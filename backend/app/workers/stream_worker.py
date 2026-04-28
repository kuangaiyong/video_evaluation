import logging

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import SessionLocal
from app.services.queue_service import QueueService
from app.workers.processor import EvaluationProcessor

logger = logging.getLogger(__name__)


def run_once() -> bool:
    settings = get_settings()
    queue = QueueService(settings)
    payload = queue.dequeue(settings.stream_queue_name)
    if payload is None:
        return False
    with SessionLocal() as db:
        EvaluationProcessor(db=db, queue=queue, settings=settings).process(payload["task_id"])
    return True


def run_forever() -> None:
    configure_logging()
    logger.info("Stream worker started")
    while True:
        run_once()


if __name__ == "__main__":
    run_forever()
