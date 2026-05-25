from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agent_runtime.app.storage.repositories import TicketRepository


router = APIRouter()


class TicketUpdate(BaseModel):
    status: str


@router.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str, request: Request):
    repo = TicketRepository(request.app.state.db)
    try:
        return repo.get(ticket_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: str, update: TicketUpdate, request: Request):
    repo = TicketRepository(request.app.state.db)
    try:
        return repo.update_status(ticket_id, update.status)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
