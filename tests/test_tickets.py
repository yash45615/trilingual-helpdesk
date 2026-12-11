
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main
from app.database import Base, get_db
from app.models.models import Message, Ticket
from app.services import rate_limit
from app.services.auth import create_agent


@pytest.fixture
def client(monkeypatch):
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

    def override_get_db():
        db = TestingSessionLocal()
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
        TestingSessionLocal,
    )

    main.app.dependency_overrides[get_db] = override_get_db
    rate_limit._requests.clear()

    with TestClient(main.app) as test_client:
        db = TestingSessionLocal()
        try:
            create_agent(
                db=db,
                username="testadmin",
                password="TestPassword123!",
                role="admin",
            )
        finally:
            db.close()

        login_response = test_client.post(
            "/api/auth/login",
            data={
                "username": "testadmin",
                "password": "TestPassword123!",
            },
        )
        assert login_response.status_code == 200

        yield test_client

    main.app.dependency_overrides.clear()
    rate_limit._requests.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()



def test_submit_security_ticket(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "My account was hacked",
            "message": "My account was hacked by an unknown person.",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["ticket_number"].startswith("TLG-")
    assert data["language"] == "english"
    assert data["category"] == "security_incident"
    assert data["urgency"] == "urgent"
    assert data["classification_source"] == "security_rule"
    assert data["queue"] == "Security"


def test_ticket_and_customer_message_are_saved(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Invoice copy",
            "message": "I need a copy of my invoice.",
        },
    )

    assert response.status_code == 201

    data = response.json()
    ticket_number = data["ticket_number"]

    assert data["category"] == "billing"
    assert data["needs_review"] is True
    assert data["queue"] == "Triage"

    db = main.SessionLocal()

    try:
        ticket = (
            db.query(Ticket)
            .filter(Ticket.ticket_number == ticket_number)
            .first()
        )

        assert ticket is not None
        assert ticket.queue.name == "Triage"
        assert ticket.needs_review is True
        assert ticket.category == "billing"
        assert ticket.classification_source == "ml"
        assert ticket.language_confidence >= 0.0
        assert ticket.category_confidence >= 0.0
        assert ticket.urgency_confidence >= 0.0
        assert ticket.language == "english"

        messages = (
            db.query(Message)
            .filter(Message.ticket_id == ticket.id)
            .all()
        )

        assert len(messages) == 1
        assert messages[0].sender_type == "customer"
        assert messages[0].body == "I need a copy of my invoice."

    finally:
        db.close()


def test_invalid_short_message_is_rejected(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Test ticket",
            "message": "Hi",
        },
    )

    assert response.status_code == 422


def test_public_submission_form_loads(client):
    response = client.get("/submit")

    assert response.status_code == 200
    assert "TriLingual Helpdesk" in response.text
    assert 'action="/submit"' in response.text
    assert 'name="subject"' in response.text
    assert 'name="message"' in response.text
    assert 'name="category"' not in response.text
    assert 'name="urgency"' not in response.text


def test_public_submission_form_creates_ticket(client):
    response = client.post(
        "/submit",
        data={
            "subject": "My account was hacked",
            "message": "My account was hacked by an unknown person.",
        },
    )

    assert response.status_code == 200
    assert "Ticket submitted successfully" in response.text
    assert "TLG-" in response.text
    assert "Security" in response.text
    assert "security_incident" in response.text
    assert "urgent" in response.text


def test_ticket_list_can_filter_by_queue(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Hacked account",
            "message": "My account was hacked by an unknown person.",
        },
    )
    assert response.status_code == 201

    ticket_number = response.json()["ticket_number"]

    response = client.get("/api/tickets/?queue=Security")

    assert response.status_code == 200
    tickets = response.json()
    assert any(
        ticket["ticket_number"] == ticket_number
        for ticket in tickets
    )
    assert all(ticket["queue"] == "Security" for ticket in tickets)


def test_ticket_list_can_filter_by_status(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Hacked account",
            "message": "My account was hacked by an unknown person.",
        },
    )
    assert response.status_code == 201

    response = client.get("/api/tickets/?status=open")

    assert response.status_code == 200
    assert all(
        ticket["status"] == "open"
        for ticket in response.json()
    )


