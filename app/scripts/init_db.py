# scripts/init_db.py
from __future__ import annotations

import sys
from pathlib import Path

# Ensure "D:\AIPortal\app" is on sys.path so "import aiportal" always works
APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from aiportal.db import engine, Base  # noqa: E402
import aiportal.models  # noqa: F401,E402



def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("OK: tables created")


if __name__ == "__main__":
    main()
