# Stress Test Report

- Generated at (UTC): `2026-02-26T12:47:40.895592+00:00`
- Base URL: `http://localhost:8000`
- Random seed: `20260226`
- Health pre-check: `{"status_code": 200, "payload": {"status": "ok", "timestamp": "2026-02-26T12:46:38.360286", "checks": {"database": "up", "redis": "up", "celery_broker": "up", "celery_worker": "up"}, "details": {}}}`

## Overall

- Total requests: `5400`
- Total success: `5400`
- Total failures: `0`
- Success rate: `100.00%`
- Aggregate throughput: `86.25 req/s`

## Infrastructure Observations

- Pre-run container snapshot: `docs/reports/artifacts/docker-stats-pre-2026-02-26.txt`
- Post-run container snapshot: `docs/reports/artifacts/docker-stats-post-2026-02-26.txt`
- Post-run health check: `docs/reports/artifacts/health-post-stress-2026-02-26.json`
- API logs tail: `docs/reports/artifacts/api-logs-tail-2026-02-26.log`
- Celery worker logs tail: `docs/reports/artifacts/celery-worker-logs-tail-2026-02-26.log`
- Log scan result: no `ERROR`/`Traceback` in API tail and no Celery `Received unregistered task` entries after fix.

## Scenario: read_heavy

- Duration: `54.79s`
- Requests: `2200`
- Success rate: `100.00%`
- Throughput: `40.15 req/s`
- Notes: `{"total_requests": 2200, "concurrency": 55}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `alerts` | 222 | 100.00% | 2223.19 | 3730.72 | 1033.88 | 4413.31 | `{"200": 222}` |
| `audit` | 234 | 100.00% | 2175.63 | 4216.92 | 1178.91 | 4408.57 | `{"200": 234}` |
| `deals` | 433 | 100.00% | 2180.62 | 3367.08 | 1023.67 | 4414.50 | `{"200": 433}` |
| `demo_users` | 230 | 100.00% | 69.96 | 217.86 | 13.69 | 239.18 | `{"200": 230}` |
| `health` | 209 | 100.00% | 6382.14 | 6492.76 | 4693.11 | 6730.15 | `{"200": 209}` |
| `portfolio` | 428 | 100.00% | 2275.24 | 3867.30 | 1105.37 | 4433.63 | `{"200": 428}` |
| `tasks` | 444 | 100.00% | 2206.84 | 4015.15 | 1064.02 | 4418.04 | `{"200": 444}` |

## Scenario: deal_monitoring_fanout_pre_writes

- Duration: `4.43s`
- Requests: `1500`
- Success rate: `100.00%`
- Throughput: `338.57 req/s`
- Notes: `{"total_requests": 1500, "concurrency": 40, "deal_pool": 50}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `deal_dd_items` | 292 | 100.00% | 341.27 | 668.58 | 106.22 | 793.40 | `{"200": 292}` |
| `deal_decisions` | 314 | 100.00% | 359.87 | 603.20 | 109.46 | 806.57 | `{"200": 314}` |
| `deal_documents` | 297 | 100.00% | 419.42 | 658.95 | 119.09 | 1023.89 | `{"200": 297}` |
| `deal_monitoring` | 303 | 100.00% | 450.55 | 701.99 | 130.85 | 1504.44 | `{"200": 303}` |
| `deal_tasks` | 294 | 100.00% | 345.40 | 672.27 | 102.86 | 928.06 | `{"200": 294}` |

## Scenario: mixed_writes

- Duration: `1.95s`
- Requests: `630`
- Success rate: `100.00%`
- Throughput: `323.06 req/s`
- Notes: `{"workflows": 90, "concurrency": 12, "created_deals": 90}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `bootstrap_dd` | 90 | 100.00% | 111.73 | 150.47 | 46.37 | 150.87 | `{"201": 90}` |
| `complete_task` | 90 | 100.00% | 82.04 | 97.96 | 32.60 | 105.40 | `{"200": 90}` |
| `create_comment` | 90 | 100.00% | 59.76 | 83.22 | 27.98 | 84.65 | `{"201": 90}` |
| `create_deal` | 90 | 100.00% | 133.65 | 168.10 | 43.70 | 168.60 | `{"201": 90}` |
| `create_task` | 90 | 100.00% | 80.42 | 94.27 | 35.77 | 123.93 | `{"201": 90}` |
| `deal_monitoring` | 90 | 100.00% | 80.59 | 103.85 | 29.15 | 104.90 | `{"200": 90}` |
| `transition_deal` | 90 | 100.00% | 89.39 | 107.54 | 38.91 | 117.10 | `{"200": 90}` |

## Scenario: deal_monitoring_fanout_post_writes

- Duration: `1.00s`
- Requests: `750`
- Success rate: `100.00%`
- Throughput: `751.11 req/s`
- Notes: `{"total_requests": 750, "concurrency": 40, "deal_pool": 50}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `deal_dd_items` | 147 | 100.00% | 173.08 | 253.43 | 52.77 | 266.43 | `{"200": 147}` |
| `deal_decisions` | 148 | 100.00% | 124.09 | 161.61 | 48.08 | 393.08 | `{"200": 148}` |
| `deal_documents` | 144 | 100.00% | 152.53 | 231.14 | 56.57 | 265.59 | `{"200": 144}` |
| `deal_monitoring` | 154 | 100.00% | 140.26 | 184.64 | 49.21 | 235.66 | `{"200": 154}` |
| `deal_tasks` | 157 | 100.00% | 124.48 | 153.76 | 48.02 | 183.12 | `{"200": 157}` |

## Scenario: async_alert_trigger

- Duration: `0.44s`
- Requests: `320`
- Success rate: `100.00%`
- Throughput: `730.75 req/s`
- Notes: `{"total_requests": 320, "concurrency": 32}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `queue_alert_run` | 320 | 100.00% | 116.15 | 165.57 | 40.82 | 268.55 | `{"200": 320}` |

## Interpretation

- Result: **PASS** (very low error rate under configured stress levels).
- Recommendation: run the same script against production-like infra and compare p95/p99 before go-live.

## Reproduction

```bash
python scripts/stress_test.py --base-url http://localhost:8000 --output-json data/processed/stress/stress-results.json --output-markdown docs/reports/stress-test-report.md
```
