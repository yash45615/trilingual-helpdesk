
import re
import unicodedata
from pathlib import Path

import joblib

HINDI_RANGE = (0x0900, 0x097F)
BANGLA_RANGE = (0x0980, 0x09FF)




def detect_script(text: str) -> str:
    """Detect native scripts before considering Latin characters."""
    counts = {
        "devanagari": 0,
        "bengali": 0,
        "latin": 0,
    }

    for character in text:
        char_name = unicodedata.name(character, "")
        category = unicodedata.category(character)

        # Count script letters and combining marks, not punctuation.
        if category[0] in {"L", "M"}:
            if char_name.startswith("DEVANAGARI "):
                counts["devanagari"] += 1
            elif char_name.startswith("BENGALI "):
                counts["bengali"] += 1
            elif character.isascii() and character.isalpha():
                counts["latin"] += 1

    if counts["devanagari"] > 0 or counts["bengali"] > 0:
        if counts["devanagari"] >= counts["bengali"]:
            return "devanagari"
        return "bengali"

    if counts["latin"] > 0:
        return "latin"

    return "unknown"


def detect_native_language(text: str) -> str | None:
    """Identify Hindi or Bangla using Unicode character names."""
    devanagari_count = 0
    bengali_count = 0

    for character in text:
        char_name = unicodedata.name(character, "")
        category = unicodedata.category(character)

        if category[0] not in {"L", "M"}:
            continue

        if char_name.startswith("DEVANAGARI "):
            devanagari_count += 1
        elif char_name.startswith("BENGALI "):
            bengali_count += 1

    if devanagari_count > 0 and bengali_count == 0:
        return "hindi"

    if bengali_count > 0 and devanagari_count == 0:
        return "bangla"

    return None



def normalize_text(text: str) -> str:
    """Normalize text for subsequent language classification."""
    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()

MODEL_PATH = (
    Path(__file__).resolve().parent
    / "artifacts"
    / "language_model.joblib"
)

LANGUAGE_CONFIDENCE_THRESHOLD = 0.60

_language_model = None


def load_language_model():
    global _language_model

    if _language_model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Language model not found: {MODEL_PATH}"
            )

        _language_model = joblib.load(MODEL_PATH)

    return _language_model


def detect_language(text: str) -> dict:
    """Detect language, script, romanisation and confidence."""

    if not text or not text.strip():
        return {
            "language": "unknown",
            "script": "unknown",
            "is_romanized": False,
            "confidence": 0.0,
            "needs_review": True,
        }

    script = detect_script(text)

    # Native Unicode characters take priority over English words.
    # This supports mixed Hindi-English and Bangla-English messages.
    native_language = detect_native_language(text)

    if native_language:
        return {
            "language": native_language,
            "script": script,
            "is_romanized": False,
            "confidence": 1.0,
            "needs_review": False,
        }

    if script != "latin":
        return {
            "language": "unknown",
            "script": script,
            "is_romanized": False,
            "confidence": 0.0,
            "needs_review": True,
        }

    model = load_language_model()

    probabilities = model.predict_proba(
        [normalize_text(text)]
    )[0]

    best_index = probabilities.argmax()
    confidence = float(probabilities[best_index])
    language = str(model.classes_[best_index])

    return {
        "language": (
            language
            if confidence >= LANGUAGE_CONFIDENCE_THRESHOLD
            else "unknown"
        ),
        "script": "latin",
        "is_romanized": language in {"hindi", "bangla"},
        "confidence": round(confidence, 4),
        "needs_review": confidence < LANGUAGE_CONFIDENCE_THRESHOLD,
    }
