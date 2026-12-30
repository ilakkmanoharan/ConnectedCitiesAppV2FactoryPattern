#!/usr/bin/env python3
"""Render a dated, append-only task plan from observed repository metadata.
No network, shell, secrets, model calls, changes to application code, or submissions.
The authorized daily cloud worker supplies a checked JSON snapshot.
"""
import argparse
import datetime as dt
import json
import re
from pathlib import Path

def clean(value):
    return str(value).replace("\r", " ").replace("\n", " ").replace("[", "(").replace("]", ")")[:300]

def render(data, date):
    repo = data["repository"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("invalid repository")
    head = data.get("head_sha", "unavailable")
    if head != "unavailable" and not re.fullmatch(r"[0-9a-f]{40}", head):
        raise ValueError("invalid head")
    lines = [f"# Daily tasks — {date}", "", f"Repository: {repo}", f"Default branch: {clean(data.get('default_branch','unknown'))}", f"Observed head: `{head}`", f"Observed at: {clean(data.get('observed_at','unknown'))}", "", "## Priority work"]
    tasks = data.get("tasks", [])
    for item in tasks:
        level = item.get("priority", "P2")
        if level not in {"P0", "P1", "P2"}:
            raise ValueError("invalid priority")
        lines.append(f"- [ ] **{level}** — {clean(item['task'])}")
        url = item.get("url", "")
        if url.startswith(f"https://github.com/{repo}/") and not any(c in url for c in " \r\n<>"):
            lines.append(f"  - Evidence: {url}")
    if not tasks:
        lines.append("- No actionable items observed in the inspected scope; not a claim that all work is complete.")
    lines += ["", "## Coverage and constraints"]
    for gap in data.get("coverage", []):
        lines.append(f"- {clean(gap)}")
    lines += ["- Inspect exact current heads before acting; preserve privacy and original evidence.", "- This file is a plan, not proof verification, CI success, publication, or an upstream submission.", "- The central authorized worker owns actual research/delivery; do not duplicate paid jobs or external submissions.", ""]
    return "\n".join(lines)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--snapshot", type=Path, required=True)
    p.add_argument("--date", required=True, help="America/Chicago local date, YYYY-MM-DD")
    p.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = p.parse_args()
    date = dt.date.fromisoformat(args.date)
    if date.isoformat() != args.date:
        raise ValueError("use ISO date")
    data = json.loads(args.snapshot.read_text(encoding="utf-8"))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    destination = args.output_dir / f"{date.isoformat()}.md"
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        out.write(render(data, date.isoformat()))
    print(destination)

if __name__ == "__main__":
    main()
