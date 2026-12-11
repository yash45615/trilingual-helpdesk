
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main
from app.database import Base, get_db
from app.models.models import Correction, Message, Queue, Ticket
from app.services.auth import create_agent
from app.services.routing import initialize_queues


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    testing_session_local = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db():
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    def override_create_tables():
        Base.metadata.create_all(bind=engine)

    monkeypatch.setattr(
        main,
        "create_tables",
        override_create_tables,
    )
    monkeypatch.setattr(
        main,
        "SessionLocal",
        testing_session_local,
    )

    main.app.dependency_overrides[get_db] = override_get_db

    with TestClient(main.app) as test_client:
                db = testing_session_local()
                try:
                    create_agent(
                        db=db,
                        username="reportsadmin",
                        password="TestPassword123!",
                        role="admin",
                    )
                finally:
                    db.close()

                login_response = test_client.post(
                    "/api/auth/login",
                    data={
                        "username": "reportsadmin",
                        "password": "TestPassword123!",
                    },
                )   
                assert login_response.status_code == 200
                yield test_client

    main.app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_reports_summary_with_tickets_and_corrections(client):
    db = main.SessionLocal()

    try:
        initialize_queues(db)

        security_queue = (
            db.query(Queue)
            .filter_by(name="Security")
            .first()
        )

        general_queue = (
            db.query(Queue)
            .filter_by(name="General Support")
            .first()
        )

        assert security_queue is not None
        assert general_queue is not None

        base_time = datetime.now(UTC) - timedelta(hours=2)

        first_ticket = Ticket(
            ticket_number="TLG-REPORT001",
            subject="Account issue",
            language="english",
            script="latin",
            is_romanized=False,
            category="account",
            urgency="high",
            language_confidence=1.0,
            category_confidence=0.9,
            urgency_confidence=0.9,
            needs_review=False,
            classification_source="ml",
            message="I cannot access my account.",
            status="open",
            queue_id=general_queue.id,
            created_at=base_time,
        )

        second_ticket = Ticket(
            ticket_number="TLG-REPORT002",
            subject="Payment issue",
            language="hindi",
            script="devanagari",
            is_romanized=False,
            category="billing",
            urgency="medium",
            language_confidence=1.0,
            category_confidence=0.9,
            urgency_confidence=0.9,
            needs_review=False,
            classification_source="ml",
            message="मेरा भुगतान विफल हो गया।",
            status="open",
            queue_id=general_queue.id,
            created_at=base_time,
        )

        db.add_all([first_ticket, second_ticket])
        db.flush()

        db.add_all(
            [
                Message(
                    ticket_id=first_ticket.id,
                    sender_type="customer",
                    body="I cannot access my account.",
                    created_at=base_time,
                ),
                Message(
                    ticket_id=first_ticket.id,
                    sender_type="internal_note",
                    body="Investigating the issue.",
                    created_at=base_time + timedelta(minutes=10),
                ),
                Message(
                    ticket_id=first_ticket.id,
                    sender_type="agent",
                    body="We are checking your account.",
                    created_at=base_time + timedelta(minutes=30),
                ),
                Message(
                    ticket_id=second_ticket.id,
                    sender_type="customer",
                    body="मेरा भुगतान विफल हो गया।",
                    created_at=base_time,
                ),
            ]
        )

        db.add_all(
            [
                Correction(
                    ticket_id=first_ticket.id,
                    field_name="category",
                    original_value="technical",
                    corrected_value="account",
                ),
                Correction(
                    ticket_id=first_ticket.id,
                    field_name="queue_id",
                    original_value=str(security_queue.id),
                    corrected_value=str(general_queue.id),
                ),
                Correction(
                    ticket_id=second_ticket.id,
                    field_name="category",
                    original_value="other",
                    corrected_value="billing",
                ),
            ]
        )

        db.commit()

    finally:
        db.close()

    response = client.get("/api/reports/summary")

    assert response.status_code == 200

    data = response.json()

    assert data["total_tickets"] == 2

    assert data["tickets_by_language"] == {
        "english": 1,
        "hindi": 1,
    }

    assert data["tickets_by_category"] == {
        "account": 1,
        "billing": 1,
    }

    assert data["routing"]["reviewed_tickets"] == 2
    assert data["routing"]["corrected_tickets"] == 1
    assert data["routing"]["unchanged_tickets"] == 1
    assert data["routing"]["correction_rate_percent"] == 50.0
    assert data["routing"]["unchanged_share_percent"] == 50.0

    assert data["first_response"]["responded_tickets"] == 1
    assert data["first_response"]["pending_response_tickets"] == 1
    assert data["first_response"]["average_minutes"] == 30.0
    assert data["first_response"]["median_minutes"] == 30.0


def test_reports_summary_with_no_tickets(client):
    response = client.get("/api/reports/summary")

    assert response.status_code == 200

    data = response.json()

    assert data["total_tickets"] == 0
    assert data["tickets_by_language"] == {}
    assert data["tickets_by_category"] == {}
    assert data["routing"]["reviewed_tickets"] == 0
    assert data["routing"]["correction_rate_percent"] is None
    assert data["first_response"]["responded_tickets"] == 0
    assert data["first_response"]["average_minutes"] is None

def test_reports_page_loads(client):
    response = client.get("/reports")

    assert response.status_code == 200
    assert "Helpdesk Reports" in response.text
    assert "Tickets by language" in response.text
    assert "Tickets by category" in response.text
    assert "Routing review statistics" in response.text
    assert "First-response performance" in response.text