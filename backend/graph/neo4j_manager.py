from neo4j import AsyncGraphDatabase, AsyncDriver
from loguru import logger
from core.config import settings
from typing import Optional


class Neo4jManager:
    """Manages Neo4j connection and schema initialization."""

    _driver: Optional[AsyncDriver] = None

    @classmethod
    async def connect(cls):
        cls._driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
        await cls._driver.verify_connectivity()
        logger.info("✅ Connected to Neo4j")
        await cls._init_schema()

    @classmethod
    async def disconnect(cls):
        if cls._driver:
            await cls._driver.close()
            logger.info("Neo4j connection closed")

    @classmethod
    def get_driver(cls) -> AsyncDriver:
        if not cls._driver:
            raise RuntimeError("Neo4j driver not initialized. Call connect() first.")
        return cls._driver

    @classmethod
    async def _init_schema(cls):
        """Create constraints and indexes for the knowledge graph."""
        schema_queries = [
            # Documents
            "CREATE CONSTRAINT doc_id IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE",
            "CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.id IS UNIQUE",
            # Entities
            "CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE",
            # Indexes for fast lookup
            "CREATE INDEX doc_type IF NOT EXISTS FOR (d:Document) ON (d.doc_type)",
            "CREATE INDEX entity_type IF NOT EXISTS FOR (e:Entity) ON (e.type)",
            "CREATE INDEX entity_name IF NOT EXISTS FOR (e:Entity) ON (e.name)",
            # Full-text search
            """
            CREATE FULLTEXT INDEX chunk_text IF NOT EXISTS
            FOR (c:Chunk) ON EACH [c.text]
            """,
        ]
        async with cls._driver.session() as session:
            for q in schema_queries:
                try:
                    await session.run(q)
                except Exception as e:
                    logger.warning(f"Schema query skipped: {e}")
        logger.info("✅ Neo4j schema initialized")

    @classmethod
    async def run_query(cls, query: str, params: dict = None):
        async with cls._driver.session() as session:
            result = await session.run(query, params or {})
            return await result.data()


neo4j_manager = Neo4jManager()
