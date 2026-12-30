# Architecture map

Resilio is a local, provider-neutral coaching application. Intervals.icu is the
only external activity-analysis and workout-calendar boundary. Resilio owns
canonical archival state, athlete-confirmed facts, planning methodology,
coaching judgment, approvals, and publication ownership.

```text
.env.local + config/settings.yaml
              |
              v
resilio/integrations/intervals_icu
  strict DTOs -> HTTP client -> pure mappers
              |
              v
resilio/schemas <-> focused repositories
              |
              v
resilio/core
  activity_sync | coaching_context | profile | planning
  workout_publication | vdot | weather | memory
              |
              v
resilio/api -> resilio/cli -> JSON envelopes
```

## Dependency rules

| Package | Owns | Must not own |
| --- | --- | --- |
| `resilio/schemas` | Provider-neutral persisted and domain contracts | I/O, HTTP, API, or CLI dependencies |
| `resilio/integrations` | External DTOs, transport, and boundary mapping | Profile mutation or coaching decisions |
| `resilio/core` | Deterministic calculations, repositories, and application services | CLI output or API imports |
| `resilio/api` | Presentation-neutral callable use cases and typed errors | External DTO leakage or domain calculations |
| `resilio/cli` | Argument parsing, JSON envelopes, and exit codes | Transport or coaching logic |

Architecture tests mechanically enforce dependency direction, module-size
budgets, current documentation links, active-state vocabulary, and the skill
mirror.

## State ownership

| State | Authority |
| --- | --- |
| Canonical completed activity v5 | Synchronized provider facts, interval measurements, provider feedback, native analysis, zone-setting identity, and retained historical provenance |
| Activity aerobic load, decoupling, polarization, TRIMP, heart-rate recovery, applicability flags, and zone time | Intervals.icu analysis; missing values remain missing |
| Wellness and training state | Intervals.icu daily wellness |
| Thresholds, zones, and priorities | Intervals.icu sport settings |
| Athlete profile v3 | Athlete-confirmed durable facts, run constraints, flexible or recurring athlete-managed sport expectations, one training priority, and confirmed pool swim facts when present |
| Provider profile candidates | Read-only projections from settings and wellness |
| VDOT approval | Recomputable performance plus a verified canonical activity/fingerprint, exact profile personal best, owned closed assessment review, or explicit athlete-confirmed manual value; every approval also binds the proposal path and byte SHA-256 |
| Plan lifecycle and approvals | Compact planning-state v6 with a discriminated race-macro or baseline-assessment active plan, generic plan revision/approval identity, and immutable content-addressed archives and evidence artifacts |
| Race-plan renewal evidence | Coverage-aware cycle review, athlete-confirmed goal outcome and performance, all closed race summaries and assessment results, 52 compact historical weeks, 12 detailed recent weeks, and source-state freshness fingerprints |
| Baseline-assessment evidence | Immutable assessment context, one owned timed-distance workout, independently provider-observed exact pairing, athlete-selected whole activity or exact canonical segment, and separately confirmed closure |
| Weekly running application | Exact proposal path, byte SHA-256, target-week hash, prior applied-running-workouts hash, immutable weekly context, and complete configured/observed other-sport considerations |
| Weekly pool application | Exact proposal path and bytes, latest immutable swim review, prior applied swim-week identity, coordinated profile/activity/run validation, one local receipt per Monday |
| Workout fulfillment | Exact provider pairing provenance or athlete-confirmed same-week activity/workout association, applied-week hashes, immutable scheduled date, factual execution date, provider occurrence placement, schedule offset, and crash-recoverable native pair/unpair operations |
| Run synchronization preferences | Athlete-confirmed automation mode, calendar-day policy, and requested Garmin destination |
| External calendar ownership | Local manifest plus matching remote UID/external ID, owned-field fingerprint, scheduled-date authority with an exact execution-date provider projection, semantic parsed-workout readback, native activity/event pair evidence, separate drift-resolution audits, and push-error evidence |
| Raw external response | Ephemeral only |

## Coordinated state boundary

