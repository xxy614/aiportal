import hashlib
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from sqlalchemy import text
from .db import engine

# 复用 OpenSearch upsert：直接 import 你的模型/函数
from .search_api import DocUpsert, upsert_doc

router = APIRouter(prefix="/ingest", tags=["ingest"])


class IngestTextRequest(BaseModel):
    owner: str
    path: str
    content: str


@router.post("/text")
async def ingest_text(req: IngestTextRequest):
    # 生成稳定 doc_id（按 owner+path 做 hash；你也可以换成 path+mtime）
    doc_id = hashlib.sha1(f"{req.owner}|{req.path}".encode("utf-8")).hexdigest()[:16]

    # 1) 写 Postgres（最小：documents 表）
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO documents (doc_id, owner, path, content)
                    VALUES (:doc_id, :owner, :path, :content)
                    ON CONFLICT (doc_id)
                    DO UPDATE SET owner=:owner, path=:path, content=:content
                    """
                ),
                {"doc_id": doc_id, "owner": req.owner, "path": req.path, "content": req.content},
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Postgres write failed: {e}")

    # 2) 写 OpenSearch（走你 search_api 的 upsert）
    payload = DocUpsert(doc_id=doc_id, owner=req.owner, path=req.path, content=req.content)
    os_resp = await upsert_doc(doc_id, payload)

    return {"doc_id": doc_id, "db": "ok", "opensearch": os_resp}
