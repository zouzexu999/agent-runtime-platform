from __future__ import annotations

import copy
import time
import uuid


class MessageBus:
    def __init__(self) -> None:
        self._inboxes: dict[str, list[dict]] = {}

    def send(self, sender: str, to: str, message_type: str, payload: dict, request_id: str | None = None) -> dict:
        msg = {
            "request_id": request_id or f"req_{uuid.uuid4().hex[:8]}",
            "from": sender,
            "to": to,
            "type": message_type,
            "payload": copy.deepcopy(payload),
            "created_at": time.time(),
        }
        self._inboxes.setdefault(to, []).append(msg)
        return copy.deepcopy(msg)

    def read_inbox(self, name: str) -> list[dict]:
        messages = copy.deepcopy(self._inboxes.get(name, []))
        self._inboxes[name] = []
        return messages
