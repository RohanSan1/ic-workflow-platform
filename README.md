# Unified Investment Decision Workflow & Due Diligence Automation Platform

A full-stack platform automating investment committee workflows end-to-end:

- Deal intake and pipeline tracking
- Multi-format document ingestion and OCR extraction
- LLM-based structured metric extraction
- Due diligence checklist and task orchestration
- Investment committee decision capture and vote analytics
- Audit-trail persistence for compliance and post-investment monitoring

## System Architecture

1. Document intelligence layer: parsing and OCR across PDF/PPTX/DOCX/TXT.
2. Extraction engine: LLM-driven metric and thesis extraction.
3. Workflow orchestration: status transitions + generated tasks + SLA checks.
4. Collaboration layer: REST API + React dashboard.
5. Compliance data layer: immutable audit logs and decision history.

## Repository Layout

- `src/`: backend application (API, models, services, workflows, tasks)
- `frontend/`: React + Vite command-center UI
- `scripts/`: DB bootstrap and demo data
- `docs/`: API and architecture references
- `tests/`: unit/integration/e2e test suites

## Backend Setup

1. Create env file:

```bash
cp .env.example .env
```

2. Start dependencies:

```bash
docker compose up -d postgres redis chromadb
```

3. Install and run backend:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/init_db.py
python scripts/seed_demo.py
uvicorn src.main:app --reload --port 8000
```

4. Open API docs: `http://localhost:8000/docs`

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend defaults to `http://localhost:8000/api/v1`. Override with:

```bash
VITE_API_BASE_URL=http://localhost:8000/api/v1 npm run dev
```

## Docker Full Stack

```bash
docker compose up --build
```

This starts API + Celery worker + Celery beat + Postgres + Redis + ChromaDB.

## Workflow Orchestration

### Celery

- Worker entrypoint: `src/tasks/celery_app.py`
- Background jobs: `src/tasks/jobs.py`
- Scheduled SLA monitor marks overdue tasks hourly.

### Prefect

- Flow module: `src/workflows/prefect_flows.py`
- Main flow: `deal_package_monitoring_flow(deal_id)`

## Security and Compliance Notes

- All API write operations support actor attribution via `X-User` header.
- Mutations emit audit records in `audit_logs`.
- Secrets and API keys are intentionally blank in `.env.example`.

## API Keys You Must Provide

Set these in `.env` when integrating live services:

- `OPENAI_API_KEY`
- `ANTHROPIC_API_KEY` (optional)
- `AZURE_FORM_RECOGNIZER_ENDPOINT` + `AZURE_FORM_RECOGNIZER_KEY` (optional)
- `SENDGRID_API_KEY` (optional)
- `SLACK_WEBHOOK_URL` (optional)
