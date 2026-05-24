import json
import re
from typing import List, Dict, Any
from dataclasses import dataclass
from loguru import logger
from core.ollama_client import ollama_client


@dataclass
class LegalEntity:
    id: str
    name: str
    type: str           # PARTY, CLAUSE, OBLIGATION, RIGHT, DATE, AMOUNT, COURT, LAW
    chunk_id: str
    doc_id: str
    context: str        # surrounding text snippet


@dataclass
class LegalRelation:
    source_id: str
    target_id: str
    relation_type: str  # BINDS, OBLIGATES, GRANTS_RIGHT, REFERENCES, DECIDED_BY, etc.
    chunk_id: str
    confidence: float = 1.0


EXTRACTION_PROMPT = """You are a legal knowledge graph extractor. Extract entities and relationships from the legal text below.

Return ONLY valid JSON in this exact format:
{
  "entities": [
    {"name": "...", "type": "PARTY|CLAUSE|OBLIGATION|RIGHT|DATE|AMOUNT|COURT|LAW|JURISDICTION|PENALTY", "context": "brief surrounding text"}
  ],
  "relations": [
    {"source": "entity_name", "target": "entity_name", "type": "BINDS|OBLIGATES|GRANTS_RIGHT|REFERENCES|DECIDED_BY|SUBJECT_TO|PENALIZES|EFFECTIVE_ON|INVOLVES"}
  ]
}

Rules:
- Extract 3-10 entities per chunk, focus on legally significant ones
- Only create relations between entities you extracted
- Types must be UPPERCASE from the lists above
- Keep entity names concise (under 60 chars)
- Be precise; this is for legal reasoning

Legal text:
"""


class EntityExtractor:
    """Extracts legal entities and relationships from text using Ollama."""

    async def extract(
        self, chunk_text: str, chunk_id: str, doc_id: str
    ) -> tuple[List[LegalEntity], List[LegalRelation]]:
        try:
            raw = await ollama_client.chat(
                messages=[{"role": "user", "content": EXTRACTION_PROMPT + chunk_text[:1200]}],
                temperature=0.0,
            )
            data = self._parse_json(raw)
        except Exception as e:
            logger.warning(f"Entity extraction failed for {chunk_id}: {e}")
            return [], []

        entities = []
        entity_name_to_id: Dict[str, str] = {}

        for i, e in enumerate(data.get("entities", [])):
            eid = f"{chunk_id}_ent_{i}"
            entity_name_to_id[e.get("name", "")] = eid
            entities.append(
                LegalEntity(
                    id=eid,
                    name=e.get("name", "Unknown"),
                    type=e.get("type", "OTHER"),
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    context=e.get("context", "")[:200],
                )
            )

        relations = []
        for r in data.get("relations", []):
            src_name = r.get("source", "")
            tgt_name = r.get("target", "")
            if src_name in entity_name_to_id and tgt_name in entity_name_to_id:
                relations.append(
                    LegalRelation(
                        source_id=entity_name_to_id[src_name],
                        target_id=entity_name_to_id[tgt_name],
                        relation_type=r.get("type", "REFERENCES"),
                        chunk_id=chunk_id,
                    )
                )

        return entities, relations

    def _parse_json(self, raw: str) -> Dict[str, Any]:
        """Robustly parse JSON from LLM output."""
        # Try direct parse
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass
        # Extract JSON block
        match = re.search(r"\{[\s\S]*\}", raw)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        return {"entities": [], "relations": []}


entity_extractor = EntityExtractor()
