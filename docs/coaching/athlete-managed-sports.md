# Athlete-managed sports

Resilio prescribes running and can propose a local pool freestyle week. It
accounts for completed activities across sports.

For swim-specific technique, training, and evidence interpretation, see the
[pool freestyle reference](swimming/methodology.md). A coached pool week uses
the existing swim expectation as its planning budget when the athlete confirms
the two cover the same participation. The athlete chooses compatible pool days.
See the [pool planning procedure](swimming/planning.md).

Two authorities stay separate:

- synchronized completed activities are factual observed exposure;
- profile entries are athlete-confirmed expectations about future
  participation.

An athlete-managed sport has one participation pattern:

- `flexible_weekly` records only an expected session count. The athlete chooses
  every date, so the run planner must not invent one;
- `recurring_weekly` records durable weekdays and whether running on the same
  day is allowed. A prohibited same-day setting is a hard run-placement
  constraint.

Both patterns retain typical session duration, athlete-reported typical
intensity, active or paused state, and optional context. A single discriminated
priority says whether running, balanced training, or one active
athlete-managed sport wins when recovery evidence requires a tradeoff.

Macro and assessment plans contain run targets and empty
`running_workouts` skeletons. Each exact running-week proposal references an
immutable planning context and includes
one auditable consideration for every configured athlete-managed sport and
every non-running sport observed in that context. The consideration binds exact
recent activity IDs and records its effect on run volume, frequency, intensity,
day placement, recovery spacing, or explicitly no adjustment.

Changing a planning-relevant expectation or priority invalidates the active
plan through the coordinated profile/planning transaction. Pausing or removing
the sport named by an athlete-managed-sport-first priority first requires a
new valid priority; the profile never persists an impossible reference.
