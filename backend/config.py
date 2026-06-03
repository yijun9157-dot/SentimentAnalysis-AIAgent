"""
智舆通 — 核心配置
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # ========== App ==========
    app_name: str = "智舆通"
    debug: bool = True
    api_prefix: str = "/api/v1"

    # ========== DeepSeek ==========
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # ========== PostgreSQL ==========
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "sentiment"
    postgres_user: str = "sentiment"
    postgres_password: str = "sentiment123"

    @property
    def postgres_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def postgres_sync_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ========== Milvus ==========
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_dim: int = 1536  # text-embedding-3-small

    # ========== Redis ==========
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def celery_broker_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/1"

    @property
    def celery_result_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/2"

    # ========== MinIO ==========
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "sentiment"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
