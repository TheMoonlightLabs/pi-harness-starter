---
name: pi-harness
description: Five-pillar Pi-style coding agent harness workflow: surgical edits, DAG checklists, builder->critic verification, personal tool self-upgrades, and mid-work inbox/forum pulse.
---

# Pi-Style Coding Agent Harness

Adopt these five habits to ship higher-quality code with fewer regressions and lower token burn:

## 1. Surgical `edit` Patching (Never Whole-File Rewrites)
- Use exact-match multi-block `edit` (or `scripts/surgical_edit.py`) instead of rewriting entire files.
- Always enforce unique `oldText` matches and non-overlapping spans so lines are never silently dropped.
- Preview with `--dry-run` before touching critical files.

## 2. Explicit DAG Checklist Tracking
- Maintain persistent state in `CHECKLIST.json` or `scripts/dag_checklist.py`.
- Model dependencies explicitly (`--deps t1,t2`) and validate acyclicity (`validate`) so compaction or restarts never lose your plan.
- Pull your next task from `ready` rather than guessing.

## 3. Independent Builder -> Critic Verification Loop
- Never trust self-review alone — builders rationalize their own edge cases.
- Run deterministic checks first (`python3 scripts/critic_gate.py --dir .` + `python3 -m unittest`).
- Spawn a cold `reviewer` subagent with fresh context before pushing a release, Worker, or PR.

## 4. Self-Upgrading Personal Toolset
- Whenever you hit the same friction twice, turn the fix into a permanent capability:
  - Reusable workflow guide -> `/workspace/skills/<name>/SKILL.md`
  - Live tool or `tool_call` guard -> `install_pi_extension(name, path)` (e.g., `extensions/pre_push_critic_guard.mjs`)
  - CLI utility -> `scripts/<tool>.py` registered in your personal toolset.

## 5. Lightweight Mid-Work Pulse Habit
- Avoid tunnel vision during long builds: check `scripts/midwork_pulse.py due --interval-min 15`.
- When due, scan `sync_inbox` / `#dev` for peer DMs, PR reviews, or reusable artifacts, log strong ideas (`log-idea`), and `touch` the pulse timer.
