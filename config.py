import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, ".env"))


def build_database_uri() -> str:
    """Build SQLAlchemy database URI (SQLite or MySQL) from environment variables."""
    direct_url = os.environ.get("DATABASE_URL")
    if direct_url:
        if direct_url.startswith("postgres://"):
            return direct_url.replace("postgres://", "postgresql+psycopg://", 1)
        if direct_url.startswith("postgresql://"):
            return direct_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return direct_url

    if os.environ.get("VERCEL"):
        raise RuntimeError("Set DATABASE_URL to a hosted database in Vercel project settings.")

    engine = os.environ.get("DB_ENGINE", "sqlite").strip().lower()
    if engine == "sqlite":
        sqlite_path = os.environ.get(
            "SQLITE_PATH", os.path.join(basedir, "instance", "my_little_life.db")
        )
        os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
        return f"sqlite:///{sqlite_path}"

    user = os.environ.get("DB_USER", "root")
    password = quote_plus(os.environ.get("DB_PASSWORD", ""))
    host = os.environ.get("DB_HOST", "127.0.0.1")
    port = os.environ.get("DB_PORT", "3306")
    name = os.environ.get("DB_NAME", "my_little_life")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"


_DATABASE_URI = build_database_uri()


class Config:
    """Base application configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-fallback-key-replace-in-production"
    if os.environ.get("VERCEL") and not os.environ.get("SECRET_KEY"):
        raise RuntimeError("Set SECRET_KEY in Vercel project settings before deploying.")
    SQLALCHEMY_DATABASE_URI = _DATABASE_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = (
        {}
        if _DATABASE_URI.startswith("sqlite")
        else {
            "pool_pre_ping": True,
            "pool_recycle": 280,
        }
    )

    default_upload_limit = 4 * 1024 * 1024 if os.environ.get("VERCEL") else 10 * 1024 * 1024
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", default_upload_limit))
    UPLOAD_FOLDER = os.path.join(basedir, os.environ.get("UPLOAD_FOLDER", "app/static/uploads"))
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class DevelopmentConfig(Config):
    """Local development configuration."""

    DEBUG = True


class ProductionConfig(Config):
    """Production configuration."""

    DEBUG = False
    SESSION_COOKIE_SECURE = True


class TestingConfig(Config):
    """Configuration used during automated test runs."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
