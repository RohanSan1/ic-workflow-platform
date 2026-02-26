from __future__ import annotations

import argparse
import asyncio
import json
import random
import statistics
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import httpx


@dataclass
class EndpointStats:
    name: str
    latencies_ms: list[float] = field(default_factory=list)
    status_codes: Counter[int] = field(default_factory=Counter)
    exception_count: int = 0
    exception_samples: list[str] = field(default_factory=list)

    def record_response(self, status_code: int, latency_ms: float) -> None:
        self.latencies_ms.append(latency_ms)
        self.status_codes[status_code] += 1

    def record_exception(self, latency_ms: float, error: Exception) -> None:
        self.latencies_ms.append(latency_ms)
        self.exception_count += 1
        if len(self.exception_samples) < 5:
            self.exception_samples.append(str(error))

    @property
    def total(self) -> int:
        return len(self.latencies_ms)

    @property
    def successes(self) -> int:
        return sum(count for code, count in self.status_codes.items() if code < 400)

    @property
    def failures(self) -> int:
        return self.total - self.successes

    def percentile(self, p: float) -> float:
        if not self.latencies_ms:
            return 0.0
        values = sorted(self.latencies_ms)
        if len(values) == 1:
            return values[0]
        rank = (len(values) - 1) * p
        lower = int(rank)
        upper = min(lower + 1, len(values) - 1)
        weight = rank - lower
        return values[lower] * (1.0 - weight) + values[upper] * weight

    def summary(self, duration_s: float) -> dict[str, Any]:
        if not self.latencies_ms:
            avg_ms = 0.0
            min_ms = 0.0
            max_ms = 0.0
        else:
            avg_ms = statistics.fmean(self.latencies_ms)
            min_ms = min(self.latencies_ms)
            max_ms = max(self.latencies_ms)

        return {
            "name": self.name,
            "requests": self.total,
            "successes": self.successes,
            "failures": self.failures,
            "success_rate": (self.successes / self.total) if self.total else 0.0,
            "throughput_rps": (self.total / duration_s) if duration_s > 0 else 0.0,
            "latency_ms": {
                "min": min_ms,
                "avg": avg_ms,
                "p50": self.percentile(0.50),
                "p90": self.percentile(0.90),
                "p95": self.percentile(0.95),
                "p99": self.percentile(0.99),
                "max": max_ms,
            },
            "status_codes": dict(self.status_codes),
            "exception_count": self.exception_count,
            "exception_samples": self.exception_samples,
        }


@dataclass
class ScenarioResult:
    name: str
    duration_s: float
    endpoints: dict[str, EndpointStats]
    notes: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total_requests = sum(item.total for item in self.endpoints.values())
        total_success = sum(item.successes for item in self.endpoints.values())
        total_failures = total_requests - total_success

        return {
            "name": self.name,
            "duration_s": self.duration_s,
            "total_requests": total_requests,
            "total_success": total_success,
            "total_failures": total_failures,
            "success_rate": (total_success / total_requests) if total_requests else 0.0,
            "throughput_rps": (total_requests / self.duration_s) if self.duration_s > 0 else 0.0,
            "notes": self.notes,
            "endpoints": {
                endpoint: stats.summary(self.duration_s)
                for endpoint, stats in sorted(self.endpoints.items())
            },
        }


def _headers(user: str = "stress.tester@firm.local", role: str = "Analyst") -> dict[str, str]:
    return {"X-User": user, "X-User-Role": role}


async def _request(
    client: httpx.AsyncClient,
    *,
    method: str,
    path: str,
    stats: EndpointStats,
    headers: dict[str, str] | None = None,
    json_payload: dict[str, Any] | None = None,
) -> httpx.Response | None:
    start = time.perf_counter()
    try:
        response = await client.request(method, path, headers=headers, json=json_payload)
        latency_ms = (time.perf_counter() - start) * 1000.0
        stats.record_response(response.status_code, latency_ms)
        return response
    except Exception as exc:  # pragma: no cover - network/path failures
        latency_ms = (time.perf_counter() - start) * 1000.0
        stats.record_exception(latency_ms, exc)
        return None


