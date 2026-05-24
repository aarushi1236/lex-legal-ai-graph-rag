import re
import uuid
from pathlib import Path
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass, field

import pdfplumber
import docx
from loguru import logger
from core.config import settings


@dataclass
class TextChunk:
    id: str
    text: str
    page: int
    chunk_index: int
    doc_id: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ParsedDocument:
    id: str
    filename: str
    doc_type: str          # contract, case_law, statute, brief, other
    full_text: str
    chunks: List[TextChunk]
    metadata: Dict[str, Any] = field(default_factory=dict)


class DocumentProcessor:
    """Extracts, cleans, and chunks legal documents."""

    LEGAL_SECTION_PATTERNS = [
        r"(?i)(WHEREAS|NOW THEREFORE|ARTICLE\s+\d+|SECTION\s+\d+|§\s*\d+)",
        r"(?i)(RECITALS|DEFINITIONS|REPRESENTATIONS|WARRANTIES|COVENANTS)",
        r"(?i)(WHEREAS|IN WITNESS WHEREOF|SCHEDULE|EXHIBIT)",
    ]

    def __init__(self):
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap

    async def process(self, file_path: str, original_filename: str) -> ParsedDocument:
        path = Path(file_path)
        ext = path.suffix.lower()

        logger.info(f"Processing document: {original_filename} ({ext})")

        if ext == ".pdf":
            text, page_map = self._extract_pdf(file_path)
        elif ext in (".docx", ".doc"):
            text, page_map = self._extract_docx(file_path)
        elif ext == ".txt":
            text, page_map = self._extract_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

        doc_id = str(uuid.uuid4())
        doc_type = self._classify_document(text, original_filename)
        clean_text = self._clean_text(text)
        chunks = self._chunk_text(clean_text, page_map, doc_id)

        return ParsedDocument(
            id=doc_id,
            filename=original_filename,
            doc_type=doc_type,
            full_text=clean_text,
            chunks=chunks,
            metadata={"extension": ext, "total_chunks": len(chunks)},
        )

    def _extract_pdf(self, path: str) -> Tuple[str, Dict[int, int]]:
        """Returns (full_text, char_to_page_map)."""
        pages_text = []
        page_map = {}  # char_offset -> page_number
        offset = 0

        with pdfplumber.open(path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text() or ""
                page_text = page_text.strip() + "\n"
                pages_text.append(page_text)
                for i in range(len(page_text)):
                    page_map[offset + i] = page_num
                offset += len(page_text)

        return "".join(pages_text), page_map

    def _extract_docx(self, path: str) -> Tuple[str, Dict[int, int]]:
        doc = docx.Document(path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs)
        # DOCX has no native page info — assign page 1
        return text, {i: 1 for i in range(len(text))}

    def _extract_txt(self, path: str) -> Tuple[str, Dict[int, int]]:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        return text, {i: 1 for i in range(len(text))}

    def _clean_text(self, text: str) -> str:
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"(\n\s*){3,}", "\n\n", text)
        text = re.sub(r"[^\x20-\x7E\n]", " ", text)
        return text.strip()

    def _classify_document(self, text: str, filename: str) -> str:
        """Heuristic doc-type classifier."""
        text_lower = (text[:2000] + filename).lower()
        if any(w in text_lower for w in ["contract", "agreement", "whereas", "parties"]):
            return "contract"
        if any(w in text_lower for w in ["plaintiff", "defendant", "court", "judgment", "v."]):
            return "case_law"
        if any(w in text_lower for w in ["statute", "act", "section", "legislature", "§"]):
            return "statute"
        if any(w in text_lower for w in ["brief", "motion", "petition", "respondent"]):
            return "brief"
        return "other"

    def _chunk_text(
        self, text: str, page_map: Dict[int, int], doc_id: str
    ) -> List[TextChunk]:
        """Split text into overlapping chunks, preserving legal section boundaries."""
        chunks = []
        size = self.chunk_size
        overlap = self.chunk_overlap
        start = 0
        idx = 0

        while start < len(text):
            end = min(start + size, len(text))

            # Try to end at a sentence boundary
            if end < len(text):
                for boundary in [".\n", ". ", "\n\n", "\n"]:
                    pos = text.rfind(boundary, start + size // 2, end)
                    if pos != -1:
                        end = pos + len(boundary)
                        break

            chunk_text = text[start:end].strip()
            if chunk_text:
                page = page_map.get(start, 1)
                chunks.append(
                    TextChunk(
                        id=f"{doc_id}_chunk_{idx}",
                        text=chunk_text,
                        page=page,
                        chunk_index=idx,
                        doc_id=doc_id,
                    )
                )
                idx += 1

            start = end - overlap if end < len(text) else len(text)

        logger.info(f"Created {len(chunks)} chunks from document {doc_id}")
        return chunks


document_processor = DocumentProcessor()
