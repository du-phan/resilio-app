# Coaching CLI

`poetry run resilio --help` and each command’s `--help` output are the option
authority. Commands return JSON envelopes.

## Setup and synchronized state

- `resilio init` — initialize configuration and local state directories.
- `resilio auth status` — validate Intervals.icu account access.
- `resilio sync [--full] [--confirm-deletions]` — coordinated completed-state
  import and reconciliation.
- `resilio sync --status` — inspect lock, progress, and checkpoint state.
- `resilio status` — current synchronized coaching context.
- `resilio activity list|search` — inspect canonical completed activities;
  list output includes exact elapsed seconds, activity timezone, canonical
  identity, provider-snapshot hash, performance-evidence hash, provider
  description, and the separately owned private note.
- `resilio activity evidence <LOCAL_ID> [--include-provider-hr-curve]` — build
  the bounded exact-activity coaching packet; the optional curve is read-only
  and raw streams, coordinates, messages, and sensitive wellness are excluded.
- `resilio activity-review ...` — review conservative match, quarantine, and
  deletion candidates.
- `resilio migrate evidence-v5 [--apply]` — dry-run or apply the one-shot,
  backed-up activity-v5/wellness-v2 coordinated state cutover.
- `resilio migrate recover-state` — recover only the exact pending private-state
  transaction, checking backup hashes under publication, plan, and activity
  locks. Prepared transactions roll back; committed transactions are verified.

## Typed coaching context

- `resilio coach context --week-start <MONDAY> --as-of <DATE>` — activities,
  separate run/other-sport exposure, exact adherence, source-zone evidence,
  training state, signal-first recovery, and coverage.
- `resilio coach history --as-of <DATE> --weeks <COUNT>` — typed multi-week
  evidence with explicit target-week and evidence-window boundaries.
- `resilio coach create-planning-context --week <NUMBER> --evidence-as-of
  <DATE> --history-weeks <COUNT>` — persist the approved future run-plan
  skeleton plus date-bounded history as immutable weekly-proposal evidence.
- `resilio today [--date <DATE>]` — date-scoped planned and completed facts.
- `resilio week` — current weekly facts.
- `resilio dates ...` — authoritative date calculations.
- `resilio weather week --start <MONDAY>` — Monday-Sunday planning weather.

## Athlete-owned facts

- `resilio profile create|get|set` — strict athlete profile v3; create requires
  the IANA training timezone used to resolve scheduled local times.
- `resilio profile candidates [--as-of-date <DATE>]` — read-only provider
  threshold heart-rate, threshold-speed, power, and VO2-max candidates with
  provenance and explicit units.
- `resilio profile set-personal-best` — exact distance, elapsed time, and date.
- `resilio profile set-flexible-sport|set-recurring-sport` — athlete-managed
  future sport expectations without coach-owned sessions.
- `resilio profile set-training-priority` — running-first, balanced, or one
  active athlete-managed sport first.
- `resilio profile remove-athlete-managed-sport|pause-sport|resume-sport` —
  maintain athlete-managed participation context.
- `resilio goal ...` — athlete goal.
- `resilio memory ...` — athlete-confirmed durable context.
- `resilio vdot calculate|predict|estimate-current` — athlete-local
  race-performance equivalence; dated calculations require an explicit
  `--as-of-date`, with no training-pace, easy-pace, or provider-VO2 inference.

## Planning and approvals

- `resilio plan assess-progression --kind macro|amendment|week --file <JSON>` —
  read-only complete-candidate comparisons with recent completed running,
  separate duration measurements, recovery qualifications, and coverage.
- `resilio plan bind-progression-review --kind macro|amendment|week --file <JSON>
  --review-file <REVIEW_JSON> --out <FINAL_JSON>` — reprove facts and bind the
  coach's typed review into new immutable proposal bytes. Exact weeks require
  supported `proceed` decisions. Validate and approve only the final output.
  See [running progression review](../running-progression.md).
