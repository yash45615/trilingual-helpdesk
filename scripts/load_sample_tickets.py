
import csv
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import SessionLocal, create_tables
from app.models.models import Message, Ticket
from app.services.routing import assign_queue, initialize_queues

DATASET_PATH = Path("data/synthetic_tickets.csv")


def load_sample_tickets(db: Session) -> int:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH.resolve()}"
        )

    initialize_queues(db)

    existing_numbers = {
        number
        for (number,) in db.query(Ticket.ticket_number).all()
    }

    loaded = 0

    with DATASET_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as csv_file:
        reader = csv.DictReader(csv_file)

        required_columns = {
            "ticket_id",
            "language",
            "script",
            "is_romanized",
            "subject",
            "message",
            "category",
            "urgency",
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError("Dataset is missing required columns.")

        for row in reader:
            ticket_number = f"SYN-{row['ticket_id']}"

            if ticket_number in existing_numbers:
                continue

            queue = assign_queue(db, row["category"])

            ticket = Ticket(
                ticket_number=ticket_number,
                subject=row["subject"],
                message=row["message"],
                language=row["language"],
                script=row["script"],
                is_romanized=row["is_romanized"].lower() == "true",
                category=row["category"],
                urgency=row["urgency"],
                queue_id=queue.id,
            )

            db.add(ticket)
            db.flush()

            db.add(
                Message(
                    ticket_id=ticket.id,
                    sender_type="customer",
                    body=row["message"],
                )
            )

            existing_numbers.add(ticket_number)
            loaded += 1

    db.commit()
    return loaded


def main():
    create_tables()

    db = SessionLocal()
    try:
        loaded = load_sample_tickets(db)
        total = db.query(Ticket).count()

        print(f"New sample tickets loaded: {loaded}")
        print(f"Total tickets in database: {total}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
