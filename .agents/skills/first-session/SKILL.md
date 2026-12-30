---
name: first-session
description: Help a new athlete get started and route first-session requests by sport. Confirm pool freestyle goals and plan appropriate pool work. Establish running evidence for race planning or baseline assessment.
---

# First session

Keep the conversation in athlete language. Do not expose commands, tools, skill
names, or local paths. Use one Poetry environment throughout.

## Authority and safety

- Treat synchronized completed activities, wellness, and sport settings as the
  factual provider record.
- Treat profile fields, constraints, goals, and approved VDOT as
  athlete-confirmed facts.
- Present provider thresholds, heart rates, power, pace, and VO2 max only as
  candidates. Never copy them into the profile without explicit confirmation.
- Never derive a missing value, convert provider VO2 max into VDOT, or present a
  composite readiness or injury-risk score.
- Ask about pain, illness, pregnancy, medication, or medical restrictions when
  relevant. Do not diagnose; recommend appropriate professional care for
  medical red flags.

## Identify the sport first

Use the athlete's stated goal and available evidence. If the desired sport
or goal is still unclear, ask one focused question and wait before account
setup, sync, profile changes, or a proposed workout.

For pool freestyle, use the [pool freestyle reference](../../../docs/coaching/swimming/methodology.md)
and [starting points by current ability](../../../docs/coaching/swimming/beginners.md#choose-the-starting-point).
Use a declared level as context and confirm only abilities or constraints
that would change the advice. Route float-only or uncertain lane competency
to instructor-led assessment. For a swimmer who loses breathing control
before the wall, explain a technique cue and suggest shorter practice only
with an instructor who can choose a safe stopping point. Before suggesting
independent lane repeats, confirm comfortable completion and recovery at
that distance in the intended stroke and setting. Established swimmers can
start with comparable endurance efforts and track how evenly they repeat them.

For a swim goal outside pool freestyle, use the appropriate reference, such
as [open-water safety resources](../../../docs/coaching/swimming/sources.md#open-water-and-triathlon).
Establish setting and experience before tailoring guidance. Leave decisions
on the safety of a specific swim to local conditions and qualified supervision.

For a pool freestyle goal, follow the
[pool planning procedure](../../../docs/coaching/swimming/planning.md).
Reuse the configured account and confirm only missing facts. Explain that
the athlete chooses when to swim. An eligible swimmer may approve a local
pool week even without a benchmark. Give swimmers who need instruction or
goal clarification the next step from the appropriate reference.

For a running goal, continue below. For an explicit mixed request, use both
routes and confirm the shared swim budget before pool-week approval.

## Running onboarding

1. Verify the CLI and account with:

   ```bash
   poetry run resilio auth status
   ```

   If the credential is absent, ask the athlete to obtain their personal
   Intervals.icu API key. Store only `INTERVALS_ICU_API_KEY=<key>` in
   `.env.local` with mode `0600`. Never print or inspect the secret.

2. Run the coordinated import:

   ```bash
   poetry run resilio sync
   poetry run resilio sync --status
   ```

   Report the returned window, counts, partial state, quarantines, and
   workout fulfillments exactly. Do not claim that quarantined or ambiguous rows
   were imported.

3. Establish dates and inspect factual state:

   ```bash
   poetry run resilio dates today
   poetry run resilio status
   poetry run resilio profile get
   poetry run resilio profile candidates
   poetry run resilio memory list --type INJURY_HISTORY
   ```

4. Create or update the profile from confirmed facts. Collect:

   - athlete name, age, and running experience;
   - minimum and maximum run days, unavailable days, and maximum session
     duration in minutes;
   - athlete-managed sports, each as either a flexible weekly expectation or a
     recurring weekday pattern, with typical session duration and intensity;
   - whether running, balanced training, or one active athlete-managed sport
     has priority when recovery constraints require a tradeoff;
   - the IANA timezone used for training schedules;
   - usual training location for local weather planning.

   Ask this in athlete language: “Where do you usually train?”
   Persist the confirmed answer through the profile `--weather-location`
   option.

   Use synchronized history to avoid asking questions that the data already
   answers, but do not store computed recent volume, typical workout patterns,
   provider vital signs, or provider thresholds in the profile.

   Flexible expectations never acquire coach-selected dates. Recurring
   patterns retain athlete-confirmed weekdays and an explicit same-day running
   permission. In both modes the athlete schedules and executes the non-run
   sessions; the coach uses them only to shape the running program.

5. Review each provider candidate with its unit, sport scope, observation date,
   provider record identity, and temporary flag. Ask for confirmation before
   updating any athlete-owned fact. Missing candidates remain missing.

6. Record confirmed personal bests with exact elapsed time and performance
   date. Capture the goal type, target date, and optional target finish time.
   Discuss feasibility from current evidence and the available plan horizon.

   Ask whether approved running workouts should be synchronized automatically to
   Intervals.icu after each weekly application. If confirmed, record the exact
   confirmation and configure:

   ```bash
   poetry run resilio workout configure \
     --run-mode after_weekly_apply \
     --confirmation-reference "<ATHLETE_CONFIRMATION>"
   poetry run resilio workout capabilities --sport run
   ```

   Explain that Intervals synchronization and Garmin forwarding are reported
   separately. `eligible_unverified` never proves watch receipt. Athlete-managed
   sports are never prescribed or published by this flow.

7. Choose the evidence path without filling gaps:

   - If a qualifying exact race, confirmed personal best, or explicit manual
     value supports baseline VDOT, run the baseline VDOT proposal procedure.
   - If baseline evidence is missing, disputed, conflicting, or stale after
     inactivity, and the athlete is not in medical rehabilitation, run the
     baseline-assessment-plan procedure. Do not invent VDOT to unlock a macro
     plan. Complete the assessment review and VDOT approval before race macro
     planning.

8. For the direct VDOT path, complete the approval chain in order:

   - run the baseline VDOT proposal procedure and retain its exact JSON file;
   - after explicit approval, bind that exact file with
     `resilio approvals approve-vdot --file <PROPOSAL_JSON>`;
   - compute the first plan Monday with `resilio dates`, then create the
     immutable evidence gate with `resilio plan create-macro-context
     --evidence-as-of <DATE> --start <MONDAY>`;
   - run the macro-plan procedure and present its methodology rationale;
   - after explicit approval, record `resilio approvals approve-plan`;
   - generate the first exact weekly proposal file;
   - after explicit approval, bind it with
     `resilio approvals approve-week --file <WEEK_JSON>`;
   - apply that unchanged file and verify persistence.

   The VDOT approval history, active plan, immutable planning context, plan
   approval, weekly approval, applied-week audit, and closed-plan references
   are one coordinated planning aggregate. Never repair or replace an approved
   file or content-addressed evidence artifact in place.

## Running onboarding completion

Finish running onboarding when authentication works, coordinated sync state
is accurately reported, and the confirmed profile, constraints, sport
expectations and goal are complete. Each step on the chosen route requires
its own approval. For a race plan, verify VDOT, the macro plan and the
first week. For a baseline assessment, verify the assessment plan and its
first week.
