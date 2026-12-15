"""Vercel entrypoint: exposes the FastAPI `app` from backend/app/main.py.

Locally run the app with `cd backend && uvicorn app.main:app --reload` instead.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from app.main import app  # noqa: E402

__all__ = ["app"]
