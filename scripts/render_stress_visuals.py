from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render stress-test visuals from recorded JSON artifacts")
    parser.add_argument(
        "--stress-json",
        default="docs/reports/artifacts/stress-results-2026-02-26.json",
        help="Path to canonical stress results JSON",
    )
    parser.add_argument(
        "--docker-pre",
        default="docs/reports/artifacts/docker-stats-pre-2026-02-26.txt",
        help="Path to pre-run docker stats text",
    )
    parser.add_argument(
        "--docker-post",
        default="docs/reports/artifacts/docker-stats-post-2026-02-26.txt",
        help="Path to post-run docker stats text",
    )
    parser.add_argument(
        "--out-dir",
        default="docs/reports/visuals",
        help="Output directory for generated charts",
    )
    return parser.parse_args()


def _parse_binary_size_to_mib(token: str) -> float:
    token = token.strip()
    units = {
        "B": 1.0 / (1024.0 * 1024.0),
        "KiB": 1.0 / 1024.0,
        "MiB": 1.0,
        "GiB": 1024.0,
        "TiB": 1024.0 * 1024.0,
        "kB": 1.0 / 1000.0,
        "MB": 1.0,
        "GB": 1000.0,
    }

    for unit in sorted(units.keys(), key=len, reverse=True):
        if token.endswith(unit):
            value = float(token[: -len(unit)])
            return value * units[unit]

    return float(token)


