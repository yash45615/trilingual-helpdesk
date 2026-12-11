
from functools import lru_cache
from pathlib import Path

import joblib

from ml.language_detector import detect_language
from ml.security_detector import detect_security_incident

ARTIFACT_DIR = (
    Path(__file__).resolve().parents[2]
    / "ml"
    / "artifacts"
)

CLASSIFICATION_CONFIDENCE_THRESHOLD = 0.60


@lru_cache(maxsize=2)
def load_classifier(target: str):
    if target not in {"category", "urgency"}:
        raise ValueError(f"Unsupported classifier: {target}")

    model_path = ARTIFACT_DIR / f"{target}_model.joblib"

    if not model_path.exists():
        raise FileNotFoundError(
            f"Trained {target} model not found: {model_path}"
        )

    return joblib.load(model_path)


def predict_with_confidence(model, text: str) -> tuple[str, float]:
    probabilities = model.predict_proba([text])[0]

    best_index = probabilities.argmax()

    prediction = str(model.classes_[best_index])
    confidence = float(probabilities[best_index])

    return prediction, round(confidence, 4)


def classify_ticket(message: str) -> dict:
    if not message or not message.strip():
        raise ValueError("Ticket message cannot be empty.")

    message = message.strip()

    # Step 1: Detect language and writing script.
    language_result = detect_language(message)

    language = language_result["language"]
    script = language_result["script"]
    is_romanized = language_result["is_romanized"]

    # Step 2: Reproduce the exact metadata format
    # used when training the category and urgency models.
    model_text = (
        f"language={language} "
        f"script={script} "
        f"romanized={is_romanized} "
        f"{message}"
    )

    # Step 3: Predict category and urgency.
    category_model = load_classifier("category")
    urgency_model = load_classifier("urgency")

    category_prediction, category_confidence = (
        predict_with_confidence(category_model, model_text)
    )

    urgency_prediction, urgency_confidence = (
        predict_with_confidence(urgency_model, model_text)
    )

    # Step 4: Apply the deterministic security override.
    security_override = detect_security_incident(message)

    category = category_prediction
    urgency = urgency_prediction

    if security_override:
        category = "security_incident"
        urgency = "urgent"

    # Step 5: Flag uncertain predictions for human review.
    needs_review = (
        language_result["needs_review"]
        or (
            not security_override
            and (
                category_confidence
                < CLASSIFICATION_CONFIDENCE_THRESHOLD
                or urgency_confidence
                < CLASSIFICATION_CONFIDENCE_THRESHOLD
            )
        )
    )

    if security_override:
        classification_source = "security_rule"
    else:
        classification_source = "ml"

    return {
        "language": language,
        "script": script,
        "is_romanized": is_romanized,
        "language_confidence": language_result["confidence"],
        "category": category,
        "urgency": urgency,
        "category_confidence": category_confidence,
        "urgency_confidence": urgency_confidence,
        "category_model_prediction": category_prediction,
        "urgency_model_prediction": urgency_prediction,
        "security_override": security_override,
        "needs_review": needs_review,
        "classification_source": classification_source,
    }
