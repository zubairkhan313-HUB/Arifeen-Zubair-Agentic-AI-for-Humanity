# Arifeen-Zubair-Agentic-AI-for-Humanity

**KAARIGAR OS** is an AI-powered workshop management platform built with FastAPI and Google Gemini. It streamlines repair operations, customer management, inventory tracking, and intelligent complaint analysis through an AI-assisted workflow with human approval.

Smarter Workshops. Intelligent Repairs. Powered by AI.

## Run on Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Open http://127.0.0.1:8000 and click **Load demo data**. API documentation: http://127.0.0.1:8000/docs.

## Included

- Dashboard backed by SQLite
- Customers, repair jobs and inventory APIs
- AI Workshop Agent workflow
- Google Gemini analysis when `GEMINI_API_KEY` is configured
- Human approval before creating a repair job
- Activity/audit log
- Demo seed data

## AI disclosure

The agent uses Gemini for preliminary triage when configured; otherwise it uses a local rules-based fallback. Diagnostic suggestions are preliminary and must be verified by a technician. Do not promise a repair, price, or completion time based on AI output.

## Production work still required

Authentication, role-based permissions, database migrations, stronger validation, automated tests, rate limiting, HTTPS, backups, monitoring, privacy controls and secure deployment. Do not expose this prototype publicly with real customer data.
