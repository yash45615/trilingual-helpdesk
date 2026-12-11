
import csv
from collections import Counter
from pathlib import Path

DATASET = Path("data/synthetic_tickets.csv")

EXPECTED_LANGUAGES = {"hindi", "bangla", "english"}
EXPECTED_CATEGORIES = {
    "billing",
    "technical",
    "security_incident",
    "account",
    "other",
}
EXPECTED_URGENCIES = {"low", "medium", "high", "urgent"}

EXPECTED_FIELDS = {
    "ticket_id",
    "language",
    "script",
    "is_romanized",
    "subject",
    "message",
    "category",
    "urgency",
}


def main():
    with DATASET.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    errors = []

    if set(reader.fieldnames or []) != EXPECTED_FIELDS:
        errors.append("CSV columns do not match the expected schema.")

    if len(rows) != 600:
        errors.append(f"Expected 600 rows, found {len(rows)}.")

    ticket_ids = [row["ticket_id"] for row in rows]
    if len(ticket_ids) != len(set(ticket_ids)):
        errors.append("Duplicate ticket IDs found.")

    for language in EXPECTED_LANGUAGES:
        count = sum(row["language"] == language for row in rows)
        if count != 200:
            errors.append(f"{language}: expected 200 rows, found {count}.")

    for row in rows:
        if row["language"] not in EXPECTED_LANGUAGES:
            errors.append(f"Invalid language: {row['language']}")

        if row["category"] not in EXPECTED_CATEGORIES:
            errors.append(f"Invalid category: {row['category']}")

        if row["urgency"] not in EXPECTED_URGENCIES:
            errors.append(f"Invalid urgency: {row['urgency']}")

        expected_script = {
            ("hindi", "true"): "latin",
            ("hindi", "false"): "devanagari",
            ("bangla", "true"): "latin",
            ("bangla", "false"): "bengali",
            ("english", "false"): "latin",
        }

        key = (row["language"], row["is_romanized"].lower())
        if expected_script.get(key) != row["script"]:
            errors.append(f"Script mismatch in {row['ticket_id']}.")

        if row["category"] == "security_incident" and row["urgency"] != "urgent":
            errors.append(
                f"Security incident is not urgent: {row['ticket_id']}"
            )

        if not row["subject"].strip() or not row["message"].strip():
            errors.append(f"Empty subject/message: {row['ticket_id']}")

    if errors:
        print("DATASET VALIDATION FAILED")
        for error in errors[:30]:
            print("-", error)
        print(f"Total errors: {len(errors)}")
        raise SystemExit(1)

    print("DATASET VALIDATION PASSED")
    print(f"Total tickets: {len(rows)}")

    print("\nLanguage counts:")
    for language, count in sorted(
        Counter(row["language"] for row in rows).items()
    ):
        print(f"{language}: {count}")

    print("\nCategory counts:")
    for category, count in sorted(
        Counter(row["category"] for row in rows).items()
    ):
        print(f"{category}: {count}")

    print("\nUrgency counts:")
    for urgency, count in sorted(
        Counter(row["urgency"] for row in rows).items()
    ):
        print(f"{urgency}: {count}")

    print("\nScript and romanisation counts:")
    for key, count in sorted(
        Counter(
            (row["language"], row["script"], row["is_romanized"])
            for row in rows
        ).items()
    ):
        print(f"{key}: {count}")


if __name__ == "__main__":
    main()
