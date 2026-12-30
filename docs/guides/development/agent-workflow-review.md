# Agent workflow review

Review date 2026-12-29. The review used the repository at `c4413c0`, project
decisions, 17 earlier top-level Codex conversations with user messages, and
253 indexed Claude user messages across 51 Resilio sessions. The Codex
conversations span August to November 2026. Claude history covers February to
August 2026 and contains user messages only. The sample identifies recurring
requests and corrections. It cannot establish failure rates or Claude's past
responses. The repository records synthetic reproductions and public evidence,
with private conversation text and athlete measurements kept out of Git.

## What the conversations exposed

| Issue | Repository evidence | Disposition |
| --- | --- | --- |
| Moved and off-schedule runs prompted repeat matching questions. | `d7fd7e0` added owned calendar-move adoption, `d628463` added native pairing, and `997ce06` preserves historical ownership across partial-week changes. | Check both exact and ambiguous pairing paths. Preserve confirmation when identity is uncertain. |
| The athlete repeatedly asked what the next week did for the macro and whether actual overcompletion changed it. | `c060279` added evidence-linked progression, including required review of completed deviations and the remaining trajectory. | Use the existing progression authority. Test that the coach explains the recovery phase and uses completed exposure first. |
| The athlete wanted usable intensity guidance and later asked whether the race beat prior expectations. | `a06bc59` protects structured pace fields across publication. `c4413c0` added official-versus-watch timing and race calibration. The [methodology](../../coaching/methodology.md) still requires a verified pace source. | Test calibration against a recorded prediction and maintain the distinction between analysis, available pace evidence, and exact-workout approval. |
| Questions about sync status mixed local state, provider publication, and watch delivery. | The [publication procedure](../../coaching/cli/index.md#running-workout-synchronization) exposes separate status and ownership checks. | Test these three outcomes with an unapproved proposal and unavailable watch verification. |
| Generic first-session guidance assumed a running goal before checking the sport. | The old skill routed every new athlete through account setup, then VDOT or a return-to-running assessment. The first review also found that the software handoff still assumed account setup and that the one-length eval could not qualify other swim levels. | Check the sport first, stop at software verification for software-only requests, and use the athlete's current swimming ability to guide the first answer. Test float-only, early improver, established swimmer, open-water, and running requests. |
| Claude's root instructions linked to the shared entry file in prose. | Claude's default instruction discovery chooses the local `CLAUDE.md` before `AGENTS.md`. A Markdown link requires an extra read. | Use an explicit `@AGENTS.md` import. Keep the two skill discovery paths byte-identical. [Claude Code instruction discovery](https://code.claude.com/docs/en/memory) |

## Skills and modules reviewed

| Area | Finding |
| --- | --- |
| macOS setup and first-session onboarding | The setup skill's former “get started” trigger overlapped with athlete onboarding. Reserve it for software setup and let first-session choose the sport before calling account or profile commands. Verify the files created by initialization directly, since the read-only status command succeeds before local configuration exists. |
| Weekly analysis, multi-week review, renewal, and macro planning | These already point to shared progression or cycle-review procedures. Keep calculations and exact comparison facts in the typed coaching context. Keep the interpretation of those facts in the owning coaching reference. |
| Baseline assessment, VDOT, weekly generation and application | The current skills use proposal, approval, validation and application as separate stages. Keep checks for exact bytes and evidence freshness in the existing planning and approval services so a prompt change cannot bypass them. |
| Fulfillment and publication | Keep ownership and drift checks in the existing workout services. The skills explain when to inspect, ask, reconcile, or report. Provider publication needs semantic readback, and Garmin delivery requires separate evidence. |
| Shared and runtime-specific instructions | Claude imports the root file. Codex loads it directly. Both skill discovery layouts have the same canonical text. The model tests target changed routing and important existing behaviors. The pytest suite enforces the runtime contracts. |

## What to keep and what to change

- Keep exact-data and owner-approval checks in the existing CLI and services.
  Keep the main coach responsible for clarification and approval. Use
  punctual, skill-specific procedures for lifecycle steps and keep the agent
  entry files focused on instructions that apply broadly. [Codex project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
  · [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills)
  · [Claude Code guidance](https://code.claude.com/docs/en/best-practices)
- CarbonAgri's source catalogue shows how to store source bytes with an edition,
  digest, rights statement and role in the method. Its review procedure and
  the shared `engineering-workflows` investigation, improvement, and review
  standards show how to freeze a candidate, reproduce a finding, and record its
  disposition. In Resilio the record belongs in Git, the work handoff, or the
  personal vault.
- Use the smallest change that corrects the observed behavior. Keep the
  existing running progression tests and evals. Use the
  [agent workflow scenarios](../../../tests/evals/agent_workflow/scenarios.md)
  and [scoring criteria](../../../tests/evals/agent_workflow/rubric.md) when
  revising shared entry points and routes. Score results and side effects
  instead of matching phrasing. Do not copy raw user history into fixtures or
  send private athlete state to model trials. [OpenAI skill evals](https://developers.openai.com/blog/eval-skills)
  · [Anthropic agent evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- The Claude-only VDOT analyst wrapper names just two return fields where
  the shared VDOT skill already specifies the evidence and exact proposal.
  Repository search found no caller. Both runtimes described the evidence and
  exact-file approval handoff through the shared skill in the direct VDOT
  case, so the wrapper was removed. See the
  [comparison results](../../../tests/evals/agent_workflow/evaluation-results.md).
