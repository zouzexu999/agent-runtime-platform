from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError

from agent_runtime.app.core.schemas import ToolCall, ToolResult
from agent_runtime.app.core.tool_registry import ToolRegistry


class ToolExecutor:
    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry

    def execute(self, call: ToolCall) -> ToolResult:
        spec = self.registry.get(call.name)
        attempt = 0
        last_error: Exception | None = None
        started = time.perf_counter()

        while attempt <= spec.retry:
            executor = ThreadPoolExecutor(max_workers=1)
            try:
                future = executor.submit(spec.handler, **call.arguments)
                output = future.result(timeout=spec.timeout_seconds)
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                return ToolResult(
                    tool_call_id=call.id,
                    content=json.dumps(
                        {"ok": True, "data": output, "latency_ms": elapsed_ms},
                        ensure_ascii=False,
                    ),
                )
            except TimeoutError as exc:
                future.cancel()
                last_error = exc
            except Exception as exc:
                last_error = exc
            finally:
                executor.shutdown(wait=False)
            if last_error is not None:
                attempt += 1

        assert last_error is not None
        return ToolResult(
            tool_call_id=call.id,
            content=json.dumps(
                {
                    "ok": False,
                    "error": type(last_error).__name__,
                    "message": str(last_error),
                },
                ensure_ascii=False,
            ),
        )
