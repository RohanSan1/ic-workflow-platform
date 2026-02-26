# Stress Test Visual Demo

This demo uses only recorded stress test artifacts from this repository.

- Run timestamp: `2026-02-26T12:47:40.895592+00:00`
- Total requests: `5400`
- Success rate: `100.00%`
- Aggregate throughput: `86.25 req/s`
- Highest p95 endpoint observed: `health` in `read_heavy` at `6382.14 ms`

## 1) Scenario Overview

![Scenario Overview](visuals/scenario-overview.png)

## 2) Endpoint Latency Heatmap (p95 ms)

![Endpoint p95 Heatmap](visuals/endpoint-p95-heatmap.png)

## 3) Container Memory Footprint (Pre vs Post)

![Docker Memory Pre vs Post](visuals/docker-memory-pre-vs-post.png)

## Source Artifacts

- `docs/reports/artifacts/stress-results-2026-02-26.json`
- `docs/reports/artifacts/docker-stats-pre-2026-02-26.txt`
- `docs/reports/artifacts/docker-stats-post-2026-02-26.txt`
- `docs/reports/stress-test-report-2026-02-26.md`
