# Unified Investment Decision Workflow & Due Diligence Automation Platform

A full-stack platform automating investment committee workflows end-to-end:

- Deal intake and pipeline tracking
- Multi-format document ingestion and OCR extraction
- Structured data extraction with free provider options
- Due diligence checklist and task orchestration
- Investment committee decision capture and vote analytics
- Audit-trail persistence for compliance and post-investment monitoring
- Monitoring APIs for per-deal and portfolio health snapshots

## Free-Only Integration Policy

This repository now runs with **free options only** by default.

- Required API keys: **none**
- Default extraction mode: `AI_PROVIDER=heuristic` (rule-based, zero API cost)
- Optional local LLM mode: `AI_PROVIDER=ollama` (no API key, local model)
- Optional free cloud mode: `AI_PROVIDER=huggingface` with free-tier token in `AI_API_KEY`
- Notifications: SMTP (MailHog locally) and generic webhook
- Optional monitoring email alert target: `MONITORING_ALERT_EMAIL`

## System Architecture

1. Document intelligence layer: parsing and OCR across PDF/PPTX/DOCX/TXT.
2. Extraction engine: heuristic first, optional free/local LLM provider.
3. Workflow orchestration: status transitions + generated tasks + SLA checks.
4. Collaboration layer: REST API + React dashboard.
5. Compliance data layer: immutable audit logs and decision history.

## Repository Layout

- `src/`: backend application (API, models, services, workflows, tasks)
- `frontend/`: React + Vite command-center UI
- `scripts/`: DB bootstrap and demo data
- `docs/`: API and architecture references
- `tests/`: unit/integration/e2e test suites
- Deployment runbook: `docs/deployment.md`

## Backend Setup

1. Create env file:

```bash
cp .env.example .env
```

2. Start dependencies:

```bash
docker compose up -d postgres redis chromadb mailhog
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

This starts API + Celery worker + Celery beat + Postgres + Redis + ChromaDB + MailHog + Frontend (`http://localhost:5173`).
Container services auto-wire DB/Redis/SMTP hosts internally, so no `.env` host rewrites are needed for Docker.

## Free AI Modes

### 1) Heuristic (default, no key)

```env
AI_PROVIDER=heuristic
```

### 2) Ollama (local, no key)

```env
AI_PROVIDER=ollama
AI_MODEL=llama3.1:8b
OLLAMA_BASE_URL=http://localhost:11434
```

### 3) Hugging Face (free tier token)

```env
AI_PROVIDER=huggingface
AI_API_KEY=hf_xxx
HUGGINGFACE_MODEL=HuggingFaceH4/zephyr-7b-beta
```

## Workflow Orchestration

### Celery

- Worker entrypoint: `src/tasks/celery_app.py`
- Background jobs: `src/tasks/jobs.py`
- Scheduled SLA monitor marks overdue tasks hourly.
- Scheduled portfolio risk monitor sends alert summaries hourly (email/webhook if configured).

### Prefect

- Flow module: `src/workflows/prefect_flows.py`
- Main flow: `deal_package_monitoring_flow(deal_id)`
- API trigger: `GET /api/v1/workflows/deals/{deal_id}/package-monitoring`

## Monitoring Endpoints

- `GET /api/v1/monitoring/deals/{deal_id}` returns document/DD/task completion, latest IC decision, and key dates.
- `GET /api/v1/monitoring/portfolio` returns pipeline status counts, task risk health, and upcoming closes.
- `POST /api/v1/monitoring/alerts/run` triggers portfolio risk alert scan manually.

## Security and Compliance Notes

- All API write operations support actor attribution via `X-User` header.
- Mutations emit audit records in `audit_logs`.
- Secrets remain out of source control (`.env` ignored).
