from datetime import datetime

from pydantic import BaseModel, Field


class UploadInitRequest(BaseModel):
    file_name: str = Field(min_length=1, max_length=255)
    size_bytes: int = Field(gt=0)
    content_type: str | None = None


class UploadInitResponse(BaseModel):
    file_id: str
    upload_status: str


class UploadChunkResponse(BaseModel):
    file_id: str
    chunk_index: int
    received: bool


class UploadedFileResponse(BaseModel):
    file_id: str
    original_name: str
    size_bytes: int
    content_type: str | None = None
    file_hash: str | None = None
    storage_path: str
    upload_status: str
    created_at: datetime

    model_config = {"from_attributes": True}
