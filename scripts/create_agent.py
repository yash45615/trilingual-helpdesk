
from getpass import getpass

from app.database import SessionLocal, create_tables
from app.models import models  # noqa: F401
from app.services.auth import create_agent


def main():
    print("\nTriLingual Helpdesk - Create Agent\n")

    username = input("Username: ").strip()
    role = input("Role (admin/agent) [admin]: ").strip().lower()
    role = role or "admin"

    if role not in {"admin", "agent"}:
        print("Invalid role. Choose admin or agent.")
        return

    password = getpass("Password (minimum 12 characters): ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        print("Passwords do not match.")
        return

    create_tables()
    db = SessionLocal()

    try:
        agent = create_agent(
            db=db,
            username=username,
            password=password,
            role=role,
        )

        print("\nAgent created successfully.")
        print(f"Username: {agent.username}")
        print(f"Role: {agent.role}")

    except ValueError as exc:
        db.rollback()
        print(f"\nCould not create agent: {exc}")

    finally:
        db.close()
        password = ""
        confirmation = ""


if __name__ == "__main__":
    main()

