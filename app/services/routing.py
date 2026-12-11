
from sqlalchemy.orm import Session

from app.models.models import Queue, RoutingRule

DEFAULT_QUEUES = {
    "Billing": "Payment, invoice and refund issues",
    "Technical Support": "Application and technical problems",
    "Security": "Account compromise and security incidents",
    "Account Support": "Account access and profile issues",
    "General Support": "General questions and other requests",
    "Triage": "Tickets requiring human classification review",
}


def initialize_queues(db: Session):
    existing = {
        queue.name for queue in db.query(Queue).all()
    }

    for name, description in DEFAULT_QUEUES.items():
        if name not in existing:
            db.add(Queue(name=name, description=description))

    db.commit()

    queues = {
        queue.name: queue.id
        for queue in db.query(Queue).all()
    }

    category_mapping = {
        "billing": "Billing",
        "technical": "Technical Support",
        "security_incident": "Security",
        "account": "Account Support",
        "other": "General Support",
    }

    for category, queue_name in category_mapping.items():
        rule = (
            db.query(RoutingRule)
            .filter(RoutingRule.category == category)
            .first()
        )

        if rule is None:
            db.add(
                RoutingRule(
                    category=category,
                    target_queue_id=queues[queue_name],
                    is_active=True,
                )
            )

    db.commit()


def assign_queue(
    db: Session,
    category: str,
    needs_review: bool = False,
) -> Queue:
    if needs_review:
        triage_queue = (
            db.query(Queue)
            .filter(Queue.name == "Triage")
            .first()
        )

        if triage_queue is None:
            raise RuntimeError("Default Triage queue is missing.")

        return triage_queue

    rule = (
        db.query(RoutingRule)
        .filter(
            RoutingRule.category == category,
            RoutingRule.is_active.is_(True),
        )
        .first()
    )

    if rule:
        queue = db.get(Queue, rule.target_queue_id)
        if queue:
            return queue

    queue = (
        db.query(Queue)
        .filter(Queue.name == "General Support")
        .first()
    )

    if queue is None:
        raise RuntimeError(
            "Default General Support queue is missing."
        )

    return queue
