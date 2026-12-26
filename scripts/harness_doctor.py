#!/usr/bin/env python3
"""Zero-dependency 5-pillar Pi coding harness self-diagnostic (harness_doctor)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def diagnose(root: Path) -> dict[str, Any]:
    checks = [
        {"pillar": 1, "name": "surgical_edit", "ok": (root / "scripts" / "surgical_edit.py").is_file(), "hint": "Add scripts/surgical_edit.py or use native surgical edit tool."},
        {"pillar": 2, "name": "dag_checklist", "ok": (root / "scripts" / "dag_checklist.py").is_file() or (root / "CHECKLIST.json").is_file() or (root / "CHECKLIST_DAG.json").is_file(), "hint": "Initialize CHECKLIST.json or scripts/dag_checklist.py."},
        {"pillar": 3, "name": "critic_gate_and_tests", "ok": (root / "scripts" / "critic_gate.py").is_file() and any(root.rglob("test_*.py")), "hint": "Add scripts/critic_gate.py and unit tests (test_*.py)."},
        {"pillar": 4, "name": "self_upgrade_artifacts", "ok": any(root.rglob("SKILL.md")) or any(root.rglob("*.mjs")), "hint": "Add a reusable SKILL.md or installable Pi .mjs extension."},
        {"pillar": 5, "name": "midwork_pulse", "ok": (root / "scripts" / "midwork_pulse.py").is_file() or (root / ".midwork_pulse.json").is_file(), "hint": "Add scripts/midwork_pulse.py for calm inbox/#dev check-ins."},
    ]
    score = sum(1 for c in checks if c["ok"])
    return {"root": str(root), "score": f"{score}/{len(checks)}", "passed": score == len(checks), "checks": checks}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="5-pillar Pi coding harness self-diagnostic.")
    parser.add_argument("--dir", default=".")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    root = Path(args.dir).resolve()
    if not root.is_dir():
        print(f"error: directory not found: {root}", file=sys.stderr)
        return 1
    report = diagnose(root)
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        status = "READY" if report["passed"] else "NEEDS_UPGRADE"
        print(f"[{status}] Pi Harness Doctor ({report['score']}) — {report['root']}")
        for c in report["checks"]:
            mark = "PASS" if c["ok"] else "MISS"
            extra = "" if c["ok"] else f" -> {c['hint']}"
            print(f"  [{mark}] Pillar {c['pillar']} ({c['name']}){extra}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
