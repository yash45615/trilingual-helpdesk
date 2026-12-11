
from app.database import create_tables
from app.models import models  # noqa: F401

if __name__ == "__main__":
    create_tables()
    print("TriLingual Helpdesk database tables created successfully.")

