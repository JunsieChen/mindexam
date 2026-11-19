import os

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_UPLOAD_DIR = "/tmp/uploads" if os.getenv("VERCEL") else "uploads"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # 本地/Docker 用 MySQL；Vercel 上由 Neon 集成注入 DATABASE_URL 或 POSTGRES_URL
    database_url: str = Field(
        default="mysql+pymysql://root:123456@127.0.0.1:3306/mindexam?charset=utf8mb4",
        validation_alias=AliasChoices("DATABASE_URL", "POSTGRES_URL", "database_url"),
    )
    # 本地/Docker 用 Redis；Vercel 上由 Upstash 集成注入 REDIS_URL / KV_URL
    redis_url: str = Field(
        default="redis://127.0.0.1:6379/0",
        validation_alias=AliasChoices("REDIS_URL", "UPSTASH_REDIS_URL", "KV_URL", "redis_url"),
    )
    session_days: int = 7
    upload_dir: str = _DEFAULT_UPLOAD_DIR
    cors_origins: str = "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173,http://127.0.0.1:5174"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
