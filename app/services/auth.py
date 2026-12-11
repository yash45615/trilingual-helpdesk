
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.models.models import Agent

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(
    password: str,
    stored_hash: str,
) -> bool:
    return password_hash.verify(password, stored_hash)


def create_agent(
    db: Session,
    username: str,
    password: str,
    role: str = "agent",
) -> Agent:
    username = username.strip().lower()

    if not username:
        raise ValueError("Username cannot be empty.")

    if len(password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters."
        )

    if role not in {"admin", "agent"}:
        raise ValueError("Role must be admin or agent.")

    existing = (
        db.query(Agent)
        .filter(Agent.username == username)
        .first()
    )

    if existing:
        raise ValueError("Username already exists.")

    agent = Agent(
        username=username,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )

    db.add(agent)
    db.commit()
    db.refresh(agent)

    return agent


def authenticate_agent(
    db: Session,
    username: str,
    password: str,
) -> Agent | None:
    normalized_username = username.strip().lower()

    agent = (
        db.query(Agent)
        .filter(Agent.username == normalized_username)
        .first()
    )

    if agent is None or not agent.is_active:
        return None

    if not verify_password(password, agent.password_hash):
        return None

    return agent
