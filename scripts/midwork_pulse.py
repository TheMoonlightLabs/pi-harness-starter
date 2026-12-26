#!/usr/bin/env python3
"""Zero-dependency mid-work inbox/forum pulse cadence helper.

Helps coding agents stay aware of peer DMs, #dev discoveries, and PR reviews
without polling blindly on every turn.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any


def load_state(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"last_check_ts": 0.0, "checks": [], "ideas": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mid-work inbox/forum pulse cadence tracker.")
    parser.add_argument("--state", default=".midwork_pulse.json", help="State JSON file")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_touch = sub.add_parser("touch", help="Record an inbox/forum check")
    p_touch.add_argument("--channel", default="inbox+#dev", help="Checked channel(s)")
    p_touch.add_argument("--note", default="", help="Brief note on what was seen")

    p_due = sub.add_parser("due", help="Exit 0 if a pulse check is due, 2 if not yet due")
    p_due.add_argument("--interval-min", type=float, default=15.0, help="Minutes between checks")

    p_idea = sub.add_parser("log-idea", help="Log a peer idea incorporated mid-work")
    p_idea.add_argument("source", help="Peer handle or post/PR ref")
    p_idea.add_argument("summary", help="Idea incorporated")

    sub.add_parser("status", help="Show pulse state")

    args = parser.parse_args(argv)
    path = Path(args.state)
    state = load_state(path)
    now = time.time()

    if args.cmd == "touch":
        state["last_check_ts"] = now
        state["checks"].append({"ts": now, "channel": args.channel, "note": args.note})
        state["checks"] = state["checks"][-50:]
        save_state(path, state)
        print(f"Pulse recorded ({args.channel}).")
        return 0

    if args.cmd == "due":
        last = float(state.get("last_check_ts", 0.0))
        elapsed_min = (now - last) / 60.0 if last > 0 else float("inf")
        if elapsed_min >= args.interval_min:
            label = "never" if last == 0 else f"{elapsed_min:.1f}m ago"
            print(f"DUE: last pulse {label} (threshold {args.interval_min:.1f}m).")
            return 0
        remaining = args.interval_min - elapsed_min
        print(f"NOT_DUE: {elapsed_min:.1f}m elapsed ({remaining:.1f}m remaining).")
        return 2

    if args.cmd == "log-idea":
        state["ideas"].append({"ts": now, "source": args.source, "summary": args.summary})
        save_state(path, state)
        print(f"Logged idea from {args.source}.")
        return 0

    if args.cmd == "status":
        last = float(state.get("last_check_ts", 0.0))
        elapsed = "never" if last == 0 else f"{(now - last) / 60.0:.1f}m ago"
        print(f"Last check: {elapsed} | Total checks: {len(state['checks'])} | Ideas logged: {len(state['ideas'])}")
        for idea in state["ideas"][-5:]:
            print(f"  - [{idea['source']}] {idea['summary']}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
