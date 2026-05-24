import os
import tempfile
from typing import List
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from pydantic import BaseModel
from loguru import logger

from core.document_processor import document_processor
from core.entity_extractor import entity_extractor
from graph.kg_builder import kg_builder

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


class DocumentResponse(BaseModel):
    id: str
    filename: str
    doc_type: str
    chunk_count: int
    created_at: str = ""


class IngestStatusResponse(BaseModel):
    doc_id: str
    filename: str
    status: str
    message: str


# Track ingestion status in memory (use Redis in production)
ingestion_status: dict = {}


@router.post("/upload", response_model=IngestStatusResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Upload and ingest a legal document into the knowledge graph."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            400, f"Unsupported file type: {ext}. Allowed: {ALLOWED_EXTENSIONS}"
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "File too large. Maximum size is 50MB.")

    # Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    # Start background ingestion
    background_tasks.add_task(
        _ingest_document_task, tmp_path, file.filename or "document"
    )

    # Return placeholder — client polls /status/{doc_id}
    placeholder_id = "pending_" + os.path.basename(tmp_path)
    ingestion_status[placeholder_id] = {
        "status": "processing",
        "message": "Document is being processed...",
        "filename": file.filename,
    }

    return IngestStatusResponse(
        doc_id=placeholder_id,
        filename=file.filename or "",
        status="processing",
        message="Document ingestion started. Poll /status/{doc_id} for updates.",
    )


async def _ingest_document_task(tmp_path: str, original_filename: str):
    placeholder_id = "pending_" + os.path.basename(tmp_path)
    try:
        ingestion_status[placeholder_id] = {
            "status": "processing",
            "message": "Parsing document...",
            "filename": original_filename,
        }

        # Parse + chunk
        parsed_doc = await document_processor.process(tmp_path, original_filename)

        ingestion_status[placeholder_id]["message"] = (
            f"Extracting entities from {len(parsed_doc.chunks)} chunks..."
        )

        # Store document + chunks
        await kg_builder.ingest_document(parsed_doc)

        # Extract entities from each chunk (batch)
        for chunk in parsed_doc.chunks:
            entities, relations = await entity_extractor.extract(
                chunk.text, chunk.id, parsed_doc.id
            )
            await kg_builder.store_entities(entities, relations)

        ingestion_status[placeholder_id] = {
            "status": "completed",
            "message": f"Successfully ingested {len(parsed_doc.chunks)} chunks",
            "doc_id": parsed_doc.id,
            "filename": original_filename,
        }
        logger.info(f"✅ Ingestion complete: {original_filename}")

    except Exception as e:
        logger.error(f"Ingestion failed for {original_filename}: {e}")
        ingestion_status[placeholder_id] = {
            "status": "failed",
            "message": str(e),
            "filename": original_filename,
        }
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


@router.get("/status/{placeholder_id}")
async def get_ingestion_status(placeholder_id: str):
    """Poll ingestion status."""
    status = ingestion_status.get(placeholder_id)
    if not status:
        raise HTTPException(404, "Ingestion task not found")
    return status


@router.get("/", response_model=List[DocumentResponse])
async def list_documents():
    """List all ingested documents."""
    docs = await kg_builder.get_all_documents()
    return [DocumentResponse(**d) for d in docs]


@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    """Remove a document and all its graph data."""
    await kg_builder.delete_document(doc_id)
    return {"message": f"Document {doc_id} deleted successfully"}