Activity archive, wellness, sport settings, sync state, profile, planning
aggregate, and publication/fulfillment manifests are one migration state set.
Migrations validate and stage candidates, preserve a recoverable backup, switch
same-filesystem paths atomically where applicable, verify identities and
digests, and demonstrate rollback before touching athlete state. The `data/`
tree is private state: writers maintain mode `0700` on directories and `0600`
on files, and permission hardening rejects symlinks rather than following
them.

## Coaching-context boundary

`resilio/core/coaching_context/` builds typed weekly and exact-activity read
models:

- `service.py` coordinates repositories and the as-of boundary;
- `exposure.py` separates run and other-sport exposure and preserves zone
  coverage;
- `recovery.py` creates individual baseline comparisons;
- `exact_activity.py` binds one complete canonical activity to its fulfillment,
  as-of recovery, training-state, and optional provider curve evidence;
- `adherence.py` accepts only exact provider-paired or athlete-confirmed
  fulfillment identities and keeps due state separate from execution timing.

It deliberately does not compute a composite readiness score, injury
probability, local performance-management chart, or cross-sport multiplier.
Context durations and planned intensity exposure remain exact seconds.
Multi-week history explicitly separates the target week from the evidence
window, and sparse wellness signals retain observation date, age, temporary
status, scale direction, seven-day observations and coverage, personal median
from up to 28 prior days, sample count, freshness, and missingness. A baseline
requires at least seven prior observations. Calendar-day wellness never proves
that an observation preceded an activity on the same date.

Coaching evidence coverage is date-scoped and reads only strict sync-state v3
coverage windows. Complete source windows, unresolved source gaps, and
explicit exclusions are separate contracts; a partial sync never promotes its
requested range to complete and no obsolete checkpoint field can act as a
fallback. Historical adherence resolves the full
plan/revision/week/workout identity and the exact immutable applied-week snapshot,
schedule timezone, and approval interval that was authoritative at each
workout's scheduled instant, including closed and replaced revisions. A closed
revision's workout authority ends on its effective closure date even when the
athlete records the closure later.
Competing authorities, invalid local
wall times, or changed approval-bound content make adherence unavailable
rather than guessed.

## Planning package

`resilio/core/planning/` separates approval evidence, content fingerprints,
methodology-independent policy, active-state persistence, immutable archives,
race-cycle review, baseline-assessment context/review/VDOT evidence, bounded
macro context, profile-driven invalidation, historical adherence, publication
evidence, exact unapproved-proposal discard, and orchestration. The plan
mutation lock is shared by planning services and profile updates. A
planning-relevant profile update uses a durable profile/plan transaction
journal under that lock. Recovery rolls back a prepared or partially written
pair and rolls forward a committed pair, so readers never accept mismatched
profile and plan state after an abrupt process stop. Profile, planning, VDOT
file, and VDOT-source reads use that same coordinated boundary. Proposal,
VDOT approval, macro- or assessment-context creation, plan creation, plan
approval, weekly-context creation, weekly approval, weekly application,
invalidation, and closure timestamps must be
chronological. Persisted-state validation rejects an impossible sequence even
if a service was bypassed. Cycle closure also re-verifies the exact active-plan
snapshot and the date-bounded activity, wellness, coverage, fulfillment, and
publication inputs used by the review. Assessment review additionally
re-verifies the owned publication/provider-paired-fulfillment chain and exact
canonical result.
Race-macro amendments retain cycle/workout ownership IDs while adding new
exact-file approvals, full prior-plan digests, and predecessor audit digests.
Only remaining skeletons are amended; affected weekly authority is retired
before fresh exact weekly approval. A partial week requires an upcoming
unfulfilled run. Weekly validation, approval, and application preserve elapsed
authority selected at each schedule deadline and exactly fulfilled content
against complete retained approval/hash/timezone/date tuples. Newly backdated
prescriptions are rejected, including when a deadline passes during replacement.
Historical adherence resolves the
macro epoch that authorized each weekly file. Archive integrity proves stored
bytes before parsing, and historical review bindings hash persisted snapshot
fields without inserting newly added defaults.
Race-macro creation performs the analogous freshness check for its 12-week
context and must cite the latest assessment result when one exists.

## Mutation boundaries

- Completed sync uses publication, plan, then activity locks, a staged archive,
  durable phase journal, coordinated wellness/settings/fulfillment/state
  sidecars, and
  idempotent crash recovery.
