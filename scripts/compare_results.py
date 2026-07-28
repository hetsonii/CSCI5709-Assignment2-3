"""
Parses baseline and optimized JMeter JTL (CSV) results and produces a
before/after comparison: a markdown table (avg latency, p95 latency,
requests/sec, error %) per scenario + endpoint, plus bar charts, for
direct inclusion in the Assignment 3 report.

Usage:
    python scripts/compare_results.py \
        --baseline monitoring/jmeter/results/baseline/results.csv \
        --optimized monitoring/jmeter/results/optimized/results.csv \
        --out-dir monitoring/jmeter/results/comparison
"""

import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

SCENARIO_PREFIXES = ["Light Load", "Moderate Load"]


def scenario_for_thread(thread_name: str) -> str:
    for prefix in SCENARIO_PREFIXES:
        if thread_name.startswith(prefix):
            return prefix
    return thread_name


def load_samples(path: Path):
    """Groups raw JTL rows by (scenario, label)."""
    groups = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            scenario = scenario_for_thread(row["threadName"])
            key = (scenario, row["label"])
            groups[key].append(row)
    return groups


def percentile(values, pct):
    if not values:
        return 0.0
    values = sorted(values)
    k = (len(values) - 1) * (pct / 100)
    f, c = int(k), min(int(k) + 1, len(values) - 1)
    if f == c:
        return values[f]
    return values[f] + (values[c] - values[f]) * (k - f)


def summarize(rows):
    elapsed = [int(r["elapsed"]) for r in rows]
    timestamps = [int(r["timeStamp"]) for r in rows]
    errors = sum(1 for r in rows if r["success"].lower() != "true")
    span_seconds = (max(timestamps) + max(elapsed) - min(timestamps)) / 1000 if rows else 0
    rps = len(rows) / span_seconds if span_seconds > 0 else 0.0
    return {
        "count": len(rows),
        "avg_ms": statistics.mean(elapsed) if elapsed else 0.0,
        "p95_ms": percentile(elapsed, 95),
        "rps": rps,
        "error_pct": (errors / len(rows) * 100) if rows else 0.0,
    }


def pct_change(before, after):
    if before == 0:
        return 0.0
    return (after - before) / before * 100


def build_table(baseline_groups, optimized_groups):
    keys = sorted(set(baseline_groups) | set(optimized_groups))
    rows = []
    for scenario, label in keys:
        b = summarize(baseline_groups.get((scenario, label), []))
        o = summarize(optimized_groups.get((scenario, label), []))
        rows.append({
            "scenario": scenario,
            "label": label,
            "baseline": b,
            "optimized": o,
            "avg_delta_pct": pct_change(b["avg_ms"], o["avg_ms"]),
            "p95_delta_pct": pct_change(b["p95_ms"], o["p95_ms"]),
            "rps_delta_pct": pct_change(b["rps"], o["rps"]),
        })
    return rows


def render_markdown(rows) -> str:
    lines = [
        "| Scenario | Endpoint | Avg (ms) before -> after (Δ%) | p95 (ms) before -> after (Δ%) | RPS before -> after (Δ%) | Error % before -> after |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        b, o = r["baseline"], r["optimized"]
        lines.append(
            f"| {r['scenario']} | {r['label']} "
            f"| {b['avg_ms']:.0f} -> {o['avg_ms']:.0f} ({r['avg_delta_pct']:+.1f}%) "
            f"| {b['p95_ms']:.0f} -> {o['p95_ms']:.0f} ({r['p95_delta_pct']:+.1f}%) "
            f"| {b['rps']:.2f} -> {o['rps']:.2f} ({r['rps_delta_pct']:+.1f}%) "
            f"| {b['error_pct']:.1f}% -> {o['error_pct']:.1f}% |"
        )
    return "\n".join(lines)


def render_charts(rows, out_dir: Path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping charts (table is still generated).")
        return

    metrics = [
        ("avg_ms", "Average response time (ms)"),
        ("p95_ms", "95th percentile response time (ms)"),
        ("rps", "Requests per second"),
    ]
    labels = [f"{r['scenario']}\n{r['label']}" for r in rows]

    for key, title in metrics:
        before = [r["baseline"][key] for r in rows]
        after = [r["optimized"][key] for r in rows]

        x = range(len(rows))
        width = 0.35
        fig, ax = plt.subplots(figsize=(max(8, len(rows) * 1.1), 5))
        ax.bar([i - width / 2 for i in x], before, width, label="Baseline")
        ax.bar([i + width / 2 for i in x], after, width, label="Optimized")
        ax.set_ylabel(title)
        ax.set_title(f"{title}: baseline vs optimized")
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
        ax.legend()
        fig.tight_layout()
        out_path = out_dir / f"chart_{key}.png"
        fig.savefig(out_path, dpi=150)
        plt.close(fig)
        print(f"Wrote {out_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--optimized", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)

    baseline_groups = load_samples(args.baseline)
    optimized_groups = load_samples(args.optimized)
    rows = build_table(baseline_groups, optimized_groups)

    table_md = render_markdown(rows)
    (args.out_dir / "comparison.md").write_text(table_md, encoding="utf-8")
    print(table_md)
    print()

    render_charts(rows, args.out_dir)


if __name__ == "__main__":
    main()
