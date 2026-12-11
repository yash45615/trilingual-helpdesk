
import csv
import json
from collections import defaultdict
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

from ml.generate_dataset import VARIATIONS

DATA_PATH = Path("data/synthetic_tickets.csv")
ARTIFACT_DIR = Path("ml/artifacts")
REPORT_PATH = Path("reports/ticket_classification_evaluation.json")

TARGETS = {
    "category": sorted({
        "billing",
        "technical",
        "security_incident",
        "account",
        "other",
    }),
    "urgency": ["low", "medium", "high", "urgent"],
}



def load_dataset():
    with DATA_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        rows = list(csv.DictReader(file))

    texts = [
    (
        f"language={row['language']} "
        f"script={row['script']} "
        f"romanized={row['is_romanized']} "
        f"{row['message'].strip()}"
    )
    for row in rows
]



    normalized_variations = {
        " ".join(variation.lower().split())
        for language_variations in VARIATIONS.values()
        for variation in language_variations
}

    groups = []

    for row in rows:
        message = " ".join(row["message"].lower().split())

        for variation in normalized_variations:
            suffix = " " + variation.lower()
            if message.endswith(suffix):
                message = message[:-len(suffix)].strip()
                break

        group = (
            row["language"],
            row["script"],
            message,
        )
        groups.append("|".join(group))
        

    languages = [row["language"] for row in rows]
    
    return rows, texts, groups, languages



def build_model():
    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(2, 5),
                sublinear_tf=True,
                min_df=1,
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


def evaluate_by_language(rows, predictions, target):
    grouped = defaultdict(lambda: {"actual": [], "predicted": []})

    for row, prediction in zip(rows, predictions):
        language = row["language"]
        grouped[language]["actual"].append(row[target])
        grouped[language]["predicted"].append(prediction)

    results = {}

    for language, values in grouped.items():
        accuracy = accuracy_score(
            values["actual"],
            values["predicted"],
        )
        results[language] = {
            "accuracy": accuracy,
            "sample_count": len(values["actual"]),
        }

    return results


def train_classifier(rows, texts, groups, target):
    labels = [row[target] for row in rows]
    classes = TARGETS[target]

    if sorted(set(labels)) != sorted(classes):
        raise ValueError(
            f"Unexpected {target} labels: {sorted(set(labels))}"
        )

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

    overall_accuracy = accuracy_score(labels, predictions)

    report = classification_report(
        labels,
        predictions,
        labels=classes,
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(
        labels,
        predictions,
        labels=classes,
    )
    if target == "category":
        print("\nMISCLASSIFIED SECURITY EXAMPLES")

        for row, actual, predicted in zip(
            rows, labels, predictions
        ):
            if (
                actual == "security_incident"
                and predicted != "security_incident"
            ):
                print(
                    f"Actual: {actual} | "
                    f"Predicted: {predicted} | "
                    f"Language: {row['language']} | "
                    f"Message: {row['message']}"
                )

    language_results = evaluate_by_language(
        rows,
        predictions,
        target,
    )

    print(f"\n{'=' * 55}")
    print(f"{target.upper()} CLASSIFICATION")
    print(f"{'=' * 55}")
    print(f"Samples evaluated: {len(texts)}")
    print("Evaluation: 4-fold stratified group cross-validation")
    print(f"Overall accuracy: {overall_accuracy:.4f}")

    print("\nCLASSIFICATION REPORT")

    for label in classes:
        metrics = report[label]
        print(
            f"{label}: "
            f"precision={metrics['precision']:.4f}, "
            f"recall={metrics['recall']:.4f}, "
            f"f1={metrics['f1-score']:.4f}, "
            f"support={metrics['support']}"
        )
    print("\nCONFUSION MATRIX")
    print("Label order:", classes)
    print(matrix)

    print("\nACCURACY BY LANGUAGE")

    for language, metrics in language_results.items():
        print(
            f"{language}: "
            f"{metrics['accuracy']:.4f} "
            f"({metrics['sample_count']} samples)"
        )

    # Fit the final model on the complete dataset.
    model.fit(texts, labels)

    model_path = ARTIFACT_DIR / f"{target}_model.joblib"
    joblib.dump(model, model_path)

    return {
        "overall_accuracy": overall_accuracy,
        "per_class": {
            label: report[label]
            for label in classes
        },
        "per_language": language_results,
        "sample_count": len(texts),
        "evaluation_method": "4-fold stratified group cross-validation",
        "model_path": str(model_path),
    }


def main():
    rows, texts, groups, languages = load_dataset()

    if len(rows) != 600:
        raise ValueError(
            f"Expected 600 tickets, found {len(rows)}"
        )

    if len(set(languages)) != 3:
        raise ValueError("Expected exactly three languages")

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    results = {}

    for target in TARGETS:
        results[target] = train_classifier(
            rows,
            texts,
            groups,
            target,
        )

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)

    print(f"\nEvaluation report saved: {REPORT_PATH}")
    print("\nBoth classifiers trained successfully.")


if __name__ == "__main__":
    main()
