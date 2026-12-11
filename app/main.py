import os
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app.config import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE,
    SESSION_SECRET,
)
from app.database import SessionLocal, create_tables, get_db
from app.models import models  # noqa: F401
from app.models.models import Agent
from app.routers import auth, corrections, queues, reports, tickets
from app.routers.tickets import TicketCreate, submit_ticket
from app.services.rate_limit import enforce_public_rate_limit
from app.services.routing import initialize_queues

templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    db = SessionLocal()
    try:
        initialize_queues(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="TriLingual Helpdesk",
    description="Multilingual Hindi, Bangla and English helpdesk.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie=SESSION_COOKIE_NAME,
    max_age=SESSION_MAX_AGE,
    same_site="lax",
    https_only=os.getenv("TRILINGUA_ENV") == "production",
)

app.include_router(auth.router)
app.include_router(tickets.router)
app.include_router(queues.router)
app.include_router(corrections.router)
app.include_router(reports.router)


@app.get("/")
def home():
    return {
        "application": "TriLingual Helpdesk",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/submit", response_class=HTMLResponse)
def submission_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="submit.html",
        context={"result": None, "error": None},
    )

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if request.session.get("agent_id"):
        return RedirectResponse("/reports", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={},
    )


@app.get("/logout")
def logout_page(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)

@app.post(
    "/submit",
    response_class=HTMLResponse,
    dependencies=[Depends(enforce_public_rate_limit)],
)
def submit_form(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    subject: str = Form(...),
    message: str = Form(...),
):
    try:
        payload = TicketCreate(
            subject=subject,
            message=message,
        )
        result = submit_ticket(payload, db)

        return templates.TemplateResponse(
            request=request,
            name="submit.html",
            context={"result": result, "error": None},
        )

    except ValidationError as exc:
        error = "; ".join(
            item["msg"] for item in exc.errors()
        )
        return templates.TemplateResponse(
            request=request,
            name="submit.html",
            context={"result": None, "error": error},
            status_code=422,
        )


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/reports", response_class=HTMLResponse)
def reports_page(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
):
    agent_id = request.session.get("agent_id")

    if agent_id is None:
        return RedirectResponse("/login", status_code=303)

    agent = (
        db.query(Agent)
        .filter(
            Agent.id == agent_id,
            Agent.is_active.is_(True),
        )
        .first()
    )

    if agent is None:
        request.session.clear()
        return RedirectResponse("/login", status_code=303)

    report_data = reports.get_report_summary(
    db=db,
    agent=agent,
    )

    return templates.TemplateResponse(
        request=request,
        name="reports.html",
        context={"report": report_data},
    )