def test_ticket_list_can_search_subject(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Invoice payment problem",
            "message": "I need help with my invoice payment.",
        },
    )
    assert response.status_code == 201

    ticket_number = response.json()["ticket_number"]

    response = client.get("/api/tickets/?search=Invoice")

    assert response.status_code == 200
    assert any(
        ticket["ticket_number"] == ticket_number
        for ticket in response.json()
    )


def test_ticket_details_include_message_history(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Hacked account",
            "message": "My account was hacked by an unknown person.",
        },
    )
    assert response.status_code == 201

    ticket_number = response.json()["ticket_number"]

    response = client.get(
        f"/api/tickets/{ticket_number}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["ticket_number"] == ticket_number
    assert data["subject"] == "Hacked account"
    assert data["queue"] == "Security"
    assert len(data["messages"]) == 1
    assert data["messages"][0]["sender_type"] == "customer"
    assert (
        data["messages"][0]["body"]
        == "My account was hacked by an unknown person."
    )


def test_unknown_ticket_details_return_404(client):
    response = client.get("/api/tickets/TLG-NOTFOUND")

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found."


def test_internal_note_is_saved(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Payment issue",
            "message": "I was charged twice for my subscription.",
        },
    )
    assert response.status_code == 201

    ticket_number = response.json()["ticket_number"]

    response = client.post(
        f"/api/tickets/{ticket_number}/notes",
        json={"body": "Contact the billing team before replying."},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["ticket_number"] == ticket_number
    assert data["sender_type"] == "internal_note"
    assert data["body"] == "Contact the billing team before replying."

    details = client.get(f"/api/tickets/{ticket_number}")
    assert details.status_code == 200

    messages = details.json()["messages"]
    assert len(messages) == 2
    assert messages[1]["sender_type"] == "internal_note"


def test_empty_internal_note_is_rejected(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Payment issue",
            "message": "I was charged twice for my subscription.",
        },
    )
    ticket_number = response.json()["ticket_number"]

    response = client.post(
        f"/api/tickets/{ticket_number}/notes",
        json={"body": "   "},
    )

    assert response.status_code == 422


def test_internal_note_for_unknown_ticket_returns_404(client):
    response = client.post(
        "/api/tickets/TLG-NOTFOUND/notes",
        json={"body": "Internal investigation note."},
    )

    assert response.status_code == 404


def test_ticket_status_can_be_updated(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Payment issue",
            "message": "I was charged twice for my subscription.",
        },
    )
    ticket_number = response.json()["ticket_number"]

    response = client.patch(
        f"/api/tickets/{ticket_number}/status",
        json={"status": "in_progress"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    details = client.get(f"/api/tickets/{ticket_number}")
    assert details.json()["status"] == "in_progress"


def test_invalid_ticket_status_is_rejected(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Payment issue",
            "message": "I was charged twice for my subscription.",
        },
    )
    ticket_number = response.json()["ticket_number"]

    response = client.patch(
        f"/api/tickets/{ticket_number}/status",
        json={"status": "pending"},
    )

    assert response.status_code == 422


def test_status_update_for_unknown_ticket_returns_404(client):
    response = client.patch(
        "/api/tickets/TLG-NOTFOUND/status",
        json={"status": "resolved"},
    )

    assert response.status_code == 404


def test_resolving_ticket_sets_resolved_at(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Payment issue",
            "message": "I need help with my payment.",
        },
    )

    ticket_number = response.json()["ticket_number"]

    status_response = client.patch(
        f"/api/tickets/{ticket_number}/status",
        json={"status": "resolved"},
    )

    assert status_response.status_code == 200
    assert status_response.json()["status"] == "resolved"
    assert status_response.json()["resolved_at"] is not None


def test_reopening_ticket_clears_resolved_at(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Payment issue",
            "message": "I need help with my payment.",
        },
    )

    ticket_number = response.json()["ticket_number"]

    client.patch(
        f"/api/tickets/{ticket_number}/status",
        json={"status": "resolved"},
    )

    status_response = client.patch(
        f"/api/tickets/{ticket_number}/status",
        json={"status": "in_progress"},
    )

    assert status_response.status_code == 200
    assert status_response.json()["status"] == "in_progress"
    assert status_response.json()["resolved_at"] is None


