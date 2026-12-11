
import csv
from collections import defaultdict

from sklearn.metrics import accuracy_score, confusion_matrix

from ml.language_detector import detect_language

DATA_PATH = "data/synthetic_tickets.csv"


def main():
    with open(DATA_PATH, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    actual = []
    predicted = []
    groups = defaultdict(lambda: {"actual": [], "predicted": []})

    for row in rows:
        result = detect_language(row["message"])
        if result["language"] != row["language"]:
            print("\nLANGUAGE ERROR")
            print("Actual:", row["language"])
            print("Predicted:", result["language"])
            print("Subject:", row["subject"])
            print("Message:", row["message"])
            print("Detection:", result)

        true_language = row["language"]
        predicted_language = result["language"]

        actual.append(true_language)
        predicted.append(predicted_language)

        group_name = (
            f"{row['language']} | "
            f"{row['script']} | "
            f"romanized={row['is_romanized']}"
        )

        groups[group_name]["actual"].append(true_language)
        groups[group_name]["predicted"].append(predicted_language)

    print("\nFULL DATASET LANGUAGE EVALUATION")
    print(f"Total samples: {len(rows)}")

    accuracy = accuracy_score(actual, predicted)
    print(f"Overall accuracy: {accuracy:.4f} ({accuracy * 100:.2f}%)")

    languages = ["bangla", "english", "hindi"]

    print("\nCONFUSION MATRIX")
    print("Language order:", languages)
    print(confusion_matrix(actual, predicted, labels=languages))

    print("\nACCURACY BY LANGUAGE")
    for language in languages:
        indices = [
            i for i, value in enumerate(actual)
            if value == language
        ]

        score = accuracy_score(
            [actual[i] for i in indices],
            [predicted[i] for i in indices],
        )

        print(f"{language}: {score:.4f} ({score * 100:.2f}%)")

    print("\nACCURACY BY SCRIPT AND ROMANISATION")
    for group_name, values in sorted(groups.items()):
        score = accuracy_score(
            values["actual"],
            values["predicted"],
        )

        print(f"{group_name}: {score:.4f} ({score * 100:.2f}%)")


if __name__ == "__main__":
    main()
