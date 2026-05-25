from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from agent_runtime.app.core.agent_loop import AgentLoop
from agent_runtime.app.core.model_client import FakeModelClient, GeminiModelClient, OpenAICompatibleModelClient
from agent_runtime.app.memory.in_memory_store import InMemorySessionStore
from agent_runtime.app.storage.repositories import TicketRepository, TraceRepository
from agent_runtime.app.tools.bootstrap import build_registry


router = APIRouter()
SESSION_STORE = InMemorySessionStore()


class ChatRequest(BaseModel):
    session_id: str
    user_id: str
    message: str
    fake: bool = True
    provider: str = "gemini"


@router.post("/chat")
def chat(req: ChatRequest, request: Request):
    tickets = TicketRepository(request.app.state.db)
    traces = TraceRepository(request.app.state.db)
    registry = build_registry(tickets)
    model = _build_model(req)
    loop = AgentLoop(model, registry, SESSION_STORE, traces)
    result = loop.run(req.session_id, req.user_id, req.message)
    return result.__dict__


def _build_model(req: ChatRequest):
    if not req.fake and req.provider == "gemini":
        return GeminiModelClient()
    if not req.fake:
        return OpenAICompatibleModelClient()
    return FakeModelClient(
        [
            {"tool": "search_docs", "args": {"query": req.message}},
            {"tool": "query_order", "args": {"order_id": "O1001"}},
            {
                "tool": "create_ticket",
                "args": {
                    "title": "退款不到账",
                    "description": "订单 O1001 退款超过 7 天未到账",
                    "priority": "high",
                    "user_id": req.user_id,
                    "order_id": "O1001",
                },
            },
            {"final": "已查询退款规则和订单状态，退款超过正常周期，已为你创建售后工单。"},
        ]
    )
