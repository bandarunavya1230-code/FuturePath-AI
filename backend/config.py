"""Configuration for the FuturePath AI Flask backend."""

import os
import secrets
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"


def _load_or_create_secret_key() -> str:
    """Use SECRET_KEY env var, or generate and persist a local dev secret."""
    env_key = os.environ.get("FUTUREPATH_SECRET_KEY") or os.environ.get("SECRET_KEY")
    if env_key:
        return env_key

    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    key_file = INSTANCE_DIR / ".secret_key"
    if key_file.exists():
        stored = key_file.read_text(encoding="utf-8").strip()
        if len(stored) >= 32:
            return stored

    generated = secrets.token_hex(32)
    try:
        key_file.write_text(generated, encoding="utf-8")
    except OSError:
        pass
    return generated


class Config:
    """Default configuration suitable for local development and demos."""

    SECRET_KEY = _load_or_create_secret_key()
    DATABASE_PATH = str(
        Path(os.environ.get("FUTUREPATH_DB_PATH", INSTANCE_DIR / "futurepath.db"))
    )

    # Session hardening
    SESSION_COOKIE_NAME = "futurepath_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FUTUREPATH_SECURE_COOKIES", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # JSON / Request limits
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB max request body
    JSON_SORT_KEYS = False


class TestConfig(Config):
    """Isolated configuration used by automated tests."""

    TESTING = True
    SECRET_KEY = "futurepath-test-secret-key-not-for-production"
    SESSION_COOKIE_SECURE = False