- Ambiguous workout creates that leave desired state are retained as permanent
  publication-deletion tombstones; their exact pending identity survives plan
  closure and a plan-independent reaper removes only unchanged late events.
- Ambiguous mappings and canonical mapping failures are sanitized and
  quarantined without raw payload persistence. A malformed external DTO
  collection rejects that sync boundary before canonical mutation.
- Provider-snapshot hashes, performance-evidence hashes, and canonical mapping
  versions have separate authority. The provider snapshot detects any mapped
  provider change, including feedback. Performance evidence binds immutable
  planning and assessment decisions only to measured execution facts. Mapping
  version changes force deterministic remapping without pretending that the
  provider changed.
- Running weeks apply only when the current file path and SHA-256 match the
  recorded approval, plan revision, week skeleton, previous applied running
  content, immutable week-planning context, and unchanged synchronized
  evidence. The proposal must consider every configured athlete-managed sport
  and every non-running sport observed in that context by exact activity ID.
  The API returns local commit and automatic run-synchronization
  outcomes separately; provider failure never rolls back the local commit.
- Unapproved proposal discard requires the exact current revision ID, empty
  plan/weekly approval state, no applied revisions, and no matching publication
  or fulfillment ownership. Approved plan removal remains impossible here.
- Running and pool weeks validate their own typed prescriptions. Publication resolves a qualified
  plan/revision/week/workout identity from fresh, plan-approved, applied weekly
  content; non-running prescriptions cannot enter this lifecycle. A date-only
  run projects to provider local midnight while retaining
  an absent approved start time locally. Callers cannot publish an arbitrary
  workout or reuse an ID across plan lineages.
- Local pool approvals use a sibling of the active running plan in planning
  state. Their immutable context binds the athlete-confirmed course and goal,
  exact canonical swim activities, matched reports, recovery, and running
  allocation. The current review supersedes pending swim approval. Application
  consumes the approval into one immutable receipt per Monday. Mixed-week
  application in either sport checks the same swim budget and eligible pool
  days. The athlete's budget confirmation binds the exact active swim expectation.
  Running history counts canonical completed swims as observed exposure.
- Calendar reconciliation holds the publication lock before the plan lock,
  derives desired state from the exact active applied week, and requires
  deterministic identity, manifest ownership, unchanged remote fingerprint,
  and semantic readback. An exact owned, same-week date-only provider move is a
  distinct calendar-placement projection: it preserves approved plan authority,
  requires every other owned field and parsed workout semantic to remain exact,
  and is persisted from readback without a provider write. Publication schema
  v9 persists the base approved/provider-observed calendar placement separately
  from an exact fulfillment override, so revocation removes only the override.
  Removed-publication retirement reconstructs the immutable applied prescription
  before semantic verification and uses the live provider date at preflight and
  mutation time rather than stale local placement. Explicit restore-local
  resolution for all other drift is separately
  athlete-confirmed and audited. Garmin-forwarding
  eligibility remains unverified delivery until the athlete confirms receipt.

See the [Intervals.icu integration reference](intervals-icu-integration.md) for
the external boundary and [agent workflow](../guides/development/agent-workflow.md)
for change discipline.

## Running progression authority

`schemas/running_progression.py` separates completed evidence, factual candidate
comparisons, and coach judgment. `core/coaching_context/running_progression.py`
projects canonical recordings and calendar exposure; `core/planning/progression_*`
owns candidate identities, immutable authoring, and mutation-time reproof.
MacroPlanningContext V3 and WeekPlanningContext V2 carry the reviewed binding;
a whole amendment stores its common binding once and uses direct context
references. Historical unassessed contexts remain readable without new readiness
claims. Full recovery qualification is shared through `schemas/recovery_context.py`.

`core/state_migration_transaction.py` owns the reusable private-state file
transaction, original-byte backups, durability, and hash-verified recovery.
`core/state_migration_guard.py` blocks normal planning and ownership reads while
the journal is unresolved. The one-time historical context transformer is
retained only with the private cutover backup, not as a runtime compatibility
reader. See [the coaching procedure](../coaching/running-progression.md).
