"""Deterministic limits for the coach's exact freestyle proposal."""

from dataclasses import dataclass
from datetime import timedelta

from resilio.core.coaching_context.swimming import unconflicted_pool_distance
from resilio.core.planning.errors import PlanOperationError
from resilio.core.planning.swim_allocation import validate_pool_allocation
from resilio.schemas.swim_planning import (
    AppliedSwimWeek,
    SwimSession,
    SwimSessionReport,
    SwimWeekContext,
    SwimWeekProposal,
)


@dataclass(frozen=True)
class SwimDose:
    sessions: int
    total_lengths: int
    longest_session_lengths: int
    longest_repeat_lengths: int

    def is_within(self, other: "SwimDose") -> bool:
        return (
            self.sessions <= other.sessions
            and self.total_lengths <= other.total_lengths
            and self.longest_session_lengths <= other.longest_session_lengths
            and self.longest_repeat_lengths <= other.longest_repeat_lengths
        )


def _session_dose(sessions: list[SwimSession]) -> SwimDose:
    blocks = [block for session in sessions for block in session.sets]
    return SwimDose(
        sessions=len(sessions),
        total_lengths=sum(session.total_lengths for session in sessions),
        longest_session_lengths=max(session.total_lengths for session in sessions),
        longest_repeat_lengths=max(block.repeat_lengths for block in blocks),
    )


def _planned_rests(sessions: list[SwimSession]) -> list[int]:
    return [
        block.rest_seconds_between_repeats
        for session in sessions
        for block in session.sets
        if block.repetitions > 1
    ] + [session.rest_seconds_between_sets for session in sessions if len(session.sets) > 1]


def _rests_preserved(
    candidate: list[SwimSession], prior: list[SwimSession], *, one_addition: bool
) -> bool:
    same_structure = len(candidate) == len(prior) and all(
        len(new.sets) == len(old.sets)
        and all(
            block.purpose == old_block.purpose
            and (
                one_addition
                or (
                    block.repeat_lengths <= old_block.repeat_lengths
                    and block.repetitions <= old_block.repetitions
                )
            )
            for block, old_block in zip(new.sets, old.sets)
        )
        for new, old in zip(candidate, prior)
    )
    if not same_structure:
        # A reordered set has no exact prior position to inherit a shorter rest from.
        prior_rest = max(_planned_rests(prior), default=0)
        return all(seconds >= prior_rest for seconds in _planned_rests(candidate))
    return all(
        new.rest_seconds_between_sets >= old.rest_seconds_between_sets
        and all(
            block.repetitions == 1
            or block.rest_seconds_between_repeats >= prior_block.rest_seconds_between_repeats
            for block, prior_block in zip(new.sets, old.sets)
        )
        for new, old in zip(candidate, prior)
    )


def _comparable_repeats(
    records: list[SwimSessionReport], *, repeat_lengths: int, rest_seconds: int | None
) -> bool:
    signatures = set()
    for record in records:
        if (
            not record.easy_and_controlled
            or record.start_type is None
            or record.equipment != "none"
            or len(record.repeats) < 2
            or any(repeat.swimming_seconds is None for repeat in record.repeats)
            or any(repeat.rest_seconds_after is None for repeat in record.repeats[:-1])
        ):
            continue
        matching = [
            (left.rest_seconds_after, right.lengths)
            for left, right in zip(record.repeats, record.repeats[1:])
            if right.lengths >= repeat_lengths
            and (rest_seconds is None or (left.rest_seconds_after or 0) <= rest_seconds)
        ]
        if not matching:
            continue
        if len(set(matching)) < len(matching):
            return True
        signature = (
            record.timing_source,
            record.start_type,
            tuple(item.lengths for item in record.repeats),
            tuple(item.rest_seconds_after for item in record.repeats[:-1]),
        )
        if signature in signatures:
            return True
        signatures.add(signature)
    return False


def _one_small_addition(candidate: list[SwimSession], prior: list[SwimSession]) -> bool:
    if len(candidate) != len(prior):
        return False
    added_blocks = 0
    for proposed, previous in zip(candidate, prior):
        if len(proposed.sets) != len(previous.sets):
            return False
        for new, old in zip(proposed.sets, previous.sets):
            unchanged_dose = (
                new.repetitions == old.repetitions and new.repeat_lengths == old.repeat_lengths
            )
            one_repeat = (
                new.repetitions == old.repetitions + 1 and new.repeat_lengths == old.repeat_lengths
            )
            one_length = (
                new.repetitions == old.repetitions == 1
                and new.repeat_lengths == old.repeat_lengths + 1
            )
            if not unchanged_dose:
                if not (one_repeat or one_length):
                    return False
                added_blocks += 1
    return added_blocks == 1


