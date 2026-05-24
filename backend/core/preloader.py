import os
from pathlib import Path
from loguru import logger
from core.document_processor import document_processor
from core.entity_extractor import entity_extractor
from graph.kg_builder import kg_builder

PRELOAD_DIR = Path("/app/preload_docs")

async def preload_documents():
    if not PRELOAD_DIR.exists():
        return

    existing = await kg_builder.get_all_documents()
    existing_names = {d["filename"] for d in existing}

    supported = {".pdf", ".docx", ".txt"}
    files = list(PRELOAD_DIR.glob("*"))

    for file in files:
        if file.suffix.lower() not in supported:
            continue
        if file.name in existing_names:
            logger.info(f"Skipping already ingested: {file.name}")
            continue
        try:
            logger.info(f"Preloading: {file.name}")
            parsed = await document_processor.process(str(file), file.name)
            await kg_builder.ingest_document(parsed)
            for chunk in parsed.chunks:
                entities, relations = await entity_extractor.extract(
                    chunk.text, chunk.id, parsed.id
                )
                await kg_builder.store_entities(entities, relations)
            logger.info(f"✅ Done: {file.name}")
        except Exception as e:
            logger.error(f"Failed: {file.name} — {e}")