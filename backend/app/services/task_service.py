from datetime import datetime
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.db.models import EvaluationResult, EvaluationTask
from app.schemas.evaluation import CreateFileEvaluationRequest, CreateStreamEvaluationRequest
from app.services.queue_service import QueueService

TERMINAL_STATUSES = {"success", "failed", "cancelled", "timeout"}


def mask_url(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlsplit(url)
    netloc = parsed.netloc
    if "@" in netloc:
        _, host = netloc.rsplit("@", 1)
        netloc = f"***:***@{host}"
    return urlunsplit((parsed.scheme, netloc, parsed.path, "", ""))


class TaskService:
    def __init__(self, db: Session, queue: QueueService | None = None) -> None:
        self.db = db
        self.queue = queue or QueueService()

    def create_stream_task(self, request: CreateStreamEvaluationRequest) -> EvaluationTask:
        task = EvaluationTask(
            task_id=uuid4().hex,
            source_type="stream",
            protocol=request.protocol,
            status="pending",
            url_masked=mask_url(request.url),
            original_url=request.url,
            duration_seconds=request.duration_seconds,
            has_audio=request.has_audio,
            rule_profile=request.rule_profile,
            expectation=request.expectation.model_dump(),
            streams=[stream.model_dump() for stream in request.streams],
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        self.queue.enqueue_stream({"task_id": task.task_id})
        return task

    def create_file_task(self, request: CreateFileEvaluationRequest) -> EvaluationTask:
        task = EvaluationTask(
            task_id=uuid4().hex,
            source_type="file",
            protocol=None,
            status="pending",
            url_masked=mask_url(request.file_url),
            original_url=request.file_url,
            file_path=request.file_id,
            duration_seconds=request.duration_seconds,
            has_audio=request.has_audio,
            rule_profile=request.rule_profile,
            expectation=request.expectation.model_dump(),
            streams=[],
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        self.queue.enqueue_file({"task_id": task.task_id})
        return task

    def list_tasks(self, limit: int = 50, offset: int = 0) -> tuple[list[EvaluationTask], int]:
        stmt: Select[tuple[EvaluationTask]] = (
            select(EvaluationTask).order_by(EvaluationTask.created_at.desc()).limit(limit).offset(offset)
        )
        items = list(self.db.scalars(stmt).all())
        total = self.db.scalar(select(func.count()).select_from(EvaluationTask)) or 0
        return items, total

    def get_task(self, task_id: str) -> EvaluationTask | None:
        return self.db.scalar(select(EvaluationTask).where(EvaluationTask.task_id == task_id))

    def cancel_task(self, task_id: str) -> EvaluationTask | None:
        task = self.get_task(task_id)
        if task is None:
            return None
        if task.status not in TERMINAL_STATUSES:
            task.status = "cancelled"
            task.finished_at = datetime.utcnow()
            self.db.add(
                EvaluationResult(
                    task_id=task.task_id,
                    conclusion="cancelled",
                    failed_item="user_cancelled",
                    failed_reason="Task cancelled by caller.",
                )
            )
            self.db.commit()
            self.db.refresh(task)
        return task

    def mark_running(self, task: EvaluationTask) -> None:
        task.status = "running"
        task.started_at = datetime.utcnow()
        self.db.commit()

    def mark_finished(
        self,
        task: EvaluationTask,
        conclusion: str,
        failed_item: str | None = None,
        failed_reason: str | None = None,
        failed_at_seconds: float | None = None,
        summary: dict | None = None,
    ) -> None:
        task.status = "success" if conclusion == "passed" else "failed"
        task.finished_at = datetime.utcnow()
        self.db.add(
            EvaluationResult(
                task_id=task.task_id,
                conclusion=conclusion,
                failed_item=failed_item,
                failed_reason=failed_reason,
                failed_at_seconds=failed_at_seconds,
                summary=summary or {},
            )
        )
        self.db.commit()
