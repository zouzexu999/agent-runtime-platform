from __future__ import annotations

import copy


class InMemorySessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, list[dict]] = {}

    def load(self, session_id: str) -> list[dict]:
        return copy.deepcopy(self._sessions.get(session_id, []))

    def save(self, session_id: str, messages: list[dict]) -> None:
        self._sessions[session_id] = copy.deepcopy(messages)