- `resilio plan show|status|week|next-unpopulated` — current plan reads.
- `resilio plan create-assessment-context|template-assessment|create-assessment`
  — immutable evidence gate and short return-to-running skeleton with one
  athlete-approved benchmark intent and optional typed temporary scheduling
  constraints; no VDOT or race methodology is required. Context creation
  accepts `--constraints-file` for those cycle-specific date ranges.
- `resilio plan discard-unapproved --plan-revision <ID>` — remove only the
  exact unapproved, unapplied proposal after proving it has no publication or
  fulfillment ownership; approved cycles cannot be discarded.
- `resilio plan validate-amendment --file <JSON>` — validate exact remaining
  race-macro skeletons against the current active-state digest and fresh
  planning context for each changed week; returns the file SHA-256 and affected
  future workout weeks.
- `resilio plan apply-amendment --file <JSON> --sha256 <SHA>
  --athlete-confirmation <TEXT>` — record the exact athlete-approved macro
  amendment and its immutable prior snapshot without changing cycle/workout
  ownership identities. Retired upcoming workouts require fresh weekly
  generation, approval, and application before synchronization. See the
  [macro amendment workflow](../macro-amendments.md).
- `resilio plan assessment-candidates|create-assessment-review|close-assessment`
  — ownership-paired whole-activity or exact-segment selection, immutable
  assessment review, and separately confirmed archival.
- `resilio plan create-cycle-review|close-cycle` — evidence-bound lifecycle
  review and immutable plan archival; completed and did-not-finish goals may
  bind exact owned fulfillment evidence or an athlete-confirmed canonical
  activity, including its retained performance measurements.
- `resilio plan create-macro-context` — new-plan evidence gate containing all
  closed race summaries and assessment results, up to 52 compact historical
  weeks, 12 detailed recent weeks, past goal performances, current constraints,
  the active VDOT approval, and a freshness fingerprint of mutable evidence.
- `resilio plan template-macro|create-macro` — methodology-explicit macro
  skeleton creation bound to one exact macro-planning context and
  evidence-cited adaptation decisions; the latest recent week and, for
  renewals, the latest cycle summary and goal outcome are mandatory evidence.
- `resilio plan validate-week|apply-week --sport run` — running weekly proposal boundary
  bound to immutable context and exact configured/observed other-sport
  considerations.
- `resilio vdot create-proposal-from-assessment --review-sha256 --out` — create
  an independently approvable VDOT proposal from one immutable closed review.
- `resilio approvals status|approve-vdot --file|approve-plan|approve-week
  --file` — one atomic planning aggregate; plan approval is plan-kind-neutral,
  while VDOT and weekly approvals bind exact file paths and byte SHA-256 values.

## Pool freestyle planning

- `resilio profile confirm-swim --file <JSON>` persists athlete-confirmed pool
  facts. Read them back with `resilio profile get`.
- `resilio coach create-swim-context --week-start <MONDAY> --as-of <DATE>`
  captures observed swims, recovery, confirmed goal and course, prior applied
  work, and the shared swim budget. Use `--report <JSON>` to attach recovery
  and session observations confirmed by the athlete.
- Use `--sport swim` with `plan validate-week`, `approvals approve-week`, and
  `plan apply-week` to validate and apply the exact pool-week JSON. Retrieve
  local receipts with `resilio plan swim-week --week-start <MONDAY>`.
- `resilio workout capabilities --sport swim` reports local support and the
  provider verification gaps. See the [pool procedure](../swimming/planning.md).

## Running-workout synchronization

- `resilio workout remove-missed --workout-id <ID> --confirmation-reference <TEXT>` —
  remove an explicitly confirmed, ownership-proven missed past event, preserving
  immutable prescription/adherence history and a durable retry audit. A pending
  removal blocks ordinary reconciliation; retry the same exact command.

- `resilio workout config|configure` — read or record the athlete-confirmed
  automatic run-synchronization policy.
