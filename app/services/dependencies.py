
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Agent


def get_current_agent(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> Agent:
    agent_id = request.session.get("agent_id")

    if agent_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    agent = db.query(Agent).filter(Agent.id == agent_id).first()

    if agent is None or not agent.is_active:
        request.session.clear()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Agent account is unavailable.",
        )

    return agent


def require_admin(
    agent: Annotated[Agent, Depends(get_current_agent)],
) -> Agent:
    if agent.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )

    return agent
