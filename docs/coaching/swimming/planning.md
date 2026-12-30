# Pool freestyle onboarding and weekly planning

The coach helps an adult who can swim freestyle in a supervised pool choose and
review repeatable work. The athlete chooses when to swim. Start with the
[ability-based guidance](beginners.md#choose-the-starting-point) and
[pool evidence reference](methodology.md).

## Confirm the swimmer's starting point

1. Establish that the goal is adult pool freestyle endurance. Clarify unfamiliar
   goals and water settings before suggesting a session. Float-only and uncertain
   lane competency route to instructor-led assessment. Offer this next step even
   when the swimmer has no account or activity history.
2. With the athlete's authorization, check `resilio auth status` and reuse valid
   Intervals.icu access. Initialize the workspace with `resilio init` if needed.
   Ask for account setup only if access is missing. Run the normal `resilio sync`
   and check its outcome. Inspect `resilio profile get`, `resilio profile candidates`,
   and `resilio activity list --sport swim` before asking for missing facts.
3. Confirm the athlete's declared level, lane competency, goal, supervised
   access, course, available days, session limits, and comfortable repeat
   and session distance in whole lengths. Ask about frequency the swimmer has
   already tolerated if proposing more than one session with no usable swim
   benchmark. In a mixed week, confirm whether the existing active swim
   expectation covers these sessions and whether same-day running is acceptable.
   Resolve an absent or conflicting shared budget through the normal profile
   and run-review workflow with the athlete before application.
4. Record the confirmation through `resilio profile confirm-swim --file <JSON>`.
   The file contains `swim` with the confirmed `PoolSwimProfile` fields. Include
   `existing_swim_expectation_covers_pool: true` alongside `swim` only after the
   athlete confirms the current swim expectation covers these sessions.
   Reconfirm when the expectation changes. On first profile creation include
   `athlete_name` and `training_timezone`. Reload with
   `resilio profile get` and verify the confirmed facts. Run the running onboarding
   procedure separately if the athlete also asks to start a running plan.

## Review, propose, and apply

1. Get the target Monday with `resilio dates`. Create the review with
   `resilio coach create-swim-context --week-start <MONDAY> --as-of <DATE>`.
   Review its training route, qualified source coverage, completed activities,
   prior prescription, existing run plan, sport settings, and recovery signals.
   A provider threshold is a candidate with its own provenance. Use easy effort
   for these pool plans. A swimmer who can manage one comfortable length can
   start there. A swimmer with repeatable lengths can start from her confirmed
   comfortable repeat and session distance.
2. For adaptation, record feedback as `--report <JSON>` on a fresh context. Use
   the `SwimReviewReport` contract with a reporting date, recovery status, and
   confirmation reference. A session report cites its exact canonical ID and
   performance evidence digest. Confirm actual course, stroke, lengths,
   control, and repeat timing and rest where known. Preserve the difference
   between device moving time, session elapsed time, and timed swimming.
   Revisit contradicted or changed records before using them to progress.
3. Write a `SwimWeekProposal` with the Monday, returned `context_reference`,
   the exact sessions, and a reason tied to the goal, completed work and
   recovery. Group easy freestyle by purpose, whole lengths per repeat, number
   of repeats, fixed rest between repeats and between sets, and the time cap
   of each session.
   Instruct the swimmer to wait until breathing is comfortable before
   starting the next repetition and to stop before control deteriorates.
   In the next week, describe the planned and completed dose side by side,
   explain the resulting change, and name material gaps in the evidence.
4. Validate with `resilio plan validate-week --sport swim --file <JSON>`.
   Present the exact sessions and reason in athlete language. After the athlete
   explicitly approves, record `resilio approvals approve-week --sport swim
   --file <JSON>` and apply the unchanged file with `resilio plan apply-week
   --sport swim --file <JSON>`. Inspect the receipt with `resilio plan swim-week
   --week-start <MONDAY>`. A new review supersedes the pending approval. An
   applied week is an immutable record. The athlete chooses pool dates within
   her access and run constraints.

Pool weeks are available locally. Check `resilio workout capabilities --sport swim`
for current provider and device status. Keep account and calendar activity within
the athlete's authorization. See the [integration reference](../../reference/intervals-icu-integration.md)
for the provider evidence boundary.
