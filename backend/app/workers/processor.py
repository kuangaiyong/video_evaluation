import json
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analyzers.audio_quality import evaluate_audio_presence
from app.analyzers.ffmpeg_probe import ProbeError, probe_media, summarize_probe
from app.analyzers.integrity import evaluate_probe_integrity
from app.analyzers.rule_engine import RuleMetric, evaluate_basic_parameters, first_failure
from app.core.config import Settings, get_settings
from app.db.models import EvaluationMetric, EvaluationTask, UploadedFile
from app.services.evidence_service import EvidenceService
from app.services.queue_service import QueueService
from app.services.task_service import TaskService

logger = logging.getLogger(__name__)


def _persist_metrics(db: Session, task_id: str, metrics: list[RuleMetric]) -> None:
    for metric in metrics:
        db.add(
            EvaluationMetric(
                task_id=task_id,
                check_item=metric.check_item,
                actual_value=metric.actual_value,
                threshold_value=metric.threshold_value,
                passed=metric.passed,
                confidence=metric.confidence,
                window_start_seconds=metric.window_start_seconds,
                window_end_seconds=metric.window_end_seconds,
            )
        )
    db.commit()


class EvaluationProcessor:
    def __init__(
        self,
        db: Session,
        queue: QueueService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.queue = queue or QueueService(self.settings)
        self.task_service = TaskService(db=db, queue=self.queue)
        self.evidence_service = EvidenceService(db=db, settings=self.settings)

    def process(self, task_id: str) -> None:
        task = self.task_service.get_task(task_id)
        if task is None:
            logger.warning("Task %s was not found", task_id)
            return
        if task.status == "cancelled":
            logger.info("Task %s was already cancelled", task_id)
            return

        self.task_service.mark_running(task)
        self.queue.set_progress(task.task_id, {"status": "running", "progress": 10})

        try:
            self._process_running_task(task)
        except ProbeError as exc:
            self._fail_task(task, "media_probe", str(exc), {"probe_error": str(exc)})
        except Exception as exc:
            logger.exception("Task %s failed unexpectedly", task.task_id)
            self._fail_task(task, "worker_error", str(exc), {"worker_error": str(exc)})

    def _process_running_task(self, task: EvaluationTask) -> None:
        source = self._resolve_source(task)
        probe = probe_media(source, ffprobe_path=self.settings.ffprobe_path)
        probe_summary = summarize_probe(probe)
        self.queue.set_progress(task.task_id, {"status": "running", "progress": 45})

        metrics = []
        metrics.extend(evaluate_probe_integrity(probe_summary))
        metrics.extend(
            evaluate_basic_parameters(
                expectation=task.expectation or {},
                actual=probe_summary,
                has_audio_expected=task.has_audio,
            )
        )
        metrics.extend(evaluate_audio_presence(task.has_audio, probe_summary))

        _persist_metrics(self.db, task.task_id, metrics)
        self.queue.set_progress(task.task_id, {"status": "running", "progress": 80})

        failure = first_failure(metrics)
        summary = {
            "source_type": task.source_type,
            "probe": probe_summary,
            "algorithm_version": self.settings.algorithm_version,
        }
        if failure:
            self._fail_task(task, failure.check_item, failure.failed_reason or "Rule failed.", summary)
            return

        self.task_service.mark_finished(task, conclusion="passed", summary=summary)
        self.queue.set_progress(task.task_id, {"status": "success", "progress": 100})

    def _resolve_source(self, task: EvaluationTask) -> str:
        if task.original_url:
            return task.original_url
        if task.file_path:
            uploaded = self.db.scalar(select(UploadedFile).where(UploadedFile.file_id == task.file_path))
            if uploaded and uploaded.upload_status == "completed":
                return uploaded.storage_path
        raise ProbeError("No available media source was found for the task")

    def _fail_task(
        self,
        task: EvaluationTask,
        failed_item: str,
        failed_reason: str,
        summary: dict,
    ) -> None:
        self.evidence_service.save_json_evidence(
            task_id=task.task_id,
            check_item=failed_item,
            file_name=f"{failed_item}.json",
            content=json.dumps(summary, ensure_ascii=False, indent=2),
        )
        self.task_service.mark_finished(
            task,
            conclusion="failed",
            failed_item=failed_item,
            failed_reason=failed_reason,
            summary=summary,
        )
        self.queue.set_progress(
            task.task_id,
            {
                "status": "failed",
                "progress": 100,
                "failed_item": failed_item,
                "failed_reason": failed_reason,
            },
        )
