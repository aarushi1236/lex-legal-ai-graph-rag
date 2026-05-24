import math
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass, field
from loguru import logger
from graph.neo4j_manager import neo4j_manager
from core.ollama_client import ollama_client
from core.config import settings


@dataclass
class CitedChunk:
    chunk_id: str
    text: str
    doc_id: str
    doc_filename: str
    page: int
    relevance_score: float
    hop_depth: int              # 0 = direct hit, 1+ = traversal


@dataclass
class ReasoningStep:
    step: int
    description: str
    entities_involved: List[str]
    chunks_used: List[str]


@dataclass
class RAGResult:
    answer: str
    cited_chunks: List[CitedChunk]
    reasoning_trace: List[ReasoningStep]
    entities_found: List[Dict[str, Any]]
    query_entities: List[str]


class KGRetriever:
    """Multi-hop Knowledge Graph RAG retriever."""

    def __init__(self):
        self.max_hop_depth = settings.max_hop_depth
        self.top_k = settings.top_k_results

    async def retrieve(self, query: str) -> Tuple[List[CitedChunk], List[ReasoningStep]]:
        reasoning = []
        all_chunks: Dict[str, CitedChunk] = {}

        # Step 1: Embed the query
        step1 = ReasoningStep(
            step=1,
            description=f"Embedding query: '{query[:80]}...' for vector similarity search",
            entities_involved=[],
            chunks_used=[],
        )
        query_embedding = await ollama_client.embed(query)

        # Step 2: Vector similarity search on chunks
        vector_chunks = await self._vector_search(query_embedding)
        step1.chunks_used = [c["chunk_id"] for c in vector_chunks[:3]]
        reasoning.append(step1)

        for c in vector_chunks:
            cid = c["chunk_id"]
            if cid not in all_chunks:
                all_chunks[cid] = CitedChunk(
                    chunk_id=cid,
                    text=c["text"],
                    doc_id=c["doc_id"],
                    doc_filename=c["filename"],
                    page=c["page"],
                    relevance_score=c["score"],
                    hop_depth=0,
                )

        # Step 3: Extract query entities via LLM
        query_entities = await self._extract_query_entities(query)
        reasoning.append(
            ReasoningStep(
                step=2,
                description=f"Identified legal entities in query: {', '.join(query_entities) or 'none'}",
                entities_involved=query_entities,
                chunks_used=[],
            )
        )

        # Step 4: Multi-hop graph traversal
        if query_entities:
            hop_chunks, hop_steps = await self._multi_hop_traversal(query_entities)
            for step in hop_steps:
                step.step = len(reasoning) + 1
                reasoning.append(step)
            for c in hop_chunks:
                if c.chunk_id not in all_chunks:
                    all_chunks[c.chunk_id] = c

        # Step 5: Full-text fallback if we have < top_k results
        if len(all_chunks) < self.top_k:
            ft_chunks = await self._fulltext_search(query)
            for c in ft_chunks:
                if c.chunk_id not in all_chunks:
                    all_chunks[c.chunk_id] = c

        # Rank and return top-k
        ranked = sorted(all_chunks.values(), key=lambda x: (-x.relevance_score, x.hop_depth))
        return ranked[: self.top_k * 2], reasoning

    async def _vector_search(self, embedding: List[float]) -> List[Dict]:
        """Cosine similarity search — computed in Cypher."""
        if not embedding:
            return []
        results = await neo4j_manager.run_query(
            """
            MATCH (c:Chunk)-[:HAS_CHUNK|HAS_CHUNK*0..1]-(d:Document)
            WHERE c.embedding IS NOT NULL AND size(c.embedding) > 0
            WITH c, d,
                 reduce(dot=0.0, i IN range(0, size(c.embedding)-1) |
                   dot + c.embedding[i] * $embedding[i]) /
                 (sqrt(reduce(n1=0.0, x IN c.embedding | n1 + x*x)) *
                  sqrt(reduce(n2=0.0, x IN $embedding  | n2 + x*x)) + 0.0001
                 ) AS score
            WHERE score > 0.3
            RETURN c.id AS chunk_id, c.text AS text, c.page AS page,
                   d.id AS doc_id, d.filename AS filename, score
            ORDER BY score DESC
            LIMIT $top_k
            """,
            {"embedding": embedding, "top_k": self.top_k},
        )
        return results

    async def _extract_query_entities(self, query: str) -> List[str]:
        try:
            raw = await ollama_client.chat(
                messages=[
                    {
                        "role": "user",
                        "content": (
                            f"Extract the key legal entities (party names, clause types, "
                            f"legal concepts, obligations) from this query. "
                            f"Return ONLY a JSON array of strings, nothing else.\n\nQuery: {query}"
                        ),
                    }
                ],
                temperature=0.0,
            )
            import json, re
            match = re.search(r"\[.*?\]", raw, re.DOTALL)
            if match:
                return json.loads(match.group())[:8]
        except Exception as e:
            logger.warning(f"Query entity extraction failed: {e}")
        return []

    async def _multi_hop_traversal(
        self, entity_names: List[str]
    ) -> Tuple[List[CitedChunk], List[ReasoningStep]]:
        """Traverse the knowledge graph up to max_hop_depth hops."""
        steps = []
        all_chunks: Dict[str, CitedChunk] = {}

        for hop in range(1, self.max_hop_depth + 1):
            results = await neo4j_manager.run_query(
                f"""
                MATCH (e:Entity)
                WHERE any(name IN $entity_names WHERE toLower(e.name) CONTAINS toLower(name))
                MATCH path = (e)-[*1..{hop}]-(e2:Entity)
                MATCH (c:Chunk)-[:MENTIONS]->(e2)
                MATCH (c)<-[:HAS_CHUNK]-(d:Document)
                WITH c, d, e2, length(path) AS dist
                RETURN DISTINCT c.id AS chunk_id, c.text AS text, c.page AS page,
                       d.id AS doc_id, d.filename AS filename,
                       collect(DISTINCT e2.name)[..3] AS related_entities,
                       1.0 / (1.0 + dist) AS score
                ORDER BY score DESC
                LIMIT $limit
                """,
                {"entity_names": entity_names, "limit": self.top_k},
            )

            hop_chunk_ids = []
            related = set()
            for r in results:
                cid = r["chunk_id"]
                hop_chunk_ids.append(cid)
                related.update(r.get("related_entities", []))
                if cid not in all_chunks:
                    all_chunks[cid] = CitedChunk(
                        chunk_id=cid,
                        text=r["text"],
                        doc_id=r["doc_id"],
                        doc_filename=r["filename"],
                        page=r["page"],
                        relevance_score=r["score"],
                        hop_depth=hop,
                    )

            if hop_chunk_ids:
                steps.append(
                    ReasoningStep(
                        step=hop + 2,
                        description=(
                            f"Hop {hop}: traversed graph from {entity_names[:2]} → "
                            f"found {len(hop_chunk_ids)} related chunks via entities: "
                            f"{', '.join(list(related)[:4])}"
                        ),
                        entities_involved=list(related)[:4],
                        chunks_used=hop_chunk_ids[:3],
                    )
                )

        return list(all_chunks.values()), steps

    async def _fulltext_search(self, query: str) -> List[CitedChunk]:
        """Neo4j full-text index fallback."""
        # Sanitize query for Lucene
        safe_q = query.replace('"', "").replace("'", "")[:200]
        try:
            results = await neo4j_manager.run_query(
                """
                CALL db.index.fulltext.queryNodes('chunk_text', $query, {limit: 5})
                YIELD node AS c, score
                MATCH (c)<-[:HAS_CHUNK]-(d:Document)
                RETURN c.id AS chunk_id, c.text AS text, c.page AS page,
                       d.id AS doc_id, d.filename AS filename, score * 0.7 AS score
                """,
                {"query": safe_q},
            )
            return [
                CitedChunk(
                    chunk_id=r["chunk_id"],
                    text=r["text"],
                    doc_id=r["doc_id"],
                    doc_filename=r["filename"],
                    page=r["page"],
                    relevance_score=r["score"],
                    hop_depth=0,
                )
                for r in results
            ]
        except Exception as e:
            logger.warning(f"Full-text search failed: {e}")
            return []


kg_retriever = KGRetriever()
