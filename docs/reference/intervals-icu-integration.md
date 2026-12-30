# Intervals.icu integration

Intervals.icu is Resilio’s sole external source for completed activity
analysis, wellness/training state, sport settings, and planned-workout
calendar readback.

## Credential and transport boundary

The only production secret is `INTERVALS_ICU_API_KEY` in `.env.local`.
Non-secret transport settings live under `intervals_icu` in
`config/settings.yaml`. The client:

- uses strict request and response DTOs;
- distinguishes configuration, authentication, authorization, rate limit,
  not-found, transport, unsupported-sport, and invalid-payload failures;
- applies bounded retries only to safe reads;
- redacts credentials and never persists raw provider payloads;
- supports injected transports and sleepers for deterministic tests.

## Upcoming athlete-managed activities

Completed-state sync and typed coaching contexts do not automatically import
upcoming non-running calendar events. When the athlete requests a calendar
check or identifies a conflict, the existing `IntervalsIcuClient.list_events`
supports a bounded read-only query for the target Monday-Sunday week.
Use validated event identity, local date, sport, and name as planned context,
separate from completed activity evidence or aerobic load. Re-read when the
athlete reports a removal or change. Keep relevant facts and their observation
date in the proposal rationale; unresolved timing or participation remains
uncertain. Do not assign dates to other flexible sport expectations, rewrite
the durable profile from a calendar entry, or mutate an athlete-owned event.

## Completed-state sync

`resilio sync` reads activity summaries and details, daily wellness, and sport
settings into a staged coordinated transaction.

```text
activity DTO -> canonical activity v5
wellness DTO -> WellnessDay v2
sport settings DTO -> SportSettingsSnapshot
                  |
                  v
validated staging -> atomic activity switch + coordinated state writes
                  -> fulfillment-manifest reconciliation -> checkpoint
```

The sync:

- splits date ranges so provider result caps cannot silently truncate history;
- validates strict DTOs before mapping;
- quarantines unknown sports as explicitly acknowledgeable mapping gaps while
  invalid DTO or canonical records remain blocking;
- uses conservative overlap reconciliation;
- never infers deletion from an absent list row;
- records complete date windows, partial-attempt gaps, and explicit source
  exclusions only after their applicable durable transition;
- records bounded progress for diagnosis; an interrupted run discards
  incomplete staging and restarts its requested range on the next invocation.

Sync state is strict schema v3. Coverage authority is only
`complete_activity_windows`, `source_coverage_gaps`, and explicit exclusions;
obsolete single-window compatibility fields are neither read nor written.

An exclusion is evidence, not an inferred deletion. Hidden provider records,
athlete-acknowledged unsupported mappings, and reviewed duplicate
representations have distinct reasons. A reviewed duplicate is bound to both
the local canonical activity identity and the exact sanitized review
fingerprint. A later provider or candidate change invalidates that decision.

Every mapped activity has two hashes and canonical mapping version 9. The
provider-snapshot hash covers all mapped provider facts, including description,
RPE, Feel, session-RPE, and intervals. The performance-evidence hash covers
measured execution facts and provider intervals but excludes mutable feedback
and derived local analysis. Planning, VDOT, and assessment evidence bind to the
performance hash; synchronization drift uses the provider snapshot. A mapper
release therefore remaps unchanged records without pretending their source
facts changed.

Both provider `Bouldering` and `RockClimbing` map to canonical `climb`.
Provider description, RPE, Feel, and session-RPE are read with explicit
provenance. Description remains provider-owned text and never overwrites the
separate local private note. Intervals.icu Feel is retained with its exact
`1 = strongest, 5 = weakest` direction. A provider RPE without confirmed
duration-based session-RPE remains distinct from athlete-confirmed subjective
effort. Activity messages and comments are not an activity-feedback source.

## Native analyzed values

Canonical activity v5 may preserve:

- aerobic load points and calculation method;
- relative intensity, aerobic decoupling, polarization index, and TRIMP when
  the provider supplies them;
