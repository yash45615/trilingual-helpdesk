
import csv
from collections import Counter
from pathlib import Path

DATASET_PATH = Path("data/synthetic_tickets.csv")


def load_dataset():
    with DATASET_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def test_dataset_contains_600_tickets():
    rows = load_dataset()

    assert len(rows) == 600


def test_dataset_has_three_languages():
    rows = load_dataset()

    counts = Counter(row["language"] for row in rows)

    assert counts == {
        "hindi": 200,
        "bangla": 200,
        "english": 200,
    }


def test_dataset_has_balanced_categories():
    rows = load_dataset()

    counts = Counter(row["category"] for row in rows)

    assert counts == {
        "billing": 120,
        "technical": 120,
        "security_incident": 120,
        "account": 120,
        "other": 120,
    }


def test_all_security_incidents_are_urgent():
    rows = load_dataset()

    security_tickets = [
        row for row in rows
        if row["category"] == "security_incident"
    ]

    assert len(security_tickets) == 120
    assert all(row["urgency"] == "urgent" for row in security_tickets)


def test_hindi_and_bangla_have_romanized_samples():
    rows = load_dataset()

    romanized = [
        row for row in rows
        if row["is_romanized"].lower() == "true"
    ]

    counts = Counter(row["language"] for row in romanized)

    assert counts["hindi"] == 100
    assert counts["bangla"] == 100


def test_ticket_ids_are_unique():
    rows = load_dataset()

    ticket_ids = [row["ticket_id"] for row in rows]

    assert len(ticket_ids) == len(set(ticket_ids))


def test_all_required_fields_are_present():
    rows = load_dataset()

    required_fields = {
        "ticket_id",
        "language",
        "script",
        "is_romanized",
        "subject",
        "message",
        "category",
        "urgency",
    }

    assert all(required_fields.issubset(row) for row in rows)
    assert all(
        all(row[field].strip() for field in required_fields)
        for row in rows
    )
