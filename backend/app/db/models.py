from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Numeric, String, Text
from sqlalchemy.dialects.mysql import JSON as MySQLJSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import JSON


def json_column() -> JSON:
    return JSON().with_variant(MySQLJSON(), "mysql")


class Base(DeclarativeBase):
    pass


class EvaluationTask(Base):
    __tablename__ = "evaluation_task"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    protocol: Mapped[str | None] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    url_masked: Mapped[str | None] = mapped_column(String(1024))
    original_url: Mapped[str | None] = mapped_column(Text)
    file_path: Mapped[str | None] = mapped_column(String(1024))
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    has_audio: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    rule_profile: Mapped[str] = mapped_column(String(64), nullable=False, default="default")
    expectation: Mapped[dict | None] = mapped_column(json_column())
    streams: Mapped[list | None] = mapped_column(json_column())
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)


class EvaluationResult(Base):
    __tablename__ = "evaluation_result"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    conclusion: Mapped[str] = mapped_column(String(32), nullable=False)
    failed_item: Mapped[str | None] = mapped_column(String(64))
    failed_reason: Mapped[str | None] = mapped_column(String(1024))
    failed_at_seconds: Mapped[float | None] = mapped_column(Numeric(10, 3))
    summary: Mapped[dict | None] = mapped_column(json_column())
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class EvaluationMetric(Base):
    __tablename__ = "evaluation_metric"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    check_item: Mapped[str] = mapped_column(String(64), nullable=False)
    actual_value: Mapped[dict | None] = mapped_column(json_column())
    threshold_value: Mapped[dict | None] = mapped_column(json_column())
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Numeric(5, 4))
    window_start_seconds: Mapped[float | None] = mapped_column(Numeric(10, 3))
    window_end_seconds: Mapped[float | None] = mapped_column(Numeric(10, 3))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class EvaluationEvidence(Base):
    __tablename__ = "evaluation_evidence"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(32), nullable=False)
    check_item: Mapped[str | None] = mapped_column(String(64))
    storage_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_hash: Mapped[str | None] = mapped_column(String(128))
    window_start_seconds: Mapped[float | None] = mapped_column(Numeric(10, 3))
    window_end_seconds: Mapped[float | None] = mapped_column(Numeric(10, 3))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class UploadedFile(Base):
    __tablename__ = "uploaded_file"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    file_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(128))
    file_hash: Mapped[str | None] = mapped_column(String(128))
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    upload_status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class AlgorithmVersion(Base):
    __tablename__ = "algorithm_version"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    algorithm_name: Mapped[str] = mapped_column(String(64), nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    threshold_version: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
