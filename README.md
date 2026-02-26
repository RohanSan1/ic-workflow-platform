# Unified Investment Decision Workflow & Due Diligence Automation Platform

A full-stack platform that automates investment committee workflows end-to-end:

- Deal intake and pipeline tracking
- Document ingestion and extraction (OCR + NLP)
- LLM-based structured metric extraction
- Due diligence checklist tracking
- Workflow/state transitions for approvals
- Audit trail and compliance artifacts
- IC decision capture and monitoring

## Architecture

1. Document intelligence layer (OCR and multi-format parsing)
2. LLM extraction engine for structured metrics and thesis generation
3. Workflow orchestration layer (state machine + async tasks)
4. Collaboration API and frontend dashboard
5. Audit trail persistence for compliance and post-investment monitoring

## Tech Stack

- Backend: FastAPI, SQLAlchemy, Celery, Prefect
- Database: PostgreSQL (SQLite for local/testing fallback)
- Queue/cache: Redis
- Vector store: ChromaDB
- Frontend: React + Vite (added in subsequent commit)
- Infra: Docker Compose

## Quick Start

1. Copy environment file:

```bash
cp .env.example .env
```

2. Start dependencies:

```bash
docker compose up -d postgres redis chromadb
```

3. Install dependencies and run API:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/init_db.py
uvicorn src.main:app --reload --port 8000
```

4. Optional demo seed:

```bash
python scripts/seed_demo.py
```

API docs: `http://localhost:8000/docs`
