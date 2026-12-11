
import csv
import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline

DATA_PATH = Path("data/synthetic_tickets.csv")
MODEL_PATH = Path("ml/artifacts/language_model.joblib")
REPORT_PATH = Path("reports/language_detection_evaluation.json")

VARIATIONS = [
    "Please help me resolve this issue.",
    "I need assistance as soon as possible.",
    "This problem is affecting my service.",
    "Please check and let me know what to do.",
    "I have already tried again but the issue remains.",
    "Kindly investigate and provide an update.",
]


def remove_appended_variation(message: str) -> str:
    """Remove a known appended sentence to identify the core example."""
    for variation in sorted(VARIATIONS, key=len, reverse=True):
        suffix = " " + variation
        if message.endswith(suffix):
            return message[:-len(suffix)]
    return message


def load_latin_samples():
    with DATA_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        rows = list(csv.DictReader(file))

    latin_rows = [
        row for row in rows
        if row["script"] == "latin"
    ]
    texts = [
    remove_appended_variation(row["message"])
    for row in latin_rows
    ]


    labels = [
        row["language"]
        for row in latin_rows
    ]

    # All variations of the same core example stay in one group.
    groups = [
    "|".join([
        row["language"],
        row["subject"],
        remove_appended_variation(row["message"]),
        ])
        for row in latin_rows
    ]


    return texts, labels, groups


def build_model():
    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(2, 5),
                sublinear_tf=True,
            ),
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=2000,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ])


def main():
    texts, labels, groups = load_latin_samples()

    if len(texts) != 400:
        raise ValueError(
            f"Expected 400 Latin-script samples, found {len(texts)}"
        )

    classes = sorted(set(labels))

    cross_validator = StratifiedGroupKFold(
        n_splits=4,
        shuffle=True,
        random_state=42,
    )

    model = build_model()

    predictions = cross_val_predict(
        model,
        texts,
        labels,
        groups=groups,
        cv=cross_validator,
    )

    accuracy = accuracy_score(labels, predictions)
    matrix = confusion_matrix(
        labels,
        predictions,
        labels=classes,
    )

    print("\nCONFUSION MATRIX")
    print("Language order:", classes)
    print(matrix)
    print("\nMISCLASSIFIED EXAMPLES")

    error_count = 0

    for actual, predicted, text in zip(labels, predictions, texts):
        if actual != predicted:
            print(f"\nActual: {actual} | Predicted: {predicted}")
            print(f"Text: {text}")

        error_count += 1

        if error_count >= 30:
            break

    print(f"\nDisplayed {error_count} misclassified examples.")
    report = classification_report(
        labels,
        predictions,
        labels=classes,
        output_dict=True,
        zero_division=0,
    )

    print("\nLATIN-SCRIPT LANGUAGE EVALUATION")
    print(f"Samples evaluated: {len(texts)}")
    print("Evaluation: 4-fold stratified group cross-validation")
    print(f"Overall accuracy: {accuracy:.4f}")

    for language in classes:
        metrics = report[language]
        print(
            f"{language}: "
            f"precision={metrics['precision']:.4f}, "
            f"recall={metrics['recall']:.4f}, "
            f"f1={metrics['f1-score']:.4f}, "
            f"support={metrics['support']}"
        )

    # Train the final model on all Latin-script samples.
    model.fit(texts, labels)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, MODEL_PATH)

    evaluation = {
        "dataset": str(DATA_PATH),
        "sample_count": len(texts),
        "evaluation_method": "4-fold stratified group cross-validation",
        "overall_accuracy": accuracy,
        "per_language": {
            language: report[language]
            for language in classes
        },
    }

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(evaluation, file, indent=2)

    print(f"\nModel saved: {MODEL_PATH}")
    print(f"Evaluation report saved: {REPORT_PATH}")


if __name__ == "__main__":
    main()