async def run_read_heavy(
    client: httpx.AsyncClient,
    *,
    total_requests: int,
    concurrency: int,
    rng: random.Random,
) -> ScenarioResult:
    endpoints = {
        "health": ("GET", "/health"),
        "deals": ("GET", "/api/v1/deals"),
        "tasks": ("GET", "/api/v1/tasks"),
        "portfolio": ("GET", "/api/v1/monitoring/portfolio"),
        "alerts": ("GET", "/api/v1/monitoring/alerts"),
        "audit": ("GET", "/api/v1/audit?limit=100"),
        "demo_users": ("GET", "/api/v1/demo/users"),
    }
    weighted_keys = [
        "health",
        "deals",
        "deals",
        "tasks",
        "tasks",
        "portfolio",
        "portfolio",
        "alerts",
        "audit",
        "demo_users",
    ]

    stats: dict[str, EndpointStats] = {name: EndpointStats(name=name) for name in endpoints}
    sem = asyncio.Semaphore(concurrency)

    async def worker(_: int) -> None:
        endpoint_key = rng.choice(weighted_keys)
        method, path = endpoints[endpoint_key]
        async with sem:
            await _request(client, method=method, path=path, stats=stats[endpoint_key])

    start = time.perf_counter()
    await asyncio.gather(*(worker(i) for i in range(total_requests)))
    duration = time.perf_counter() - start

    return ScenarioResult(
        name="read_heavy",
        duration_s=duration,
        endpoints=stats,
        notes={"total_requests": total_requests, "concurrency": concurrency},
    )


async def fetch_deal_ids(client: httpx.AsyncClient) -> list[int]:
    response = await client.get("/api/v1/deals")
    if response.status_code >= 400:
        return []
    payload = response.json()
    return [int(item["id"]) for item in payload if "id" in item]


async def run_deal_monitoring_fanout(
    client: httpx.AsyncClient,
    *,
    total_requests: int,
    concurrency: int,
    rng: random.Random,
    deal_ids: list[int],
    scenario_name: str = "deal_monitoring_fanout",
) -> ScenarioResult:
    if not deal_ids:
        return ScenarioResult(
            name=scenario_name,
            duration_s=0.0,
            endpoints={},
            notes={"skipped": "no deal ids available"},
        )

    stats: dict[str, EndpointStats] = {
        "deal_monitoring": EndpointStats(name="deal_monitoring"),
        "deal_tasks": EndpointStats(name="deal_tasks"),
        "deal_dd_items": EndpointStats(name="deal_dd_items"),
        "deal_documents": EndpointStats(name="deal_documents"),
        "deal_decisions": EndpointStats(name="deal_decisions"),
    }

    sem = asyncio.Semaphore(concurrency)

    async def worker(_: int) -> None:
        deal_id = rng.choice(deal_ids)
        endpoint_key = rng.choice(list(stats.keys()))
        if endpoint_key == "deal_monitoring":
            path = f"/api/v1/monitoring/deals/{deal_id}"
        elif endpoint_key == "deal_tasks":
            path = f"/api/v1/tasks?deal_id={deal_id}"
        elif endpoint_key == "deal_dd_items":
            path = f"/api/v1/dd-items?deal_id={deal_id}"
        elif endpoint_key == "deal_documents":
            path = f"/api/v1/documents?deal_id={deal_id}"
        else:
            path = f"/api/v1/ic-decisions?deal_id={deal_id}"

        async with sem:
            await _request(client, method="GET", path=path, stats=stats[endpoint_key])

    start = time.perf_counter()
    await asyncio.gather(*(worker(i) for i in range(total_requests)))
    duration = time.perf_counter() - start

    return ScenarioResult(
        name=scenario_name,
        duration_s=duration,
        endpoints=stats,
        notes={"total_requests": total_requests, "concurrency": concurrency, "deal_pool": len(deal_ids)},
    )


