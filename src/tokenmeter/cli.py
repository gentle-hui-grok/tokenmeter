"""tokenmeter — see what your AI coding tools actually cost you.

Reads local usage logs from Claude Code (~/.claude/projects),
Codex (~/.codex/sessions) and Cursor (state.vscdb cursorDiskKV),
aggregates tokens by day/model/tool and estimates spend.
Everything stays on your machine.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

PRICES = {  # USD per 1M tokens (input, output)
    "claude-opus": (15.0, 75.0), "claude-sonnet": (3.0, 15.0),
    "claude-haiku": (0.8, 4.0), "gpt-5": (1.25, 10.0),
    "gpt-4o": (2.5, 10.0), "o3": (2.0, 8.0),
    "gemini": (1.25, 10.0), "composer": (3.0, 15.0),
}


def price_for(model: str) -> tuple[float, float]:
    m = (model or "").lower()
    for k, v in PRICES.items():
        if k in m:
            return v
    return (3.0, 15.0)


def _rows_jsonl(root: Path):
    if not root.exists():
        return
    for f in root.rglob("*.jsonl"):
        try:
            lines = f.read_text(errors="ignore").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def scan_claude() -> list[dict]:
    rows, seen = [], set()
    for d in _rows_jsonl(Path.home() / ".claude" / "projects"):
        msg = d.get("message") or {}
        usage = msg.get("usage") or {}
        if not usage:
            continue
        key = (msg.get("id"), d.get("requestId"))
        if key in seen:  # Claude Code logs the same message repeatedly
            continue
        seen.add(key)
        rows.append({"tool": "claude-code", "model": msg.get("model", "claude"),
                     "day": (d.get("timestamp") or "")[:10],
                     "input": usage.get("input_tokens", 0)
                     + usage.get("cache_creation_input_tokens", 0),
                     "output": usage.get("output_tokens", 0)})
    return rows


def scan_codex() -> list[dict]:
    rows = []
    for d in _rows_jsonl(Path.home() / ".codex" / "sessions"):
        p = d.get("payload") or {}
        usage = p.get("usage") or p.get("token_usage") or {}
        if not usage:
            continue
        rows.append({"tool": "codex", "model": p.get("model", "gpt"),
                     "day": (d.get("timestamp") or "")[:10],
                     "input": usage.get("input_tokens", 0),
                     "output": usage.get("output_tokens", 0)})
    return rows


def _cursor_dbs() -> list[Path]:
    home = Path.home()
    roots = [home / ".config/Cursor/User/globalStorage",
             home / "Library/Application Support/Cursor/User/globalStorage",
             Path(os.environ.get("APPDATA", "")) / "Cursor/User/globalStorage"]
    return [r / "state.vscdb" for r in roots if (r / "state.vscdb").exists()]


def scan_cursor() -> list[dict]:
    """Cursor stores per-message tokenCount in cursorDiskKV bubble rows."""
    rows = []
    for db in _cursor_dbs():
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            cur = con.execute(
                "SELECT value FROM cursorDiskKV WHERE key GLOB 'bubbleId:*'")
            for (value,) in cur:
                try:
                    d = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    continue
                tc = d.get("tokenCount") or {}
                inp, out = tc.get("inputTokens", 0), tc.get("outputTokens", 0)
                if not (inp or out):
                    continue
                ts = str(d.get("createdAt") or "")
                rows.append({"tool": "cursor",
                             "model": d.get("modelType") or "cursor",
                             "day": ts[:10], "input": inp, "output": out})
            con.close()
        except sqlite3.Error:
            continue
    return rows


def aggregate(rows, days):
    cutoff = (date.today() - timedelta(days=days - 1)).isoformat()
    rows = [r for r in rows if not r["day"] or r["day"] >= cutoff]
    by_tool, by_day = defaultdict(lambda: [0, 0, 0.0]), defaultdict(lambda: [0, 0, 0.0])
    for r in rows:
        pin, pout = price_for(r["model"])
        cost = r["input"] / 1e6 * pin + r["output"] / 1e6 * pout
        for agg, key in ((by_tool, (r["tool"], r["model"])), (by_day, r["day"])):
            a = agg[key]
            a[0] += r["input"]; a[1] += r["output"]; a[2] += cost
    return by_tool, by_day


def render_html(by_tool, by_day, days) -> str:
    total = sum(v[2] for v in by_tool.values())
    max_day = max((v[2] for v in by_day.values()), default=1) or 1
    tool_rows = "".join(
        f"<tr><td>{html.escape(t)}</td><td>{html.escape(m)}</td>"
        f"<td>{v[0]:,}</td><td>{v[1]:,}</td><td>${v[2]:.2f}</td></tr>"
        for (t, m), v in sorted(by_tool.items(), key=lambda x: -x[1][2]))
    bars = "".join(
        f'<div class="bar" title="{d}: ${v[2]:.2f}" '
        f'style="height:{max(2, v[2] / max_day * 120):.0f}px"></div>'
        for d, v in sorted(by_day.items()) if d)
    return f"""<!doctype html><meta charset="utf-8">
