"""Test bootstrap: isolate tests from the developer's PostgreSQL database."""
from __future__ import annotations
import os
import tempfile
from pathlib import Path

# Must be set before importing app.config/app.database. Respect explicit CI overrides.
_test_db = Path(tempfile.gettempdir()) / "ai_film_studio_pytest.sqlite3"
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_test_db.as_posix()}")
os.environ.setdefault("AI_MODE", "demo")
