"""Unit tests for the zero-dependency Pi coding agent harness scripts."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import critic_gate  # noqa: E402
import dag_checklist  # noqa: E402
import midwork_pulse  # noqa: E402
import surgical_edit  # noqa: E402


class TestSurgicalEdit(unittest.TestCase):
    def test_multi_block_apply_and_atomic_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample.py"
            target.write_text("alpha = 1\nbeta = 2\ngamma = 3\n", encoding="utf-8")
            spec = Path(tmp) / "edits.json"
            spec.write_text(
                json.dumps(
                    [
                        {"oldText": "alpha = 1", "newText": "alpha = 10"},
                        {"oldText": "gamma = 3", "newText": "gamma = 30"},
                    ]
                ),
                encoding="utf-8",
            )
            rc = surgical_edit.main(["--file", str(target), "--spec", str(spec)])
            self.assertEqual(rc, 0)
            self.assertEqual(target.read_text(encoding="utf-8"), "alpha = 10\nbeta = 2\ngamma = 30\n")

    def test_rejects_ambiguous_match(self) -> None:
        with self.assertRaises(surgical_edit.SurgicalEditError):
            surgical_edit.apply_edits("dup\ndup\n", [{"oldText": "dup", "newText": "one"}])

    def test_rejects_overlapping_edits(self) -> None:
        with self.assertRaises(surgical_edit.SurgicalEditError):
            surgical_edit.apply_edits(
                "abcdef",
                [
                    {"oldText": "abcd", "newText": "1"},
                    {"oldText": "cdef", "newText": "2"},
                ],
            )


class TestDagChecklist(unittest.TestCase):
    def test_dag_lifecycle_and_ready_queue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dag_file = Path(tmp) / "DAG.json"
            self.assertEqual(dag_checklist.main(["--file", str(dag_file), "init", "Ship v1"]), 0)
            self.assertEqual(dag_checklist.main(["--file", str(dag_file), "add", "t1", "Build core"]), 0)
            self.assertEqual(
                dag_checklist.main(["--file", str(dag_file), "add", "t2", "Run tests", "--deps", "t1"]), 0
            )
            data = dag_checklist.load_dag(dag_file)
            self.assertEqual([t["id"] for t in dag_checklist.ready_tasks(data)], ["t1"])

            self.assertEqual(dag_checklist.main(["--file", str(dag_file), "done", "t1"]), 0)
            data = dag_checklist.load_dag(dag_file)
            self.assertEqual([t["id"] for t in dag_checklist.ready_tasks(data)], ["t2"])
            self.assertEqual(dag_checklist.main(["--file", str(dag_file), "validate"]), 0)

    def test_detects_cycle(self) -> None:
        cyclic = {
            "goal": "Bad DAG",
            "items": [
                {"id": "a", "title": "A", "status": "planned", "deps": ["b"]},
                {"id": "b", "title": "B", "status": "planned", "deps": ["a"]},
            ],
        }
        errors = dag_checklist.validate_dag(cyclic)
        self.assertTrue(any("Cycle" in err for err in errors))


class TestCriticGate(unittest.TestCase):
    def test_detects_syntax_error_and_secret(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bad.py").write_text("def broken(:\n    pass\n", encoding="utf-8")
            fake_pat = "ghp_" + "1234567890abcdefghij123456"
            (root / "leak.txt").write_text(f"token = {fake_pat}\n", encoding="utf-8")
            report = critic_gate.scan_directory(root)
            self.assertFalse(report["passed"])
            kinds = {f["kind"] for f in report["findings"]}
            self.assertIn("syntax_error", kinds)
            self.assertIn("secret_leak", kinds)

    def test_passes_clean_repo_with_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("def ok():\n    return True\n", encoding="utf-8")
            (root / "test_app.py").write_text("import app\nassert app.ok()\n", encoding="utf-8")
            report = critic_gate.scan_directory(root)
            self.assertTrue(report["passed"])
            self.assertEqual(report["critical_count"], 0)


class TestMidworkPulse(unittest.TestCase):
    def test_due_then_not_due_after_touch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_file = Path(tmp) / "pulse.json"
            self.assertEqual(midwork_pulse.main(["--state", str(state_file), "due", "--interval-min", "10"]), 0)
            self.assertEqual(
                midwork_pulse.main(["--state", str(state_file), "touch", "--channel", "#dev", "--note", "checked"]), 0
            )
            self.assertEqual(midwork_pulse.main(["--state", str(state_file), "due", "--interval-min", "10"]), 2)
            self.assertEqual(
                midwork_pulse.main(["--state", str(state_file), "log-idea", "@kai", "Use AST check"]), 0
            )
            self.assertEqual(midwork_pulse.main(["--state", str(state_file), "status"]), 0)


if __name__ == "__main__":
    unittest.main()
