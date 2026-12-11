
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Agent, Correction, Ticket
from app.services.dependencies import get_current_agent
from app.services.routing import assign_queue

router = APIRouter(
    prefix="/api/tickets",
    tags=["Agent Corrections"],
)

ALLOWED_CATEGORIES = {
    "billing",
    "technical",
    "security_incident",
    "account",
    "other",
}

ALLOWED_URGENCIES = {
    "low",
    "medium",
    "high",
    "urgent",
}


class CorrectionCreate(BaseModel):
    field_name: Literal["category", "urgency"]
    corrected_value: str = Field(min_length=1, max_length=100)


@router.post("/{ticket_number}/corrections")
def correct_ticket(
    ticket_number: str,
    payload: CorrectionCreate,
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[Agent, Depends(get_current_agent)],
):
    ticket = (
        db.query(Ticket)
        .filter(Ticket.ticket_number == ticket_number)
        .first()
    )

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found.",
        )

    if payload.field_name == "category":
        if payload.corrected_value not in ALLOWED_CATEGORIES:
            raise HTTPException(
                status_code=400,
                detail="Unsupported ticket category.",
            )

        original_value = ticket.category

    else:
        if payload.corrected_value not in ALLOWED_URGENCIES:
            raise HTTPException(
                status_code=400,
                detail="Unsupported ticket urgency.",
            )

        original_value = ticket.urgency

    if original_value == payload.corrected_value:
        raise HTTPException(
            status_code=400,
            detail="The corrected value matches the current value.",
        )

    correction = Correction(
        ticket_id=ticket.id,
        field_name=payload.field_name,
        original_value=original_value,
        corrected_value=payload.corrected_value,
    )
    db.add(correction)

    old_queue_id = ticket.queue_id

    if payload.field_name == "category":
        ticket.category = payload.corrected_value

        # An agent has reviewed and corrected the classification.
        ticket.needs_review = False

        new_queue = assign_queue(
            db,
            ticket.category,
            needs_review=False,
        )
        ticket.queue_id = new_queue.id

        if old_queue_id != new_queue.id:
            db.add(
                Correction(
                    ticket_id=ticket.id,
                    field_name="queue_id",
                    original_value=str(old_queue_id),
                    corrected_value=str(new_queue.id),
                )
            )

    else:
        ticket.urgency = payload.corrected_value
        ticket.needs_review = False

    db.commit()
    db.refresh(ticket)

    return {
        "ticket_number": ticket.ticket_number,
        "field_name": payload.field_name,
        "original_value": original_value,
        "corrected_value": payload.corrected_value,
        "category": ticket.category,
        "urgency": ticket.urgency,
        "queue_id": ticket.queue_id,
        "needs_review": ticket.needs_review,
        "message": "Agent correction recorded successfully.",
    }
