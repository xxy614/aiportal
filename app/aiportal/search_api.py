"""
app/aiportal/search_api.py

FastAPI Router providing:
- GET  /health/opensearch
- PUT  /docs/{doc_id}          (upsert into OpenSearch)
- POST /search                 (search via content.ngram; optional owner/path filters)

Environment variables:
  OPENSEARCH_URL=http://127.0.0.1:9200
  OPENSEARCH_USER=admin            (optional)
  OPENSEARCH_PASSWORD=admin        (optional)
  OPENSEARCH_INDEX_ALIAS=aiporal_docs

Run (from project root D:\\AIPortal):
  python -m uvicorn app.aiportal.main:app --reload
"""

from __future__ import annotations

import os
from typing import Any, Optional, List, Dict

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


router = APIRouter(tags=["search"])


def _env(name: str, default: Optional[str] = None) -> str:
    v = os.getenv(name)
    return v if v not in (None, "") else (default or "")


OPENSEARCH_URL = _env("OPENSEARCH_URL", "http://127.0.0.1:9200").rstrip("/")
INDEX_ALIAS = _env("OPENSEARCH_INDEX_ALIAS", "aiporal_docs")
OPENSEARCH_USER = os.getenv("OPENSEARCH_USER")
OPENSEARCH_PASSWORD = os.getenv("OPENSEARCH_PASSWORD")


def _auth():
    if OPENSEARCH_USER and OPENSEARCH_PASSWORD:
        return (OPENSEARCH_USER, OPENSEARCH_PASSWORD)
    return None


async def _os_request(
    method: str,
    path: str,
    *,
    json_body: Any = None,
    params: Dict[str, Any] | None = None
) -> Any:
    async with httpx.AsyncClient(base_url=OPENSEARCH_URL, auth=_auth(), timeout=30.0) as client:
        r = await client.request(
            method,
            path,
            params=params,
            json=json_body,
            headers={"Content-Type": "application/json"},
        )
        if r.status_code >= 400:
            # Avoid returning extremely long error bodies
            body = (r.text or "")[:2000]
            raise HTTPException(status_code=502, detail=f"OpenSearch {r.status_code}: {body}")
        if r.text.strip() == "":
            return None
        return r.json()


# --------- Models ---------

class DocUpsert(BaseModel):
    doc_id: str = Field(..., description="Document id (should match URL path)")
    owner: str
    path: str
    content: str


class SearchRequest(BaseModel):
    query: str = Field(..., description="Search text")
    owner: Optional[str] = Field(None, description="Owner filter (keyword)")
    path_prefix: Optional[str] = Field(None, description="Prefix filter for path (keyword)")
    size: int = Field(10, ge=1, le=50)
    from_: int = Field(0, ge=0, alias="from")

    # NEW: for RAG use-cases
    return_content: bool = Field(
        False,
        description="If true, include full 'content' in each hit (useful for RAG). Default false to keep responses small.",
    )


class SearchHit(BaseModel):
    doc_id: str
    owner: str
    path: str
    score: float
    snippet: Optional[str] = None

    # NEW: only present when return_content=true
    content: Optional[str] = None


class SearchResponse(BaseModel):
    total: int
    hits: List[SearchHit]


# --------- Routes ---------

@router.get("/health/opensearch")
async def health_opensearch():
    info = await _os_request("GET", "/")
    return {
        "opensearch_url": OPENSEARCH_URL,
        "index_alias": INDEX_ALIAS,
        "cluster_name": info.get("cluster_name"),
        "version": (info.get("version") or {}).get("number"),
        "status": "ok",
    }


@router.put("/docs/{doc_id}")
async def upsert_doc(doc_id: str, payload: DocUpsert):
    if payload.doc_id != doc_id:
        raise HTTPException(status_code=400, detail="doc_id in body must match path doc_id")

    resp = await _os_request(
        "PUT",
        f"/{INDEX_ALIAS}/_doc/{doc_id}",
        json_body=payload.model_dump(),
        params={"refresh": "wait_for"},
    )

    return {
        "result": resp.get("result"),
        "_index": resp.get("_index"),
        "_id": resp.get("_id"),
        "_version": resp.get("_version"),
    }


@router.post("/search", response_model=SearchResponse)
async def search(req: SearchRequest):
    # Chinese-friendly search primarily via content.ngram
    must_clause = [
        {
            "multi_match": {
                "query": req.query,
                "fields": ["content.ngram^2", "content"],
            }
        }
    ]

    filters = []
    if req.owner:
        filters.append({"term": {"owner": req.owner}})
    if req.path_prefix:
        filters.append({"prefix": {"path": req.path_prefix}})

    body = {
        "from": req.from_,
        "size": req.size,
        "query": {
            "bool": {
                "must": must_clause,
                "filter": filters,
            }
        },
        "highlight": {
            "fields": {
                "content": {"fragment_size": 120, "number_of_fragments": 2},
                "content.ngram": {"fragment_size": 120, "number_of_fragments": 2},
            }
        },
        "_source": ["doc_id", "owner", "path", "content"],
    }

    resp = await _os_request("POST", f"/{INDEX_ALIAS}/_search", json_body=body)

    total = int(((resp.get("hits") or {}).get("total") or {}).get("value") or 0)
    hits_out: list[SearchHit] = []

    for h in (resp.get("hits") or {}).get("hits") or []:
        src = h.get("_source") or {}
        hl = h.get("highlight") or {}

        snippet = None
        if isinstance(hl.get("content"), list) and hl["content"]:
            snippet = " ... ".join(hl["content"])
        elif isinstance(hl.get("content.ngram"), list) and hl["content.ngram"]:
            snippet = " ... ".join(hl["content.ngram"])
        else:
            c = src.get("content") or ""
            snippet = (c[:120] + "…") if c and len(c) > 120 else (c or None)

        hit = SearchHit(
            doc_id=str(src.get("doc_id") or h.get("_id") or ""),
            owner=str(src.get("owner") or ""),
            path=str(src.get("path") or ""),
            score=float(h.get("_score") or 0.0),
            snippet=snippet,
        )

        if req.return_content:
            hit.content = str(src.get("content") or "")

        hits_out.append(hit)

    return SearchResponse(total=total, hits=hits_out)
