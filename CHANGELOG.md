# AIPortal Change Log

This file tracks project-level documentation and code updates.

## [2026-02-11]

### Added
- Added `plan.md` with a full general logic summary of the current AIPortal architecture and request flows.
- Added `CHANGELOG.md` to keep a running record of all future changes.

### Notes
- Environment/context note from request: **AI Portal on Windows 11 Pro (Rocky)**.
- Going forward, each meaningful change should append a new dated entry in this file.

---

## [2026-02-11] DeepSeek RAG + UI alignment update

### Updated
- `app/llm_client.py`
  - Added async-compatible client factory `get_async_llm_client()` using OpenAI-compatible `AsyncOpenAI`.
  - Kept env-driven settings and sync client behavior intact.

- `app/aiportal/chat_api.py`
  - Switched LLM call to async client (`await client.chat.completions.create(...)`) for non-blocking FastAPI usage.
  - Preserved RAG flow: retrieve top_k hits from OpenSearch, build prompt using full content/snippet fallback, call DeepSeek, return `mode/answer/citations/hits`.
  - Kept `/chat` response shape stable and compatible with existing API behavior.

- `app/aiportal/static/index.html`
  - Default backend base URL set to `http://127.0.0.1:8000`.
  - Added configurable base URL input and badge/preview display.
  - Added cache-buster (`?_ts=Date.now()`) to all API calls.
  - Updated `/chat` payload fields to `question, owner, top_k, use_llm, include_hits`.
  - Ensured `/search` payload includes `return_content`.
  - Improved response rendering for both SearchResponse and ChatResponse while keeping overall UI structure.
  - Fixed ingest payload to match backend `/ingest/text` schema (removed `doc_id` from request body).

### Unchanged (by design)
- `app/aiportal/search_api.py`
- `app/aiportal/ingest_api.py`
- API route paths remain unchanged.

---

## [2026-02-11] Intranet/LAN run support

### Added
- `scripts/run_lan.ps1`
  - Starts uvicorn for LAN access with all-interface bind by default:
    - `--host 0.0.0.0 --port 8080`
  - Supports optional parameters:
    - `-HostAddress` (default `0.0.0.0`)
    - `-Port` (default `8080`)

### Updated
- `app/aiportal/main.py`
  - Added short LAN deployment note explaining:
    1) `127.0.0.1` is local-only
    2) LAN access uses `0.0.0.0` + machine IP (`http://<machine-ip>:8080/ui/`)
    3) firewall may need to allow the selected port

### Confirmed
- UI remains at `/ui/`
- API paths unchanged: `/search`, `/ingest/text`, `/chat`
