
import csv
import json
from pathlib import Path

from ml.language_detector import detect_language

DATA_PATH = Path("data/synthetic_tickets.csv")
REPORT_DIR = Path("reports")

LANGUAGE_REPORT = REPORT_DIR / "language_detection_evaluation.json"
CLASSIFICATION_REPORT = REPORT_DIR / "ticket_classification_evaluation.json"

CSV_OUTPUT = REPORT_DIR / "accuracy_by_language.csv"
MARKDOWN_OUTPUT = REPORT_DIR / "accuracy_report.md"


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def evaluate_native_script(rows):
    results = {}

    for language in ("hindi", "bangla"):
        samples = [
            row for row in rows
            if row["language"] == language
            and row["script"] != "latin"
        ]

        correct = sum(
            detect_language(row["message"])["language"] == language
            for row in samples
        )

        results[language] = {
            "correct": correct,
            "samples": len(samples),
            "accuracy": correct / len(samples) if samples else None,
        }

    return results


def percentage(value):
    if value is None:
        return "N/A"
    return f"{value * 100:.2f}%"


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    with DATA_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        rows = list(csv.DictReader(file))

    language_report = load_json(LANGUAGE_REPORT)
    classification_report = load_json(CLASSIFICATION_REPORT)

    native_results = evaluate_native_script(rows)

    languages = ("hindi", "bangla", "english")
    results = []

    for language in languages:
        latin_metrics = language_report["per_language"][language]
        category_metrics = classification_report["category"]["per_language"][language]
        urgency_metrics = classification_report["urgency"]["per_language"][language]

        latin_samples = int(latin_metrics["support"])
        latin_accuracy = latin_metrics["recall"]

        native = native_results.get(
            language,
            {"correct": 0, "samples": 0, "accuracy": None},
        )

        total_samples = native["samples"] + latin_samples
        correct_predictions = (
            native["correct"] + round(latin_accuracy * latin_samples)
        )

        combined_accuracy = (
            correct_predictions / total_samples
            if total_samples else None
        )

        results.append({
            "language": language,
            "language_detection_accuracy": combined_accuracy,
            "native_script_accuracy": native["accuracy"],
            "native_samples": native["samples"],
            "latin_script_accuracy": latin_accuracy,
            "latin_samples": latin_samples,
            "category_accuracy": category_metrics["accuracy"],
            "category_samples": category_metrics["sample_count"],
            "urgency_accuracy": urgency_metrics["accuracy"],
            "urgency_samples": urgency_metrics["sample_count"],
        })

    total_native = sum(item["native_samples"] for item in results)
    total_latin = sum(item["latin_samples"] for item in results)

    total_correct = sum(
        round(item["native_script_accuracy"] * item["native_samples"])
        if item["native_samples"] else 0
        for item in results
    ) + sum(
        round(item["latin_script_accuracy"] * item["latin_samples"])
        for item in results
    )

    overall_language_accuracy = (
        total_correct / (total_native + total_latin)
    )

    fieldnames = list(results[0].keys())

    with CSV_OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    lines = [
        "# TriLingual Helpdesk â€” Classification Accuracy Report",
        "",
        "## Evaluation dataset",
        "",
        f"- Dataset: `{DATA_PATH}`",
        f"- Total labelled tickets: {len(rows)}",
        "- Languages: Hindi, Bangla and English",
        ("- Language detection: native-script rule evaluation and "
        "4-fold stratified group cross-validation for Latin-script samples."),
        "- Category and urgency: 4-fold stratified group cross-validation.",
        "",
        "## Accuracy by language",
        "",
        "| Language | Language detection | Category | Urgency |",
        "|---|---:|---:|---:|",
    ]

    for item in results:
        lines.append(
            f"| {item['language'].title()} "
            f"| {percentage(item['language_detection_accuracy'])} "
            f"| {percentage(item['category_accuracy'])} "
            f"| {percentage(item['urgency_accuracy'])} |"
        )

    lines.extend([
        "",
        "## Language detection breakdown",
        "",
        ("| Language | Native script accuracy | Native samples | "
        "Latin script accuracy | Latin samples |"),
        "|---|---:|---:|---:|---:|",
    ])

    for item in results:
        lines.append(
            f"| {item['language'].title()} "
            f"| {percentage(item['native_script_accuracy'])} "
            f"| {item['native_samples']} "
            f"| {percentage(item['latin_script_accuracy'])} "
            f"| {item['latin_samples']} |"
        )

    lines.extend([
        "",
        "## Overall language detection",
        "",
        f"- Combined accuracy: {percentage(overall_language_accuracy)}",
        f"- Native-script samples evaluated directly: {total_native}",
        f"- Latin-script samples evaluated using grouped cross-validation: {total_latin}",
        "",
        "## Important evaluation limitations",
        "",
        ("- These results measure performance on the project's synthetic "
        "dataset, not on independently collected real customer messages."),
        ("- Native-script language detection uses Unicode script rules. "
        "Its accuracy is reported separately from the Latin-script model."),
        ("- Latin-script language accuracy uses grouped cross-validation "
        "to reduce leakage between related message variations."),
        ("- Category and urgency scores are cross-validation estimates. "
        "They should not be interpreted as guaranteed production accuracy."),
        ("- Security incidents also have a separate rule-based safety "
        "override in the application."),
        "",
        "## Classification sample counts",
        "",
        "| Language | Category samples | Urgency samples |",
        "|---|---:|---:|",
    ])

    for item in results:
        lines.append(
            f"| {item['language'].title()} "
            f"| {item['category_samples']} "
            f"| {item['urgency_samples']} |"
        )

    MARKDOWN_OUTPUT.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    print("Accuracy report generated successfully.")
    print(f"CSV: {CSV_OUTPUT}")
    print(f"Markdown: {MARKDOWN_OUTPUT}")
    print(f"Overall language detection: {percentage(overall_language_accuracy)}")

    for item in results:
        print(
            f"{item['language'].title()}: "
            f"Language={percentage(item['language_detection_accuracy'])}, "
            f"Category={percentage(item['category_accuracy'])}, "
            f"Urgency={percentage(item['urgency_accuracy'])}"
        )


if __name__ == "__main__":
    main()

