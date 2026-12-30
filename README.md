# Resilio

Resilio is a local AI-assisted running coach for multi-sport athletes. It
imports completed activities through Intervals.icu, preserves
provider-computed training state locally, builds signal-first coaching
context, and can publish owned running workouts back to the external calendar.

Open this repository in Claude Code or Codex and tell the assistant what sport
you want to train for. Running onboarding can guide account setup, activity
sync, profile setup, and planning. For adult pool freestyle the assistant
helps you choose a starting point and interpret swims, and you manage your
swimming schedule. [Pool freestyle guide](docs/coaching/swimming/methodology.md)

## Local software setup

```bash
poetry install
poetry run resilio init
```

## Connect Intervals.icu to import activities

Add the personal Intervals.icu API key to the permission-restricted
`.env.local` created by `resilio init`:

```text
INTERVALS_ICU_API_KEY=your-personal-api-key
```

Then validate and import:

```bash
poetry run resilio auth status
poetry run resilio sync
poetry run resilio profile candidates
poetry run resilio status
```

Garmin, Wahoo, climbing, bouldering, yoga, strength, and other recorded or
manual activities should flow into Intervals.icu first. Resilio retains its
canonical local history and remains authoritative for athlete-confirmed facts,
methodology-guided coaching, plans, and approvals. Missing provider analysis
is never silently reconstructed.

Free Intervals.icu accounts should be opened at least once every 90 days so
the account does not become dormant and stop processing new files.

## Development

```bash
poetry run pytest
poetry run mypy resilio
poetry run ruff check resilio tests
```

Start with [AGENTS.md](AGENTS.md) and the
[documentation index](docs/index.md). The architecture is summarized in
[docs/reference/architecture-map.md](docs/reference/architecture-map.md).

Skills are authored in `.agents/skills`; `.claude/skills` is a mechanically
validated discovery mirror.

## License

MIT
