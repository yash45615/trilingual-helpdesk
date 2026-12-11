from collections import Counter
from statistics import mean, median
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Agent, Correction, Message, Ticket
from app.services.dependencies import get_current_agent

router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"],
)


@router.get("/summary")
def get_report_summary(
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[Agent, Depends(get_current_agent)],
):
    tickets = db.query(Ticket).all()
    corrections = db.query(Correction).all()

    messages = (
        db.query(Message)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )

    language_counts = Counter(ticket.language for ticket in tickets)
    category_counts = Counter(ticket.category for ticket in tickets)

    category_reviewed_tickets = {
        correction.ticket_id
        for correction in corrections
        if correction.field_name == "category"
    }

    queue_corrected_tickets = {
        correction.ticket_id
        for correction in corrections
        if correction.field_name == "queue_id"
    }

    reviewed_count = len(category_reviewed_tickets)
    corrected_count = len(
        category_reviewed_tickets & queue_corrected_tickets
    )
    unchanged_count = reviewed_count - corrected_count

    correction_rate = (
        round(corrected_count / reviewed_count * 100, 2)
        if reviewed_count
        else None
    )

    unchanged_share = (
        round(unchanged_count / reviewed_count * 100, 2)
        if reviewed_count
        else None
    )

    customer_message_times = {}
    first_response_times = {}

    ticket_by_id = {
        ticket.id: ticket
        for ticket in tickets
    }

    for message in messages:
        ticket = ticket_by_id.get(message.ticket_id)

        if ticket is None:
            continue

        if message.sender_type == "customer":
            customer_message_times.setdefault(
                message.ticket_id,
                message.created_at,
            )

        elif message.sender_type == "agent":
            first_response_times.setdefault(
                message.ticket_id,
                message.created_at,
            )

    response_times = []

    for ticket_id, response_time in first_response_times.items():
        customer_time = customer_message_times.get(ticket_id)

        if customer_time is None:
            continue

        elapsed_minutes = (
            response_time - customer_time
        ).total_seconds() / 60

        response_times.append(max(elapsed_minutes, 0))

    total_tickets = len(tickets)

    return {
        "total_tickets": total_tickets,
        "tickets_by_language": dict(sorted(language_counts.items())),
        "tickets_by_category": dict(sorted(category_counts.items())),
        "routing": {
            "reviewed_tickets": reviewed_count,
            "corrected_tickets": corrected_count,
            "unchanged_tickets": unchanged_count,
            "correction_rate_percent": correction_rate,
            "unchanged_share_percent": unchanged_share,
        },
        "first_response": {
            "responded_tickets": len(response_times),
            "pending_response_tickets": (
                total_tickets - len(response_times)
            ),
            "average_minutes": (
                round(mean(response_times), 2)
                if response_times
                else None
            ),
            "median_minutes": (
                round(median(response_times), 2)
                if response_times
                else None
            ),
        },
    }
