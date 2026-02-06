from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .search_api import router as search_router
from .ingest_api import router as ingest_router
from .chat_api import router as chat_router

app = FastAPI(title="AIPortal", version="0.1")

from fastapi.staticfiles import StaticFiles

app.mount("/", StaticFiles(directory="app/aiportal/static", html=True), name="static")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # 本地测试先放开
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(search_router)
app.include_router(ingest_router)
app.include_router(chat_router)

# Optional: print LLM env settings at startup
try:
    from ..llm_client import get_llm_settings
    print("LLM SETTINGS:", get_llm_settings())
except Exception as e:
    print("LLM SETTINGS not loaded:", e)
