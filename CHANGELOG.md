# Changelog

All notable changes to TriLingual Helpdesk are documented in this file.

## [0.1.0] - 2026-12-11

### Added
- Public customer ticket submission through a web form and JSON API.
- Hindi, Bangla and English language detection, including romanised Hindi and Bangla.
- Automatic ticket category and urgency classification.
- Security incident detection with urgent priority and Security queue routing.
- Six support queues, configurable category routing rules and low-confidence Triage routing.
- Agent authentication with admin and agent roles.
- Password hashing and session-based authentication.
- Ticket search, queue filtering and status management APIs.
- Internal notes, agent replies and classification correction history.
- Intent-aware multilingual reply drafts for security, refunds, passwords, billing, account closure, complaints, technical issues and general enquiries.
- Romanised Hinglish/Banglish intent detection in reply generation.
- Optional Google Gemini integration with local-language fallback replies.
- Urgency-based SLA tracking.
- Reports for ticket volume, classification corrections and first-response performance.
- 600 labelled synthetic sample tickets.
- Per-language language detection, category and urgency evaluation reports.
- AI-assisted review of 20 Hindi and Bangla reply drafts, with corrected examples.
- PowerShell installation script with virtual environment setup, environment configuration, database initialization, sample data loading and initial admin creation.
- Automated tests covering authentication, classification, routing, reply generation, ticket operations, reports, SLA logic and rate limiting.

### Security
- Protected agent and reporting endpoints.
- Admin-only routing rule updates.
- Input validation and public submission rate limiting.
- Environment-based configuration for session secrets and optional LLM credentials.
- Sensitive environment files and local databases excluded through `.gitignore`.

### Documentation
- Added installation, configuration, usage, API, testing and troubleshooting instructions in `README.md`.

### Validation
- Ruff checks pass.
- Full automated test suite: 135 passed.
- Fresh-folder installation and application smoke tests completed.

### Known limitations
- No real email server integration.
- Ticket-management operations are currently provided through APIs rather than a complete visual agent workspace.
- Public submission rate limiting uses in-memory storage and is intended for a single application process.
- The included evaluation uses synthetic data; real-world performance may differ.
- Romanised Hindi/Bangla intent detection is supported, but fallback replies use native scripts.
- The 20-reply quality review is AI-assisted and has not been validated by native Hindi and Bangla speakers.
