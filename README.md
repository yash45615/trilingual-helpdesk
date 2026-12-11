# TriLingual Helpdesk

**Multilingual customer support with automatic language detection, classification and ticket routing.**

TriLingual Helpdesk is a Python-based customer support application that accepts customer tickets in Hindi, Bangla and English, including romanised Hindi and Bangla (Hinglish and Banglish).

It automatically detects the language and writing script, classifies the ticket category and urgency, and routes the ticket to the appropriate support queue. Agents can review tickets, add internal notes, correct classifications, manage ticket status and generate multilingual reply drafts.

## Features

- **Multilingual detection:** Hindi, Bangla and English, including romanised messages.
- **Automatic classification:** Billing, technical, security incident, account and other categories.
- **Urgency detection:** Low, medium, high and urgent.
- **Security prioritisation:** Detected security incidents receive urgent priority and security queue routing.
- **Automatic routing:** Billing, Technical Support, Security, Account Support, General Support and Triage queues.
- **Low-confidence review:** Uncertain classifications can be sent to Triage.
- **Agent authentication:** Password hashing, session-based login and admin/agent roles.
- **Ticket management API:** Search, queue filtering, status updates, internal notes and classification corrections.
- **Multilingual reply drafts:** Optional Google Gemini integration with local-language fallback replies.
- **SLA tracking:** Urgency-based response targets.
- **Reports:** Ticket volume by language and category, correction statistics and first-response performance.
- **Sample dataset:** 600 labelled synthetic tickets across the three supported languages.

## Technology Stack

- Python 3.11
- FastAPI
- SQLAlchemy
- SQLite
- scikit-learn
- TF-IDF and Logistic Regression
- Pydantic
- Jinja2
- HTTPX
- Google Gemini API (optional)
- Pytest and Ruff

## Requirements

- Windows 10 or Windows 11
- Python 3.11 installed and available through the Python launcher (`py`)
- Internet connection for installing Python dependencies
- PowerShell
- At least 2 GB of available disk space recommended

## Installation

### 1. Download or extract the project

Open PowerShell in the project directory.

### 2. Run the installer

```powershell
.\install.ps1
```

The installer automatically:

1. Checks for Python 3.11.
2. Creates or reuses the `.venv` virtual environment.
3. Installs the dependencies from `requirements.txt`.
4. Creates `.env` from `.env.example` if it does not already exist.
5. Generates a session secret for a new configuration.
6. Initializes the SQLite database.
7. Loads the 600 sample tickets without duplicating existing sample records.
8. Checks for an active administrator account and prompts for creation if necessary.

The installer preserves an existing `.env` file.

### 3. Start the application

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 4. Open the application

| Page | URL |
|---|---|
| Customer ticket submission | http://127.0.0.1:8000/submit |
| Agent login | http://127.0.0.1:8000/login |
| Reports dashboard | http://127.0.0.1:8000/reports |
| Health check | http://127.0.0.1:8000/health |
| API documentation | http://127.0.0.1:8000/docs |

The application listens on localhost by default.

## Configuration

Configuration is stored in the `.env` file in the project root.

The installer creates this file automatically.

### Session configuration

```dotenv
TRILINGUA_ENV=development
TRILINGUA_SESSION_SECRET=your-generated-session-secret
```

Do not share or commit your session secret.

### Optional Google Gemini integration

To enable AI-generated reply drafts, configure:

```dotenv
TRILINGUA_LLM_ENDPOINT=https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent
TRILINGUA_LLM_API_KEY=your-gemini-api-key
```

Replace the API key placeholder with your own key. Never commit `.env` or share your API key.

If the API is not configured or a request fails, the application uses its built-in Hindi, Bangla or English fallback reply.

Generated replies should always be reviewed and edited by an agent before sending.

## Using the Application

### Customer workflow