async def run_mixed_writes(
    client: httpx.AsyncClient,
    *,
    workflows: int,
    concurrency: int,
    rng: random.Random,
) -> ScenarioResult:
    stats: dict[str, EndpointStats] = {
        "create_deal": EndpointStats(name="create_deal"),
        "bootstrap_dd": EndpointStats(name="bootstrap_dd"),
        "transition_deal": EndpointStats(name="transition_deal"),
        "create_comment": EndpointStats(name="create_comment"),
        "create_task": EndpointStats(name="create_task"),
        "complete_task": EndpointStats(name="complete_task"),
        "deal_monitoring": EndpointStats(name="deal_monitoring"),
    }

    created_deals: list[int] = []
    sem = asyncio.Semaphore(concurrency)

    async def workflow(worker_id: int) -> None:
        async with sem:
            suffix = f"{worker_id}-{int(time.time() * 1000)}-{rng.randint(1000, 9999)}"
            deal_payload = {
                "deal_name": f"Stress Deal {suffix}",
                "target_name": f"Target {suffix}",
                "deal_type": "equity",
                "industry": "StressTest",
                "geography": "US",
                "deal_size": 1000000 + rng.randint(0, 5000000),
                "valuation": 10000000 + rng.randint(0, 40000000),
                "currency": "USD",
                "source": "stress_harness",
                "originator": "stress.tester@firm.local",
            }
            create_response = await _request(
                client,
                method="POST",
                path="/api/v1/deals",
                stats=stats["create_deal"],
                headers=_headers(role="Analyst"),
                json_payload=deal_payload,
            )
            if create_response is None or create_response.status_code >= 400:
                return

            deal_id = int(create_response.json()["id"])
            created_deals.append(deal_id)

            await _request(
                client,
                method="POST",
                path=f"/api/v1/workflows/deals/{deal_id}/bootstrap-dd",
                stats=stats["bootstrap_dd"],
                headers=_headers(role="Analyst"),
            )

            await _request(
                client,
                method="POST",
                path=f"/api/v1/workflows/deals/{deal_id}/transition",
                stats=stats["transition_deal"],
                headers=_headers(role="Partner"),
                json_payload={"target_status": "analyst_review", "reason": "stress pipeline advance"},
            )

            await _request(
                client,
                method="POST",
                path="/api/v1/comments",
                stats=stats["create_comment"],
                headers=_headers(role="Compliance"),
                json_payload={
                    "deal_id": deal_id,
                    "user": "stress.tester@firm.local",
                    "comment_text": "Stress test comment",
                    "tagged_section": "stress_test",
                },
            )

            task_response = await _request(
                client,
                method="POST",
                path="/api/v1/tasks",
                stats=stats["create_task"],
                headers=_headers(role="Analyst"),
                json_payload={
                    "deal_id": deal_id,
                    "task_type": "stress_task",
                    "task_name": "Stress completion task",
                    "description": "Generated by stress harness",
                    "assigned_to": "stress.tester@firm.local",
                    "status": "pending",
                },
            )

            if task_response is not None and task_response.status_code < 400:
                task_id = int(task_response.json()["id"])
                await _request(
                    client,
                    method="PATCH",
                    path=f"/api/v1/tasks/{task_id}",
                    stats=stats["complete_task"],
                    headers=_headers(role="Analyst"),
                    json_payload={"status": "completed", "completed_by": "stress.tester@firm.local"},
                )

            await _request(
                client,
                method="GET",
                path=f"/api/v1/monitoring/deals/{deal_id}",
                stats=stats["deal_monitoring"],
            )

    start = time.perf_counter()
    await asyncio.gather(*(workflow(i) for i in range(workflows)))
    duration = time.perf_counter() - start

    return ScenarioResult(
        name="mixed_writes",
        duration_s=duration,
        endpoints=stats,
        notes={"workflows": workflows, "concurrency": concurrency, "created_deals": len(created_deals)},
    )


