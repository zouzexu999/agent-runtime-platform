from agent_runtime.app.core.schemas import ToolCall, ToolResult
from agent_runtime.app.core.schemas import ToolSpec
from agent_runtime.app.core.tool_registry import ToolRegistry


def test_tool_call_signature_is_stable_for_sorted_args():
    a = ToolCall(id="1", name="query_order", arguments={"b": 2, "a": 1})
    b = ToolCall(id="2", name="query_order", arguments={"a": 1, "b": 2})
    assert a.signature() == b.signature()


def test_tool_result_can_render_message_part():
    result = ToolResult(tool_call_id="call_1", content='{"ok": true}')
    assert result.to_message_part() == {
        "type": "tool_result",
        "tool_use_id": "call_1",
        "content": '{"ok": true}',
    }


def test_tool_registry_registers_and_exports_schema():
    def handler(order_id: str):
        return {"order_id": order_id}

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="query_order",
            description="Query order",
            input_schema={
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
            handler=handler,
            retry=1,
        )
    )

    assert registry.get("query_order").handler(order_id="O1001") == {"order_id": "O1001"}
    assert registry.llm_schemas()[0]["name"] == "query_order"
