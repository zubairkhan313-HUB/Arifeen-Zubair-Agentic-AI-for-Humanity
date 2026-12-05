# KAARIGAR OS — Hackathon Starter

Agentic workshop-management prototype built with FastAPI, SQLite, SQLAlchemy and a responsive browser UI.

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
- Human approval before creating a repair job
- Activity/audit log
- Demo seed data

## Important AI disclosure
The included agent is a **local rules-based demo**, not a connected OpenAI/Gemini LLM. It demonstrates workflow planning, inventory lookup and human approval without an API key. Its diagnostic suggestions are preliminary and must be verified by a technician. Do not claim it is LLM-powered until a real provider integration is implemented and tested.

## Production work still required
Authentication, role-based permissions, database migrations, stronger validation, automated tests, rate limiting, HTTPS, backups, monitoring, privacy controls and secure deployment. Do not expose this prototype publicly with real customer data.
