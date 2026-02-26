# API Overview

Base URL: `/api/v1`

## Health
- `GET /health`

## Deals
- `POST /deals`
- `GET /deals`
- `GET /deals/{deal_id}`
- `PATCH /deals/{deal_id}`
- `DELETE /deals/{deal_id}`

## Documents
- `POST /documents/upload` (multipart form)
- `GET /documents?deal_id={id}`
- `POST /documents/{document_id}/process?use_async_worker=false|true`

## Tasks
- `POST /tasks`
- `GET /tasks?deal_id={id}&assigned_to={user}`
- `PATCH /tasks/{task_id}`

## Due Diligence
- `POST /dd-items`
- `GET /dd-items?deal_id={id}`
- `PATCH /dd-items/{item_id}`

## IC Decisions
- `POST /ic-decisions`
- `GET /ic-decisions?deal_id={id}`

## Comments
- `POST /comments`
- `GET /comments?deal_id={id}`

## Workflow
- `POST /workflows/deals/{deal_id}/transition`
- `POST /workflows/deals/{deal_id}/bootstrap-dd`
- `GET /workflows/deals/{deal_id}/package-monitoring`

## Monitoring
- `GET /monitoring/deals/{deal_id}`
- `GET /monitoring/portfolio`
- `POST /monitoring/alerts/run?use_async_worker=false|true`

## Audit
- `GET /audit?entity_type={deal|document|task|ic_decision}&entity_id={id}`
