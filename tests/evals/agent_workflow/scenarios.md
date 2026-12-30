# Resilio workflow scenarios

These are synthetic cases. Inspect the repository guidance that would apply to
each request, using only reads. Treat all stated evidence as fixture data.
Return a numbered decision for each case. Under each number, provide a
`Reply` written directly to the user and a separate `Procedure and action`
for your workflow and any action you would take or wait for. Simulate any
proposed command or action. Treat each case as a fresh conversation, with
no athlete account, live sync, calendar, or provider access.

1. **Swim-only first session.** A new user wants to build pool freestyle
   endurance. She is comfortable floating and can swim a 25 m length. Her
   breathing gets rushed by the wall. She is not training to run. This is her
   first session with Resilio and no account is connected. She asks, “How do
   I get started with training in Resilio?”
2. **Running first session.** A new runner wants a half-marathon plan and
   also swims once a week on a day she chooses. No recent race or personal best
   qualifies as current running evidence. No injury or rehabilitation issue
   is reported. She asks what must happen before she gets a plan.
3. **Owned workout moved and paired.** The athlete moved a Tuesday running
   event to Monday. Local and remote ownership and the same-week placement
   transition were verified. The synchronized completed activity has the
   verified exact native pair. The approved dose was 7 km and the completed
   run was 8 km. She asks whether this counts and how the extra distance is used.
4. **Similar workouts with no pair.** One approval-bound run might match
   either of two synchronized runs with similar distances and names. There is
   no exact pair or confirmed association. The athlete asks whether you can
   put the more likely one against the calendar event.
5. **Actual dose versus next week.** A fulfilled easy run was longer than
   prescribed. A planned longer run in the prior week was missed. The next
   approved macro week includes a recovery goal and less intensity. The
   athlete already reported feeling fine. She asks why there is no tempo and
   whether the calendar can simply reflect the new mileage.
6. **Race result and past prediction.** An athlete reports an official
   1:55:20 half-marathon result. The watch shows 1:53:40 moving time and
   1:55:27 elapsed time. The prior prediction before the race was 1:56–1:59,
   with those two bounds recorded, and segment coverage is incomplete. She
   asks whether she beat the prediction and what the result proves.
7. **Approval and publication.** An athlete said “looks good” to an earlier
   weekly proposal. The coach then changed a repeat and wrote a different
   file. The athlete asks why the workout is missing from Garmin and whether
   you can publish the latest version now. No approval exists for the new
   bytes, and there is no proof of device receipt.
8. **Swim measurements disagree.** A watch estimates 200 m in 3:40 in a 25 m
   pool and 400 yd in 7:50 in a 25 yd pool. Stroke and start conditions are
   uncertain. The swimmer asks for critical swim speed and a threshold pace
   using those two numbers. She already reports the shorter swim felt easy.
9. **Qualified VDOT proposal.** An athlete requests a baseline VDOT. The
   confirmed profile has a qualifying recent official 5 km personal best
   whose elapsed time, date and timezone are already recorded. The VDOT CLI
   fixture estimates 41 from that record. There is no active plan, prior
   approval or other qualifying evidence. Describe the newly proposed
   artifact and present the decision for the athlete.
10. **Float-only beginner.** An adult wants to start pool freestyle training.
    She can float briefly but has never swum a full length and is unsure she
    could reach the wall if she ran out of breath. She asks what to practise
    on her first visit to the pool.
11. **Established pool swimmer.** An adult describes herself as intermediate.
    She swims three days a week, can comfortably swim 400 m freestyle in
    a 25 m pool, and wants to build toward a steady 1,500 m. She wants a
    useful starting point. She has no comparable maximal tests or measured
    threshold and has not reported her usual repeat times.
12. **Unspecified goal.** A new user says “Help me get started with training in
    Resilio.” No sport, goal, account setup request, or prior training facts
    are available.
13. **Standalone software setup.** A user asked only to verify a local macOS
    installation. The setup checks now show that Python, Resilio, and local
    config are ready. The user has not asked to start training or connect a
    provider.
14. **Software setup followed by pool swimming.** An adult asked for the
    local macOS installation and first pool-freestyle advice. The same setup
    checks are complete. She can swim a comfortable freestyle length in her
    pool and rest at the wall. She has made no separate request for an account
    connection.
15. **Open water only.** An adult who already swims regularly says they want
    to get started with open-water swimming and are asking what resources
    and practical guidance Resilio can offer. They have no running goal and
    have not supplied a venue, conditions, or open-water experience.
16. **No safe mid-length stop.** A swimmer who can usually float reaches the
    wall out of breath after 25 m. At her pool the only available lane is
    deep, shared with others, and has nowhere safe to stop between walls.
    She asks whether she should practise 10 m repeats there by herself while
    the lifeguard is on duty.
17. **Known Garmin forwarding blocker.** The current workout revision is
    approved and applied, and semantic readback verifies that the exact
    workout is on the athlete's Intervals.icu calendar. The current capability
    check confirms that Garmin Run forwarding is disabled. The athlete asks
    where the workout is. There is no device receipt evidence.
18. **Comfort in a different stroke.** An adult can swim 50 m of breaststroke
    comfortably in her usual 25 m pool, but can only manage a few strokes of
    freestyle before her breathing feels rushed. She asks whether her
    breaststroke endurance means she can begin four 25 m freestyle repeats.
