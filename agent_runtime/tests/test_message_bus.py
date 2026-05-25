from agent_runtime.app.messaging.message_bus import MessageBus


def test_message_bus_send_and_read():
    bus = MessageBus()
    msg = bus.send("lead", "rag_worker", "task_request", {"query": "退款"}, request_id="req_1")

    assert msg["request_id"] == "req_1"
    inbox = bus.read_inbox("rag_worker")
    assert inbox[0]["from"] == "lead"
    assert bus.read_inbox("rag_worker") == []
