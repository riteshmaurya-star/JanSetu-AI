from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    DATABASE_URL: str = "sqlite:///./jansetu.db"
    SESSION_SECRET: str = "change-me-in-production-use-a-long-random-string"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    APP_NAME: str = "JanSetu AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    MAX_UPLOAD_SIZE_MB: int = 5
    UPLOAD_DIR: str = "private_uploads"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