1. Open `/submit`.
2. Enter a subject and describe the issue.
3. Write in Hindi, Bangla or English. Romanised Hindi and Bangla are also supported.
4. Submit the ticket.
5. The application generates a unique ticket number and displays the detected language, category, urgency and assigned queue.

### Agent workflow

1. Open `/login` and sign in with an agent account.
2. Use the authenticated API to retrieve queues and tickets.
3. Open a ticket to inspect its conversation and classification.
4. Add internal notes or update its status.
5. Correct its category or urgency when necessary.
6. Generate a reply draft, review it and submit the edited reply.
7. Use the reports dashboard to review ticket and response statistics.

### Creating another agent

Run:

```powershell
.\.venv\Scripts\python.exe -m scripts.create_agent
```

Enter a username, role and password when prompted.

Passwords must be at least 12 characters. Passwords are entered securely through the terminal.

Available roles:

- `admin`: Can manage routing rules.
- `agent`: Can perform normal ticket-management operations.

## API Reference

Interactive API documentation is available at `/docs`.

### Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Agent login |
| GET | `/api/auth/me` | Current agent details |
| POST | `/api/auth/logout` | End the session |

### Tickets

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/tickets/` | Submit a ticket using JSON |
| GET | `/api/tickets/` | List tickets |
| GET | `/api/tickets/{ticket_number}` | Get ticket details and messages |
| POST | `/api/tickets/{ticket_number}/notes` | Add an internal note |
| PATCH | `/api/tickets/{ticket_number}/status` | Update ticket status |
| POST | `/api/tickets/{ticket_number}/draft` | Generate a reply draft |
| POST | `/api/tickets/{ticket_number}/replies` | Save an agent reply |
| POST | `/api/tickets/{ticket_number}/corrections` | Correct category or urgency |

Ticket listing supports optional `queue`, `status` and `search` query parameters.

Ticket creation is public. Ticket listing, details and agent operations require authentication.

### Queues and routing rules

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/queues/` | List queues and their tickets |
| GET | `/api/queues/rules` | View routing rules |
| PUT | `/api/queues/rules/{category}` | Update a routing rule (admin only) |

