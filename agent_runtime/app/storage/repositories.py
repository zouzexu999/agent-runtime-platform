from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid


ALLOWED_TICKET_STATUSES = {"pending", "processing", "resolved", "closed", "failed"}
_CONNECTION_LOCKS: dict[int, threading.RLock] = {}
_CONNECTION_LOCKS_GUARD = threading.RLock()


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _row_to_dict(row: sqlite3.Row) -> dict:
    return dict(row)


def _lock_for(conn: sqlite3.Connection) -> threading.RLock:
    with _CONNECTION_LOCKS_GUARD:
        return _CONNECTION_LOCKS.setdefault(id(conn), threading.RLock())


class TicketRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self._lock = _lock_for(conn)

    def create(
        self,
        title: str,
        description: str,
        priority: str,
        user_id: str | None = None,
        order_id: str | None = None,
        assignee: str | None = None,
    ) -> dict:
        with self._lock:
            for attempt in range(3):
                ticket_id = f"T{uuid.uuid4().hex[:12].upper()}"
                now = _now()
                try:
                    self.conn.execute(
                        """
                        INSERT INTO tickets
                        (id, title, description, status, priority, assignee, user_id, order_id, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (ticket_id, title, description, "pending", priority, assignee, user_id, order_id, now, now),
                    )
                    self.conn.commit()
                    return self.get(ticket_id)
                except sqlite3.IntegrityError:
                    self.conn.rollback()
                    if attempt == 2:
                        raise
            raise RuntimeError("Failed to create ticket")

    def get(self, ticket_id: str) -> dict:
        with self._lock:
            row = self.conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
            if row is None:
                raise KeyError(f"Ticket not found: {ticket_id}")
            return _row_to_dict(row)

    def update_status(self, ticket_id: str, status: str) -> dict:
        if status not in ALLOWED_TICKET_STATUSES:
            raise ValueError(f"Invalid ticket status: {status}")
        with self._lock:
            self.conn.execute(
                "UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?",
                (status, _now(), ticket_id),
            )
            self.conn.commit()
            return self.get(ticket_id)


class TraceRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self._lock = _lock_for(conn)

    def log(self, session_id: str, step: int, event_type: str, payload: dict, latency_ms: int | None = None) -> dict:
        with self._lock:
            trace_id = f"tr_{uuid.uuid4().hex[:12]}"
            now = _now()
            self.conn.execute(
                """
                INSERT INTO traces (id, session_id, step, event_type, payload, latency_ms, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (trace_id, session_id, step, event_type, json.dumps(payload, ensure_ascii=False), latency_ms, now),
            )
            self.conn.commit()
            return {
                "id": trace_id,
                "session_id": session_id,
                "step": step,
                "event_type": event_type,
                "payload": payload,
                "latency_ms": latency_ms,
                "created_at": now,
            }

    def list_by_session(self, session_id: str) -> list[dict]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM traces WHERE session_id = ? ORDER BY seq ASC",
                (session_id,),
            ).fetchall()
            items = []
            for row in rows:
                item = _row_to_dict(row)
                item["payload"] = json.loads(item["payload"])
                items.append(item)
            return items
