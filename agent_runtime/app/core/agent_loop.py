from __future__ import annotations

import json
import uuid

from agent_runtime.app.core.context_manager import ContextManager
from agent_runtime.app.core.model_client import ModelClient
from agent_runtime.app.core.schemas import ChatResult
from agent_runtime.app.core.tool_executor import ToolExecutor
from agent_runtime.app.core.tool_registry import ToolRegistry
from agent_runtime.app.memory.session_store import SessionStore
from agent_runtime.app.prompts.system_prompt import SYSTEM_PROMPT
from agent_runtime.app.storage.repositories import TraceRepository


class AgentLoop:
    def __init__(
        self,
        model: ModelClient,
        registry: ToolRegistry,
        session_store: SessionStore,
        trace_repo: TraceRepository,
        max_iterations: int = 8,
        duplicate_limit: int = 2,
    ) -> None:
        self.model = model
        self.registry = registry
        self.session_store = session_store
        self.trace_repo = trace_repo
        self.max_iterations = max_iterations
        self.duplicate_limit = duplicate_limit
        self.executor = ToolExecutor(registry)
        self.context = ContextManager()

    def run(self, session_id: str, user_id: str, message: str) -> ChatResult:
        trace_id = f"tr_{uuid.uuid4().hex[:12]}"
        messages = self.session_store.load(session_id)
        if not messages:
            messages.append({"role": "system", "content": SYSTEM_PROMPT})
        messages.append({"role": "user", "content": message})
        last_signature = None
        duplicate_count = 0
        latest_ticket_id = None

        for step in range(1, self.max_iterations + 1):
            messages = self.context.compact(messages)
            self.trace_repo.log(session_id, step, "llm_request", {"messages_count": len(messages), "user_id": user_id})
            response = self.model.chat(messages, self.registry.llm_schemas())
            self.trace_repo.log(
                session_id,
                step,
                "llm_response",
                {"text": response.text, "tool_calls": [call.name for call in response.tool_calls]},
            )

            if not response.tool_calls:
                answer = response.text or "处理完成。"
                messages.append({"role": "assistant", "content": answer})
                self.session_store.save(session_id, messages)
                self.trace_repo.log(session_id, step, "final_answer", {"answer": answer})
                return ChatResult(answer=answer, ticket_id=latest_ticket_id, trace_id=trace_id)

            messages.append({"role": "assistant", "content": response.content})
            tool_parts = []
            for call in response.tool_calls:
                signature = call.signature()
                duplicate_count = duplicate_count + 1 if signature == last_signature else 1
                last_signature = signature
                if duplicate_count > self.duplicate_limit:
                    answer = "检测到重复工具调用，已停止自动处理并建议转人工。"
                    self.trace_repo.log(
                        session_id,
                        step,
                        "guardrail_stop",
                        {"reason": "duplicate_tool_call", "tool": call.name},
                    )
                    self.session_store.save(session_id, messages)
                    return ChatResult(answer=answer, ticket_id=latest_ticket_id, trace_id=trace_id)

                self.trace_repo.log(session_id, step, "tool_call", {"name": call.name, "arguments": call.arguments})
                result = self.executor.execute(call)
                self.trace_repo.log(session_id, step, "tool_result", {"name": call.name, "result": result.content})
                if call.name == "create_ticket":
                    latest_ticket_id = _extract_ticket_id(result.content) or latest_ticket_id
                part = result.to_message_part()
                part["tool_name"] = call.name
                tool_parts.append(part)

            messages.append({"role": "user", "content": tool_parts})

        answer = "当前任务执行轮次过多，已停止自动处理并建议转人工。"
        self.trace_repo.log(session_id, self.max_iterations, "guardrail_stop", {"reason": "max_iterations"})
        self.session_store.save(session_id, messages)
        return ChatResult(answer=answer, ticket_id=latest_ticket_id, trace_id=trace_id)


def _extract_ticket_id(content: str) -> str | None:
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return None
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, dict):
        ticket_id = data.get("ticket_id")
        return str(ticket_id) if ticket_id else None
    return None