async def run_async_alert_triggers(
    client: httpx.AsyncClient,
    *,
    total_requests: int,
    concurrency: int,
) -> ScenarioResult:
    stats = {"queue_alert_run": EndpointStats(name="queue_alert_run")}
    sem = asyncio.Semaphore(concurrency)

    async def worker(_: int) -> None:
        async with sem:
            await _request(
                client,
                method="POST",
                path="/api/v1/monitoring/alerts/run?use_async_worker=true",
                stats=stats["queue_alert_run"],
            )

    start = time.perf_counter()
    await asyncio.gather(*(worker(i) for i in range(total_requests)))
    duration = time.perf_counter() - start

    return ScenarioResult(
        name="async_alert_trigger",
        duration_s=duration,
        endpoints=stats,
        notes={"total_requests": total_requests, "concurrency": concurrency},
    )


def _format_pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _format_ms(value: float) -> str:
    return f"{value:.2f}"


def render_markdown_report(result: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Stress Test Report")
    lines.append("")
    lines.append(f"- Generated at (UTC): `{result['generated_at_utc']}`")
    lines.append(f"- Base URL: `{result['base_url']}`")
    lines.append(f"- Random seed: `{result['seed']}`")
    lines.append(f"- Health pre-check: `{json.dumps(result['health_precheck'])}`")
    lines.append("")

    overall = result["overall"]
    lines.append("## Overall")
    lines.append("")
    lines.append(f"- Total requests: `{overall['total_requests']}`")
    lines.append(f"- Total success: `{overall['total_success']}`")
    lines.append(f"- Total failures: `{overall['total_failures']}`")
    lines.append(f"- Success rate: `{_format_pct(overall['success_rate'])}`")
    lines.append(f"- Aggregate throughput: `{overall['throughput_rps']:.2f} req/s`")
    lines.append("")

    for scenario in result["scenarios"]:
        lines.append(f"## Scenario: {scenario['name']}")
        lines.append("")
        lines.append(f"- Duration: `{scenario['duration_s']:.2f}s`")
        lines.append(f"- Requests: `{scenario['total_requests']}`")
        lines.append(f"- Success rate: `{_format_pct(scenario['success_rate'])}`")
        lines.append(f"- Throughput: `{scenario['throughput_rps']:.2f} req/s`")
        if scenario.get("notes"):
            lines.append(f"- Notes: `{json.dumps(scenario['notes'])}`")
        lines.append("")
        lines.append("| Endpoint | Requests | Success % | P95 ms | P99 ms | Avg ms | Max ms | Status codes |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|---|")
        for endpoint_name, endpoint in scenario["endpoints"].items():
            latency = endpoint["latency_ms"]
            lines.append(
                "| "
                f"`{endpoint_name}` | {endpoint['requests']} | {_format_pct(endpoint['success_rate'])} | "
                f"{_format_ms(latency['p95'])} | { _format_ms(latency['p99']) } | { _format_ms(latency['avg']) } | "
                f"{_format_ms(latency['max'])} | `{json.dumps(endpoint['status_codes'])}` |"
            )
        lines.append("")

    lines.append("## Interpretation")
    lines.append("")
    if overall["success_rate"] >= 0.995:
        lines.append("- Result: **PASS** (very low error rate under configured stress levels).")
    elif overall["success_rate"] >= 0.98:
        lines.append("- Result: **PASS with observations** (minor error rate present).")
    else:
        lines.append("- Result: **FAIL** (error rate above acceptable threshold).")

    lines.append(
        "- Recommendation: run the same script against production-like infra and compare p95/p99 before go-live."
    )
    lines.append("")
    lines.append("## Reproduction")
    lines.append("")
    lines.append("```bash")
    lines.append(
        "python scripts/stress_test.py --base-url http://localhost:8000 --output-json data/processed/stress/stress-results.json --output-markdown docs/reports/stress-test-report.md"
    )
    lines.append("```")

    return "\n".join(lines)


async def main_async(args: argparse.Namespace) -> dict[str, Any]:
    rng = random.Random(args.seed)

    timeout = httpx.Timeout(connect=5.0, read=25.0, write=25.0, pool=30.0)
    limits = httpx.Limits(max_connections=max(args.read_concurrency, args.deal_concurrency, args.write_concurrency) * 2)

    async with httpx.AsyncClient(base_url=args.base_url.rstrip("/"), timeout=timeout, limits=limits) as client:
        health = await client.get("/health")
        health_precheck = {
            "status_code": health.status_code,
            "payload": health.json() if health.status_code < 400 else health.text,
        }

        scenarios: list[ScenarioResult] = []

        scenarios.append(
            await run_read_heavy(
                client,
                total_requests=args.read_requests,
                concurrency=args.read_concurrency,
                rng=rng,
            )
        )

        current_deals = await fetch_deal_ids(client)
        scenarios.append(
            await run_deal_monitoring_fanout(
                client,
                total_requests=args.deal_requests,
                concurrency=args.deal_concurrency,
                rng=rng,
                deal_ids=current_deals,
                scenario_name="deal_monitoring_fanout_pre_writes",
            )
        )

        scenarios.append(
            await run_mixed_writes(
                client,
                workflows=args.write_workflows,
                concurrency=args.write_concurrency,
                rng=rng,
            )
        )

        refreshed_deals = await fetch_deal_ids(client)
        scenarios.append(
            await run_deal_monitoring_fanout(
                client,
                total_requests=max(args.deal_requests // 2, 1),
                concurrency=args.deal_concurrency,
                rng=rng,
                deal_ids=refreshed_deals,
                scenario_name="deal_monitoring_fanout_post_writes",
            )
        )

        scenarios.append(
            await run_async_alert_triggers(
                client,
                total_requests=args.async_alert_requests,
                concurrency=args.async_alert_concurrency,
            )
        )

    scenario_dicts = [scenario.to_dict() for scenario in scenarios]
    total_requests = sum(item["total_requests"] for item in scenario_dicts)
    total_success = sum(item["total_success"] for item in scenario_dicts)
    total_failures = total_requests - total_success
    total_duration = sum(item["duration_s"] for item in scenario_dicts)

    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url,
        "seed": args.seed,
        "health_precheck": health_precheck,
        "config": {
            "read_requests": args.read_requests,
            "read_concurrency": args.read_concurrency,
            "deal_requests": args.deal_requests,
            "deal_concurrency": args.deal_concurrency,
            "write_workflows": args.write_workflows,
            "write_concurrency": args.write_concurrency,
            "async_alert_requests": args.async_alert_requests,
            "async_alert_concurrency": args.async_alert_concurrency,
        },
        "scenarios": scenario_dicts,
        "overall": {
            "total_requests": total_requests,
            "total_success": total_success,
            "total_failures": total_failures,
            "success_rate": (total_success / total_requests) if total_requests else 0.0,
            "throughput_rps": (total_requests / total_duration) if total_duration > 0 else 0.0,
        },
    }

    return result


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stress test harness for IC workflow platform")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Base URL of API")
    parser.add_argument("--seed", type=int, default=20260226, help="Random seed")

    parser.add_argument("--read-requests", type=int, default=2200)
    parser.add_argument("--read-concurrency", type=int, default=55)

    parser.add_argument("--deal-requests", type=int, default=1500)
    parser.add_argument("--deal-concurrency", type=int, default=40)

    parser.add_argument("--write-workflows", type=int, default=90)
    parser.add_argument("--write-concurrency", type=int, default=12)

    parser.add_argument("--async-alert-requests", type=int, default=320)
    parser.add_argument("--async-alert-concurrency", type=int, default=32)

    parser.add_argument(
        "--output-json",
        default="data/processed/stress/stress-results.json",
        help="Path for JSON result",
    )
    parser.add_argument(
        "--output-markdown",
        default="docs/reports/stress-test-report.md",
        help="Path for markdown report",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    result = asyncio.run(main_async(args))

    output_json = Path(args.output_json)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(result, indent=2), encoding="utf-8")

    output_markdown = Path(args.output_markdown)
    output_markdown.parent.mkdir(parents=True, exist_ok=True)
    output_markdown.write_text(render_markdown_report(result), encoding="utf-8")

    print(f"Wrote JSON result to {output_json}")
    print(f"Wrote markdown report to {output_markdown}")
    print(
        "Overall success rate: "
        f"{result['overall']['success_rate'] * 100:.2f}% across {result['overall']['total_requests']} requests"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
