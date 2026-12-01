from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    DATABASE_URL: str = "sqlite:///./jansetu.db"
    SESSION_SECRET: str = "change-me-in-production-use-a-long-random-string"
    CORS_ORIGINS: str = "http://localhost:5173"
    APP_NAME: str = "JanSetu AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    MAX_UPLOAD_SIZE_MB: int = 5
    UPLOAD_DIR: str = "private_uploads"
    CROSS_SITE_COOKIES: bool = False
    AUTO_SEED_ON_EMPTY: bool = True

    @property
    def is_vercel(self) -> bool:
        return bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production" or self.is_vercel

    @property
    def effective_database_url(self) -> str:
        url = self.DATABASE_URL
        # On Vercel serverless, the deployment root is read-only; fall back to /tmp if default SQLite is used
        if self.is_vercel and url == "sqlite:///./jansetu.db":
            return "sqlite:////tmp/jansetu.db"
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def effective_upload_dir(self) -> Path:
        upload_path = Path(self.UPLOAD_DIR)
        if upload_path.is_absolute():
            return upload_path
        if self.is_vercel:
            return Path("/tmp") / self.UPLOAD_DIR
        backend_dir = Path(__file__).resolve().parents[2]
        return backend_dir / self.UPLOAD_DIR

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
