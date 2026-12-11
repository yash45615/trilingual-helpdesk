
import pytest

from app.services.classification import classify_ticket


@pytest.mark.parametrize(
    ("message", "expected_language", "expected_script", "expected_romanized"),
    [
        (
            "मेरे खाते में अनजान जगह से लॉगिन हुआ है।",
            "hindi",
            "devanagari",
            False,
        ),
        (
            "আমার অ্যাকাউন্টে অজানা স্থান থেকে লগইন হয়েছে।",
            "bangla",
            "bengali",
            False,
        ),
        (
            "Mera account hack ho gaya hai.",
            "hindi",
            "latin",
            True,
        ),
        (
            "Amar account hack hoyeche.",
            "bangla",
            "latin",
            True,
        ),
        (
            "My account was hacked by an unknown person.",
            "english",
            "latin",
            False,
        ),
    ],
)
def test_security_ticket_classification(
    message,
    expected_language,
    expected_script,
    expected_romanized,
):
    result = classify_ticket(message)

    assert result["language"] == expected_language
    assert result["script"] == expected_script
    assert result["is_romanized"] is expected_romanized

    assert result["category"] == "security_incident"
    assert result["urgency"] == "urgent"
    assert result["security_override"] is True
    assert result["classification_source"] == "security_rule"


def test_normal_invoice_ticket_is_not_security_override():
    result = classify_ticket("I need a copy of my invoice.")

    assert result["language"] == "english"
    assert result["security_override"] is False
    assert result["category"] in {
        "billing",
        "technical",
        "security_incident",
        "account",
        "other",
    }
    assert result["urgency"] in {"low", "medium", "high", "urgent"}


def test_low_confidence_prediction_requires_review():
    result = classify_ticket("I need a copy of my invoice.")

    if (
        result["category_confidence"] < 0.60
        or result["urgency_confidence"] < 0.60
    ):
        assert result["needs_review"] is True


def test_empty_message_is_rejected():
    with pytest.raises(ValueError, match="cannot be empty"):
        classify_ticket("   ")
