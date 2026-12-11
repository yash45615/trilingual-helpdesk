# TriLingual Helpdesk â€” Classification Accuracy Report

## Evaluation dataset

- Dataset: `data\synthetic_tickets.csv`
- Total labelled tickets: 600
- Languages: Hindi, Bangla and English
- Language detection: native-script rule evaluation and 4-fold stratified group cross-validation for Latin-script samples.
- Category and urgency: 4-fold stratified group cross-validation.

## Accuracy by language

| Language | Language detection | Category | Urgency |
|---|---:|---:|---:|
| Hindi | 100.00% | 76.50% | 81.00% |
| Bangla | 100.00% | 75.00% | 85.50% |
| English | 90.00% | 99.00% | 87.50% |

## Language detection breakdown

| Language | Native script accuracy | Native samples | Latin script accuracy | Latin samples |
|---|---:|---:|---:|---:|
| Hindi | 100.00% | 100 | 100.00% | 100 |
| Bangla | 100.00% | 100 | 100.00% | 100 |
| English | N/A | 0 | 90.00% | 200 |

## Overall language detection

- Combined accuracy: 96.67%
- Native-script samples evaluated directly: 200
- Latin-script samples evaluated using grouped cross-validation: 400

## Important evaluation limitations

- These results measure performance on the project's synthetic dataset, not on independently collected real customer messages.
- Native-script language detection uses Unicode script rules. Its accuracy is reported separately from the Latin-script model.
- Latin-script language accuracy uses grouped cross-validation to reduce leakage between related message variations.
- Category and urgency scores are cross-validation estimates. They should not be interpreted as guaranteed production accuracy.
- Security incidents also have a separate rule-based safety override in the application.

## Classification sample counts

| Language | Category samples | Urgency samples |
|---|---:|---:|
| Hindi | 200 | 200 |
| Bangla | 200 | 200 |
| English | 200 | 200 |

