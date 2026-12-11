from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Agent, Queue, RoutingRule
from app.services.dependencies import get_current_agent, require_admin

router = APIRouter(prefix="/api/queues", tags=["Queues"])

ALLOWED_CATEGORIES = {
    "billing",
    "technical",
    "security_incident",
    "account",
    "other",
}


class RoutingRuleUpdate(BaseModel):
    target_queue_id: int = Field(gt=0)
    is_active: bool = True


@router.get("/")
def list_queues(
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[Agent, Depends(get_current_agent)],
):
    queues = db.query(Queue).order_by(Queue.name).all()

    return [
        {
            "id": queue.id,
            "name": queue.name,
            "description": queue.description,
            "ticket_count": len(queue.tickets),
            "tickets": [
                {
                    "ticket_number": ticket.ticket_number,
                    "subject": ticket.subject,
                    "category": ticket.category,
                    "urgency": ticket.urgency,
                    "status": ticket.status,
                }
                for ticket in queue.tickets
            ],
        }
        for queue in queues
    ]


@router.get("/rules")
def list_routing_rules(
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[Agent, Depends(get_current_agent)],
):
    rules = db.query(RoutingRule).order_by(
        RoutingRule.category
    ).all()

    return [
        {
            "id": rule.id,
            "category": rule.category,
            "target_queue_id": rule.target_queue_id,
            "queue_name": db.get(
                Queue, rule.target_queue_id
            ).name,
            "is_active": rule.is_active,
        }
        for rule in rules
    ]


@router.put("/rules/{category}")
def update_routing_rule(
    category: str,
    payload: RoutingRuleUpdate,
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[Agent, Depends(require_admin)],
):
    if category not in ALLOWED_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported ticket category.",
        )

    target_queue = db.get(Queue, payload.target_queue_id)

    if target_queue is None:
        raise HTTPException(
            status_code=404,
            detail="Target queue not found.",
        )

    rule = (
        db.query(RoutingRule)
        .filter(RoutingRule.category == category)
        .first()
    )

    if rule is None:
        rule = RoutingRule(category=category)
        db.add(rule)

    rule.target_queue_id = target_queue.id
    rule.is_active = payload.is_active

    db.commit()
    db.refresh(rule)

    return {
        "id": rule.id,
        "category": rule.category,
        "target_queue_id": rule.target_queue_id,
        "queue_name": target_queue.name,
        "is_active": rule.is_active,
        "message": "Routing rule updated successfully.",
    }
