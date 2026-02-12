from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .search_api import router as search_router
from .ingest_api import router as ingest_router
from .chat_api import router as chat_router
import os

# LAN run note (intranet deployment):
# 1) 127.0.0.1 (localhost) is local-only on this machine.
# 2) For LAN access, bind to all interfaces and use machine IP:
#    python -m uvicorn app.aiportal.main:app --host 0.0.0.0 --port 8080
#    then open http://<machine-ip>:8080/ui/
# 3) If other devices cannot connect, allow the chosen port in firewall.


# 先创建 app
app = FastAPI(title="AIPortal", version="0.1")

# 再加 middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 再 include routers
app.include_router(search_router)
app.include_router(ingest_router)
app.include_router(chat_router)

# 最后 mount UI
app.mount(
    "/ui",
    StaticFiles(directory="app/aiportal/static", html=True),
    name="ui",
)
