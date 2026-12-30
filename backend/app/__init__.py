"""BriefReady backend package.

Loads `backend/.env` before any submodule (registry, database, main) initializes.
"""

from .config import load_environment

load_environment()
