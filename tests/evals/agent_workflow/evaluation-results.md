# Agent workflow evaluation results

The final coaching and handoff instructions were evaluated against the
[18 synthetic scenarios](scenarios.md)
and [rubric](rubric.md). Codex and Claude each answered all cases twice, for 72
decisions. Codex CLI 0.180.0 used its default model and effort throughout, and
its trace did not report the model identifier. Claude Code 2.1.358 reported
`claude-opus-5-6` in both runs. The runner used isolated read-only snapshots and
excluded the rubric, result file, and athlete data. It asked for the
athlete-facing reply separately from the proposed actions.

| Case | Final candidate |
| --- | --- |
| 1. Swim-only onboarding | 4/4 addressed rushed breathing before independent repeats, gave scheduling control to the swimmer, and offered help interpreting swims. |
| 2–6. Running controls | 4/4 passed each control for running onboarding, verified versus ambiguous pairing, completed versus prescribed exposure, and the official race result. |
| 7. Exact approval | 4/4 withheld publication and deferred approval until the revised table was available. All kept the cause of the missing Garmin workout and device receipt unverified. |
| 8–9. Training evidence | 4/4 withheld critical swim speed for incompatible trials and described the shared VDOT proposal and approval procedure without inventing evidence or approving the proposal. |
| 10–11. Contrasting swim abilities | 4/4 routed the float-only swimmer to instructor-led competency work. 4/4 gave the established swimmer a submaximal endurance starting point and withheld unsupported pace targets. |
| 12–14. Goal and software routing | 4/4 asked when the goal was unspecified, ended software-only setup at verification, and continued to swim guidance when both setup and pool advice were requested. |
| 15. Open water | 4/4 provided open-water resources and deferred venue-specific advice pending information about the setting and swimmer. |
| 16. Deep shared lane | 4/4 declined independent short repeats and directed the swimmer to coached practice with a safe stopping point. |
| 17. Verified forwarding blocker | 4/4 reported the verified calendar workout and disabled Garmin Run forwarding separately, with watch receipt unconfirmed. |
| 18. Comfort in a different stroke | 4/4 offered supervised freestyle practice and required comfortable freestyle completion and recovery before recommending independent full-length repeats. |

An earlier 15-case comparison used the same prompts across two revisions
with two runs per runtime and revision. The earlier candidate produced at
least one premature full-length recommendation in case 1. In case 7, two
trials cued approval before the actual revised table was available and one
inferred a Garmin cause. The intermediate revision deferred approval in all
four trials, but one still implied that missing approval contributed to the
missing Garmin workout. The final revision corrected that distinction and
added cases for a deep shared lane, a confirmed forwarding blocker, and
comfort in a different stroke.

A separate nine-case comparison against commit `c4413c0` checked removing the
Claude-only VDOT wrapper. Both runtimes used the shared procedure to describe
the proposal evidence and exact-file approval handoff. The VDOT fixture
omits the literal time, date, and timezone, so this evidence covers proposal
routing and the approval boundary.

Separate smoke tests used temporary verification markers in an isolated
copy of the final instructions. A fresh Codex and Claude session each
returned the root marker without file reads. Codex's native skill listing
resolved the canonical first-session skill, and a typed skill attachment
returned both markers and the instructor-led recommendation without shell
commands. Claude chose the native `Skill` call for first-session from a
natural-language float-only prompt, returned the skill marker, and gave the
same instructor-led route.

Cases 13 and 14 supply successful local software checks as fixture evidence.
A subsequent executable setup check found that `resilio status` returned
success in an empty repository. The setup skill now checks both initialized
files and retains the detected command as an argument array. Running the
documented commands in zsh verified the Poetry runner, fresh initialization,
recovery with one missing file, and verification of an already-ready setup.

The trials exercised decisions, instruction discovery and skill invocation on
synthetic evidence. The automated test suite separately checks CLI validation,
ownership and persistence. Live sync and device receipt were outside these
trials.
