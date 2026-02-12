from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from app.llm_client import get_llm_client, get_llm_settings

app = FastAPI()

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/llm_ping")
def llm_ping():
    client = get_llm_client()
    s = get_llm_settings()

    resp = client.chat.completions.create(
        model=s["model"],
        messages=[{"role": "user", "content": "Reply only with: OK"}],
        temperature=0,
        max_tokens=5,
    )

    return {
        "ok": True,
        "model": s["model"],
        "reply": resp.choices[0].message.content,
    }

# Debug: print routes at startup
for r in app.routes:
    print(r.path, [m for m in getattr(r, "methods", [])])
