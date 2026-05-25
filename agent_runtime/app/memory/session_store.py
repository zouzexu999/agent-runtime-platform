from __future__ import annotations

from typing import Protocol


class SessionStore(Protocol):
    def load(self, session_id: str) -> list[dict]:
        ...

    def save(self, session_id: str, messages: list[dict]) -> None:
        ...
