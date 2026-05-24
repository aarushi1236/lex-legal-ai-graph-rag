import json
from typing import Optional
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from core.rag_engine import rag_engine

router = APIRouter(prefix="/query", tags=["query"])


class QueryRequest(BaseModel):
    question: str
    stream: bool = True


class DraftRequest(BaseModel):
    doc_type: str   # e.g. "Non-Disclosure Agreement", "Employment Contract"
    details: str    # user-provided details


class QueryResponse(BaseModel):
    answer: str
    cited_chunks: list
    reasoning_trace: list
    query_entities: list


@router.post("/", response_model=QueryResponse)
async def query_documents(req: QueryRequest):
    """Non-streaming legal query."""
    result = await rag_engine.query(req.question)
    return QueryResponse(
        answer=result.answer,
        cited_chunks=[
            {
                "chunk_id": c.chunk_id,
                "doc_filename": c.doc_filename,
                "page": c.page,
                "text_preview": c.text[:200] + "...",
                "relevance_score": round(c.relevance_score, 3),
                "hop_depth": c.hop_depth,
            }
            for c in result.cited_chunks[:8]
        ],
        reasoning_trace=[
            {"step": r.step, "description": r.description, "entities": r.entities_involved}
            for r in result.reasoning_trace
        ],
        query_entities=result.query_entities,
    )


@router.post("/stream")
async def query_stream(req: QueryRequest):
    """
    Server-Sent Events streaming endpoint.
    Each event is a JSON object with a `type` field.
    """
    async def event_generator():
        async for event in rag_engine.query_stream(req.question):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/draft")
async def draft_document(req: DraftRequest):
    """Draft a legal document."""
    draft = await rag_engine.draft_document(req.doc_type, req.details)
    return {"doc_type": req.doc_type, "draft": draft}
