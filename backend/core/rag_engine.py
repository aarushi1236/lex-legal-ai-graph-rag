from typing import AsyncGenerator, List
from dataclasses import dataclass, field
from loguru import logger
from graph.kg_retriever import kg_retriever, CitedChunk, ReasoningStep, RAGResult
from core.ollama_client import ollama_client


LEGAL_SYSTEM_PROMPT = """You are an expert Legal AI Assistant with deep knowledge of law, contracts, and legal reasoning.

You have been given relevant legal document excerpts retrieved from a knowledge graph. Your task is to:
1. Answer the question accurately based ONLY on the provided documents
2. Cite specific sources for every claim using [Doc: filename, Page X] format
3. Identify relevant legal principles, obligations, rights, and risks
4. If information is insufficient, clearly state what is missing
5. Never fabricate legal information not present in the documents

Format your response clearly with:
- A direct answer to the question
- Detailed analysis with citations
- Key legal implications
- Any caveats or limitations in your analysis
"""


def _build_context(chunks: List[CitedChunk]) -> str:
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        context_parts.append(
            f"[Source {i}] Document: {chunk.doc_filename} | Page {chunk.page}\n"
            f"{chunk.text}\n"
            f"{'─' * 60}"
        )
    return "\n\n".join(context_parts)


class LegalRAGEngine:
    """Orchestrates KG retrieval → context building → LLM generation."""

    async def query(self, question: str) -> RAGResult:
        logger.info(f"Processing query: {question[:80]}")

        # Retrieve relevant chunks + reasoning trace
        chunks, reasoning = await kg_retriever.retrieve(question)

        if not chunks:
            return RAGResult(
                answer="No relevant legal documents found in the knowledge base. Please upload relevant documents first.",
                cited_chunks=[],
                reasoning_trace=reasoning,
                entities_found=[],
                query_entities=[],
            )

        # Build context from top chunks
        context = _build_context(chunks[: 8])

        # Generate answer
        user_message = (
            f"Legal Question: {question}\n\n"
            f"Retrieved Legal Documents:\n{context}\n\n"
            f"Please provide a comprehensive legal analysis with citations."
        )

        answer = await ollama_client.chat(
            messages=[{"role": "user", "content": user_message}],
            system=LEGAL_SYSTEM_PROMPT,
            temperature=0.1,
        )

        return RAGResult(
            answer=answer,
            cited_chunks=chunks,
            reasoning_trace=reasoning,
            entities_found=[],
            query_entities=reasoning[1].entities_involved if len(reasoning) > 1 else [],
        )

    async def query_stream(
        self, question: str
    ) -> AsyncGenerator[dict, None]:
        """Streaming version — yields events for SSE."""

        # Phase 1: Retrieve
        yield {"type": "status", "message": "🔍 Searching knowledge graph..."}
        chunks, reasoning = await kg_retriever.retrieve(question)

        yield {"type": "status", "message": f"📚 Found {len(chunks)} relevant passages..."}

        for step in reasoning:
            yield {
                "type": "reasoning_step",
                "step": step.step,
                "description": step.description,
                "entities": step.entities_involved,
            }

        if not chunks:
            yield {
                "type": "answer_chunk",
                "content": "No relevant documents found. Please upload legal documents first.",
            }
            yield {"type": "done", "cited_chunks": [], "reasoning_trace": []}
            return

        yield {"type": "status", "message": "⚖️ Generating legal analysis..."}

        context = _build_context(chunks[:8])
        user_message = (
            f"Legal Question: {question}\n\n"
            f"Retrieved Legal Documents:\n{context}\n\n"
            f"Provide a comprehensive legal analysis with citations."
        )

        # Stream the answer tokens
        async for token in ollama_client.chat_stream(
            messages=[{"role": "user", "content": user_message}],
            system=LEGAL_SYSTEM_PROMPT,
            temperature=0.1,
        ):
            yield {"type": "answer_chunk", "content": token}

        # Final citations
        cited = [
            {
                "chunk_id": c.chunk_id,
                "doc_filename": c.doc_filename,
                "page": c.page,
                "text_preview": c.text[:200] + "...",
                "relevance_score": round(c.relevance_score, 3),
                "hop_depth": c.hop_depth,
            }
            for c in chunks[:8]
        ]
        reasoning_out = [
            {
                "step": r.step,
                "description": r.description,
                "entities": r.entities_involved,
            }
            for r in reasoning
        ]
        yield {"type": "done", "cited_chunks": cited, "reasoning_trace": reasoning_out}

    async def draft_document(self, doc_type: str, details: str) -> str:
        """Draft a legal document based on type and user-provided details."""
        draft_system = """You are an expert legal document drafter. Create professional, 
        legally sound documents based on the provided details. Include all standard clauses 
        for the document type. Add [FILL IN] placeholders where specific information is needed."""

        prompt = (
            f"Draft a {doc_type} with the following details:\n{details}\n\n"
            f"Create a complete, professional legal document with all necessary sections, "
            f"clauses, and legal language appropriate for this document type."
        )

        return await ollama_client.chat(
            messages=[{"role": "user", "content": prompt}],
            system=draft_system,
            temperature=0.2,
        )


rag_engine = LegalRAGEngine()