def test_draft_reply_does_not_save_message(client, monkeypatch):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Invoice copy",
            "message": "I need a copy of my invoice.",
        },
    )

    ticket_number = response.json()["ticket_number"]

    def fake_generate_reply(**kwargs):
        assert kwargs["language"] == "english"
        return {
            "draft": "Hello, we will help you with your invoice.",
            "source": "fallback",
        }

    monkeypatch.setattr(
        "app.routers.tickets.generate_reply",
        fake_generate_reply,
    )

    draft_response = client.post(
        f"/api/tickets/{ticket_number}/draft"
    )

    assert draft_response.status_code == 200
    assert draft_response.json()["draft"] == (
        "Hello, we will help you with your invoice."
    )
    assert draft_response.json()["source"] == "fallback"

    details = client.get(
        f"/api/tickets/{ticket_number}"
    ).json()

    assert len(details["messages"]) == 1
    assert details["messages"][0]["sender_type"] == "customer"


def test_agent_can_edit_and_send_reply(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Invoice copy",
            "message": "I need a copy of my invoice.",
        },
    )

    ticket_number = response.json()["ticket_number"]

    edited_reply = (
        "Hello, your invoice is attached. "
        "Please let us know if you need anything else."
    )

    send_response = client.post(
        f"/api/tickets/{ticket_number}/replies",
        json={"body": edited_reply},
    )

    assert send_response.status_code == 201
    assert send_response.json()["sender_type"] == "agent"
    assert send_response.json()["body"] == edited_reply

    details = client.get(
        f"/api/tickets/{ticket_number}"
    ).json()

    assert details["messages"][-1]["sender_type"] == "agent"
    assert details["messages"][-1]["body"] == edited_reply


def test_empty_agent_reply_is_rejected(client):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": "Invoice copy",
            "message": "I need a copy of my invoice.",
        },
    )

    ticket_number = response.json()["ticket_number"]

    send_response = client.post(
        f"/api/tickets/{ticket_number}/replies",
        json={"body": "   "},
    )

    assert send_response.status_code == 422


def test_draft_for_unknown_ticket_returns_404(client):
    response = client.post(
        "/api/tickets/TLG-UNKNOWN123/draft"
    )

    assert response.status_code == 404


def test_api_and_form_share_public_rate_limit(client):
    api_payload = {
        "subject": "Payment problem",
        "message": "I need help with my payment.",
    }

    for _ in range(3):
        response = client.post(
            "/api/tickets/",
            json=api_payload,
        )
        assert response.status_code == 201

    form_payload = {
        "subject": "Invoice problem",
        "message": "I need help with my invoice.",
    }

    for _ in range(2):
        response = client.post(
            "/submit",
            data=form_payload,
        )
        assert response.status_code == 200

    response = client.post(
        "/api/tickets/",
        json=api_payload,
    )

    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_public_form_sixth_submission_is_rejected(client):
    payload = {
        "subject": "Invoice problem",
        "message": "I need help with my invoice.",
    }

    for _ in range(5):
        response = client.post("/submit", data=payload)
        assert response.status_code == 200

    response = client.post("/submit", data=payload)

    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_public_form_rejects_short_message(client):
    response = client.post(
        "/submit",
        data={
            "subject": "Valid subject",
            "message": "Hi",
        },
    )

    assert response.status_code == 422
    assert "String should have at least 5 characters" in response.text


def test_public_form_rejects_whitespace_subject(client):
    response = client.post(
        "/submit",
        data={
            "subject": "   ",
            "message": "This is a valid message.",
        },
    )

    assert response.status_code == 422
    assert "String should have at least 3 characters" in response.text


def test_public_form_rejects_oversized_message(client):
    response = client.post(
        "/submit",
        data={
            "subject": "Valid subject",
            "message": "A" * 10001,
        },
    )

    assert response.status_code == 422
    assert "String should have at most 10000 characters" in response.text

