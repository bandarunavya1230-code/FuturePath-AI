"""Configuration for the FuturePath AI Flask backend."""

import os
import secrets
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = (
    Path("/tmp/futurepath-instance")
    if os.environ.get("VERCEL")
    else BASE_DIR / "instance"
)


def _normalize_database_url(raw_url: str) -> str:
    """Normalize postgres:// URLs (used by some hosts) to postgresql:// for psycopg."""
    url = (raw_url or "").strip()
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://"):]
    return url


def _load_or_create_secret_key() -> tuple[str, bool]:
    """Use env SECRET_KEY, or generate/persist a local dev secret.

    Returns (secret_key, is_ephemeral_cloud_secret).
    """
    env_key = os.environ.get("FUTUREPATH_SECRET_KEY") or os.environ.get("SECRET_KEY")
    if env_key:
        return env_key, False

    in_cloud_run = bool(os.environ.get("K_SERVICE"))
    if in_cloud_run:
        return secrets.token_hex(32), True

    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    key_file = INSTANCE_DIR / ".secret_key"
    if key_file.exists():
        stored = key_file.read_text(encoding="utf-8").strip()
        if len(stored) >= 32:
            return stored, False

    generated = secrets.token_hex(32)
    try:
        key_file.write_text(generated, encoding="utf-8")
    except OSError:
        pass
    return generated, False


_SECRET_KEY, _EPHEMERAL_SECRET = _load_or_create_secret_key()


class Config:
    """Default configuration for local SQLite dev and Cloud Run PostgreSQL."""

    SECRET_KEY = _SECRET_KEY
    USING_EPHEMERAL_SECRET = _EPHEMERAL_SECRET

    # Managed PostgreSQL (production / Cloud Run) when DATABASE_URL is provided;
    # falls back seamlessly to local SQLite when unset.
    DATABASE_URL = _normalize_database_url(os.environ.get("DATABASE_URL", ""))
    DATABASE_PATH = str(
        Path(os.environ.get("FUTUREPATH_DB_PATH", INSTANCE_DIR / "futurepath.db"))
    )

    # Session hardening
    SESSION_COOKIE_NAME = "futurepath_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FUTUREPATH_SECURE_COOKIES", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # Request limits (aligned above notice_engine.MAX_PDF_BYTES = 5 MB + multipart overhead)
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024  # 6 MB max request body
    JSON_SORT_KEYS = False


class TestConfig(Config):
    """Isolated configuration used by automated tests (always SQLite)."""

    TESTING = True
    DATABASE_URL = ""
    SECRET_KEY = "futurepath-test-secret-key-not-for-production"
    USING_EPHEMERAL_SECRET = False
    SESSION_COOKIE_SECURE = False
