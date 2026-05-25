from __future__ import annotations

from agent_runtime.app.storage.repositories import TicketRepository


def create_ticket_tool(
    repo: TicketRepository,
    title: str,
    description: str,
    priority: str,
    user_id: str = "",
    order_id: str = "",
) -> dict[str, str]:
    ticket = repo.create(
        title=title,
        description=description,
        priority=priority,
        user_id=user_id,
        order_id=order_id,
    )
    return {"ticket_id": ticket["id"], "status": ticket["status"]}


def get_ticket_tool(repo: TicketRepository, ticket_id: str) -> dict:
    return repo.get(ticket_id)


def update_ticket_tool(repo: TicketRepository, ticket_id: str, status: str) -> dict:
    return repo.update_status(ticket_id, status)