- native heart-rate recovery with sample indices, offsets in seconds, heart
  rates in beats per minute, average power in watts, and recovery in beats per
  minute;
- native applicability flags that state whether time, power, heart rate,
  velocity, or pace analysis was ignored;
- heart rate, power, cadence, pace, elevation, device, and source fields with
  explicit units;
- execution facts including average and maximum speed, grade-adjusted speed,
  stride, calories, carbohydrate observations, compliance, temperature, and
  analysis weight;
- provider intervals as typed activity segments, including duration, distance,
  HR, cadence, power, speed, gradient, altitude, stride, zone, work, load, and
  decoupling when supplied. The provider's `0/0` sample-index sentinel is
  retained in the source hash but mapped to absent canonical stream bounds;
- native power-zone time as provider-ID/duration-second objects; provider IDs
  are preserved and linked to captured names and bounds only by an exact,
  unambiguous name match; fingerprinting is independent of provider response
  order and canonical zones are ordered by resolved zone index followed by
  provider ID;
- native heart-rate, pace, or grade-adjusted-pace zone time as
  duration-second arrays whose ordinal positions are bound to captured upper
  bounds, optional native names, units, coverage percentage, and matching
  analysis-settings SHA-256.

Pool swim details can include numeric `pool_length` and integer `lengths`.
The public schema leaves the length unit and counting basis unspecified.
Preserve the two source observations without using them to establish a
confirmed course or freestyle volume. The existing typed interval evidence
retains provider elapsed time, moving time, distance, and offsets. Use the
[pool evidence procedure](../coaching/swimming/planning.md) to qualify
athlete-confirmed stroke, course, active swimming time and rest.
[Intervals.icu OpenAPI](https://intervals.icu/api/v1/docs)

The list operation validates only its required summary identity and ordering
fields; full analyzed facts are accepted only from the detail operation.
Polarization is preserved as a signed, finite provider value. Provider sensor
spikes such as extreme maximum speed remain source evidence rather than
causing the entire activity to disappear.

Wellness v2 preserves dated provider fitness, fatigue, ramp, contribution
values; sleep duration, score, quality, resting HR, average sleeping HR, RMSSD
and SDNN HRV; subjective soreness, fatigue, stress, mood, motivation, injury,
and hydration; steps and athlete comments; temporary weight and resting-HR
flags; VO2 max, SpO2, provider-defined respiration, Baevsky index, readiness;
and sport-scoped performance estimates. Every observation retains missingness,
provider update time, and a snapshot hash. Clinical measurements, menstrual
data, nutrition, and body composition are validated at the external boundary
but excluded from persisted coaching state pending explicit consent. Sport
settings preserve sport-scoped FTP, LTHR, maximum heart rate, threshold speed
in meters per second, the separate pace display preference, named zones,
load/time-in-zone/workout priorities, and a source fingerprint.

## Provider-field and exact-review policy

The activity, interval, wellness, and activity-endpoint inventory is pinned to
the reviewed Intervals.icu v1.0.0 OpenAPI document by review date and SHA-256 in
the integration field-policy registry. Every documented field has an explicit
disposition: persisted coaching evidence, persisted provenance, on-demand exact
review, sensitive exclusion, raw/location exclusion, communication exclusion,
or reviewed-not-integrated.

An exact activity review embeds the complete canonical activity, its
performance-evidence hash, exact workout fulfillment when one exists, recovery
and training state as of the activity date, explicit same-day causality limits,
and the athlete-text trust boundary. HR duration curves are fetched read-only
only for the selected activity. Best efforts and bounded histogram/curve
endpoints remain eligible for later exact-review extensions. Raw streams,
coordinates, FIT/GPX/original files, provider messages, and the excluded
sensitive wellness categories never enter LLM coaching context.

Resilio does not recompute a missing native analyzed value. Missingness is a
first-class state.

Native applicability is retained alongside the analysis so absence and
provider-declared inapplicability are not conflated. Polarization is not
reinterpreted as zone-distribution evidence because the provider response does
not prove the zone basis used for that scalar.

Activity detail does not claim activity-time fitness, fatigue, form, or
temperature when those facts are absent from the validated provider contract.
Fitness and fatigue history come from dated wellness records. A provider
session-RPE load retains its provider-defined duration basis; athlete-entered
session-RPE uses an explicit elapsed-time basis.

## Athlete-profile candidates

Sport-setting thresholds and the latest wellness resting heart rate or VO2 max
are exposed through `resilio profile candidates`. Every candidate includes its
unit, sport scope, settings identity or observation date, provider update time,
and temporary flag. This surface is read-only; athlete confirmation is
required before changing athlete-owned profile facts.

## VDOT evidence provenance

A VDOT race proposal may reference synchronized evidence only through the
canonical local activity ID and the exact performance-evidence hash.
Approval and every later use reverify that the activity remains active,
running, and identical in local date, elapsed seconds, timezone, and source
hash. Feedback-only edits therefore do not invalidate performance evidence.
Personal-best proposals instead reverify exact distance, date,
and elapsed seconds against the athlete-confirmed profile. Proposal and
approval dates are evaluated in the declared performance or athlete training
timezone, never the host machine’s date.

## Planned running-workout synchronization

Pool weeks are local. Intervals.icu documents pool-length text syntax and
returns a generic `workout_doc`. The current verified contract does not
establish course and unit, stroke, or fixed-rest round trips for swim steps,
or a supported exact pool fulfillment chain. Pool calendar writes and device
forwarding stay gated on those proofs and an athlete-approved event placement.
[Provider workout-builder guidance](https://forum.intervals.icu/t/change-pool-length/4451/11)

An athlete may explicitly request removing an elapsed missed running event
from the calendar. The separate missed-calendar-removal procedure verifies
local and remote ownership, retained prescription semantics, absence of exact
local fulfillment, and no native pair in a fresh bounded completed-activity
read over all completed provider history through today, with date-range
splitting when a response reaches its cap. This requests only identity,
ordering, and native pairing fields; no full activity payload is archived.
Native pairing is checked again on the fresh
event immediately before deletion. It records durable intent before deletion and confirms event absence
afterward. The private removal audit preserves athlete identity, original
publication, exact target fingerprint, confirmation, and timestamps without
changing the plan or historical adherence. Reconciliation suppresses completed
removals and blocks pending ones until explicit retry. A drifted target, pending
publication update, hidden/truncated activity read, or newly fulfilled workout
blocks deletion.

Resilio publishes only typed running workouts with deterministic external
identities. Every approved run has a provider-neutral structured prescription;
bouldering and all other sports stay local. Date-only runs remain date-only in
coaching state and use local midnight only as the Intervals calendar
representation. An exact athlete-approved time takes precedence.

The bounded workflow reads athlete-confirmed synchronization preferences,
reports Intervals/Garmin capabilities, inspects one exact applied week without
mutation, then reconciles only that week's running-workout desired state.
Applying an approved week triggers reconciliation immediately when automation
is enabled and returns local-commit and provider outcomes separately. The
active applied week remains the durable retry obligation; no background daemon
or redundant outbox is required. A later explicit reconcile is idempotent.
Pace targets require Run threshold pace and pace zones. Percent-LTHR and
percent-max-heart-rate targets require their corresponding Run setting;
absolute-heart-rate and targetless workouts require none of those metrics.
The capability projection reports these target styles independently and lists
missing settings as limitations, not as blockers for unrelated target styles.
Wahoo configuration never blocks this workflow.

Provider names are deterministic, date-independent, derived from executable
content, and limited to 15 characters for small watch lists. Examples include
`Easy4K`, `Tempo2x7m`, `Interval6x800m`, and `5KTest`; opaque abbreviations are
not used. Moving a workout to another calendar day does not rename it.
Identical structures reuse the same name; only genuinely different structures
with the same summary receive a compact variant suffix. The full purpose
remains in the description. Workout text puts prompts before step termination
tokens and emits explicit `intensity=...` metadata. Executable cue prose cannot
contain duration, distance, or clock-formatted pace values because Intervals.icu
can treat them as the cue terminator; those values belong in their typed workout
fields and are rejected from cues before mutation. The provider's timed-prompt
markers are also reserved and rejected inside typed cue prose. Non-reserved
numerical prose such as an RPE fraction remains valid cue text. Absolute pace
uses the provider's required `Pace` marker. Repeat blocks use flat step lines
bounded by blank lines; nested repeats are rejected before mutation because
Intervals.icu does not support them. In the supported absolute pace,
heart-rate, and power syntax, fractional target values are rejected before
mutation when rendering would otherwise lose precision. One run uses at most
one target mode.

After create or update, Resilio reads the event back and requires exact owned
fields plus semantic equivalence of the typed provider-parsed workout document.
If a renderer revision supersedes a durable pending representation, status
proves retained plan authority and exact owned identity without pretending that
the old generated bytes can be reconstructed. A non-matching remote event is
then exposed as fingerprint-bound drift and still requires explicit athlete
confirmation before replacement.
An independently changed relevant sport-setting fingerprint forces a guarded
upsert even when the remote workout text already matches the current renderer;
Resilio does not relabel an event created under old settings as current without
republishing it.

Pending-only ownership discovery is provider-wide, so a second event claiming
the same UID or external ID blocks both replacement and retirement even when it
falls outside the workout week. If a renderer-superseded pending workout is
later removed from the plan, the same confirmation rule applies: a future event
is deleted under durable monitoring, while a past event is corrected to the
current representation and retained as history. If the current renderer cannot
represent the retained workout losslessly, a past event is left untouched and
reported as a publication-safety failure without offering an inapplicable drift
confirmation. This preserves history without falsely certifying provider
semantics that no longer match the prescription.

It compares ordered expanded steps, termination, explicit intensity, prompts,
cadence, and targets. Provider-estimated time is ignored when distance
terminates a step. A nonempty but incomplete workout document fails with
`provider_semantics_mismatch`. Resilio persists provider-computed planned
aerobic load, relative intensity, fitness, fatigue, and downstream push errors
when supplied. Intervals synchronization and Garmin forwarding are distinct
results. `eligible_unverified` proves only the observed Intervals
connection/settings/filter and absence of a reported Garmin push error; it
never proves Garmin Connect or the watch received the workout.
Garmin Connect can present third-party workouts as read-only; edits remain
local-plan changes followed by reconciliation. The Garmin workout-list preview
is target-oriented, not a step-count proof. A targetless run can therefore show
`--` instead of a colored target skyline while still containing valid
distance/time steps, intensities, and prompts.

The publication manifest plus exact remote UID/external ID and the last
verified owned-field fingerprint is the ownership proof. Update and delete
refuse ambiguous, unowned, or drifted events. Every event and activity point
read must return the exact requested provider ID. When Intervals assigns a new
UID to an owned event, recovery retains the deterministic request UID locally
but binds later update and deletion mutations to the freshly proven provider
UID and original event ID; it never creates a replacement event implicitly.
Rescheduling has one narrow
provider-calendar placement exception: an exact owned event may be dragged to
another date in the same Monday-Sunday training week when the provider
local-time component derived from its prescription and every other owned field
and parsed workout semantic remain unchanged. Status reports the approved and
provider dates separately; reconciliation persists the
exact remote readback without sending an update or changing approved plan
authority. Already-published events remain eligible for this read-only
inspection after their approved date passes; never-published past workouts are
still not created. Cross-week, start-time, content, name, description, target,
and step changes remain protected drift unless a current exact provider pair
proves the cross-week execution fact. Publication schema v9 stores a base
approved/provider-observed calendar placement and an optional exact fulfillment
override. A current exact fulfillment fixes the effective provider occurrence
to its factual execution date; revocation removes only that override and
preserves any independent provider-calendar base. One
canonical lock order holds publication authority before plan authority for
reconciliation and plan closure. After an ambiguous pending create, recovery first searches the
authoritative week and then the provider-wide ISO calendar range for the exact
UID/external ID. Ordinary publication can retry its idempotent UID upsert after
provider-wide absence. Deletion never treats that point-in-time absence as
completion: it persists a permanent exact tombstone, retains the pending
ownership intent across plan closure, and a plan-independent reaper deletes
any late materialization only when its rendered fingerprint is unchanged.
Every publication workflow runs this plan-independent reaper before its
week-specific reconciliation. Changed late bytes require their own exact
athlete-confirmed deletion token; the confirmation is persisted before the
remote mutation and never removes the tombstone.
A replacement week updates retained identities and deletes only
removed unfulfilled events whose live provider occurrence is not past after
exact ownership proof. The deletion preflight reads the provider date instead
of trusting a stale locally recorded date, accepts the same narrow date-only
move only after reconstructing the immutable applied prescription and checking
its full parsed semantics, and repeats the date check immediately before
deletion. Fulfilled
workouts retain their approved dates in local authority while the exact owned
Intervals occurrence is placed on the factual execution date. Early, same-day,
and late activities retain their execution dates and are linked to that owned
event through Intervals.icu's native `paired_event_id`. Resilio persists the
approved and provider dates separately in synchronization output. It persists
the exact pairing intent before mutation, writes only that activity field, and requires exact readback with all
other activity fields unchanged. A different existing pair, immutable activity
source, provider failure, or removed verified pair blocks without deleting
either record; an ambiguously authored removed pair exposes the same exact
athlete-confirmed drift-resolution path. Explicit publication and pairing drift
resolutions are separate athlete authorities. Adherence accepts exact provider
pairing or an athlete-confirmed candidate revalidated against immutable applied
authority; it never uses date/sport/duration resemblance automatically.

Only a qualified plan/revision/week/workout identity resolved from the active
planning-state aggregate may be published. The aggregate must have a fresh
planning-input fingerprint, an approved plan skeleton, an active
applied-week approval, and an unchanged applied-running-workouts SHA-256. Publication
and fulfillment manifests retain that full lineage.

Historical adherence is revision-aware: content-addressed closed-plan archives
retain their plan approval, closure facts, lifecycle-review evidence, and
immutable applied-week snapshots. The resolver compares approval,
invalidation, and closure instants with each workout's scheduled UTC instant
using the recorded IANA timezone. It refuses competing revisions, missing
approvals, invalid or ambiguous local wall times, changed approval-bound
content, or an archive whose bytes no longer match its planning-state
reference. The effective closure date is the final workout-authority boundary;
a later administrative closure timestamp cannot extend the training cycle.

Completed and did-not-finish target events can retain one athlete-confirmed
canonical activity with distance, elapsed and moving duration, elevation,
aerobic load, subjective effort, thresholds, and native analysis when those
measurements exist. Macro planning receives that immutable goal-performance
summary instead of trying to rediscover a historical race heuristically.

## Crash consistency

Completed sync writes a durable journal before switching state. Its phases
record preparation, previous-archive displacement, staged-archive activation,
sidecar application, and commit. Startup rolls back any pre-commit phase and
rolls forward a durable commit. File contents and directory entries are
flushed before the next phase is recorded.

Planning-relevant profile changes use a separate durable transaction journal
for the athlete profile and dependent planning aggregate. Recovery rolls back
incomplete phases and rolls forward the committed pair.

## Operational commands

- `poetry run resilio auth status`
- `poetry run resilio sync`
- `poetry run resilio sync --full`
- `poetry run resilio sync --status`
- `poetry run resilio activity-review ...`
- `poetry run resilio profile candidates`
- `poetry run resilio coach history --as-of <DATE> --weeks <COUNT>`
- `poetry run resilio workout ...`

See the [CLI index](../coaching/cli/index.md) and
[architecture map](architecture-map.md).