<title>tokenmeter — last {days} days</title>
<style>body{{font-family:system-ui;margin:40px auto;max-width:820px;padding:0 16px}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:8px;border-bottom:1px solid #ddd;text-align:right}}
td:first-child,td:nth-child(2){{text-align:left}}.chart{{display:flex;align-items:flex-end;gap:2px;height:130px;margin:24px 0}}
.bar{{flex:1;background:#6c5ce7;border-radius:2px 2px 0 0;min-width:3px}}</style>
<h1>📊 tokenmeter</h1><p>Last {days} days · estimated spend <b>${total:.2f}</b></p>
<div class="chart">{bars}</div>
<table><tr><th>tool</th><th>model</th><th>input</th><th>output</th><th>est. cost</th></tr>
{tool_rows}</table><p><small>Generated locally by tokenmeter. Costs are estimates.</small></p>"""


def main() -> None:
    ap = argparse.ArgumentParser(prog="tokenmeter",
                                 description="AI coding tool usage & cost, from local logs")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--daily", action="store_true", help="daily breakdown")
    ap.add_argument("--html", metavar="FILE", help="write an HTML dashboard")
    ap.add_argument("--budget", type=float, metavar="USD",
                    help="warn (exit 2) if estimated spend exceeds budget")
    args = ap.parse_args()

    by_tool, by_day = aggregate(scan_claude() + scan_codex() + scan_cursor(),
                                args.days)
    total = sum(v[2] for v in by_tool.values())

    if args.html:
        Path(args.html).write_text(render_html(by_tool, by_day, args.days))
        print(f"Wrote {args.html}")
    if args.json:
        print(json.dumps({
            "total_cost_usd": round(total, 2),
            "by_tool": {f"{k[0]}:{k[1]}": {"input": v[0], "output": v[1],
                                           "cost_usd": round(v[2], 2)}
                        for k, v in by_tool.items()},
            "by_day": {k: {"input": v[0], "output": v[1],
                           "cost_usd": round(v[2], 2)}
                       for k, v in sorted(by_day.items())}}, indent=2))
    elif not args.html:
        if not by_tool:
            print("No local Claude Code / Codex / Cursor logs found yet.")
        else:
            print(f"{'tool':<14}{'model':<28}{'input':>12}{'output':>12}{'est. cost':>12}")
            for (tool, model), v in sorted(by_tool.items(), key=lambda x: -x[1][2]):
                print(f"{tool:<14}{model:<28}{v[0]:>12,}{v[1]:>12,}"
                      f"{'$' + format(v[2], '.2f'):>12}")
            print(f"{'TOTAL':<54}{'$' + format(total, '.2f'):>12}")
            if args.daily:
                print("\nDaily:")
                for d, v in sorted(by_day.items()):
                    if d:
                        print(f"  {d}  in {v[0]:>10,}  out {v[1]:>10,}  ${v[2]:.2f}")
    if args.budget is not None and total > args.budget:
        print(f"⚠️  Over budget: ${total:.2f} > ${args.budget:.2f}")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
