#!/usr/bin/env python3
"""Zero-dependency pre-push / pre-PR static critic gate.

Runs fast deterministic checks before you invoke a cold reviewer subagent or
push to GitHub:
  1. Python AST syntax check on all .py files
  2. Secret / credential leak scan
  3. Unresolved BLOCKER / FIXME markers
  4. Presence of at least one test file
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("github_pat", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]

BLOCKER_PATTERN = re.compile(r"\b(?:BLOCKER|FIXME)\b")


def scan_directory(root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    py_files = 0
    test_files = 0

    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue

        rel = str(path.relative_to(root))
        if "test" in path.name.lower() and path.suffix in {".py", ".js", ".mjs", ".ts"}:
            test_files += 1

        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        if path.suffix == ".py":
            py_files += 1
            try:
                ast.parse(text, filename=rel)
            except SyntaxError as exc:
                findings.append(
                    {
                        "severity": "critical",
                        "kind": "syntax_error",
                        "file": rel,
                        "line": exc.lineno or 0,
                        "message": f"Python SyntaxError: {exc.msg}",
                    }
                )

        for lineno, line in enumerate(text.splitlines(), start=1):
            for secret_name, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        {
                            "severity": "critical",
                            "kind": "secret_leak",
                            "file": rel,
                            "line": lineno,
                            "message": f"Potential {secret_name} detected.",
                        }
                    )
            if BLOCKER_PATTERN.search(line) and "critic_gate.py" not in path.name and "test" not in path.name.lower():
                findings.append(
                    {
                        "severity": "warning",
                        "kind": "unresolved_marker",
                        "file": rel,
                        "line": lineno,
                        "message": "Unresolved FIXME/BLOCKER marker.",
                    }
                )

    if test_files == 0:
        findings.append(
            {
                "severity": "warning",
                "kind": "missing_tests",
                "file": ".",
                "line": 0,
                "message": "No test files found in repository.",
            }
        )

    critical_count = sum(1 for f in findings if f["severity"] in {"critical", "high"})
    return {
        "root": str(root),
        "py_files": py_files,
        "test_files": test_files,
        "critical_count": critical_count,
        "findings": findings,
        "passed": critical_count == 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pre-push static critic gate.")
    parser.add_argument("--dir", default=".", help="Directory to scan")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)

    root = Path(args.dir).resolve()
    if not root.is_dir():
        print(f"error: directory not found: {root}", file=sys.stderr)
        return 1

    report = scan_directory(root)
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        status = "PASS" if report["passed"] else "FAIL"
        print(f"[{status}] Scanned {report['root']} ({report['py_files']} .py files, {report['test_files']} test files)")
        for f in report["findings"]:
            print(f"  - [{f['severity'].upper()}] {f['file']}:{f['line']} ({f['kind']}): {f['message']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