### Reports

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/reports/summary` | Retrieve report statistics |

## SLA Targets

The application calculates SLA time based on ticket urgency.

| Urgency | Target |
|---|---:|
| Urgent | 15 minutes |
| High | 60 minutes |
| Medium | 240 minutes |
| Low | 480 minutes |

Resolved and closed tickets stop accumulating SLA time. Reopened tickets resume SLA tracking.

These are configured application targets, not guarantees of actual response times.

## Dataset and Model Evaluation

The project includes 600 synthetic labelled tickets.

| Language | Samples |
|---|---:|
| Hindi | 200 |
| Bangla | 200 |
| English | 200 |
| **Total** | **600** |

The dataset includes native-script and romanised examples.

Evaluation results are available in:

- `reports/accuracy_report.md`
- `reports/accuracy_by_language.csv`
- `reports/language_detection_evaluation.json`
- `reports/ticket_classification_evaluation.json`
- `reports/ai_reply_quality_review.xlsx`

The Excel reply-quality review contains 20 Hindi and Bangla reply examples, original draft assessments and corrected AI-assisted drafts. The corrected drafts are rated for issue relevance, safety and usefulness. Native-speaker linguistic validation is still pending.
### Current evaluation results

| Language | Language detection | Category accuracy | Urgency accuracy |
|---|---:|---:|---:|
| Hindi | 100.00% | 76.50% | 81.00% |
| Bangla | 100.00% | 75.00% | 85.50% |
| English | 90.00% | 99.00% | 87.50% |

Combined language detection accuracy: **96.67%**.

Native-script detection uses Unicode script rules, while Latin-script detection is evaluated using grouped cross-validation. The category and urgency results are cross-validation estimates.

These results are measured on a synthetic dataset and should not be treated as guaranteed real-world accuracy.

## Security and Validation

- Passwords are hashed using Argon2.
- Agent sessions use signed session cookies.
- Admin-only access is enforced for routing rule changes.
- Ticket subjects, messages, notes and replies have input length validation.
- Public ticket submissions are rate-limited to five requests per IP address per 60 seconds.
- `.env`, databases and local development files are excluded through `.gitignore`.

The current rate limiter is in-memory and intended for a single-process deployment. Multi-worker production deployments require a shared rate-limit backend.

For public production deployment, use HTTPS, a strong session secret and an appropriately configured reverse proxy and shared rate limiter.

## Running Tests

Activate the virtual environment if necessary:

```powershell
.\.venv\Scripts\Activate.ps1
```

Run all tests:

```powershell
pytest -v
```

Run code quality checks:

```powershell
ruff check app ml scripts tests
```

The latest verification completed 135 tests successfully, with Ruff reporting no errors.

## Troubleshooting

### Python 3.11 is not found

Install Python 3.11 and confirm that this command works:

```powershell
py -3.11 --version
```

### Virtual environment activation is blocked

You can run the application directly without activating the environment:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Port 8000 is already in use

Stop the existing application or use another port:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

### Gemini replies are not generated

Check that the endpoint and API key are configured correctly in `.env`. Restart the application after changing configuration.

The application will use fallback replies if the Gemini request is unavailable.

### No administrator account exists

Run:

```powershell
.\.venv\Scripts\python.exe -m scripts.create_agent
```

Create an account with the `admin` role.

### Database or sample data problems

Run:

```powershell
.\.venv\Scripts\python.exe -m scripts.init_db
.\.venv\Scripts\python.exe -m scripts.load_sample_tickets
```

The sample loader skips existing sample ticket numbers.

## Stopping and Uninstalling

Stop the running application with `Ctrl+C` in its PowerShell terminal.

To remove the local installation, stop the application and delete the project directory after backing up anything you want to retain.

The local database is `trilingua.db`. The `.env` file contains local configuration and secrets. Back these up securely if needed.

## Project Structure

```text
TriLinguaHelpdesk/
â”œâ”€â”€ app/
â”‚   â”œâ”€â”€ models/
â”‚   â”œâ”€â”€ routers/
â”‚   â”œâ”€â”€ services/
â”‚   â”œâ”€â”€ templates/
â”‚   â”œâ”€â”€ config.py
â”‚   â”œâ”€â”€ database.py
â”‚   â””â”€â”€ main.py
â”œâ”€â”€ data/
â”‚   â””â”€â”€ synthetic_tickets.csv
â”œâ”€â”€ ml/
â”‚   â”œâ”€â”€ artifacts/
â”‚   â”œâ”€â”€ language_detector.py
â”‚   â”œâ”€â”€ security_detector.py
â”‚   â”œâ”€â”€ train_language_model.py
â”‚   â”œâ”€â”€ train_ticket_classifiers.py
â”‚   â””â”€â”€ build_accuracy_report.py
â”œâ”€â”€ reports/
â”‚   â”œâ”€â”€ accuracy_report.md
â”‚   â”œâ”€â”€ accuracy_by_language.csv
â”‚   â”œâ”€â”€ language_detection_evaluation.json
â”‚   â”œâ”€â”€ ticket_classification_evaluation.json
â”‚   â””â”€â”€ ai_reply_quality_review.xlsx
â”œâ”€â”€ scripts/
â”œâ”€â”€ tests/
â”œâ”€â”€ .env.example
â”œâ”€â”€ .gitignore
â”œâ”€â”€ install.ps1
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ README.md
â””â”€â”€ CHANGELOG.md
```

## Scope and Limitations

- Supported languages are Hindi, Bangla and English.
- The application does not connect to a real email server.
- Ticket submission is available through a web form and JSON API.
- Reply drafts require agent review before sending.
- The current agent ticket-management workflow is API-based.
- Sample tickets are synthetic and are provided for testing and evaluation.

