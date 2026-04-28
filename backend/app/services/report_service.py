from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import EvaluationEvidence, EvaluationMetric, EvaluationResult
from app.schemas.result import ReportResponse


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def build_report(self, task_id: str) -> ReportResponse:
        result = self.db.scalar(
            select(EvaluationResult)
            .where(EvaluationResult.task_id == task_id)
            .order_by(EvaluationResult.created_at.desc())
        )
        metrics = list(
            self.db.scalars(
                select(EvaluationMetric)
                .where(EvaluationMetric.task_id == task_id)
                .order_by(EvaluationMetric.created_at.asc())
            ).all()
        )
        evidence = list(
            self.db.scalars(
                select(EvaluationEvidence)
                .where(EvaluationEvidence.task_id == task_id)
                .order_by(EvaluationEvidence.created_at.asc())
            ).all()
        )

        return ReportResponse(
            task_id=task_id,
            conclusion=result.conclusion if result else None,
            failed_item=result.failed_item if result else None,
            failed_reason=result.failed_reason if result else None,
            failed_at_seconds=float(result.failed_at_seconds) if result and result.failed_at_seconds else None,
            summary=result.summary if result else None,
            metrics=metrics,
            evidence=evidence,
        )
