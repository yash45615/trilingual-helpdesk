
import os
import secrets

from dotenv import load_dotenv

load_dotenv()

SESSION_SECRET = os.getenv("TRILINGUA_SESSION_SECRET")

if not SESSION_SECRET:
    if os.getenv("TRILINGUA_ENV") == "production":
        raise RuntimeError(
            "TRILINGUA_SESSION_SECRET must be configured."
        )

    SESSION_SECRET = secrets.token_urlsafe(32)

SESSION_COOKIE_NAME = "trilingua_session"
SESSION_MAX_AGE = 60 * 60 * 8
