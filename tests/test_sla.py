from datetime import UTC, datetime, timedelta

from app.services.sla import calculate_sla


def test_urgent_ticket_sla_before_deadline():
    created_at = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    current_time = created_at + timedelta(minutes=10)

    result = calculate_sla(
        urgency="urgent",
        created_at=created_at,
        status="open",
        current_time=current_time,
    )

    assert result["target_minutes"] == 15
    assert result["elapsed_minutes"] == 10
    assert result["remaining_minutes"] == 5
    assert result["breached"] is False
    assert result["is_stopped"] is False


def test_ticket_sla_breach():
    created_at = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    current_time = created_at + timedelta(minutes=20)

    result = calculate_sla(
        urgency="urgent",
        created_at=created_at,
        status="open",
        current_time=current_time,
    )

    assert result["breached"] is True
    assert result["remaining_minutes"] == 0


def test_resolved_ticket_sla_stops_at_resolution_time():
    created_at = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    resolved_at = created_at + timedelta(minutes=8)
    current_time = created_at + timedelta(minutes=30)

    result = calculate_sla(
        urgency="urgent",
        created_at=created_at,
        status="resolved",
        resolved_at=resolved_at,
        current_time=current_time,
    )

    assert result["elapsed_minutes"] == 8
    assert result["remaining_minutes"] == 7
    assert result["breached"] is False
    assert result["is_stopped"] is True


def test_naive_sqlite_datetime_is_supported():
    created_at = datetime(2026, 12, 9, 10, 0)
    current_time = datetime(2026, 12, 9, 10, 5)

    result = calculate_sla(
        urgency="high",
        created_at=created_at,
        status="in_progress",
        current_time=current_time,
    )

    assert result["elapsed_minutes"] == 5
    assert result["remaining_minutes"] == 55


def test_unsupported_urgency_is_rejected():
    created_at = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)

    try:
        calculate_sla(
            urgency="critical",
            created_at=created_at,
            status="open",
        )
    except ValueError as error:
        assert str(error) == "Unsupported ticket urgency."
    else:
        raise AssertionError("Expected ValueError for unsupported urgency.")