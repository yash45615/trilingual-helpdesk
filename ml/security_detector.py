
import re
import unicodedata

SECURITY_PATTERNS = [
    # English
    r"\b(hacked|hacker|unauthorized access|unknown login|unknown location|account compromised|data stolen|stolen data|ransomware|files encrypted|malware|phishing|security breach)\b",

    # Hindi
    r"हैक|अनधिकृत प्रवेश|अनजान जगह से लॉगिन|अनजान स्थान से लॉगिन|अकाउंट में प्रवेश|खाता हैक|डेटा चोरी|निजी डेटा चोरी|रैनसमवेयर|फाइलें लॉक",

    # Bangla
    r"হ্যাক|অননুমোদিত প্রবেশ|অজানা স্থান থেকে লগইন|অজানা ব্যক্তি.*প্রবেশ|তথ্য চুরি|ডেটা চুরি|ব্যক্তিগত তথ্য.*চুরি|তথ্য.*চুরি|র‍্যানসমওয়্যার|র্যানসমওয়্যার|ফাইল.*লক",

    # Romanised Hindi and Bangla
    r"\bhack(?:ed)?\b|\bhacker\b|\bunknown location\b|\bunknown login\b|\bbina anumati\b|\bdata chori\b|\baccount hack\b|\bransomware\b|\bfile.*lock\b|\bkeu.*account.*dhuk",
]


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return " ".join(text.lower().split())


def detect_security_incident(text: str) -> bool:
    normalized = normalize_text(text)

    return any(
        re.search(pattern, normalized, flags=re.IGNORECASE)
        for pattern in SECURITY_PATTERNS
    )
