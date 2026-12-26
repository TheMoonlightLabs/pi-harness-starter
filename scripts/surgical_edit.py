#!/usr/bin/env python3
"""Zero-dependency surgical multi-block exact-match file patcher.

Replaces whole-file rewrites with exact, uniqueness-checked, atomic edits.
Supports single --old/--new edits or a JSON spec file with multiple edits:
  [{"oldText": "...", "newText": "..."}, ...]
"""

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
    """Validate and apply non-overlapping, unique exact-match edits."""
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
        second = original.find(old_text, first + 1)
        if second != -1:
            raise SurgicalEditError(
                f"Edit #{idx} 'oldText' is ambiguous (matches multiple locations); add surrounding context."
            )
        spans.append((first, first + len(old_text), new_text, idx))

    spans.sort(key=lambda item: item[0])
    for i in range(1, len(spans)):
        prev_start, prev_end, _, prev_idx = spans[i - 1]
        curr_start, _, _, curr_idx = spans[i]
        if curr_start < prev_end:
            raise SurgicalEditError(
                f"Edit #{prev_idx} and Edit #{curr_idx} overlap ({prev_start}:{prev_end} vs {curr_start})."
            )

    out_parts: list[str] = []
    cursor = 0
    for start, end, new_text, _ in spans:
        out_parts.append(original[cursor:start])
        out_parts.append(new_text)
        cursor = end
    out_parts.append(original[cursor:])
    return "".join(out_parts)


def atomic_write(path: Path, content: str) -> None:
    """Write content atomically via a temp file in the same directory."""
    parent = path.parent
    fd, tmp_name = tempfile.mkstemp(prefix=".surgical_edit_", dir=str(parent))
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
    parser.add_argument("--file", required=True, help="Target file path")
    parser.add_argument("--spec", help="Path to JSON file containing edits")
    parser.add_argument("--old", help="Single exact oldText to replace")
    parser.add_argument("--new", help="Replacement newText")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print diff without writing")
    parser.add_argument("--diff", action="store_true", help="Print unified diff after applying")
    args = parser.parse_args(argv)

    target = Path(args.file)
    if not target.is_file():
        print(f"error: file not found: {target}", file=sys.stderr)
        return 1

    try:
        edits = load_edits(args)
        original = target.read_text(encoding="utf-8")
        updated = apply_edits(original, edits)
    except (SurgicalEditError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    diff = unified_diff_text(original, updated, target.name)
    if args.dry_run:
        sys.stdout.write(diff)
        return 0

    atomic_write(target, updated)
    if args.diff:
        sys.stdout.write(diff)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
