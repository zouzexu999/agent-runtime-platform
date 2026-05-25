from agent_runtime.app.core.model_client import _from_gemini_response, _to_gemini_contents, _to_gemini_tool


def test_to_gemini_tool_exports_function_declaration():
    tool = {
        "name": "query_order",
        "description": "Query order status.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    }

    declaration = _to_gemini_tool(tool)

    assert declaration["name"] == "query_order"
    assert declaration["parameters"]["required"] == ["order_id"]


def test_to_gemini_contents_maps_tool_use_and_result():
    messages = [
        {"role": "user", "content": "check order O1001"},
        {
            "role": "assistant",
            "content": [{"type": "tool_use", "id": "call_1", "name": "query_order", "input": {"order_id": "O1001"}}],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "call_1",
                    "tool_name": "query_order",
                    "content": '{"success": true}',
                }
            ],
        },
    ]

    contents = _to_gemini_contents(messages)

    assert contents[1]["role"] == "model"
    assert contents[1]["parts"][0]["functionCall"]["name"] == "query_order"
    assert contents[2]["role"] == "user"
    assert contents[2]["parts"][0]["functionResponse"]["name"] == "query_order"


def test_from_gemini_response_extracts_text_and_function_calls():
    response = _from_gemini_response(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "I need to check it."},
                            {"functionCall": {"name": "query_order", "args": {"order_id": "O1001"}}},
                        ]
                    }
                }
            ]
        }
    )

    assert response.text == "I need to check it."
    assert response.tool_calls[0].name == "query_order"
    assert response.tool_calls[0].arguments == {"order_id": "O1001"}
