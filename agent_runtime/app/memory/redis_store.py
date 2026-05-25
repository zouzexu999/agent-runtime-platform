from __future__ import annotations

import json

import redis


class RedisSessionStore:
    def __init__(self, url: str = "redis://localhost:6379/0", ttl_seconds: int = 86400) -> None:
        self.client = redis.Redis.from_url(url, decode_responses=True)
        self.ttl_seconds = ttl_seconds

    def _key(self, session_id: str) -> str:
        return f"agent:session:{session_id}:messages"

    def load(self, session_id: str) -> list[dict]:
        raw = self.client.get(self._key(session_id))
        return json.loads(raw) if raw else []

    def save(self, session_id: str, messages: list[dict]) -> None:
        payload = json.dumps(messages, ensure_ascii=False, default=str)
        self.client.setex(self._key(session_id), self.ttl_seconds, payload)