def _parse_docker_stats(path: Path) -> dict[str, dict[str, float]]:
    lines = [line.rstrip("\n") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(lines) < 2:
        return {}

    stats: dict[str, dict[str, float]] = {}
    for line in lines[1:]:
        # Columns are fixed-width-ish with repeated spaces.
        parts = [chunk for chunk in line.split("  ") if chunk.strip()]
        if len(parts) < 6:
            continue

        name = parts[0].strip()
        cpu = float(parts[1].replace("%", "").strip())
        mem_usage = parts[2].split("/")[0].strip()
        mem_pct = float(parts[3].replace("%", "").strip())

        stats[name] = {
            "cpu_pct": cpu,
            "mem_mib": _parse_binary_size_to_mib(mem_usage),
            "mem_pct": mem_pct,
        }

    return stats


def _save_overview_chart(stress: dict[str, Any], out_path: Path) -> None:
    scenarios = stress["scenarios"]
    names = [item["name"] for item in scenarios]
    reqs = [item["total_requests"] for item in scenarios]
    throughput = [item["throughput_rps"] for item in scenarios]

    x = np.arange(len(names))

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax1 = plt.subplots(figsize=(12, 6))
    bars = ax1.bar(x, reqs, color="#0f4c81", alpha=0.9, label="Requests")
    ax1.set_ylabel("Requests", color="#0f4c81")
    ax1.tick_params(axis="y", labelcolor="#0f4c81")
    ax1.set_xticks(x)
    ax1.set_xticklabels(names, rotation=15, ha="right")

    ax2 = ax1.twinx()
    ax2.plot(x, throughput, color="#f26a2e", marker="o", linewidth=2.5, label="Throughput (req/s)")
    ax2.set_ylabel("Throughput (req/s)", color="#f26a2e")
    ax2.tick_params(axis="y", labelcolor="#f26a2e")

    for rect, val in zip(bars, reqs):
        ax1.text(rect.get_x() + rect.get_width() / 2.0, rect.get_height() + 18, f"{val}", ha="center", va="bottom", fontsize=9)

    for i, val in enumerate(throughput):
        ax2.text(x[i], val + 8, f"{val:.1f}", ha="center", va="bottom", fontsize=9, color="#f26a2e")

    fig.suptitle("Stress Test Scenario Overview (Real Run Data)", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def _save_p95_heatmap(stress: dict[str, Any], out_path: Path) -> None:
    scenarios = stress["scenarios"]
    scenario_names = [item["name"] for item in scenarios]

    endpoint_names = sorted({endpoint for item in scenarios for endpoint in item["endpoints"].keys()})
    matrix = np.zeros((len(scenarios), len(endpoint_names)), dtype=float)

    for row, scenario in enumerate(scenarios):
        for col, endpoint in enumerate(endpoint_names):
            if endpoint in scenario["endpoints"]:
                matrix[row, col] = scenario["endpoints"][endpoint]["latency_ms"]["p95"]

    plt.style.use("seaborn-v0_8-white")
    fig, ax = plt.subplots(figsize=(max(12, len(endpoint_names) * 0.9), 6.5))
    im = ax.imshow(matrix, cmap="YlOrRd", aspect="auto")

    ax.set_xticks(np.arange(len(endpoint_names)))
    ax.set_yticks(np.arange(len(scenario_names)))
    ax.set_xticklabels(endpoint_names, rotation=35, ha="right")
    ax.set_yticklabels(scenario_names)

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = matrix[i, j]
            if val <= 0.0:
                continue
            color = "black" if val < (matrix.max() * 0.55) else "white"
            ax.text(j, i, f"{val:.0f}", ha="center", va="center", fontsize=8, color=color)

    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("p95 latency (ms)")
    ax.set_title("Endpoint p95 Latency Heatmap by Scenario", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def _save_docker_memory_chart(pre: dict[str, dict[str, float]], post: dict[str, dict[str, float]], out_path: Path) -> None:
    container_names = sorted(set(pre.keys()) | set(post.keys()))
    x = np.arange(len(container_names))
    pre_mem = [pre.get(name, {}).get("mem_mib", 0.0) for name in container_names]
    post_mem = [post.get(name, {}).get("mem_mib", 0.0) for name in container_names]

    width = 0.36
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(13, 6.8))
    ax.bar(x - width / 2.0, pre_mem, width=width, label="Pre-run", color="#4c78a8")
    ax.bar(x + width / 2.0, post_mem, width=width, label="Post-run", color="#f58518")

    ax.set_xticks(x)
    ax.set_xticklabels(container_names, rotation=30, ha="right")
    ax.set_ylabel("Memory usage (MiB)")
    ax.set_title("Container Memory Usage: Pre vs Post Stress Run", fontsize=13, fontweight="bold")
    ax.legend()

    for i, (a, b) in enumerate(zip(pre_mem, post_mem)):
        delta = b - a
        ax.text(x[i], max(a, b) + 3.5, f"Δ {delta:+.1f}", ha="center", va="bottom", fontsize=8)

    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def _write_visual_demo_markdown(stress: dict[str, Any], out_dir: Path) -> None:
    overview_path = "visuals/scenario-overview.png"
    heatmap_path = "visuals/endpoint-p95-heatmap.png"
    memory_path = "visuals/docker-memory-pre-vs-post.png"

    max_p95 = ("", "", 0.0)
    for scenario in stress["scenarios"]:
        for endpoint, payload in scenario["endpoints"].items():
            p95 = payload["latency_ms"]["p95"]
            if p95 > max_p95[2]:
                max_p95 = (scenario["name"], endpoint, p95)

    md = []
    md.append("# Stress Test Visual Demo")
    md.append("")
    md.append("This demo uses only recorded stress test artifacts from this repository.")
    md.append("")
    md.append(f"- Run timestamp: `{stress['generated_at_utc']}`")
    md.append(f"- Total requests: `{stress['overall']['total_requests']}`")
    md.append(f"- Success rate: `{stress['overall']['success_rate'] * 100:.2f}%`")
    md.append(f"- Aggregate throughput: `{stress['overall']['throughput_rps']:.2f} req/s`")
    md.append(
        f"- Highest p95 endpoint observed: `{max_p95[1]}` in `{max_p95[0]}` at `{max_p95[2]:.2f} ms`"
    )
    md.append("")
    md.append("## 1) Scenario Overview")
    md.append("")
    md.append(f"![Scenario Overview]({overview_path})")
    md.append("")
    md.append("## 2) Endpoint Latency Heatmap (p95 ms)")
    md.append("")
    md.append(f"![Endpoint p95 Heatmap]({heatmap_path})")
    md.append("")
    md.append("## 3) Container Memory Footprint (Pre vs Post)")
    md.append("")
    md.append(f"![Docker Memory Pre vs Post]({memory_path})")
    md.append("")
    md.append("## Source Artifacts")
    md.append("")
    md.append("- `docs/reports/artifacts/stress-results-2026-02-26.json`")
    md.append("- `docs/reports/artifacts/docker-stats-pre-2026-02-26.txt`")
    md.append("- `docs/reports/artifacts/docker-stats-post-2026-02-26.txt`")
    md.append("- `docs/reports/stress-test-report-2026-02-26.md`")

    (out_dir / "stress-visual-demo-2026-02-26.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    stress_path = Path(args.stress_json)
    docker_pre_path = Path(args.docker_pre)
    docker_post_path = Path(args.docker_post)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    stress = json.loads(stress_path.read_text(encoding="utf-8"))
    pre = _parse_docker_stats(docker_pre_path)
    post = _parse_docker_stats(docker_post_path)

    _save_overview_chart(stress, out_dir / "scenario-overview.png")
    _save_p95_heatmap(stress, out_dir / "endpoint-p95-heatmap.png")
    _save_docker_memory_chart(pre, post, out_dir / "docker-memory-pre-vs-post.png")
    _write_visual_demo_markdown(stress, out_dir.parent)

    print(f"Generated visuals in {out_dir}")
    print(f"Generated markdown demo at {out_dir.parent / 'stress-visual-demo-2026-02-26.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
