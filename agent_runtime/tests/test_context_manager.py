from agent_runtime.app.core.context_manager import ContextManager
from agent_runtime.app.memory.in_memory_store import InMemorySessionStore


def test_in_memory_session_store_round_trip():
    store = InMemorySessionStore()
    store.save("s1", [{"role": "user", "content": "hello"}])
    assert store.load("s1")[0]["content"] == "hello"


def test_context_manager_compacts_old_tool_results():
    messages = []
    for i in range(5):
        messages.append(
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": str(i),
                        "content": "x" * 200,
                    }
                ],
            }
        )

    compacted = ContextManager(keep_recent_tool_results=2).compact(messages)
    assert compacted[0]["content"][0]["content"].startswith("[Previous tool result compacted")
    assert compacted[-1]["content"][0]["content"] == "x" * 200
