from functools import lru_cache
from pathlib import Path
from urllib.parse import quote, unquote

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _quote_userinfo_value(value: str) -> str:
    return quote(unquote(value), safe="")


def normalize_database_url(value: str) -> str:
    if "://" not in value:
        return value

    scheme, rest = value.split("://", 1)
    authority, separator, suffix = rest.partition("/")
    if "@" not in authority:
        return value

    userinfo, hostinfo = authority.rsplit("@", 1)
    if not hostinfo:
        return value

    if ":" in userinfo:
        username, password = userinfo.split(":", 1)
        userinfo = f"{_quote_userinfo_value(username)}:{_quote_userinfo_value(password)}"
    else:
        userinfo = _quote_userinfo_value(userinfo)

    return f"{scheme}://{userinfo}@{hostinfo}{separator}{suffix}"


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
    ffprobe_path: str = "ffprobe"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_file_encoding="utf-8")

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        return normalize_database_url(value)


@lru_cache
def get_settings() -> Settings:
    return Settings()
