"""
app/aiportal/chat_api.py

RAG Chat endpoint:
- POST /chat

Flow:
1) call local search() to retrieve top-k docs from OpenSearch (with return_content=True)
2) build evidence pack with stable citations
3) call LLM (Novita DeepSeek via OpenAI-compatible client)
4) return answer + citations + search hits (for UI / debugging)

Run:
  python -m uvicorn app.aiportal.main:app --reload
"""

from __future__ import annotations

from typing import Optional, List, Dict
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

# IMPORTANT: use relative import inside package
from .search_api import SearchRequest, search

# LLM client lives in app/llm_client.py (one level up from aiportal/)
from ..llm_client import get_async_llm_client, get_llm_settings

router = APIRouter(tags=["chat"])


class ChatRequest(BaseModel):
    question: str = Field(..., description="User question")
    owner: Optional[str] = Field(None, description="Optional owner filter")
    path_prefix: Optional[str] = Field(None, description="Optional path prefix filter")
    top_k: int = Field(6, ge=1, le=20, description="How many search hits to use as evidence")
    use_llm: bool = Field(True, description="If false, returns search-only results")
    include_hits: bool = Field(True, description="Include search hits in response (recommended for UI/debug)")


class EvidenceChunk(BaseModel):
    cite: str
    doc_id: str
    owner: str
    path: str
    score: float
    snippet: Optional[str] = None
    content: Optional[str] = None


class ChatResponse(BaseModel):
    mode: str
    answer: str
    citations: List[str] = Field(default_factory=list)
    hits: Optional[List[EvidenceChunk]] = None


def _make_cite(doc_id: str, path: str) -> str:
    # Stable citation format; keep it short and deterministic
    # Example: [handbook_2025.pdf#abc123]
    short_id = (doc_id or "")[:8]
    return f"[{path}#{short_id}]" if path else f"[doc#{short_id}]"


def _build_messages(question: str, chunks: List[EvidenceChunk]) -> List[Dict[str, str]]:
    # Evidence text: we keep citations on top of each chunk so model can cite precisely
    evidence_blocks = []
    for c in chunks:
        # Prefer full content; fallback to snippet
        text = (c.content or c.snippet or "").strip()
        if not text:
            continue
        evidence_blocks.append(
            f"{c.cite}\n"
            f"owner={c.owner}\n"
            f"path={c.path}\n"
            f"text:\n{text}"
        )

    evidence = "\n\n---\n\n".join(evidence_blocks)

    system = (
        "You are a factual assistant for an internal document portal.\n"
        "You MUST follow these rules:\n"
        "1) Answer ONLY using the EVIDENCE provided.\n"
        "2) If the answer is not in the evidence, say exactly: \"Not found in documents.\" and ask ONE short follow-up.\n"
        "3) Every key claim MUST include citations using the exact cite tokens shown in evidence, e.g. [path#id].\n"
        "4) Do NOT invent policies, numbers, dates, or names.\n"
        "5) Keep it concise.\n"
    )

    user = (
        f"QUESTION:\n{question}\n\n"
        f"EVIDENCE:\n{evidence}\n\n"
        "Return your response in this format:\n"
        "Answer:\n"
        "<your answer with citations>\n"
        "\n"
        "Citations:\n"
        "- <cite token 1>\n"
        "- <cite token 2>\n"
    )

    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    # 1) Search (return_content=True so we can do real RAG)
    sreq = SearchRequest(
        query=req.question,
        owner=req.owner,
        path_prefix=req.path_prefix,
        size=req.top_k,
        **{"from": 0},
        return_content=True,
    )

    sresp = await search(sreq)

    # Normalize to EvidenceChunk
    chunks: List[EvidenceChunk] = []
    for h in (sresp.hits or []):
        doc_id = getattr(h, "doc_id", "") or ""
        owner = getattr(h, "owner", "") or ""
        path = getattr(h, "path", "") or ""
        score = float(getattr(h, "score", 0.0) or 0.0)
        snippet = getattr(h, "snippet", None)

        # SearchHit has optional 'content' only when return_content=True
        content = getattr(h, "content", None)

        chunks.append(
            EvidenceChunk(
                cite=_make_cite(doc_id=doc_id, path=path),
                doc_id=doc_id,
                owner=owner,
                path=path,
                score=score,
                snippet=snippet,
                content=content,
            )
        )

    # If user wants search-only mode
    if not req.use_llm:
        return ChatResponse(
            mode="search_only",
            answer="(search only)",
            citations=[],
            hits=chunks if req.include_hits else None,
        )

    # If no evidence, short-circuit
    if not chunks:
        return ChatResponse(
            mode="rag",
            answer="Not found in documents. What document (owner/path) should I search in?",
            citations=[],
            hits=[] if req.include_hits else None,
        )

    # 2) LLM call (async-compatible client)
    client = get_async_llm_client()
    settings = get_llm_settings()
    messages = _build_messages(req.question, chunks)

    try:
        resp = await client.chat.completions.create(
            model=settings["model"],
            messages=messages,
            temperature=settings["temperature"],
            max_tokens=settings["max_tokens"],
        )
        text = resp.choices[0].message.content or ""
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM call failed: {e}")

    # 3) Extract citations (lightweight: collect any cite tokens present in output)
    # We dedupe + keep order by scanning chunks in ranking order
    citations: List[str] = []
    for c in chunks:
        if c.cite in text and c.cite not in citations:
            citations.append(c.cite)

    return ChatResponse(
        mode="rag",
        answer=text.strip(),
        citations=citations,
        hits=chunks if req.include_hits else None,
    )
