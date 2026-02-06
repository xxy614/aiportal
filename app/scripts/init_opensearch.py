"""
scripts/init_opensearch.py

Creates an OpenSearch index (versioned) with a Chinese-friendly ngram subfield:
  content.ngram

Then atomically switches an alias (default: aiporal_docs) to the new index.
Optionally reindexes data from the existing alias target into the new index.

Environment variables:
  OPENSEARCH_URL=http://127.0.0.1:9200
  OPENSEARCH_USER=admin            (optional, if security enabled)
  OPENSEARCH_PASSWORD=admin        (optional, if security enabled)
  OPENSEARCH_INDEX_ALIAS=aiporal_docs
  OPENSEARCH_REINDEX_FROM_ALIAS=true|false   (default true)

Usage:
  cd D:\AIPortal\app
  python .\scripts\init_opensearch.py
"""

from __future__ import annotations

import os
import sys
import time
import secrets
from typing import Any, Optional, Tuple

import httpx


def _env(name: str, default: Optional[str] = None) -> str:
    v = os.getenv(name)
    return v if v not in (None, "") else (default or "")


def _bool_env(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "y", "on")


def _client() -> Tuple[httpx.Client, str]:
    base_url = _env("OPENSEARCH_URL", "http://127.0.0.1:9200").rstrip("/")
    user = os.getenv("OPENSEARCH_USER")
    pwd = os.getenv("OPENSEARCH_PASSWORD")
    auth = (user, pwd) if user and pwd else None
    c = httpx.Client(base_url=base_url, auth=auth, timeout=30.0)
    return c, base_url


def _req_json(client: httpx.Client, method: str, path: str, *, json_body: Any | None = None) -> Any:
    r = client.request(method, path, headers={"Content-Type": "application/json"}, json=json_body)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path} -> {r.status_code}\n{r.text}")
    if r.text.strip() == "":
        return None
    return r.json()


def _alias_targets(client: httpx.Client, alias: str) -> list[str]:
    r = client.get(f"/_alias/{alias}")
    if r.status_code == 404:
        return []
    if r.status_code >= 400:
        raise RuntimeError(f"GET /_alias/{alias} -> {r.status_code}\n{r.text}")
    data = r.json()
    return list(data.keys())


def _build_index_body() -> dict:
    # IMPORTANT:
    # - Chinese will be indexed via ngrams (2..4) without token_chars filtering
    # - index.max_ngram_diff must be >= (max_gram - min_gram) = 2
    return {
        "settings": {
            "index.max_ngram_diff": 2,
            "analysis": {
                "tokenizer": {
                    "cn_ngram_tokenizer": {
                        "type": "ngram",
                        "min_gram": 2,
                        "max_gram": 4,
                    }
                },
                "analyzer": {
                    "cn_ngram_analyzer": {
                        "type": "custom",
                        "tokenizer": "cn_ngram_tokenizer",
                    }
                },
            },
        },
        "mappings": {
            "properties": {
                "doc_id": {"type": "keyword"},
                "owner": {"type": "keyword"},
                "path": {"type": "keyword"},
                "content": {
                    "type": "text",
                    "fields": {
                        "ngram": {"type": "text", "analyzer": "cn_ngram_analyzer"}
                    },
                },
            }
        },
    }


def main() -> int:
    alias = _env("OPENSEARCH_INDEX_ALIAS", "aiporal_docs")
    reindex = _bool_env("OPENSEARCH_REINDEX_FROM_ALIAS", True)

    client, base_url = _client()
    try:
        # Create a unique versioned index name
        stamp = time.strftime("%Y%m%d")
        suffix = secrets.token_hex(3)
        new_index = f"{alias}-{stamp}-{suffix}"

        print(f"OpenSearch: {base_url}")
        print(f"Alias:      {alias}")
        print(f"New index:  {new_index}")

        # Create index
        body = _build_index_body()
        _req_json(client, "PUT", f"/{new_index}", json_body=body)
        print("OK: index created")

        # Reindex from current alias -> new index (optional)
        old_targets = _alias_targets(client, alias)
        if reindex and old_targets:
            print(f"Reindex: {alias} -> {new_index}")
            reindex_body = {
                "source": {"index": alias},
                "dest": {"index": new_index},
            }
            _req_json(client, "POST", "/_reindex?refresh=true", json_body=reindex_body)
            print("OK: reindex complete")
        else:
            print("Skip reindex (no existing alias target or disabled).")

        # Atomically switch alias
        actions: list[dict[str, Any]] = []
        for idx in old_targets:
            actions.append({"remove": {"index": idx, "alias": alias}})
        actions.append({"add": {"index": new_index, "alias": alias}})

        _req_json(client, "POST", "/_aliases", json_body={"actions": actions})
        print(f"OK: alias '{alias}' now points to '{new_index}'")
        return 0

    except Exception as e:
        print("\n[ERROR]", str(e), file=sys.stderr)
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
