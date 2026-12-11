
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main
from app.database import Base, get_db
from app.models.models import (
    Correction,
    Queue,
    RoutingRule,
    Ticket,
)
from app.services.auth import create_agent
from app.services.routing import assign_queue, initialize_queues


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    try:
        initialize_queues(session)
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.mark.parametrize(
    ("category", "expected_queue"),
    [
        ("billing", "Billing"),
        ("technical", "Technical Support"),
        ("security_incident", "Security"),
        ("account", "Account Support"),
        ("other", "General Support"),
    ],
)
def test_category_routing(db, category, expected_queue):
    queue = assign_queue(db, category)

    assert queue.name == expected_queue

def test_all_six_queues_are_initialized(db):
    queues = db.query(Queue).all()

    assert len(queues) == 6
    assert any(queue.name == "Triage" for queue in queues)


def test_routing_rules_are_initialized(db):
    rules = db.query(RoutingRule).filter(
        RoutingRule.is_active.is_(True)
    ).all()

    assert len(rules) == 5


def test_unknown_category_uses_general_support(db):
    queue = assign_queue(db, "unknown_category")

    assert queue.name == "General Support"

def test_low_confidence_ticket_goes_to_triage(db):
    queue = assign_queue(
        db,
        "billing",
        needs_review=True,
    )

    assert queue.name == "Triage"



@pytest.fixture
def api_client(db):
    create_agent(
        db=db,
        username="routingadmin",
        password="TestPassword123!",
        role="admin",
    )

    def override_get_db():
        yield db

    main.app.dependency_overrides[get_db] = override_get_db

    with TestClient(main.app) as client:
        login_response = client.post(
            "/api/auth/login",
            data={
                "username": "routingadmin",
                "password": "TestPassword123!",
            },
        )
        assert login_response.status_code == 200

        yield client

    main.app.dependency_overrides.clear()

@pytest.fixture
def sample_ticket(db):
    billing_queue = (
        db.query(Queue)
        .filter(Queue.name == "Billing")
        .first()
    )

    ticket = Ticket(
        ticket_number="TH-TEST-001",
        subject="Payment issue",
        language="english",
        script="latin",
        is_romanized=False,
        category="billing",
        urgency="low",
        message="I was charged twice for my subscription.",
        queue_id=billing_queue.id,
    )

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return ticket


def test_list_routing_rules(api_client):
    response = api_client.get("/api/queues/rules")

    assert response.status_code == 200

    rules = response.json()

    assert len(rules) == 5
    assert any(
        rule["category"] == "billing"
        for rule in rules
    )


def test_update_billing_routing_rule(api_client, db):
    general_queue = (
        db.query(Queue)
        .filter(Queue.name == "General Support")
        .first()
    )

    response = api_client.put(
        "/api/queues/rules/billing",
        json={
            "target_queue_id": general_queue.id,
            "is_active": True,
        },
    )

    assert response.status_code == 200
    assert response.json()["queue_name"] == "General Support"

    updated_queue = assign_queue(db, "billing")

    assert updated_queue.name == "General Support"


def test_disable_routing_rule_uses_fallback(api_client, db):
    billing_rule = (
        db.query(RoutingRule)
        .filter(RoutingRule.category == "billing")
        .first()
    )

    response = api_client.put(
        "/api/queues/rules/billing",
        json={
            "target_queue_id": billing_rule.target_queue_id,
            "is_active": False,
        },
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False

    queue = assign_queue(db, "billing")

    assert queue.name == "General Support"


def test_invalid_routing_rule_is_rejected(api_client):
    response = api_client.put(
        "/api/queues/rules/unknown",
        json={
            "target_queue_id": 1,
            "is_active": True,
        },
    )

    assert response.status_code == 400


def test_missing_target_queue_is_rejected(api_client):
    response = api_client.put(
        "/api/queues/rules/billing",
        json={
            "target_queue_id": 99999,
            "is_active": True,
        },
    )

    assert response.status_code == 404


def test_category_correction_updates_queue(
    api_client,
    db,
    sample_ticket,
):
    response = api_client.post(
        f"/api/tickets/{sample_ticket.ticket_number}/corrections",
        json={
            "field_name": "category",
            "corrected_value": "technical",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["category"] == "technical"
    assert data["queue_id"] == (
        db.query(Queue)
        .filter(Queue.name == "Technical Support")
        .first()
        .id
    )
    assert data["needs_review"] is False

    db.refresh(sample_ticket)

    assert sample_ticket.category == "technical"
    assert sample_ticket.queue.name == "Technical Support"


def test_urgency_correction_updates_ticket(
    api_client,
    db,
    sample_ticket,
):
    response = api_client.post(
        f"/api/tickets/{sample_ticket.ticket_number}/corrections",
        json={
            "field_name": "urgency",
            "corrected_value": "urgent",
        },
    )

    assert response.status_code == 200
    assert response.json()["urgency"] == "urgent"

    db.refresh(sample_ticket)

    assert sample_ticket.urgency == "urgent"


def test_correction_history_is_saved(
    api_client,
    db,
    sample_ticket,
):
    api_client.post(
        f"/api/tickets/{sample_ticket.ticket_number}/corrections",
        json={
            "field_name": "category",
            "corrected_value": "technical",
        },
    )

    corrections = (
        db.query(Correction)
        .filter(Correction.ticket_id == sample_ticket.id)
        .all()
    )

    assert len(corrections) == 2

    history = {
        (item.field_name, item.original_value, item.corrected_value)
        for item in corrections
    }

    assert (
        "category",
        "billing",
        "technical",
    ) in history


@pytest.mark.parametrize(
    ("field_name", "corrected_value"),
    [
        ("category", "invalid_category"),
        ("urgency", "critical"),
    ],
)
def test_invalid_agent_correction_is_rejected(
    api_client,
    sample_ticket,
    field_name,
    corrected_value,
):
    response = api_client.post(
        f"/api/tickets/{sample_ticket.ticket_number}/corrections",
        json={
            "field_name": field_name,
            "corrected_value": corrected_value,
        },
    )

    assert response.status_code == 400


def test_correction_for_unknown_ticket_is_rejected(api_client):
    response = api_client.post(
        "/api/tickets/TH-UNKNOWN-999/corrections",
        json={
            "field_name": "category",
            "corrected_value": "technical",
        },
    )

    assert response.status_code == 404
