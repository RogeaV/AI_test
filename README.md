# Agent Factory — Multi-Agent Collaboration System

A structured agent factory system with 5 specialized agents orchestrated in a workflow chain: Analyst → Architect → Developer → Reviewer → Tester.

> *"What I cannot create, I do not understand" — Richard Feynman.*

## Architecture

```
User → [Analyst] → [Architect] → [Developer] → [Reviewer] → [Tester]
                                ↑              ↓
                                ←←← (reject if needed, max 3x)
```

### Agents

| Agent | Role | Output |
|-------|------|--------|
| **Analyst** | Receives raw task, produces structured requirements | `requirements.md` |
| **Architect** | Designs architecture and tech stack from requirements | `architecture.md` |
| **Developer** | Implements the solution following the architecture | Source code in `dev/` |
| **Reviewer** | Reviews code for quality, security, correctness | `review-report.md` |
| **Tester** | Creates and runs automated tests | `test-report.md` |

Each agent has a configuration (`config.yaml`), working rules (`rules/main.md`), and specialized skills. Agents communicate via structured messages and escalate critical questions to the user when needed.

## Directory Structure

```
.kilo/
├── factory-config.yaml       # Workflow orchestration config
├── kilo.jsonc                # Kilo configuration (MCP, providers)
├── AGENTS.md                 # Launch instructions & workflow guide
├── agents/
│   ├── analyst/              # Analysis phase: requirements, scope, risks
│   │   ├── config.yaml
│   │   └── rules/main.md
│   ├── architect/            # Design phase: architecture, tech selection
│   │   ├── config.yaml
│   │   └── rules/main.md
│   ├── developer/            # Implementation phase: code writing
│   │   ├── config.yaml
│   │   └── rules/main.md
│   ├── reviewer/             # Quality assurance: code review, security
│   │   ├── config.yaml
│   │   └── rules/main.md
│   └── tester/               # Testing phase: unit, integration, E2E
│       ├── config.yaml
│       └── rules/main.md
└── skills/
    ├── shared/               # Cross-cutting skills used by multiple agents
    │   ├── system-design.md        # Architectural patterns (layered, hexagonal, clean)
    │   ├── design-patterns.md      # GoF patterns: creational, structural, behavioral
    │   ├── code-writing.md         # Clean code rules, naming conventions
    │   ├── static-analysis.md      # Code smells, type safety, anti-pattern detection
    │   ├── requirement-analysis.md # MoSCoW prioritization, acceptance criteria
    │   ├── test-coverage.md        # Line/branch/function/statement coverage targets
    │   └── test-automation.md      # Test pyramid, framework selection, patterns
    ├── analyst/              # Requirement analysis skills
    │   ├── stakeholder-mapping.md     # Stakeholder categorization & influence matrix
    │   ├── scope-definition.md        # In-scope/out-of-scope, assumptions, constraints
    │   └── risk-assessment.md         # Risk scoring, mitigation strategies
    ├── architect/            # Design skills
    │   ├── tech-selection.md       # Weighted decision framework for technology choices
    │   ├── performance-planning.md # Caching strategies, scalability targets
    │   ├── data-modeling.md        # Entity design, relationships, storage selection
    │   └── api-design.md           # REST conventions, response/error formats
    ├── developer/            # Implementation skills
    │   ├── code-structure.md   # Layered & feature-based architecture layouts
    │   ├── error-handling.md   # Try-catch, Result pattern, retry with backoff
    │   └── logging.md          # Log levels, structured format, best practices
    ├── reviewer/             # Review skills
    │   ├── code-review.md      # Six-category review checklist with severity levels
    │   └── security-audit.md   # OWASP Top 10 checklist & remediation priority
    └── tester/               # Testing skills
        ├── unit-testing.md         # Unit test design, AAA pattern
        ├── integration-testing.md  # Integration test strategies
        ├── mocking-stubbing.md     # Mocking frameworks, stub patterns
        └── e2e-testing.md          # End-to-end test design & execution
```

## Quick Start

### Run the full pipeline

```bash
kilo factory run --task task.md --workflow full
# Automatically chains: analyst → architect → developer → reviewer → tester → PR to main
```

### Run agents individually

```bash
# 1. Analyst — analyze task
kilo agent run analyst --task task.md

# 2. Architect — design from requirements
kilo agent run architect --input .kilo/output/requirements.md

# 3. Developer — implement architecture
kilo agent run developer --input .kilo/output/architecture.md --branch dev/task-name

# 4. Reviewer — check code quality
kilo agent run reviewer --from dev/task-name --to test/task-name

# 5. Tester — run tests
kilo agent run tester --input review-pass --branch test/task-name
```

### Agent Manager (GUI)

1. Open Kilo/TUI → Agent Manager
2. Click **New Worktree** for task isolation
3. Set `baseBranch: dev`
4. Select agents in workflow order

## Workflow Model

| Branch | Purpose | Who pushes |
|--------|---------|------------|
| `main` | Stable code, merge from test only | User only |
| `test` | Passed review + tests | Agent (auto) |
| `dev` | Current agent development | Agent (auto) |

## Output Structure

```
.kilo/output/
├── requirements.md          # Analyst output
├── architecture.md          # Architect output
├── dev/                     # Developer code in dev branch
│   └── task-{{name}}/
│       ├── src/
│       ├── tests/
│       └── README.md
├── review-report.md         # Reviewer report
├── test-report.md           # Tester report
└── archive/                 # Archived completed tasks
    └── task-{{name}}/
        ├── all-artifacts.md
        └── merge-commit-hash.txt
```

## Skills Inventory

### Shared Skills (7)

| Skill | Description | Used By |
|-------|-------------|---------|
| `system-design.md` | Architectural patterns & component design | architect, developer |
| `design-patterns.md` | GoF creational, structural, behavioral patterns | architect, developer |
| `code-writing.md` | Clean code rules, naming conventions, organization | developer, architect |
| `static-analysis.md` | Code smells, type safety, anti-pattern detection | reviewer, tester |
| `requirement-analysis.md` | MoSCoW prioritization, acceptance criteria | analyst, architect |
| `test-coverage.md` | Line/branch/function/statement coverage targets | tester |
| `test-automation.md` | Test pyramid, framework selection, patterns | tester |

### Per-Agent Skills

| Agent | Skills |
|-------|--------|
| **Analyst** | stakeholder-mapping, scope-definition, risk-assessment |
| **Architect** | tech-selection, performance-planning, data-modeling, api-design |
| **Developer** | code-structure, error-handling, logging |
| **Reviewer** | code-review, security-audit (OWASP Top 10) |
| **Tester** | unit-testing, integration-testing, mocking-stubbing, e2e-testing |

## Configuration

- `factory-config.yaml` — Agent workflow orchestration: chain order, retry limits, escalation protocol
- `kilo.jsonc` — Kilo provider/MCP configuration

See `.kilo/AGENTS.md` for detailed instructions on repository setup, branch management, PowerShell automation script, and escalation format.
