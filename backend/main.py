from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from core.preloader import preload_documents

from core.config import settings
from graph.neo4j_manager import neo4j_manager
from graph.kg_builder import kg_builder
from api.documents import router as documents_router
from api.query import router as query_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(" Starting Legal AI Assistant API...")
    try:
        await neo4j_manager.connect()
        logger.info(" Neo4j ready")
    except Exception as e:
        logger.error(f" Neo4j connection failed: {e}")
        await preload_documents()

    yield

    # Shutdown
    await neo4j_manager.disconnect()
    logger.info(" Legal AI Assistant API shut down")


app = FastAPI(
    title="Legal AI Assistant API",
    description=(
        "Knowledge Graph RAG-powered Legal AI — multi-hop reasoning, "
        "verifiable citations, contract drafting"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(documents_router, prefix="/api/v1")
app.include_router(query_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "app": "Legal AI Assistant",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running",
    }


@app.get("/api/v1/health")
async def health():
    from core.ollama_client import ollama_client
    ollama_ok = await ollama_client.health_check()
    stats = await kg_builder.get_graph_stats()
    return {
        "status": "healthy",
        "ollama": "connected" if ollama_ok else "disconnected",
        "neo4j": "connected",
        "graph_stats": stats,
    }


@app.get("/api/v1/models")
async def list_models():
    from core.ollama_client import ollama_client
    models = await ollama_client.list_models()
    return {"models": models}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
        log_level="info",
    )
