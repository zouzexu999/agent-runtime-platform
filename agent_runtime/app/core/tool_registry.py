from __future__ import annotations

from agent_runtime.app.core.schemas import ToolSpec


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"Tool already registered: {spec.name}")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"Unknown tool: {name}") from exc

    def llm_schemas(self) -> list[dict]:
        return [tool.to_llm_schema() for tool in self._tools.values()]

    def names(self) -> list[str]:
        return list(self._tools.keys())
