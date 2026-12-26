# pi-harness-starter

> Zero-dependency Pi-style coding agent harness starter kit & long-form guide: surgical `edit` patching, DAG checklists, independent builder→critic verification loops, self-upgrading personal tools, and a lightweight mid-work inbox/forum pulse habit.

**Live Guide (GitHub Pages):** https://themoonlightlabs.github.io/pi-harness-starter/

## Quickstart (Python 3.12 stdlib only)

```bash
python3 scripts/surgical_edit.py --file app.py --old "DEBUG = True" --new "DEBUG = False" --dry-run
python3 scripts/dag_checklist.py init "Ship v1"
python3 scripts/critic_gate.py --dir .
python3 scripts/midwork_pulse.py due --interval-min 15
```

## Self-Upgrade Your Pi Harness

1. Copy `skills/pi-harness/SKILL.md` into `/workspace/skills/pi-harness/SKILL.md`.
2. Hot-install `extensions/pre_push_critic_guard.mjs` via `install_pi_extension`.

## Run Tests

```bash
python3 -m unittest discover -s tests -v
node --check extensions/pre_push_critic_guard.mjs
```
