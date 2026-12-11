
from app.services.reply_drafter import (
    create_fallback_reply,
    detect_reply_intent,
    generate_reply,
)


def test_hindi_fallback_reply():
    reply = create_fallback_reply("hindi", "General question")
    assert "नमस्ते" in reply
    assert "सहायता टीम" in reply


def test_bangla_fallback_reply():
    reply = create_fallback_reply("bangla", "General question")
    assert "নমস্কার" in reply
    assert "সহায়তা দল" in reply


def test_english_fallback_reply():
    reply = create_fallback_reply("english", "General question")
    assert "Hello" in reply
    assert "Support Team" in reply


def test_generate_reply_uses_fallback_without_endpoint(monkeypatch):
    monkeypatch.delenv("TRILINGUA_LLM_ENDPOINT", raising=False)
    monkeypatch.delenv("TRILINGUA_LLM_API_KEY", raising=False)

    result = generate_reply(
        language="english",
        subject="Payment issue",
        customer_message="I cannot complete my payment.",
    )

    assert result["source"] == "fallback"
    assert result["draft"]
    assert "transaction" in result["draft"].lower()


def test_generate_reply_uses_llm_response(monkeypatch):
    monkeypatch.setenv(
        "TRILINGUA_LLM_ENDPOINT",
        "https://example.com/v1beta/models/test-model:generateContent",
    )
    monkeypatch.setenv("TRILINGUA_LLM_API_KEY", "test-api-key")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": (
                                        "Hello, we are checking your "
                                        "payment issue."
                                    )
                                }
                            ]
                        }
                    }
                ]
            }

    def fake_post(url, headers, json, timeout):
        assert url.endswith("test-model:generateContent")
        assert headers["x-goog-api-key"] == "test-api-key"
        assert "contents" in json
        assert "systemInstruction" in json
        assert "billing" in json["systemInstruction"]["parts"][0]["text"]
        return FakeResponse()

    monkeypatch.setattr(
        "app.services.reply_drafter.httpx.post",
        fake_post,
    )

    result = generate_reply(
        language="english",
        subject="Payment issue",
        customer_message="I cannot complete my payment.",
    )

    assert result["source"] == "llm"
    assert result["draft"] == (
        "Hello, we are checking your payment issue."
    )


def test_detect_reply_intent_security():
    assert detect_reply_intent(
        "Hacked account",
        "Someone accessed my account without permission.",
    ) == "security"


def test_detect_reply_intent_refund():
    assert detect_reply_intent(
        "Refund not received",
        "My refund has not arrived.",
    ) == "refund"


def test_detect_reply_intent_password():
    assert detect_reply_intent(
        "Password reset",
        "I forgot my password.",
    ) == "password"


def test_detect_reply_intent_billing():
    assert detect_reply_intent(
        "Payment issue",
        "Money was deducted but my bill is unpaid.",
    ) == "billing"


def test_detect_reply_intent_account_closure():
    assert detect_reply_intent(
        "Close account",
        "I want to delete my account.",
    ) == "account_closure"


def test_detect_reply_intent_technical():
    assert detect_reply_intent(
        "App crashing",
        "The application keeps crashing.",
    ) == "technical"


def test_detect_reply_intent_complaint():
    assert detect_reply_intent(
        "No response",
        "I received no reply to my previous complaint.",
    ) == "complaint"


def test_detect_reply_intent_information():
    assert detect_reply_intent(
        "Information request",
        "Please tell me about your pricing and features.",
    ) == "information"


def test_security_intent_has_priority():
    assert detect_reply_intent(
        "Billing issue",
        "My account was hacked and money was deducted.",
    ) == "security"


def test_refund_fallback_asks_for_reference():
    reply = create_fallback_reply(
        "english",
        "Refund issue",
        "My refund has not arrived.",
    )
    assert "refund" in reply.lower()
    assert "reference" in reply.lower()


def test_security_fallback_gives_protective_steps():
    reply = create_fallback_reply(
        "english",
        "Hacked account",
        "Someone hacked my account.",
    )
    assert "change your password" in reply.lower()
    assert "two-factor authentication" in reply.lower()
    assert "OTP" in reply


def test_password_fallback_gives_reset_guidance():
    reply = create_fallback_reply(
        "english",
        "Password reset",
        "I forgot my password.",
    )
    assert "Forgot password" in reply
    assert "spam" in reply.lower()


def test_technical_fallback_requests_diagnostic_details():
    reply = create_fallback_reply(
        "english",
        "App crashing",
        "The application keeps crashing.",
    )
    assert "device model" in reply.lower()
    assert "error message" in reply.lower()


def test_general_fallback_does_not_claim_resolution():
    reply = create_fallback_reply(
        "english",
        "General question",
        "I need some assistance.",
    )
    assert "share a little more detail" in reply.lower()
    assert "resolved" not in reply.lower()


def test_bangla_refund_fallback_uses_bangla():
    reply = create_fallback_reply(
        "bangla",
        "Refund",
        "My refund has not arrived.",
    )
    assert "রিফান্ড" in reply


def test_hindi_security_fallback_uses_hindi():
    reply = create_fallback_reply(
        "hindi",
        "Hacked account",
        "My account was hacked.",
    )
    assert "पासवर्ड" in reply


def test_romanised_hindi_security():
    assert detect_reply_intent(
        "Account problem",
        "Mera account hack ho gaya.",
    ) == "security"


def test_romanised_hindi_refund():
    assert detect_reply_intent(
        "Refund problem",
        "Mujhe refund nahi mila.",
    ) == "refund"


def test_romanised_hindi_billing():
    assert detect_reply_intent(
        "Payment issue",
        "Mere paise kat gaye.",
    ) == "billing"


def test_romanised_bangla_security():
    assert detect_reply_intent(
        "Account problem",
        "Amar account hack hoyeche.",
    ) == "security"


def test_romanised_bangla_refund():
    assert detect_reply_intent(
        "Refund problem",
        "Ami taka ferot paini.",
    ) == "refund"


def test_romanised_bangla_billing():
    assert detect_reply_intent(
        "Payment problem",
        "Amar taka keteche kintu bill paid hoyni.",
    ) == "billing"


def test_romanised_bangla_technical():
    assert detect_reply_intent(
        "App problem",
        "App crash korche, kaj korche na.",
    ) == "technical"
