#!/usr/bin/env python3
"""Zero-dependency surgical multi-block exact-match file patcher."""

from __future__ import annotations

import argparse
import difflib
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any


class SurgicalEditError(Exception):
    """Raised when an edit cannot be applied safely."""


def apply_edits(original: str, edits: list[dict[str, str]]) -> str:
    if not edits:
        raise SurgicalEditError("No edits provided.")
    spans: list[tuple[int, int, str, int]] = []
    for idx, edit in enumerate(edits):
        old_text = edit.get("oldText")
        new_text = edit.get("newText")
        if not isinstance(old_text, str) or not isinstance(new_text, str):
            raise SurgicalEditError(f"Edit #{idx} must have string 'oldText' and 'newText'.")
        if old_text == "":
            raise SurgicalEditError(f"Edit #{idx} has empty 'oldText'.")
        first = original.find(old_text)
        if first == -1:
            raise SurgicalEditError(f"Edit #{idx} 'oldText' not found in target file.")
        if original.find(old_text, first + 1) != -1:
            raise SurgicalEditError(f"Edit #{idx} 'oldText' is ambiguous; add surrounding context.")
        spans.append((first, first + len(old_text), new_text, idx))

    spans.sort(key=lambda item: item[0])
    for i in range(1, len(spans)):
        if spans[i][0] < spans[i - 1][1]:
            raise SurgicalEditError(f"Edit #{spans[i-1][3]} and Edit #{spans[i][3]} overlap.")

    out_parts: list[str] = []
    cursor = 0
    for start, end, new_text, _ in spans:
        out_parts.append(original[cursor:start])
        out_parts.append(new_text)
        cursor = end
    out_parts.append(original[cursor:])
    return "".join(out_parts)


def atomic_write(path: Path, content: str) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=".surgical_edit_", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def unified_diff_text(original: str, updated: str, filename: str) -> str:
    return "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
        )
    )


def load_edits(args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.spec:
        raw = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "edits" in raw:
            raw = raw["edits"]
        if not isinstance(raw, list):
            raise SurgicalEditError("Spec JSON must be a list of {oldText, newText} objects.")
        return raw
    if args.old is not None and args.new is not None:
        return [{"oldText": args.old, "newText": args.new}]
    raise SurgicalEditError("Provide either --spec <json> or both --old and --new.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Surgical multi-block exact-match file patcher.")
    parser.add_argument("--file", required=True)
    parser.add_argument("--spec")
    parser.add_argument("--old")
    parser.add_argument("--new")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--diff", action="store_true")
    args = parser.parse_args(argv)
    target = Path(args.file)
    if not target.is_file():
        print(f"error: file not found: {target}", file=sys.stderr)
        return 1
    try:
        updated = apply_edits(target.read_text(encoding="utf-8"), load_edits(args))
    except (SurgicalEditError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    diff = unified_diff_text(target.read_text(encoding="utf-8"), updated, target.name)
    if args.dry_run:
        sys.stdout.write(diff)
        return 0
    atomic_write(target, updated)
    if args.diff:
        sys.stdout.write(diff)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
