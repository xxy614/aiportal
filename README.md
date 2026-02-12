# AIPortal – Local RAG System (FastAPI + OpenSearch + DeepSeek)

## Overview

AIPortal is a local AI document portal for document ingestion, retrieval, and grounded Q&A.
It combines OpenSearch retrieval with LLM generation to support a practical RAG workflow:

**Ingest → Search → RAG → LLM answer**

At a high level, documents are ingested into storage and indexing layers, searched through OpenSearch, and then used as evidence for DeepSeek-based response generation.

---

## Architecture

- **FastAPI**: API layer and routing
- **OpenSearch**: retrieval engine (including ngram-friendly search)
- **PostgreSQL**: structured document storage (pgvector-ready foundation)
- **DeepSeek LLM (OpenAI-compatible API)**: answer generation for RAG chat
- **Static UI**: served at `/ui/`

---

## Features

- Document ingestion into storage/index pipeline
- Full-text + ngram search via OpenSearch
- RAG-based chat with evidence-driven responses
- LAN-access deployment mode
- Environment-based LLM and service configuration

---

## Installation (Windows Example)

> Assumes Python is installed and available in PATH.

1. **Clone / open project**
   ```powershell
   cd D:\AIPortal
   ```

2. **Create and activate virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure `.env`**
   - Create/edit `.env` in project root
   - Fill values as described in the next section

5. **Start OpenSearch** (if not already running)
   - Ensure `OPENSEARCH_URL` is reachable
   - Initialize index/alias if needed (see scripts under `app/scripts/`)

6. **Run FastAPI server**
   ```powershell
   python -m uvicorn app.aiportal.main:app --host 127.0.0.1 --port 8000
   ```

---

## .env Configuration

Use environment variables for all runtime service settings:

- `PG_DSN`
- `OPENSEARCH_URL`
- `OPENSEARCH_INDEX_ALIAS`
- `LLM_BASE_URL`
- `LLM_API_KEY`
- `LLM_MODEL`
- `LLM_TEMPERATURE`
- `LLM_MAX_TOKENS`

> Do not place real secrets in source control.

---

## Run Modes

### Local Mode

```powershell
python -m uvicorn app.aiportal.main:app --host 127.0.0.1 --port 8000
```

### LAN Mode

```powershell
python -m uvicorn app.aiportal.main:app --host 0.0.0.0 --port 8080
```

LAN notes:

- `127.0.0.1` = local machine only
- `0.0.0.0` = accessible from other devices on the network
- Windows firewall may need to allow inbound traffic on the selected port

Optional helper script:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_lan.ps1
```

---

## UI Access

- Local: `http://127.0.0.1:8000/ui/`
- LAN: `http://<LAN-IP>:8080/ui/`

---

## API Endpoints

- `GET /health/opensearch`
- `POST /ingest/text`
- `POST /search`
- `POST /chat`

---

## Security Notes

- Never commit `.env` to source control
- Protect and rotate LLM API keys
- Use LAN mode only inside trusted networks
- Apply proper access control before any wider exposure

---

## Roadmap

- Enhanced UI/UX improvements
- Authentication and authorization layer
- Dockerized deployment workflow
- Additional production hardening and observability