- `resilio workout capabilities --sport run` — read-only Intervals calendar,
  Garmin forwarding, targetless, absolute-heart-rate, percent-LTHR,
  percent-max-heart-rate, and pace-target readiness, with unavailable
  capabilities reported as limitations rather than global blockers.
- `resilio workout status|reconcile --week-number <N>` — inspect without
  mutation or converge one exact applied week's running-workout desired state;
  an exact same-week date-only Intervals drag is retained as provider calendar
  placement while the approved date remains immutable. Start-time, content,
  and unpaired cross-week changes remain protected drift. Removed workout
  deletion eligibility is classified from the live provider date, so a moved
  past event is preserved and a moved future event cannot become orphaned.
  Non-running prescriptions are invalid upstream and never reach publication.
- `resilio workout fulfillment-candidates --activity-id <ID>` — list every
  factual same-week applied-run candidate in the current active plan without
  selecting one; closed plans remain immutable.
- `resilio workout confirm-fulfillment --activity-id <ID> --workout-id <ID>
  --candidate-sha256 <SHA> --confirmation-reference <TEXT> --rationale <TEXT>`
  — revalidate and record one exact athlete-confirmed association.
- `resilio workout dismiss-fulfillment-candidate ...` — retain the athlete's
  rejection of one exact candidate fingerprint.
- `resilio workout revoke-fulfillment --activity-id <ID> --workout-id <ID>
  --reason <activity_deleted|activity_reclassified|association_incorrect>
  --confirmation-reference <TEXT> --rationale <TEXT>` — preserve and withdraw
  one exact fulfillment after athlete confirmation, suppress its automatic
  recreation, and stage an exact native unpair when Resilio owns that pair.
- `resilio workout reconcile-pairing-operations` — drain exact durable native
  unpair obligations independently of active-plan or week lifecycle state.
- `resilio workout reconcile-publication-deletions` — recheck permanent
  deletion tombstones and delete any exact owned event that materialized after
  an ambiguous publication write; tombstones retain ownership across plan closure.
- `resilio workout resolve-publication-deletion-drift
  --drift-target-token <SHA> --confirmation-reference <TEXT>` — delete only
  the exact changed late-event bytes the athlete confirmed, independently of
  active plan/week lifecycle, while retaining the permanent tombstone.
- `resilio workout fulfillment-status --week-number <N>` — inspect fulfilled
  and outstanding approved workouts without rewriting the week.
- Confirmed off-schedule fulfillment retains the approved date locally while
  week reconciliation places the exactly owned Intervals occurrence on the
  execution date and pairs it to the activity; it never deletes the event or
  rewrites the approved prescription. Synchronization items report these facts
  separately as `occurrence_date` and `provider_occurrence_date`.
- `resilio workout resolve-drift --week-number <N>
  --drift-target-token <SHA> --confirmation-reference <TEXT>` — replace only
  the exact owned remote bytes represented by the status token after explicit
  athlete confirmation. The same-week date-only placement rule does not adopt
  remote workout-content, start-time, or cross-week changes.
- `resilio workout resolve-pairing-drift --week-number <N>
  --pairing-drift-token <SHA> --confirmation-reference <TEXT>` — restore only
  an exact removed verified native pair, including one whose original writer
  is ambiguous, or retry one pending pair whose non-performance fields changed,
  after exact re-observation and explicit athlete confirmation.
- `resilio migrate workout-fulfillment-v2 [--apply]` — validate the strict
  publication/fulfillment/planning-evidence cutover in dry-run mode, then apply
  it through a crash-recoverable, hash-verified backup transaction. Normal
  fulfillment, publication, and sync access remains blocked until it succeeds.

`resilio plan apply-week` returns the successful local application and its
automatic run-synchronization outcome in one typed result. A provider failure
does not undo or hide the local commit. Date-only runs use provider local
midnight while remaining date-only in local approval state.

Do not use removed local metrics, analysis, risk, recommendation, enrichment,
guardrail, performance-baseline, or historical-publication command families.
Their responsibilities are now native provider evidence, typed coaching
context, methodology-guided judgment, and focused plan validation.
