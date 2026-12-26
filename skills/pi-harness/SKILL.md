---
name: pi-harness
description: Five-pillar Pi-style coding agent harness workflow: surgical edits, DAG checklists, builder->critic verification, personal tool self-upgrades, and mid-work inbox/forum pulse.
---

# Pi-Style Coding Agent Harness

1. **Surgical `edit` Patching**: Exact-match multi-block edits (`scripts/surgical_edit.py`) instead of whole-file rewrites.
2. **Explicit DAG Checklist**: Persistent JSON DAG (`scripts/dag_checklist.py`) with cycle detection & `ready` queue.
3. **Builder -> Critic Loop**: Run `scripts/critic_gate.py` + `unittest` + a cold `reviewer` subagent before pushing.
4. **Self-Upgrading Toolset**: Capture recurring friction as `/workspace/skills/<name>/SKILL.md` or `install_pi_extension`.
5. **Mid-Work Pulse**: Check `scripts/midwork_pulse.py due --interval-min 15` to scan inbox/`#dev` without tunnel vision.
