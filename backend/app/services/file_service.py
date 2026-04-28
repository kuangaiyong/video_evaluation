import hashlib
import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.models import UploadedFile as UploadedFileModel
from app.schemas.files import UploadInitRequest


class FileService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()

    def init_upload(self, request: UploadInitRequest) -> UploadedFileModel:
        file_id = uuid4().hex
        safe_name = Path(request.file_name).name
        storage_dir = self.settings.upload_root / file_id
        storage_dir.mkdir(parents=True, exist_ok=True)
        uploaded = UploadedFileModel(
            file_id=file_id,
            original_name=safe_name,
            size_bytes=request.size_bytes,
            content_type=request.content_type,
            storage_path=str(storage_dir / safe_name),
            upload_status="initialized",
        )
        self.db.add(uploaded)
        self.db.commit()
        self.db.refresh(uploaded)
        return uploaded

    def get_file(self, file_id: str) -> UploadedFileModel | None:
        return self.db.scalar(select(UploadedFileModel).where(UploadedFileModel.file_id == file_id))

    def save_chunk(self, file_id: str, chunk_index: int, chunk: UploadFile) -> bool:
        uploaded = self.get_file(file_id)
        if uploaded is None:
            return False
        chunk_dir = Path(uploaded.storage_path).parent / "chunks"
        chunk_dir.mkdir(parents=True, exist_ok=True)
        chunk_path = chunk_dir / f"{chunk_index:08d}.part"
        with chunk_path.open("wb") as output:
            shutil.copyfileobj(chunk.file, output)
        uploaded.upload_status = "uploading"
        self.db.commit()
        return True

    def complete_upload(self, file_id: str) -> UploadedFileModel | None:
        uploaded = self.get_file(file_id)
        if uploaded is None:
            return None

        target_path = Path(uploaded.storage_path)
        chunk_dir = target_path.parent / "chunks"
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with target_path.open("wb") as output:
            for chunk_path in sorted(chunk_dir.glob("*.part")):
                with chunk_path.open("rb") as chunk_file:
                    shutil.copyfileobj(chunk_file, output)

        digest = hashlib.sha256()
        with target_path.open("rb") as input_file:
            for block in iter(lambda: input_file.read(1024 * 1024), b""):
                digest.update(block)

        uploaded.file_hash = digest.hexdigest()
        uploaded.size_bytes = target_path.stat().st_size
        uploaded.upload_status = "completed"
        self.db.commit()
        self.db.refresh(uploaded)
        return uploaded
