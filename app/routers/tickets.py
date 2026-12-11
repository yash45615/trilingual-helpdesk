from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Agent, Message, Queue, Ticket, utc_now
from app.services.classification import classify_ticket
from app.services.dependencies import get_current_agent
from app.services.rate_limit import enforce_public_rate_limit
from app.services.reply_drafter import generate_reply
from app.services.routing import assign_queue
from app.services.sla import calculate_sla

router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


class TicketCreate(BaseModel):
    subject: str = Field(min_length=3, max_length=250)
    message: str = Field(min_length=5, max_length=10000)

    @field_validator("subject", "message", mode="before")
    @classmethod
    def strip_input(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class InternalNoteCreate(BaseModel):
    body: str = Field(min_length=1, max_length=10000)

    @field_validator("body", mode="before")
    @classmethod
    def strip_body(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class TicketStatusUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved", "closed"]


class AgentReplyCreate(BaseModel):
    body: str = Field(min_length=1, max_length=10000)

    @field_validator("body", mode="before")
    @classmethod
    def strip_body(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value
    
@router.post(
    "/",
    status_code=201,
    dependencies=[Depends(enforce_public_rate_limit)],
)
def submit_ticket(
    payload: TicketCreate,
    db: Annotated[Session, Depends(get_db)],
):
    classification = classify_ticket(payload.message)

    queue = assign_queue(
        db,
        classification["category"],
        needs_review=classification["needs_review"],
    )

    ticket_number = f"TLG-{uuid4().hex[:10].upper()}"

    ticket = Ticket(
        ticket_number=ticket_number,
        subject=payload.subject,
        message=payload.message,
        language=classification["language"],
        script=classification["script"],
        is_romanized=classification["is_romanized"],
        category=classification["category"],
        urgency=classification["urgency"],
        language_confidence=classification["language_confidence"],
        category_confidence=classification["category_confidence"],
        urgency_confidence=classification["urgency_confidence"],
        needs_review=classification["needs_review"],
        classification_source=classification["classification_source"],
        queue_id=queue.id,
    )

    db.add(ticket)
    db.flush()

    db.add(
        Message(
            ticket_id=ticket.id,
            sender_type="customer",
            body=payload.message,
        )
    )

    try:
        db.commit()
        db.refresh(ticket)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save the ticket.",
        )

    return {
        "ticket_number": ticket.ticket_number,
        "subject": ticket.subject,
        "language": ticket.language,
        "script": ticket.script,
        "is_romanized": ticket.is_romanized,
        "category": ticket.category,
        "urgency": ticket.urgency,
        "category_confidence": classification["category_confidence"],
        "urgency_confidence": classification["urgency_confidence"],
        "language_confidence": classification["language_confidence"],
        "needs_review": classification["needs_review"],
        "classification_source": classification["classification_source"],
        "queue": queue.name,
        "status": ticket.status,
        "message": "Ticket submitted successfully.",
    }


@router.get("/")
def list_tickets(
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[Agent, Depends(get_current_agent)],
    queue: str | None = None,
    status: str | None = None,
    search: str | None = None,
):
    query = db.query(Ticket)

    if queue:
        query = query.join(Ticket.queue).filter(
            Queue.name == queue
        )

    if status:
        query = query.filter(Ticket.status == status)

    if search:
        search_term = f"%{search.strip()}%"
        query = query.filter(
            Ticket.subject.ilike(search_term)
            | Ticket.ticket_number.ilike(search_term)
        )

    tickets = query.order_by(
        Ticket.created_at.desc(),
        Ticket.id.desc(),
    ).all()

    return [
        {
            "ticket_number": ticket.ticket_number,
            "subject": ticket.subject,
            "category": ticket.category,
            "urgency": ticket.urgency,
            "language": ticket.language,
            "queue": ticket.queue.name,
            "status": ticket.status,
            "needs_review": ticket.needs_review,
            "created_at": ticket.created_at,
            "sla": calculate_sla(
                urgency=ticket.urgency,
                created_at=ticket.created_at,
                status=ticket.status,
                resolved_at=ticket.resolved_at,
            ),
        }
        for ticket in tickets
    ]


@router.get("/{ticket_number}")
def get_ticket_details(
    ticket_number: str,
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

    messages = sorted(
        ticket.messages,
        key=lambda message: (message.created_at, message.id),
    )

    return {
        "ticket_number": ticket.ticket_number,
        "subject": ticket.subject,
        "message": ticket.message,
        "language": ticket.language,
        "script": ticket.script,
        "is_romanized": ticket.is_romanized,
        "category": ticket.category,
        "urgency": ticket.urgency,
        "queue": ticket.queue.name,
        "status": ticket.status,
        "needs_review": ticket.needs_review,
        "language_confidence": ticket.language_confidence,
        "category_confidence": ticket.category_confidence,
        "urgency_confidence": ticket.urgency_confidence,
        "created_at": ticket.created_at,
        "sla": calculate_sla(
            urgency=ticket.urgency,
            created_at=ticket.created_at,
            status=ticket.status,
            resolved_at=ticket.resolved_at,
        ),
        "messages": [
            {
                "id": message.id,
                "sender_type": message.sender_type,
                "body": message.body,
                "created_at": message.created_at,
            }
            for message in messages
        ],
    }


@router.post("/{ticket_number}/notes", status_code=201)
def add_internal_note(
    ticket_number: str,
    payload: InternalNoteCreate,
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

    note = Message(
        ticket_id=ticket.id,
        sender_type="internal_note",
        body=payload.body.strip(),
    )

    if not note.body:
        raise HTTPException(
            status_code=422,
            detail="Internal note cannot be empty.",
        )

    db.add(note)
    db.commit()
    db.refresh(note)

    return {
        "id": note.id,
        "ticket_number": ticket.ticket_number,
        "sender_type": note.sender_type,
        "body": note.body,
        "message": "Internal note added successfully.",
    }


@router.patch("/{ticket_number}/status")
def update_ticket_status(
    ticket_number: str,
    payload: TicketStatusUpdate,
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

    final_statuses = {"resolved", "closed"}

    if payload.status in final_statuses:
        if ticket.status not in final_statuses:
            ticket.resolved_at = utc_now()
    else:
        ticket.resolved_at = None

    ticket.status = payload.status

    db.commit()
    db.refresh(ticket)

    return {
        "ticket_number": ticket.ticket_number,
        "status": ticket.status,
        "resolved_at": ticket.resolved_at,
    }


@router.post("/{ticket_number}/draft")
def draft_ticket_reply(
    ticket_number: str,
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

    result = generate_reply(
        language=ticket.language,
        subject=ticket.subject,
        customer_message=ticket.message,
    )

    return {
        "ticket_number": ticket.ticket_number,
        "language": ticket.language,
        "draft": result["draft"],
        "source": result["source"],
        "message": "Reply draft generated. Review it before sending.",
    }


@router.post("/{ticket_number}/replies", status_code=201)
def send_ticket_reply(
    ticket_number: str,
    payload: AgentReplyCreate,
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

    body = payload.body.strip()

    if not body:
        raise HTTPException(
            status_code=422,
            detail="Reply cannot be empty.",
        )

    reply = Message(
        ticket_id=ticket.id,
        sender_type="agent",
        body=body,
    )

    db.add(reply)
    db.commit()
    db.refresh(reply)

    return {
        "id": reply.id,
        "ticket_number": ticket.ticket_number,
        "sender_type": reply.sender_type,
        "body": reply.body,
        "created_at": reply.created_at,
        "message": "Agent reply saved successfully.",
    }
