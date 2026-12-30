"""Explicit, idempotent environment loading for BriefReady backend.

Always resolves `backend/.env` relative to this file so configuration loads
consistently regardless of the working directory Uvicorn is launched from.
Existing process/deployment environment variables take precedence (`override=False`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_ENV_PATH = BACKEND_DIR / ".env"

_loaded_paths: set[Path] = set()


def load_environment(env_path: Optional[Path] = None, *, force: bool = False) -> bool:
    """Load environment variables from `backend/.env` without overwriting existing env vars.

    Returns True if a `.env` file existed and was loaded; False otherwise.
    Never logs or returns secret values.
    """
    target = (env_path or DEFAULT_ENV_PATH).resolve()
    if not force and target in _loaded_paths:
        return target.is_file()
    if not target.is_file():
        return False

    load_dotenv(dotenv_path=target, override=False)
    _loaded_paths.add(target)
    return True
