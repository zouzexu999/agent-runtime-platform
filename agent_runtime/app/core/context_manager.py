from __future__ import annotations


class ContextManager:
    def __init__(self, keep_recent_tool_results: int = 3, compact_threshold_chars: int = 100) -> None:
        self.keep_recent_tool_results = keep_recent_tool_results
        self.compact_threshold_chars = compact_threshold_chars

    def compact(self, messages: list[dict]) -> list[dict]:
        tool_parts = []
        for msg in messages:
            content = msg.get("content")
            if msg.get("role") == "user" and isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "tool_result":
                        tool_parts.append(part)

        if len(tool_parts) <= self.keep_recent_tool_results:
            return messages

        for part in tool_parts[:-self.keep_recent_tool_results]:
            content = part.get("content", "")
            if isinstance(content, str) and len(content) > self.compact_threshold_chars:
                tool_name = part.get("tool_name", "unknown")
                part["content"] = f"[Previous tool result compacted: {tool_name}]"
        return messages
