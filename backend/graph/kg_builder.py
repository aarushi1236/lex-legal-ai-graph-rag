from typing import List
from loguru import logger
from graph.neo4j_manager import neo4j_manager
from core.document_processor import ParsedDocument, TextChunk
from core.entity_extractor import LegalEntity, LegalRelation
from core.ollama_client import ollama_client


class KnowledgeGraphBuilder:
    """Builds the legal knowledge graph in Neo4j."""

    async def ingest_document(self, doc: ParsedDocument) -> None:
        logger.info(f"Ingesting document {doc.id} ({doc.filename})")

        # 1. Create Document node
        await neo4j_manager.run_query(
            """
            MERGE (d:Document {id: $id})
            SET d.filename = $filename,
                d.doc_type = $doc_type,
                d.created_at = datetime(),
                d.chunk_count = $chunk_count
            """,
            {
                "id": doc.id,
                "filename": doc.filename,
                "doc_type": doc.doc_type,
                "chunk_count": len(doc.chunks),
            },
        )

        # 2. Create Chunk nodes + embed them
        for chunk in doc.chunks:
            await self._store_chunk(chunk, doc.filename)

        logger.info(f"Stored {len(doc.chunks)} chunks for {doc.id}")

    async def _store_chunk(self, chunk: TextChunk, doc_filename: str) -> None:
        # Generate embedding
        try:
            embedding = await ollama_client.embed(chunk.text)
        except Exception as e:
            logger.warning(f"Embedding failed for {chunk.id}: {e}")
            embedding = []

        await neo4j_manager.run_query(
            """
            MERGE (c:Chunk {id: $id})
            SET c.text = $text,
                c.page = $page,
                c.chunk_index = $chunk_index,
                c.doc_id = $doc_id,
                c.embedding = $embedding
            WITH c
            MATCH (d:Document {id: $doc_id})
            MERGE (d)-[:HAS_CHUNK]->(c)
            """,
            {
                "id": chunk.id,
                "text": chunk.text,
                "page": chunk.page,
                "chunk_index": chunk.chunk_index,
                "doc_id": chunk.doc_id,
                "embedding": embedding,
            },
        )

    async def store_entities(
        self, entities: List[LegalEntity], relations: List[LegalRelation]
    ) -> None:
        # Store entities
        for entity in entities:
            await neo4j_manager.run_query(
                """
                MERGE (e:Entity {id: $id})
                SET e.name = $name,
                    e.type = $type,
                    e.context = $context,
                    e.doc_id = $doc_id
                WITH e
                MATCH (c:Chunk {id: $chunk_id})
                MERGE (c)-[:MENTIONS]->(e)
                """,
                {
                    "id": entity.id,
                    "name": entity.name,
                    "type": entity.type,
                    "context": entity.context,
                    "doc_id": entity.doc_id,
                    "chunk_id": entity.chunk_id,
                },
            )

        # Store relations
        for rel in relations:
            await neo4j_manager.run_query(
                f"""
                MATCH (a:Entity {{id: $source_id}})
                MATCH (b:Entity {{id: $target_id}})
                MERGE (a)-[r:{rel.relation_type}]->(b)
                SET r.chunk_id = $chunk_id,
                    r.confidence = $confidence
                """,
                {
                    "source_id": rel.source_id,
                    "target_id": rel.target_id,
                    "chunk_id": rel.chunk_id,
                    "confidence": rel.confidence,
                },
            )

    async def get_all_documents(self) -> list:
        return await neo4j_manager.run_query(
            """
            MATCH (d:Document)
            RETURN d.id AS id, d.filename AS filename,
                   d.doc_type AS doc_type, d.chunk_count AS chunk_count,
                   toString(d.created_at) AS created_at
            ORDER BY d.created_at DESC
            """
        )

    async def delete_document(self, doc_id: str) -> None:
        await neo4j_manager.run_query(
            """
            MATCH (d:Document {id: $doc_id})
            OPTIONAL MATCH (d)-[:HAS_CHUNK]->(c:Chunk)
            OPTIONAL MATCH (c)-[:MENTIONS]->(e:Entity)
            DETACH DELETE d, c, e
            """,
            {"doc_id": doc_id},
        )
        logger.info(f"Deleted document {doc_id} and all related nodes")

    async def get_graph_stats(self) -> dict:
        result = await neo4j_manager.run_query(
            """
            MATCH (d:Document) WITH count(d) AS docs
            MATCH (c:Chunk)    WITH docs, count(c) AS chunks
            MATCH (e:Entity)   WITH docs, chunks, count(e) AS entities
            MATCH ()-[r]->()   WITH docs, chunks, entities, count(r) AS rels
            RETURN docs, chunks, entities, rels
            """
        )
        return result[0] if result else {"docs": 0, "chunks": 0, "entities": 0, "rels": 0}


kg_builder = KnowledgeGraphBuilder()
