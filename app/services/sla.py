from datetime import UTC, datetime, timedelta

SLA_TARGETS = {
    "urgent": 15,
    "high": 60,
    "medium": 240,
    "low": 480,
}

FINAL_STATUSES = {"resolved", "closed"}


def normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


def calculate_sla(
    urgency: str,
    created_at: datetime,
    status: str,
    resolved_at: datetime | None = None,
    current_time: datetime | None = None,
) -> dict:
    target_minutes = SLA_TARGETS.get(urgency)

    if target_minutes is None:
        raise ValueError("Unsupported ticket urgency.")

    start = normalize_datetime(created_at)
    now = normalize_datetime(current_time or datetime.now(UTC))

    is_stopped = status in FINAL_STATUSES

    if is_stopped and resolved_at is not None:
        end = normalize_datetime(resolved_at)
    else:
        end = now

    elapsed_minutes = max(
        (end - start).total_seconds() / 60,
        0,
    )

    remaining_minutes = max(
        target_minutes - elapsed_minutes,
        0,
    )

    deadline = start + timedelta(minutes=target_minutes)

    return {
        "target_minutes": target_minutes,
        "elapsed_minutes": round(elapsed_minutes, 2),
        "remaining_minutes": round(remaining_minutes, 2),
        "deadline": deadline,
        "breached": elapsed_minutes > target_minutes,
        "is_stopped": is_stopped,
    }