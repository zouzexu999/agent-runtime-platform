from concurrent.futures import ThreadPoolExecutor

from agent_runtime.app.storage.db import init_db
from agent_runtime.app.storage.repositories import TicketRepository, TraceRepository


def test_ticket_lifecycle(tmp_path):
    db_path = tmp_path / "agent.db"
    conn = init_db(str(db_path))
    repo = TicketRepository(conn)

    ticket = repo.create(
        title="退款不到账",
        description="订单 O1001 退款超过 7 天未到账",
        priority="high",
        user_id="u_001",
        order_id="O1001",
    )

    assert ticket["status"] == "pending"
    assert ticket["id"].startswith("T")
    assert len(ticket["id"]) == 13
    updated = repo.update_status(ticket["id"], "processing")
    assert updated["status"] == "processing"
    assert repo.get(ticket["id"])["order_id"] == "O1001"


def test_trace_repository_writes_events(tmp_path):
    db_path = tmp_path / "agent.db"
    conn = init_db(str(db_path))
    repo = TraceRepository(conn)

    event = repo.log(
        session_id="s_001",
        step=1,
        event_type="tool_call",
        payload={"tool": "query_order"},
        latency_ms=12,
    )

    assert event["event_type"] == "tool_call"
    assert len(repo.list_by_session("s_001")) == 1


def test_trace_repository_preserves_insertion_order(tmp_path):
    db_path = tmp_path / "agent.db"
    conn = init_db(str(db_path))
    repo = TraceRepository(conn)

    repo.log(session_id="s_001", step=2, event_type="second", payload={"order": 2})
    repo.log(session_id="s_001", step=1, event_type="first", payload={"order": 1})

    events = repo.list_by_session("s_001")

    assert [event["event_type"] for event in events] == ["second", "first"]


def test_ticket_repository_instances_share_connection_lock(tmp_path):
    db_path = tmp_path / "agent.db"
    conn = init_db(str(db_path))
    total = 40

    def create_ticket(index):
        repo = TicketRepository(conn)
        return repo.create(
            title=f"ticket {index}",
            description="created concurrently",
            priority="normal",
            user_id=f"u_{index}",
        )

    with ThreadPoolExecutor(max_workers=8) as executor:
        tickets = list(executor.map(create_ticket, range(total)))

    count = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]

    assert len(tickets) == total
    assert count == total
