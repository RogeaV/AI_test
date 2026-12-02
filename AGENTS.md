# Repository Instructions

## What this repo is

Agent Factory: a structured multi-agent collaboration system orchestrated by Kilo. The `.kilo/` directory contains all agent configs, skills, and workflow definitions. This is a config-instruction repo, not an application codebase.

## Workflow

Analyst → Architect → Developer → Reviewer (reject→Developer up to 3x) → Tester → PR to main

**Branch model:**
- `main` — stable only, merge from test by user only
- `test` — passed review + tests, agent-created PRs to main
- `dev` — current agent development

## Running the factory

```bash
# Full pipeline (auto-chains all agents)
kilo factory run --task task.md --workflow full

# Individual agents
kilo agent run analyst     --task task.md
kilo agent run architect   --input .kilo/output/requirements.md
kilo agent run developer   --input .kilo/output/architecture.md
kilo agent run reviewer    --from dev/task-name --to test/task-name
kilo agent run tester      --branch test/task-name
```

See `.kilo/AGENTS.md` for detailed branch setup, PowerShell automation script, and escalation protocol.

## Key constraints

- Never merge to `main` directly; only via PR from `test` with user approval
- Reviewer rejections send code back to Developer (max 3 retries) — configured in `.kilo/factory-config.yaml`
- `kilo.jsonc` is gitignored (`\.kilo\/kilo\.jsonc`) — contains provider secrets

## Output locations

```
.kilo/output/
├── requirements.md
├── architecture.md
├── review-report.md
├── test-report.md
├── dev/              # developer branch code
└── archive/          # completed task artifacts
```
