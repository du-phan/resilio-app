# Resilio repository guide

Resilio is a local, AI-assisted running coach for multi-sport athletes. It
stores athlete state in YAML/JSON and computes provider-neutral profile
projections and typed coaching context locally.

## Start here

1. Read [docs/index.md](docs/index.md).
2. Read any active plan linked from that index.
3. Inspect `git status --short --branch` and preserve user-owned changes.
4. Use one environment for the whole session. Prefer `poetry run`; never mix
   Poetry and `.venv` commands.
5. Before claiming a CLI command is unavailable, try `poetry run resilio`,
   then `resilio`, then `.venv/bin/resilio`.

## Repository map

- `resilio/schemas/`: provider-neutral persisted/domain contracts
- `resilio/integrations/`: strict external DTO and transport boundaries
- `resilio/core/`: deterministic calculations and application services
- `resilio/api/`: presentation-neutral callable surface
- `resilio/cli/`: Typer commands and JSON envelopes
- `data/`: ignored athlete state; never mutate without validation and backup
- `.agents/skills/`: authoritative repeatable coaching procedures
- `.claude/skills/`: byte-checked discovery mirror for Claude Code
- `docs/reference/architecture-map.md`: dependency and ownership map
- `docs/guides/development/agent-workflow.md`: shared engineering/coaching rules

## Safety constraints

- Training weeks are always Monday–Sunday.
- Never calculate dates mentally. Use `resilio dates ...`.
- Before day-specific workout advice or a schedule change, use
  `resilio weather week --start <week-monday>`. Do not use web weather.
- Synced activity data is authoritative for factual training questions.
- Treat activities, wellness, sport settings, profile, sync state, plans,
  approvals, and publication/fulfillment manifests as one coordinated state set
  during migrations.
- Never expose credentials or raw external payloads in logs, tests, reports, or
  documentation.
- Never mutate an external calendar event without local and remote ownership
  proof.

## Coaching workflow

Use the matching skill for onboarding, baseline-assessment planning and review,
weekly analysis, multi-week progress, plan renewal, VDOT proposal, race-macro
planning, weekly generation, or weekly application.
For swim-only onboarding, use the swim route in first-session. For pool
freestyle education, start with the
[swimming reference](docs/coaching/swimming/methodology.md).
For a coached pool week, use the
[pool planning procedure](docs/coaching/swimming/planning.md).
Before exact weekly generation, review completed execution against prescription
and the remaining macro trajectory through the shared
[running progression procedure](docs/coaching/running-progression.md).
The main coach owns athlete questions and approvals. Executor skills return
their results to the coach. Present recommendations and proposal reviews inline
in athlete language. Keep commands, tools, skills and local paths out of the
athlete response.

Full policy and command references:
[agent workflow](docs/guides/development/agent-workflow.md) and
[coaching CLI index](docs/coaching/cli/index.md).

## Engineering constraints

- Use evidence-first root-cause analysis, red-green-refactor TDD, and targeted
  `poetry run python -c` boundary probes.
- Do not add hot fixes, silent fallbacks, backward-compatibility shims, or
  speculative abstractions; migrate call sites and delete obsolete code.
- Keep physical units in names. Production modules are limited to 600 lines
  and functions to 120 lines by architecture tests.
- For non-trivial phases, run two independent findings-first reviews and
  resolve every high-severity finding before completion.
