# Compliance and Audit Model

## What is captured
All mutating API calls record entries in `audit_logs`.

Each entry stores:
- `entity_type`, `entity_id`, `action`
- `user` from `X-User` header
- `user_role` from `X-User-Role` header
- `before_state` and `after_state` snapshots (when available)
- `timestamp`, plus optional `ip_address` and `user_agent`

## Header convention
Set headers on all write requests:
- `X-User: analyst.demo@firm.local`
- `X-User-Role: Analyst`

If omitted, backend falls back to `system@platform.local`.

## Mutations with audit events
- Deals: create, update, delete
- Documents: upload, queue for processing, processed
- Tasks: create, update
- DD items: create, update, checklist bootstrap
- Workflow transitions: status transitions
- IC decisions: decision recorded with quorum/threshold context
- Comments: comment created

## Alert governance
Operational risk events are stored in `monitoring_alerts` with:
- severity, source, status, created/resolved timestamps
- optional deal linkage (`deal_id`)
- alert `details` payload for evidence

## Export for regulators and internal audit
Use CSV export script:

```bash
python scripts/export_audit_log.py --output data/processed/audit_log_export.csv
```

Common filters:

```bash
python scripts/export_audit_log.py --entity-type deal --entity-id 12
python scripts/export_audit_log.py --start 2026-01-01T00:00:00 --end 2026-01-31T23:59:59
```

## Data residency and self-hosting
This platform is self-hostable. Firms can keep all operational data in their own environment:
- PostgreSQL for transactions and audit logs
- Redis for queue/cache
- Chroma for vector storage (optional)
- Local/S3-compatible document storage under firm control

No SaaS control plane is required for core workflow execution.
