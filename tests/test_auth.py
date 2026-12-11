
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main
from app.database import Base, get_db
from app.models.models import Agent, Queue
from app.services.auth import create_agent
from app.services.routing import initialize_queues


@pytest.fixture
def db():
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

    Base.metadata.create_all(bind=engine)
    session = testing_session_local()

    try:
        initialize_queues(session)

        create_agent(
            db=session,
            username="authadmin",
            password="TestPassword123!",
            role="admin",
        )
        create_agent(
            db=session,
            username="authagent",
            password="TestPassword123!",
            role="agent",
        )
        inactive_agent = create_agent(
            db=session,
            username="inactiveagent",
            password="TestPassword123!",
            role="agent",
        )
        inactive_agent.is_active = False
        session.commit()

        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    main.app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        main.app.dependency_overrides.clear()


def login(client, username, password="TestPassword123!"):
    return client.post(
        "/api/auth/login",
        data={
            "username": username,
            "password": password,
        },
    )


def test_admin_can_login_and_view_own_profile(client):
    response = login(client, "authadmin")

    assert response.status_code == 200
    assert response.json()["agent"]["role"] == "admin"

    profile = client.get("/api/auth/me")

    assert profile.status_code == 200
    assert profile.json()["username"] == "authadmin"
    assert profile.json()["role"] == "admin"


def test_agent_can_login(client):
    response = login(client, "authagent")

    assert response.status_code == 200
    assert response.json()["agent"]["role"] == "agent"


def test_invalid_password_is_rejected(client):
    response = login(client, "authadmin", "WrongPassword123!")

    assert response.status_code == 401


def test_unknown_username_is_rejected(client):
    response = login(client, "unknownagent")

    assert response.status_code == 401


def test_profile_requires_authentication(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_logout_clears_session(client):
    assert login(client, "authadmin").status_code == 200

    logout_response = client.post("/api/auth/logout")
    profile_response = client.get("/api/auth/me")

    assert logout_response.status_code == 200
    assert profile_response.status_code == 401


def test_inactive_agent_cannot_login(client):
    response = login(client, "inactiveagent")

    assert response.status_code == 401


def test_deactivated_agent_session_is_rejected(client, db):
    assert login(client, "authadmin").status_code == 200

    agent = (
        db.query(Agent)
        .filter(Agent.username == "authadmin")
        .first()
    )
    agent.is_active = False
    db.commit()

    response = client.get("/api/auth/me")

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/tickets/",
        "/api/queues/",
        "/api/queues/rules",
        "/api/reports/summary",
    ],
)
def test_protected_api_endpoints_reject_anonymous_users(
    client,
    endpoint,
):
    response = client.get(endpoint)

    assert response.status_code == 401


def test_reports_page_redirects_anonymous_users(client):
    response = client.get("/reports", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_agent_cannot_update_routing_rules(client, db):
    assert login(client, "authagent").status_code == 200

    technical_queue = (
        db.query(Queue)
        .filter(Queue.name == "Technical Support")
        .first()
    )

    response = client.put(
        "/api/queues/rules/billing",
        json={"target_queue_id": technical_queue.id},
    )

    assert response.status_code == 403


def test_admin_can_update_routing_rules(client, db):
    assert login(client, "authadmin").status_code == 200

    technical_queue = (
        db.query(Queue)
        .filter(Queue.name == "Technical Support")
        .first()
    )

    response = client.put(
        "/api/queues/rules/billing",
        json={"target_queue_id": technical_queue.id},
    )

    assert response.status_code == 200
    assert response.json()["queue_name"] == "Technical Support"
