from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.files import (
    UploadChunkResponse,
    UploadInitRequest,
    UploadInitResponse,
    UploadedFileResponse,
)
from app.services.file_service import FileService

router = APIRouter(prefix="/files", tags=["files"])


def get_file_service(db: Session = Depends(get_db)) -> FileService:
    return FileService(db)


@router.post("/upload/init", response_model=UploadInitResponse, status_code=201)
def init_upload(
    request: UploadInitRequest,
    service: FileService = Depends(get_file_service),
) -> UploadInitResponse:
    uploaded = service.init_upload(request)
    return UploadInitResponse(file_id=uploaded.file_id, upload_status=uploaded.upload_status)


@router.post("/upload/chunk", response_model=UploadChunkResponse)
def upload_chunk(
    file_id: str,
    chunk_index: int,
    chunk: UploadFile = File(...),
    service: FileService = Depends(get_file_service),
) -> UploadChunkResponse:
    received = service.save_chunk(file_id=file_id, chunk_index=chunk_index, chunk=chunk)
    if not received:
        raise HTTPException(status_code=404, detail="File upload not found")
    return UploadChunkResponse(file_id=file_id, chunk_index=chunk_index, received=True)


@router.post("/upload/complete", response_model=UploadedFileResponse)
def complete_upload(
    file_id: str,
    service: FileService = Depends(get_file_service),
) -> UploadedFileResponse:
    uploaded = service.complete_upload(file_id)
    if uploaded is None:
        raise HTTPException(status_code=404, detail="File upload not found")
    return uploaded


@router.get("/{file_id}", response_model=UploadedFileResponse)
def get_uploaded_file(
    file_id: str,
    service: FileService = Depends(get_file_service),
) -> UploadedFileResponse:
    uploaded = service.get_file(file_id)
    if uploaded is None:
        raise HTTPException(status_code=404, detail="File not found")
    return uploaded
