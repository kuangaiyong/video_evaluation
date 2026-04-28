import hashlib
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.models import EvaluationEvidence


class EvidenceService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()

    def evidence_dir(self, task_id: str) -> Path:
        path = self.settings.evidence_root / task_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_json_evidence(
        self,
        task_id: str,
        check_item: str,
        file_name: str,
        content: str,
        window_start_seconds: float | None = None,
        window_end_seconds: float | None = None,
    ) -> EvaluationEvidence:
        path = self.evidence_dir(task_id) / file_name
        path.write_text(content, encoding="utf-8")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        evidence = EvaluationEvidence(
            task_id=task_id,
            evidence_type="metric_snapshot",
            check_item=check_item,
            storage_url=str(path),
            file_hash=digest,
            window_start_seconds=window_start_seconds,
            window_end_seconds=window_end_seconds,
        )
        self.db.add(evidence)
        self.db.commit()
        self.db.refresh(evidence)
        return evidence
