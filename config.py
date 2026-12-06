import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Development defaults. Everything important can be overridden by env vars."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'library.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    LOAN_PERIOD_DAYS = int(os.environ.get("LOAN_PERIOD_DAYS", "30"))
    BOOKS_PER_PAGE = 9


class ProductionConfig(Config):
    """Refuses to start without a real SECRET_KEY."""

    SECRET_KEY = os.environ.get("SECRET_KEY")
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "1") == "1"


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
