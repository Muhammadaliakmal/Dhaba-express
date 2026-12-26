"""Vercel Python runtime entrypoint for the existing FastAPI application."""

from pathlib import Path
import sys

_SOURCE_ROOT = str(Path(__file__).resolve().parent / "src")
if _SOURCE_ROOT not in sys.path:
    sys.path.insert(0, _SOURCE_ROOT)

from dhaba.backend.main import app  # noqa: E402

__all__ = ["app"]
