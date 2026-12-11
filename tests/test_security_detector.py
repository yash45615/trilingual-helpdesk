
import pytest

from ml.security_detector import detect_security_incident


@pytest.mark.parametrize(
    "message",
    [
        # English
        "My account was hacked by an unknown person.",
        "I noticed an unauthorized access to my account.",
        "My computer files are locked by ransomware.",

        # Hindi
        "मेरे खाते में अनजान जगह से लॉगिन हुआ है।",
        "किसी अनजान व्यक्ति ने मेरे अकाउंट में प्रवेश किया है।",
        "मेरे कंप्यूटर की फाइलें ransomware से लॉक हो गई हैं।",

        # Bangla
        "আমার অ্যাকাউন্টে অজানা স্থান থেকে লগইন হয়েছে।",
        "একজন অজানা ব্যক্তি আমার অ্যাকাউন্টে প্রবেশ করেছে।",
        "আমার ব্যক্তিগত তথ্য কেউ চুরি করেছে বলে সন্দেহ হচ্ছে।",

        # Romanised Hindi and Bangla
        "Mera account hack ho gaya hai.",
        "Kisi ne bina anumati mere account mein entry ki.",
        "Amar account hack hoyeche.",
        "Keu amar account e dhukechhe.",
    ],
)
def test_security_incidents_are_detected(message):
    assert detect_security_incident(message) is True


@pytest.mark.parametrize(
    "message",
    [
        # English
        "I need a copy of my invoice.",
        "Please help me reset my password.",
        "The application crashes when I open it.",

        # Bangla
        "আমার বিলের কপি দরকার।",

        # Hindi
        "मुझे अपना पासवर्ड रीसेट करना है।",
    ],
)
def test_normal_tickets_are_not_security_incidents(message):
    assert detect_security_incident(message) is False
