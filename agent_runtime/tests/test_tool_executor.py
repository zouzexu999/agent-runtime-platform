import json
import time

from agent_runtime.app.core.schemas import ToolCall, ToolSpec
from agent_runtime.app.core.tool_executor import ToolExecutor
from agent_runtime.app.core.tool_registry import ToolRegistry
from agent_runtime.app.storage.db import init_db
from agent_runtime.app.storage.repositories import TicketRepository
from agent_runtime.app.tools.bootstrap import build_registry


def test_query_order_tool_returns_refund_pending_order(tmp_path):
    conn = init_db(str(tmp_path / "agent.db"))
    executor = ToolExecutor(build_registry(TicketRepository(conn)))

    result = executor.execute(ToolCall(id="call_1", name="query_order", arguments={"order_id": "O1001"}))
    content = json.loads(result.content)

    assert result.tool_call_id == "call_1"
    assert content["ok"] is True
    assert content["data"]["order_id"] == "O1001"
    assert content["data"]["status"] == "refund_pending"


def test_create_ticket_tool_persists_ticket_and_returns_ticket_id(tmp_path):
    conn = init_db(str(tmp_path / "agent.db"))
    repo = TicketRepository(conn)
    executor = ToolExecutor(build_registry(repo))

    result = executor.execute(
        ToolCall(
            id="call_2",
            name="create_ticket",
            arguments={
                "title": "Refund delayed",
                "description": "Order O1001 refund has been pending for 10 days",
                "priority": "high",
                "user_id": "u_001",
                "order_id": "O1001",
            },
        )
    )
    content = json.loads(result.content)

    assert result.tool_call_id == "call_2"
    assert content["ok"] is True
    assert "ticket_id" in content["data"]
    assert repo.get(content["data"]["ticket_id"])["order_id"] == "O1001"


def test_tool_executor_timeout_returns_without_waiting_for_handler():
    def slow_tool():
        time.sleep(0.2)
        return {"done": True}

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="slow_tool",
            description="Slow tool",
            input_schema={"type": "object", "properties": {}},
            handler=slow_tool,
            timeout_seconds=0.01,
            retry=0,
        )
    )
    executor = ToolExecutor(registry)

    started = time.perf_counter()
    result = executor.execute(ToolCall(id="call_timeout", name="slow_tool", arguments={}))
    elapsed = time.perf_counter() - started
    content = json.loads(result.content)

    assert elapsed < 0.15
    assert content["ok"] is False
    assert content["error"] == "TimeoutError"
