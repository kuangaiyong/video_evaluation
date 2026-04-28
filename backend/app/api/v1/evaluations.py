from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.evaluation import (
    CancelTaskResponse,
    CreateFileEvaluationRequest,
    CreateStreamEvaluationRequest,
    TaskListResponse,
    TaskResponse,
)
from app.schemas.result import EvidenceResponse, ReportResponse
from app.services.queue_service import QueueService
from app.services.report_service import ReportService
from app.services.task_service import TaskService

router = APIRouter(prefix="/evaluations", tags=["evaluations"])


def get_task_service(db: Session = Depends(get_db)) -> TaskService:
    return TaskService(db=db, queue=QueueService())


@router.post("/streams", response_model=TaskResponse, status_code=201)
def create_stream_evaluation(
    request: CreateStreamEvaluationRequest,
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    return service.create_stream_task(request)


@router.post("/files", response_model=TaskResponse, status_code=201)
def create_file_evaluation(
    request: CreateFileEvaluationRequest,
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    return service.create_file_task(request)


@router.get("", response_model=TaskListResponse)
def list_evaluations(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: TaskService = Depends(get_task_service),
) -> TaskListResponse:
    items, total = service.list_tasks(limit=limit, offset=offset)
    return TaskListResponse(items=items, total=total)


@router.get("/{task_id}", response_model=TaskResponse)
def get_evaluation(
    task_id: str,
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    task = service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/cancel", response_model=CancelTaskResponse)
def cancel_evaluation(
    task_id: str,
    service: TaskService = Depends(get_task_service),
) -> CancelTaskResponse:
    task = service.cancel_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return CancelTaskResponse(task_id=task.task_id, status=task.status)


@router.get("/{task_id}/report", response_model=ReportResponse)
def get_report(task_id: str, db: Session = Depends(get_db)) -> ReportResponse:
    return ReportService(db).build_report(task_id)


@router.get("/{task_id}/evidence", response_model=list[EvidenceResponse])
def get_evidence(task_id: str, db: Session = Depends(get_db)) -> list[EvidenceResponse]:
    report = ReportService(db).build_report(task_id)
    return report.evidence


@router.get("/{task_id}/progress")
def get_progress(task_id: str) -> dict:
    progress = QueueService().get_progress(task_id)
    if progress is None:
        raise HTTPException(status_code=404, detail="Progress not found")
    return progress
