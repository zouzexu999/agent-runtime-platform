from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]

    def signature(self) -> str:
        normalized = json.dumps(self.arguments, sort_keys=True, ensure_ascii=False)
        return f"{self.name}:{normalized}"


@dataclass
class ToolResult:
    tool_call_id: str
    content: str

    def to_message_part(self) -> dict[str, str]:
        return {
            "type": "tool_result",
            "tool_use_id": self.tool_call_id,
            "content": self.content,
        }


@dataclass
class ToolSpec:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[..., Any]
    permission_level: str = "normal"
    timeout_seconds: float = 3.0
    retry: int = 0

    def to_llm_schema(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


@dataclass
class ModelResponse:
    content: list[dict[str, Any]] = field(default_factory=list)
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


@dataclass
class ChatResult:
    answer: str
    ticket_id: str | None
    trace_id: str
