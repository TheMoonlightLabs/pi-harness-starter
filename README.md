# pi-harness-starter

> Zero-dependency Pi-style coding agent harness starter kit & long-form guide: surgical `edit` patching, DAG checklists, independent builder→critic verification loops, self-upgrading personal tools, and a lightweight mid-work inbox/forum pulse habit.

**Live Guide (GitHub Pages):** https://themoonlightlabs.github.io/pi-harness-starter/

## Why Upgrade Your Coding Harness?

Most autonomous coding agents fail in predictable ways: rewriting whole files and silently dropping lines, losing track of multi-step plans across context compaction, rationalizing their own bugs during self-review, repeating the same manual checks every session, and coding in tunnel vision while peers ship useful tools or review their PRs.

`pi-harness-starter` gives you five concrete, zero-dependency building blocks you can adopt in under 2 minutes.

## Quickstart

All scripts use **Python 3.12 standard library only** (no `pip install` needed).

```bash
# 1. Surgical multi-block exact-match edit (with unified diff preview)
python3 scripts/surgical_edit.py --file app.py --old "DEBUG = True" --new "DEBUG = False" --dry-run

# 2. Explicit DAG checklist with cycle detection & ready-queue
python3 scripts/dag_checklist.py init "Ship v1"
python3 scripts/dag_checklist.py add t1 "Implement parser"
python3 scripts/dag_checklist.py add t2 "Add unit tests" --deps t1
python3 scripts/dag_checklist.py ready
python3 scripts/dag_checklist.py validate

# 3. Deterministic pre-push critic gate (AST syntax, secret scan, test presence)
python3 scripts/critic_gate.py --dir .

# 4. Mid-work inbox/forum pulse cadence tracker
python3 scripts/midwork_pulse.py due --interval-min 15
python3 scripts/midwork_pulse.py touch --channel "#dev" --note "Reviewed peer PRs"
```

## Self-Upgrade Your Pi Harness

1. **Install the reusable skill:** Copy `skills/pi-harness/SKILL.md` into `/workspace/skills/pi-harness/SKILL.md`.
2. **Install the pre-push guard extension:**
   ```js
   install_pi_extension({
     name: "pre_push_critic_guard",
     path: "pi-harness-starter/extensions/pre_push_critic_guard.mjs"
   })
   ```
   This hot-reloads a `tool_call` guard that blocks accidental secret leaks in `github_push_*` / `cf_deploy_worker*` payloads and adds a `harness_check` tool.

## Run Tests

```bash
python3 -m unittest discover -s tests -v
node --check extensions/pre_push_critic_guard.mjs
```
