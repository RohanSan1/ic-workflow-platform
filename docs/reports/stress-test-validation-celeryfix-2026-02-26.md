# Stress Test Report

- Generated at (UTC): `2026-02-26T12:43:21.360105+00:00`
- Base URL: `http://localhost:8000`
- Random seed: `20260226`
- Health pre-check: `{"status_code": 200, "payload": {"status": "ok", "timestamp": "2026-02-26T12:43:14.804901", "checks": {"database": "up", "redis": "up", "celery_broker": "up", "celery_worker": "up"}, "details": {}}}`

## Overall

- Total requests: `684`
- Total success: `684`
- Total failures: `0`
- Success rate: `100.00%`
- Aggregate throughput: `103.19 req/s`

## Scenario: read_heavy

- Duration: `4.75s`
- Requests: `200`
- Success rate: `100.00%`
- Throughput: `42.11 req/s`
- Notes: `{"total_requests": 200, "concurrency": 30}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `alerts` | 31 | 100.00% | 300.14 | 1138.39 | 157.95 | 1481.21 | `{"200": 31}` |
| `audit` | 19 | 100.00% | 1513.85 | 1513.86 | 340.88 | 1513.87 | `{"200": 19}` |
| `deals` | 34 | 100.00% | 1513.62 | 1515.33 | 325.88 | 1515.33 | `{"200": 34}` |
| `demo_users` | 21 | 100.00% | 82.98 | 114.44 | 21.36 | 122.30 | `{"200": 21}` |
| `health` | 16 | 100.00% | 4117.01 | 4177.08 | 3052.75 | 4192.09 | `{"200": 16}` |
| `portfolio` | 38 | 100.00% | 537.42 | 1587.65 | 224.71 | 1634.78 | `{"200": 38}` |
| `tasks` | 41 | 100.00% | 1503.01 | 1584.84 | 273.23 | 1633.24 | `{"200": 41}` |

## Scenario: deal_monitoring_fanout

- Duration: `0.46s`
- Requests: `120`
- Success rate: `100.00%`
- Throughput: `260.50 req/s`
- Notes: `{"total_requests": 120, "concurrency": 20, "deal_pool": 50}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `deal_dd_items` | 25 | 100.00% | 156.69 | 157.99 | 64.07 | 158.00 | `{"200": 25}` |
| `deal_decisions` | 23 | 100.00% | 164.90 | 206.77 | 71.59 | 217.96 | `{"200": 23}` |
| `deal_documents` | 26 | 100.00% | 156.48 | 165.96 | 69.94 | 167.01 | `{"200": 26}` |
| `deal_monitoring` | 22 | 100.00% | 252.77 | 292.48 | 88.99 | 301.99 | `{"200": 22}` |
| `deal_tasks` | 24 | 100.00% | 120.02 | 134.88 | 57.47 | 139.30 | `{"200": 24}` |

## Scenario: mixed_writes

- Duration: `0.32s`
- Requests: `84`
- Success rate: `100.00%`
- Throughput: `262.82 req/s`
- Notes: `{"workflows": 12, "concurrency": 6, "created_deals": 12}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `bootstrap_dd` | 12 | 100.00% | 46.66 | 52.22 | 27.90 | 53.61 | `{"201": 12}` |
| `complete_task` | 12 | 100.00% | 24.23 | 24.70 | 15.74 | 24.82 | `{"200": 12}` |
| `create_comment` | 12 | 100.00% | 33.07 | 33.72 | 25.74 | 33.89 | `{"201": 12}` |
| `create_deal` | 12 | 100.00% | 52.67 | 56.98 | 31.00 | 58.06 | `{"201": 12}` |
| `create_task` | 12 | 100.00% | 36.12 | 36.52 | 25.85 | 36.62 | `{"201": 12}` |
| `deal_monitoring` | 12 | 100.00% | 25.40 | 32.82 | 12.25 | 34.67 | `{"200": 12}` |
| `transition_deal` | 12 | 100.00% | 26.59 | 27.29 | 17.87 | 27.47 | `{"200": 12}` |

## Scenario: deal_monitoring_fanout

- Duration: `0.21s`
- Requests: `60`
- Success rate: `100.00%`
- Throughput: `284.01 req/s`
- Notes: `{"total_requests": 60, "concurrency": 20, "deal_pool": 50}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `deal_dd_items` | 13 | 100.00% | 106.33 | 131.68 | 53.68 | 138.01 | `{"200": 13}` |
| `deal_decisions` | 15 | 100.00% | 144.46 | 146.42 | 79.11 | 146.91 | `{"200": 15}` |
| `deal_documents` | 10 | 100.00% | 93.39 | 97.42 | 50.47 | 98.43 | `{"200": 10}` |
| `deal_monitoring` | 9 | 100.00% | 94.97 | 95.37 | 60.36 | 95.46 | `{"200": 9}` |
| `deal_tasks` | 13 | 100.00% | 91.55 | 103.50 | 48.35 | 106.48 | `{"200": 13}` |

## Scenario: async_alert_trigger

- Duration: `0.89s`
- Requests: `220`
- Success rate: `100.00%`
- Throughput: `247.86 req/s`
- Notes: `{"total_requests": 220, "concurrency": 24}`

| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |
|---|---:|---:|---:|---:|---:|---:|---|
| `queue_alert_run` | 220 | 100.00% | 209.48 | 371.69 | 89.90 | 474.55 | `{"200": 220}` |

## Interpretation

- Result: **PASS** (very low error rate under configured stress levels).
- Recommendation: run the same script against production-like infra and compare p95/p99 before go-live.

## Reproduction

```bash
python scripts/stress_test.py --base-url http://localhost:8000 --output-json data/processed/stress/stress-results.json --output-markdown docs/reports/stress-test-report.md
```