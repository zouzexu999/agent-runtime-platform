from agent_runtime.app.core.agent_loop import AgentLoop
from agent_runtime.app.core.model_client import FakeModelClient
from agent_runtime.app.memory.in_memory_store import InMemorySessionStore
from agent_runtime.app.storage.db import init_db
from agent_runtime.app.storage.repositories import TicketRepository, TraceRepository
from agent_runtime.app.tools.bootstrap import build_registry


def test_agent_loop_creates_ticket_for_refund_issue(tmp_path):
    conn = init_db(str(tmp_path / "agent.db"))
    tickets = TicketRepository(conn)
    traces = TraceRepository(conn)
    registry = build_registry(tickets)
    model = FakeModelClient(
        scripted=[
            {"tool": "search_docs", "args": {"query": "退款多久到账"}},
            {"tool": "query_order", "args": {"order_id": "O1001"}},
            {
                "tool": "create_ticket",
                "args": {
                    "title": "退款不到账",
                    "description": "订单 O1001 退款超过 7 天未到账",
                    "priority": "high",
                    "user_id": "u_001",
                    "order_id": "O1001",
                },
            },
            {"final": "已为你创建售后工单。"},
        ]
    )

    loop = AgentLoop(model, registry, InMemorySessionStore(), traces, max_iterations=6)
    result = loop.run("s1", "u_001", "我的订单 O1001 退款十天还没到账")

    assert "已为你创建售后工单" in result.answer
    assert result.ticket_id is not None
    assert len(traces.list_by_session("s1")) >= 4
    assert loop.session_store.load("s1")[0]["role"] == "system"
