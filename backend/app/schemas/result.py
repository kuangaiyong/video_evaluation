from datetime import datetime

from pydantic import BaseModel


class MetricResponse(BaseModel):
    check_item: str
    actual_value: dict | None = None
    threshold_value: dict | None = None
    passed: bool
    confidence: float | None = None
    window_start_seconds: float | None = None
    window_end_seconds: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class EvidenceResponse(BaseModel):
    evidence_type: str
    check_item: str | None = None
    storage_url: str
    file_hash: str | None = None
    window_start_seconds: float | None = None
    window_end_seconds: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportResponse(BaseModel):
    task_id: str
    conclusion: str | None = None
    failed_item: str | None = None
    failed_reason: str | None = None
    failed_at_seconds: float | None = None
    summary: dict | None = None
    metrics: list[MetricResponse]
    evidence: list[EvidenceResponse]
