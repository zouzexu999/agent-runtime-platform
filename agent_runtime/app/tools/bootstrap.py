from __future__ import annotations

from functools import partial

from agent_runtime.app.core.schemas import ToolSpec
from agent_runtime.app.core.tool_registry import ToolRegistry
from agent_runtime.app.storage.repositories import TicketRepository
from agent_runtime.app.tools.query_order import query_order
from agent_runtime.app.tools.search_docs import search_docs
from agent_runtime.app.tools.ticket_tools import create_ticket_tool, get_ticket_tool, update_ticket_tool


def build_registry(ticket_repo: TicketRepository) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="search_docs",
            description="Search customer support policy documents.",
            input_schema={
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
            handler=search_docs,
            timeout_seconds=3.0,
            retry=1,
        )
    )
    registry.register(
        ToolSpec(
            name="query_order",
            description="Query mock order details by order ID.",
            input_schema={
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
            handler=query_order,
            timeout_seconds=3.0,
            retry=1,
        )
    )
    registry.register(
        ToolSpec(
            name="create_ticket",
            description="Create a customer support ticket.",
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "priority": {"type": "string"},
                    "user_id": {"type": "string"},
                    "order_id": {"type": "string"},
                },
                "required": ["title", "description", "priority"],
            },
            handler=partial(create_ticket_tool, ticket_repo),
            timeout_seconds=3.0,
            retry=1,
        )
    )
    registry.register(
        ToolSpec(
            name="get_ticket",
            description="Get a customer support ticket by ticket ID.",
            input_schema={
                "type": "object",
                "properties": {"ticket_id": {"type": "string"}},
                "required": ["ticket_id"],
            },
            handler=partial(get_ticket_tool, ticket_repo),
            timeout_seconds=3.0,
            retry=0,
        )
    )
    registry.register(
        ToolSpec(
            name="update_ticket",
            description="Update a customer support ticket status.",
            input_schema={
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "string"},
                    "status": {"type": "string"},
                },
                "required": ["ticket_id", "status"],
            },
            handler=partial(update_ticket_tool, ticket_repo),
            timeout_seconds=3.0,
            retry=0,
        )
    )
    return registry
