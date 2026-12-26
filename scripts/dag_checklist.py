#!/usr/bin/env python3
"""Zero-dependency DAG checklist CLI for coding agents.

Persists tasks and dependencies in JSON, validates against cycles (Kahn's
algorithm) and missing refs, and surfaces only dependency-ready tasks.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path
from typing import Any

VALID_STATUSES = {"planned", "ongoing", "done", "blocked"}


def load_dag(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Checklist file not found: {path}. Run 'init' first.")
    return json.loads(path.read_text(encoding="utf-8"))


def save_dag(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def validate_dag(data: dict[str, Any]) -> list[str]:
    """Return list of validation errors (missing deps, duplicate ids, cycles)."""
    errors: list[str] = []
    items = data.get("items", [])
    by_id: dict[str, dict[str, Any]] = {}
    for item in items:
        tid = item.get("id")
        if not tid:
            errors.append("Task missing 'id'.")
            continue
        if tid in by_id:
            errors.append(f"Duplicate task id: {tid}")
        by_id[tid] = item
        if item.get("status") not in VALID_STATUSES:
            errors.append(f"Task '{tid}' has invalid status: {item.get('status')}")

    in_degree: dict[str, int] = {tid: 0 for tid in by_id}
    adj: dict[str, list[str]] = {tid: [] for tid in by_id}
    for tid, item in by_id.items():
        for dep in item.get("deps", []):
            if dep not in by_id:
                errors.append(f"Task '{tid}' depends on unknown task '{dep}'.")
            else:
                adj[dep].append(tid)
                in_degree[tid] += 1

    queue = deque(tid for tid, deg in in_degree.items() if deg == 0)
    visited = 0
    while queue:
        node = queue.popleft()
        visited += 1
        for nxt in adj[node]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if visited != len(by_id):
        errors.append("Cycle detected in task dependency graph.")
    return errors


def ready_tasks(data: dict[str, Any]) -> list[dict[str, Any]]:
    done_ids = {item["id"] for item in data.get("items", []) if item.get("status") == "done"}
    ready: list[dict[str, Any]] = []
    for item in data.get("items", []):
        if item.get("status") != "planned":
            continue
        if all(dep in done_ids for dep in item.get("deps", [])):
            ready.append(item)
    return ready


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DAG checklist CLI for autonomous coding agents.")
    parser.add_argument("--file", default="CHECKLIST_DAG.json", help="Path to DAG JSON file")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize a new DAG checklist")
    p_init.add_argument("goal", help="Milestone goal")

    p_add = sub.add_parser("add", help="Add a task node")
    p_add.add_argument("id", help="Short unique task id")
    p_add.add_argument("title", help="Task title")
    p_add.add_argument("--deps", default="", help="Comma-separated dependency task ids")
    p_add.add_argument("--notes", default="", help="Optional notes")

    sub.add_parser("ready", help="List planned tasks with all dependencies satisfied")

    for verb in ("start", "done"):
        p = sub.add_parser(verb, help=f"Mark task as {verb}")
        p.add_argument("id", help="Task id")

    p_block = sub.add_parser("block", help="Mark task as blocked")
    p_block.add_argument("id", help="Task id")
    p_block.add_argument("--reason", default="", help="Blocker reason")

    sub.add_parser("status", help="Show full checklist summary")
    sub.add_parser("validate", help="Validate DAG integrity and acyclicity")

    args = parser.parse_args(argv)
    path = Path(args.file)

    if args.cmd == "init":
        save_dag(path, {"goal": args.goal, "items": []})
        print(f"Initialized DAG checklist at {path}")
        return 0

    try:
        data = load_dag(path)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.cmd == "add":
        deps = [d.strip() for d in args.deps.split(",") if d.strip()]
        if any(it["id"] == args.id for it in data["items"]):
            print(f"error: task id '{args.id}' already exists", file=sys.stderr)
            return 1
        data["items"].append(
            {"id": args.id, "title": args.title, "status": "planned", "deps": deps, "notes": args.notes}
        )
        errors = validate_dag(data)
        if errors:
            print("error: " + "; ".join(errors), file=sys.stderr)
            return 1
        save_dag(path, data)
        print(f"Added task {args.id}: {args.title}")
        return 0

    if args.cmd == "ready":
        for item in ready_tasks(data):
            print(f"{item['id']}\t{item['title']}")
        return 0

    if args.cmd in ("start", "done", "block"):
        target_status = {"start": "ongoing", "done": "done", "block": "blocked"}[args.cmd]
        for item in data["items"]:
            if item["id"] == args.id:
                item["status"] = target_status
                if args.cmd == "block" and args.reason:
                    item["notes"] = args.reason
                save_dag(path, data)
                print(f"Task {args.id} -> {target_status}")
                return 0
        print(f"error: unknown task id '{args.id}'", file=sys.stderr)
        return 1

    if args.cmd == "status":
        print(f"Goal: {data.get('goal', '')}")
        for item in data.get("items", []):
            deps = ",".join(item.get("deps", [])) or "-"
            print(f"  [{item['status']:7}] {item['id']}: {item['title']} (deps: {deps})")
        return 0

    if args.cmd == "validate":
        errors = validate_dag(data)
        if errors:
            for err in errors:
                print(f"INVALID: {err}", file=sys.stderr)
            return 1
        print(f"OK: {len(data.get('items', []))} tasks valid, acyclic.")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
