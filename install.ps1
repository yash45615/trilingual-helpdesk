
$ErrorActionPreference = "Stop"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "       TriLingual Helpdesk Installer" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Set-Location $PSScriptRoot

# 1. Check Python 3.11
Write-Host "[1/6] Checking Python 3.11..."

py -3.11 --version
if ($LASTEXITCODE -ne 0) {
    throw "Python 3.11 is required. Install it before continuing."
}

# 2. Create virtual environment if needed
Write-Host "`n[2/6] Preparing virtual environment..."

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        throw "Virtual environment creation failed."
    }
}
else {
    Write-Host "Existing virtual environment found. Reusing it."
}

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# 3. Install dependencies
Write-Host "`n[3/6] Installing dependencies..."

& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "pip upgrade failed."
}

& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    throw "Dependency installation failed."
}

# 4. Prepare environment configuration
Write-Host "`n[4/6] Preparing environment configuration..."

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"

    & $python -c "from pathlib import Path; import secrets; p=Path('.env'); s=p.read_text(encoding='utf-8'); s=s.replace('replace-with-a-long-random-secret', secrets.token_urlsafe(48)); p.write_text(s, encoding='utf-8')"

    if ($LASTEXITCODE -ne 0) {
        throw "Session secret generation failed."
    }

    Write-Host "Created .env with a generated session secret."
}
else {
    Write-Host "Existing .env found. Preserving current configuration."
}

# 5. Initialize database and load sample tickets
Write-Host "`n[5/6] Initializing database..."

& $python -m scripts.init_db
if ($LASTEXITCODE -ne 0) {
    throw "Database initialization failed."
}

& $python -m scripts.load_sample_tickets
if ($LASTEXITCODE -ne 0) {
    throw "Sample ticket loading failed."
}

# 6. Ensure an administrator exists
Write-Host "`n[6/6] Checking administrator account..."

$adminCount = & $python -c "from app.database import SessionLocal; from app.models.models import Agent; db=SessionLocal(); print(db.query(Agent).filter(Agent.role == 'admin', Agent.is_active.is_(True)).count()); db.close()"

if ($LASTEXITCODE -ne 0) {
    throw "Could not check administrator accounts."
}

$adminCount = [int]("$adminCount".Trim())

if ($adminCount -eq 0) {
    Write-Host "No active administrator found. Create one now." -ForegroundColor Yellow

    & $python -m scripts.create_agent
    if ($LASTEXITCODE -ne 0) {
        throw "Administrator creation failed."
    }
}
else {
    Write-Host "An active administrator already exists. Skipping account creation."
}

Write-Host "`n========================================" -ForegroundColor Green
Write-Host " Installation completed successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green

Write-Host "`nStart the application with:"
Write-Host ".\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

Write-Host "`nOpen these pages:"
Write-Host "Login:   http://127.0.0.1:8000/login"
Write-Host "Submit:  http://127.0.0.1:8000/submit"
Write-Host "Reports: http://127.0.0.1:8000/reports"

Write-Host "`nOptional: Add your Gemini API key to .env to enable LLM replies."

