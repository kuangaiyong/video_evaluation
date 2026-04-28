import json
from typing import Any

import redis

from app.core.config import Settings, get_settings


class QueueService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.client = redis.Redis.from_url(self.settings.redis_url, decode_responses=True)

    def enqueue_stream(self, payload: dict[str, Any]) -> None:
        self.client.rpush(self.settings.stream_queue_name, json.dumps(payload, ensure_ascii=False))
        self.set_progress(payload["task_id"], {"status": "pending", "progress": 0})

    def enqueue_file(self, payload: dict[str, Any]) -> None:
        self.client.rpush(self.settings.file_queue_name, json.dumps(payload, ensure_ascii=False))
        self.set_progress(payload["task_id"], {"status": "pending", "progress": 0})

    def dequeue(self, queue_name: str, timeout_seconds: int = 5) -> dict[str, Any] | None:
        item = self.client.blpop(queue_name, timeout=timeout_seconds)
        if item is None:
            return None
        _, raw_payload = item
        return json.loads(raw_payload)

    def set_progress(self, task_id: str, payload: dict[str, Any], ttl_seconds: int = 3600) -> None:
        key = f"task:{task_id}:progress"
        self.client.set(key, json.dumps(payload, ensure_ascii=False), ex=ttl_seconds)

    def get_progress(self, task_id: str) -> dict[str, Any] | None:
        raw_payload = self.client.get(f"task:{task_id}:progress")
        if raw_payload is None:
            return None
        return json.loads(raw_payload)