def _recent_qualified_reports(context: SwimWeekContext) -> list[SwimSessionReport]:
    if context.report is None:
        return []
    previous_monday = context.week_start - timedelta(weeks=1)
    previous_week = {
        item.local_activity_id: item
        for item in context.completed_swims
        if previous_monday <= item.local_date < context.week_start
        and item.source_sport_type != "OpenWaterSwim"
    }
    return [
        item
        for item in context.report.sessions
        if item.local_activity_id in previous_week
        and item.course == context.profile.course
        and item.stroke == "freestyle"
        and unconflicted_pool_distance(item, previous_week[item.local_activity_id])
    ]


def _check_next_dose(
    context: SwimWeekContext,
    proposal: SwimWeekProposal,
    proposed: SwimDose,
    prior: AppliedSwimWeek,
) -> None:
    previous = _session_dose(prior.proposal.sessions)
    one_addition = _one_small_addition(proposal.sessions, prior.proposal.sessions)
    if not _rests_preserved(proposal.sessions, prior.proposal.sessions, one_addition=one_addition):
        raise PlanOperationError("Preserve recovery between planned swim repeats and sets")
    actual = _recent_qualified_reports(context)
    completed_week = (
        context.as_of_date >= context.week_start - timedelta(days=1)
        and context.coverage.status == "complete"
    )
    recovery = context.report.recovery if context.report else "unknown"
    controlled = [report for report in actual if report.easy_and_controlled]
    actual_coverage = completed_week and len(actual) >= previous.sessions
    uncontrolled = len(controlled) < len(actual)
    short_dose = actual_coverage and (
        sum(item.completed_lengths for item in controlled) < previous.total_lengths
    )
    held = proposed.is_within(previous)
    if recovery == "not_recovered" or uncontrolled or short_dose:
        if actual and not controlled:
            raise PlanOperationError("Review pool readiness before prescribing more repeats")
        if (
            not held
            or proposed.total_lengths >= previous.total_lengths
            or (
                controlled
                and proposed.total_lengths > sum(item.completed_lengths for item in controlled)
            )
        ):
            raise PlanOperationError("Reduce the swim dose to reflect completed work and recovery")
        return
    if held:
        return
    if not (
        recovery == "recovered"
        and actual_coverage
        and len(controlled) == len(actual)
        and _comparable_repeats(
            controlled,
            repeat_lengths=previous.longest_repeat_lengths,
            rest_seconds=min(
                (
                    block.rest_seconds_between_repeats
                    for session in proposal.sessions
                    for block in session.sets
                    if block.repetitions > 1
                    and block.repeat_lengths >= previous.longest_repeat_lengths
                ),
                default=None,
            ),
        )
        and one_addition
    ):
        raise PlanOperationError(
            "A swim increase requires comparable controlled repeats, recovery, "
            "and a single addition"
        )


def validate_swim_prescription(
    context: SwimWeekContext,
    proposal: SwimWeekProposal,
    prior: AppliedSwimWeek | None,
) -> None:
    if context.training_route != "pool_week":
        raise PlanOperationError(f"Swim planning requires {context.training_route}")
    if context.report and context.report.recovery == "pain_or_distress":
        raise PlanOperationError("Pause pool training and review the reported pain or distress")
    validate_pool_allocation(proposal.sessions, context.run_allocation)
    proposed = _session_dose(proposal.sessions)
    profile = context.profile
    if proposed.longest_repeat_lengths > (
        profile.comfortable_repeat_lengths or 0
    ) or proposed.longest_session_lengths > (profile.comfortable_session_lengths or 0):
        raise PlanOperationError("Swim dose exceeds confirmed comfortable freestyle ability")
    if prior is not None and prior.course == profile.course:
        _check_next_dose(context, proposal, proposed, prior)
    elif context.report and context.report.recovery == "not_recovered":
        raise PlanOperationError("Review recovery before starting a pool week on this course")
    elif proposed.sessions > (profile.comfortable_sessions_per_week or 1):
        raise PlanOperationError("Swim frequency exceeds the confirmed familiar starting dose")
