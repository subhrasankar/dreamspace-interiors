import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _normalize_database_url(url: str | None) -> str:
    """Normalize PostgreSQL URLs (e.g. Render's postgres://) for SQLAlchemy."""
    if not url:
        return f"sqlite:///{BASE_DIR / 'instance' / 'dreamspace.db'}"
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    # Use psycopg v3 driver when postgresql:// is provided without an explicit driver
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


_DEV_INSECURE_SECRET_KEY = "dev-only-insecure-key-change-in-production"


class Config:
    """Base configuration shared across all environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or _DEV_INSECURE_SECRET_KEY
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    # Session & Cookie security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "False").lower() == "true"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    # CSRF & Uploads
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB max upload
    UPLOAD_FOLDER = str(BASE_DIR / "app" / "static" / "uploads")
    ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

    # Business metadata
    BUSINESS_NAME = "DreamSpace Interiors"
    BUSINESS_LOCATION = "Salt Lake, Sector V, Kolkata, West Bengal, India"
    BUSINESS_EMAIL = "studio@dreamspaceinteriors.in"
    BUSINESS_PHONE = "+91 33 4012 8890"


class DevelopmentConfig(Config):
    """Local development configuration using SQLite by default."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(os.environ.get("DATABASE_URL"))


class TestingConfig(Config):
    """Automated testing configuration using isolated in-memory or temporary SQLite."""

    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False


class ProductionConfig(Config):
    """Production configuration for Render / PostgreSQL HTTPS hosting."""

    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "True").lower() == "true"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE

    @classmethod
    def apply_and_validate(cls, app) -> None:
        """Load production secrets dynamically from env and forbid SQLite/default keys."""
        secret = os.environ.get("SECRET_KEY", "").strip()
        raw_db_url = os.environ.get("DATABASE_URL", "").strip()
        if not secret or secret == _DEV_INSECURE_SECRET_KEY:
            raise RuntimeError(
                "Production startup blocked: SECRET_KEY environment variable must be set."
            )
        if not raw_db_url:
            raise RuntimeError(
                "Production startup blocked: DATABASE_URL environment variable must be set."
            )
        normalized_db = _normalize_database_url(raw_db_url)
        if normalized_db.startswith("sqlite:"):
            raise RuntimeError(
                "Production startup blocked: DATABASE_URL must point to PostgreSQL, not SQLite."
            )
        app.config["SECRET_KEY"] = secret
        app.config["SQLALCHEMY_DATABASE_URI"] = normalized_db
        secure_cookie = os.environ.get("SESSION_COOKIE_SECURE", "True").lower() == "true"
        app.config["SESSION_COOKIE_SECURE"] = secure_cookie
        app.config["REMEMBER_COOKIE_SECURE"] = secure_cookie


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
