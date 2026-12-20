"""tokenmeter — see what your AI coding tools actually cost you.

Reads local usage logs from Claude Code (~/.claude/projects) and
Codex (~/.codex/sessions), aggregates tokens by day/model/tool and
estimates spend. Everything stays on your machine.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

# USD per 1M tokens (input, output). Update as prices change.
PRICES = {
    "claude-opus": (15.0, 75.0),
    "claude-sonnet": (3.0, 15.0),
    "claude-haiku": (0.8, 4.0),
    "gpt-5": (1.25, 10.0),
    "gpt-4o": (2.5, 10.0),
    "o3": (2.0, 8.0),
}


def price_for(model: str) -> tuple[float, float]:
    for key, price in PRICES.items():
        if key in model:
            return price
    return (3.0, 15.0)


def scan_claude() -> list[dict]:
    rows = []
    root = Path.home() / ".claude" / "projects"
    for f in root.rglob("*.jsonl"):
        for line in f.read_text(errors="ignore").splitlines():
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            usage = (d.get("message") or {}).get("usage") or {}
            if not usage:
                continue
            rows.append({
                "tool": "claude-code",
                "model": (d.get("message") or {}).get("model", "claude"),
                "day": (d.get("timestamp") or "")[:10],
                "input": usage.get("input_tokens", 0),
                "output": usage.get("output_tokens", 0),
            })
    return rows


def scan_codex() -> list[dict]:
    rows = []
    root = Path.home() / ".codex" / "sessions"
    for f in root.rglob("*.jsonl"):
        for line in f.read_text(errors="ignore").splitlines():
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            payload = d.get("payload") or {}
            usage = payload.get("usage") or payload.get("token_usage") or {}
            if not usage:
                continue
            rows.append({
                "tool": "codex",
                "model": payload.get("model", "gpt"),
                "day": (d.get("timestamp") or "")[:10],
                "input": usage.get("input_tokens", 0),
                "output": usage.get("output_tokens", 0),
            })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(prog="tokenmeter",
                                 description="AI coding tool usage & cost, from local logs")
    ap.add_argument("--days", type=int, default=30, help="lookback window label")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()

    rows = scan_claude() + scan_codex()
    agg: dict[tuple, dict] = defaultdict(
        lambda: {"input": 0, "output": 0, "cost": 0.0})
    for r in rows:
        a = agg[(r["tool"], r["model"])]
        pin, pout = price_for(r["model"])
        a["input"] += r["input"]
        a["output"] += r["output"]
        a["cost"] += r["input"] / 1e6 * pin + r["output"] / 1e6 * pout

    if args.json:
        print(json.dumps({f"{k[0]}:{k[1]}": v for k, v in agg.items()},
                         indent=2))
        return
    if not agg:
        print("No local Claude Code / Codex logs found yet.")
        return
    print(f"{'tool':<14}{'model':<28}{'input':>12}{'output':>12}{'est. cost':>12}")
    total = 0.0
    for (tool, model), v in sorted(agg.items(), key=lambda x: -x[1]["cost"]):
        total += v["cost"]
        print(f"{tool:<14}{model:<28}{v['input']:>12,}{v['output']:>12,}"
              f"{'$' + format(v['cost'], '.2f'):>12}")
    print(f"{'TOTAL':<54}{'$' + format(total, '.2f'):>12}")


if __name__ == "__main__":
    main()
