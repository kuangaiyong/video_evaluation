from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Video Evaluation"
    api_prefix: str = "/api/v1"
    database_url: str = (
        "mysql+pymysql://video_eval:video_eval@127.0.0.1:3306/video_evaluation?charset=utf8mb4"
    )
    redis_url: str = "redis://127.0.0.1:6379/0"
    evidence_root: Path = Path("storage/evidence")
    upload_root: Path = Path("storage/uploads")
    default_duration_seconds: int = 300
    max_duration_seconds: int = 1800
    stream_queue_name: str = "queue:stream_analysis"
    file_queue_name: str = "queue:file_analysis"
    algorithm_version: str = "mvp-0.1.0"
    rule_profile: str = "default"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
