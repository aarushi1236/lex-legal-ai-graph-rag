# ⚖️ Lex — Legal AI Assistant

Lex is a full-stack Legal AI Assistant that lets you upload legal documents and ask questions about them — getting back answers with exact citations, reasoning traces, and source references. It uses a Knowledge Graph to connect information across multiple documents, so it can answer complex questions that span several files at once.

Built with FastAPI, Neo4j, Groq, and React. Runs on your own machine.

---

## What it actually does

You upload a contract, judgment, or statute. Lex breaks it into chunks, extracts legal entities (parties, obligations, clauses, penalties), and builds a graph connecting all of them. When you ask a question, it doesn't just do a keyword search — it traverses the graph to find related information across documents, then generates a cited answer explaining exactly how it got there.

For example: *"What penalties does Party A face for breach?"* — even if the penalty clause never mentions Party A by name, Lex follows the graph: `Party A → bound by → Contract → contains → Penalty Clause → amount → ₹50,00,000`.

---

## Current Stack

| Component | What's running |
|---|---|
| **LLM** | Groq (`llama-3.1-8b-instant`) — fast, free |
| **Embeddings** | Ollama (`nomic-embed-text`) — local |
| **Graph DB** | Neo4j 5.19 — local via Docker |
| **Backend** | FastAPI + Python |
| **Frontend** | React + Vite + Tailwind |
| **Deployment** | Docker Compose |

---

## Features

- **Multi-hop reasoning** — follows entity relationships up to 3 hops deep across documents
- **Verifiable citations** — every answer links back to the exact document and page
- **Reasoning trace** — expandable panel shows exactly how the answer was derived
- **Document support** — PDF, DOCX, TXT (contracts, judgments, statutes, briefs)
- **Document drafting** — generates NDAs, employment contracts, lease agreements, and more
- **Persistent storage** — documents are ingested once and stored permanently in Neo4j

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) — must be running
- [Ollama](https://ollama.ai/download) — for embeddings
- [Groq API key](https://console.groq.com) — free, sign up takes 2 minutes

---

## Setup

**1. Pull the embedding model**
```bash
ollama pull nomic-embed-text
```

**2. Start Ollama so Docker can reach it**
```bash
# Windows PowerShell
$env:OLLAMA_HOST="0.0.0.0:11434"
$env:OLLAMA_ORIGINS="*"
ollama serve
```
Keep this terminal open.

**3. Add your Groq key**

Open `backend/core/ollama_client.py` and set your key:
```python
groq_client = AsyncGroq(api_key="gsk_your_key_here")
```

**4. Start everything**
```bash
docker compose up --build
```

Wait about 60 seconds for Neo4j to fully start. Then open:
- **App** → http://localhost:3000
- **API docs** → http://localhost:8000/docs
- **Neo4j browser** → http://localhost:7474

---

## Daily use

Every time you want to use the app:

```bash
# Terminal 1 — start Ollama
$env:OLLAMA_HOST="0.0.0.0:11434"
$env:OLLAMA_ORIGINS="*"
ollama serve

# Terminal 2 — start the app
docker compose up
```

To stop: `docker compose down` — your documents and graph data are saved automatically.

> ⚠️ Never run `docker compose down -v` — the `-v` flag deletes all your stored data.

---

## Adding documents

**Manually** — drag and drop any PDF, DOCX, or TXT into the Documents tab. Takes a few seconds per document.

**Auto-ingest on startup** — drop files into `backend/preload_docs/`. They'll be ingested automatically when the app starts. Already-ingested files are skipped, so restarts are fast.

Documents are stored permanently in Neo4j. You only ever ingest once.

---

## How it works under the hood

### Ingestion
1. PDF/DOCX/TXT is parsed and cleaned
2. Split into ~800-token overlapping chunks
3. Each chunk is embedded with `nomic-embed-text` and stored in Neo4j
4. Groq extracts legal entities and relationships from each chunk
5. Entities and relations are added to the knowledge graph

### Query
1. Your question is embedded and matched against chunks by cosine similarity
2. Groq identifies the legal concepts in your question
3. The graph is traversed up to 3 hops to find related information
4. Full-text search fills any gaps
5. Top results are sent to Groq which writes a cited answer and streams it back

### Graph schema
```
(Document)-[:HAS_CHUNK]->(Chunk)-[:MENTIONS]->(Entity)
(Entity)-[:OBLIGATES|GRANTS_RIGHT|REFERENCES|PENALIZES|...]->(Entity)
```

---

## API

| Endpoint | Method | What it does |
|---|---|---|
| `/api/v1/documents/upload` | POST | Upload and ingest a document |
| `/api/v1/documents/` | GET | List all ingested documents |
| `/api/v1/documents/{id}` | DELETE | Remove a document |
| `/api/v1/query/stream` | POST | Ask a question (streaming) |
| `/api/v1/query/draft` | POST | Draft a legal document |
| `/api/v1/health` | GET | System status and graph stats |

Full interactive docs at `http://localhost:8000/docs`

---

## Troubleshooting

**Ollama shows disconnected in health check**
Make sure you started Ollama with `OLLAMA_ORIGINS="*"` and `OLLAMA_HOST="0.0.0.0:11434"` before running Docker.

**Backend crashes on startup**
Neo4j takes ~30-60 seconds to start. The backend will retry automatically up to 5 times. Just wait.

**Network error in the frontend**
Check `http://localhost:8000/api/v1/health` — if that works, the frontend nginx proxy may need your local IP. Update `frontend/nginx.conf` to use `http://host.docker.internal:8000`.

**Want to start completely fresh**
```bash
docker compose down -v   # deletes all data
docker compose up --build
```

---

## Planned improvements

- Indian Kanoon integration (API access pending)
- Google AI Studio embeddings for faster ingestion
- Bulk ingestion script for large document sets
- User authentication for multi-user deployment
