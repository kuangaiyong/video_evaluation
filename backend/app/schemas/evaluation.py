from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

SourceType = Literal["stream", "file"]
ProtocolType = Literal["RTSP", "RTSPS", "HLS", "HLS_HTTPS", "FLV_HTTP", "FLV_HTTPS", "RTSP_WS"]
TaskStatus = Literal["pending", "running", "success", "failed", "cancelled", "timeout"]


class EvaluationExpectation(BaseModel):
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: float = Field(gt=0)
    bitrate_kbps: int = Field(gt=0)
    bitrate_tolerance: float = Field(default=0.25, ge=0, le=1)


class StreamExpectation(BaseModel):
    stream_type: Literal["main", "sub", "custom"] = "main"
    url: str | None = None
    expected_width: int = Field(gt=0)
    expected_height: int = Field(gt=0)
    expected_fps: float = Field(gt=0)
    expected_bitrate_kbps: int = Field(gt=0)


class CreateStreamEvaluationRequest(BaseModel):
    source_type: Literal["stream"] = "stream"
    protocol: ProtocolType
    url: str
    duration_seconds: int = Field(default=300, gt=0, le=1800)
    has_audio: bool = True
    expectation: EvaluationExpectation
    streams: list[StreamExpectation] = Field(default_factory=list)
    rule_profile: str = "default"

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        if "://" not in value:
            raise ValueError("url must include a protocol scheme")
        return value


class CreateFileEvaluationRequest(BaseModel):
    source_type: Literal["file"] = "file"
    file_id: str | None = None
    file_url: str | None = None
    duration_seconds: int = Field(default=300, gt=0, le=1800)
    has_audio: bool = True
    expectation: EvaluationExpectation
    rule_profile: str = "default"

    @model_validator(mode="after")
    def validate_file_source(self) -> "CreateFileEvaluationRequest":
        if not self.file_id and not self.file_url:
            raise ValueError("file_id or file_url is required")
        return self


class TaskResponse(BaseModel):
    task_id: str
    source_type: SourceType
    protocol: str | None = None
    status: TaskStatus
    duration_seconds: int
    has_audio: bool
    rule_profile: str
    url_masked: str | None = None
    expectation: dict | None = None
    streams: list | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int


class CancelTaskResponse(BaseModel):
    task_id: str
    status: TaskStatus
