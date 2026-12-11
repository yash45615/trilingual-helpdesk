
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Agent
from app.services.auth import authenticate_agent

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/login")
def login(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    username: str = Form(...),
    password: str = Form(...),
):
    agent = authenticate_agent(db, username, password)

    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    request.session.clear()
    request.session["agent_id"] = agent.id

    return {
        "message": "Login successful.",
        "agent": {
            "id": agent.id,
            "username": agent.username,
            "role": agent.role,
        },
    }


@router.get("/me")
def get_current_agent(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
):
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

    return {
        "id": agent.id,
        "username": agent.username,
        "role": agent.role,
    }


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"message": "Logout successful."}
