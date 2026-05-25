from __future__ import annotations

from agent_runtime.app.storage.repositories import TraceRepository


class TraceLogger:
    def __init__(self, repo: TraceRepository, session_id: str) -> None:
        self.repo = repo
        self.session_id = session_id

    def log(self, step: int, event_type: str, payload: dict, latency_ms: int | None = None) -> None:
        self.repo.log(self.session_id, step, event_type, payload, latency_ms)
