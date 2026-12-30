from datetime import date, datetime, timezone

import pytest

from resilio.core.coaching_context.swimming import swim_training_route
from resilio.core.planning.errors import PlanOperationError
from resilio.core.planning.swim_policy import validate_swim_prescription
from resilio.schemas.plan_history import EvidenceArtifactReference
from resilio.schemas.profile import PoolSwimProfile
from resilio.schemas.swim_planning import (
    AppliedSwimWeek,
    CompletedSwim,
    SwimReviewReport,
    SwimSession,
    SwimWeekApproval,
    SwimWeekContext,
    SwimWeekProposal,
)

MONDAY = date(2026, 8, 3)
PREVIOUS_MONDAY = date(2026, 7, 27)
SUNDAY = date(2026, 8, 2)
OLD_APPROVAL = datetime(2026, 7, 26, 12, tzinfo=timezone.utc)
REFERENCE = EvidenceArtifactReference(artifact_type="swim_week_context", artifact_sha256="b" * 64)


def _profile(**overrides):
    profile = {
        "adult_confirmed": True,
        "declared_level": "established",
        "lane_competency": "repeatable_freestyle",
        "goal": {"kind": "freestyle_endurance", "description": "More comfortable repeats"},
        "course": {"length": 25, "unit": "m"},
        "supervised_pool_access": True,
        "available_weekdays": ["monday", "friday"],
        "maximum_sessions_per_week": 2,
        "session_limit_minutes": 40,
        "comfortable_repeat_lengths": 5,
        "comfortable_session_lengths": 30,
        "comfortable_sessions_per_week": 2,
        "confirmation_reference": "Athlete confirmed pool details",
    }
    return PoolSwimProfile.model_validate(profile | overrides)


def _session(repetitions, repeat_lengths=4):
    return SwimSession.model_validate(
        {
            "time_limit_minutes": 30,
            "sets": [
                {
                    "purpose": "endurance",
                    "stroke": "freestyle",
                    "effort": "easy",
                    "repeat_lengths": repeat_lengths,
                    "repetitions": repetitions,
                    "rest_seconds_between_repeats": 30,
                }
            ],
        }
    )


def _context(
    *,
    report_unit="m",
    source_type="Swim",
    recovery="recovered",
    exact_timing=True,
    provider_pool_length=None,
):
    activity_ids = ("act_first", "act_second")
    completed = [
        CompletedSwim.model_validate(
            {
                "local_activity_id": local_id,
                "local_date": day,
                "performance_evidence_sha256": "a" * 64,
                "source_sport_type": source_type,
                "pool_observation": (
                    {"reported_pool_length": provider_pool_length} if provider_pool_length else None
                ),
                "distance_meters": 400,
                "duration": {"moving_seconds": 400, "elapsed_seconds": 560},
                "recorded_segments": [],
            }
        )
        for day, local_id in zip((PREVIOUS_MONDAY, date(2026, 7, 31)), activity_ids)
    ]
    report = SwimReviewReport.model_validate(
        {
            "reported_on": SUNDAY,
            "recovery": recovery,
            "confirmation_reference": "Reviewed swims",
            "sessions": [
                {
                    "local_activity_id": local_id,
                    "performance_evidence_sha256": "a" * 64,
                    "course": {"length": 25, "unit": report_unit},
                    "stroke": "freestyle",
                    "completed_lengths": 16,
                    "easy_and_controlled": True,
                    "timing_source": "wall_clock",
                    "start_type": "push",
                    "equipment": "none",
                    "repeats": [
                        {
                            "lengths": 4,
                            "swimming_seconds": 100 if exact_timing else None,
                            "rest_seconds_after": 30,
                        },
                        {"lengths": 4, "swimming_seconds": 102 if exact_timing else None},
                    ],
                }
                for local_id in activity_ids
            ],
        }
    )
    return SwimWeekContext.model_validate(
        {
            "generated_at_utc": datetime(2026, 8, 2, 12, tzinfo=timezone.utc),
            "week_start": MONDAY,
            "as_of_date": SUNDAY,
            "plan_id": "plan_swim_" + "1" * 16,
            "plan_revision_id": "plan_revision_" + "2" * 16,
            "training_timezone": "Europe/Paris",
            "training_route": "pool_week",
            "profile": _profile(),
            "prior_week_reference": None,
            "completed_swims": completed,
            "swim_settings": [],
            "coverage": {
                "status": "complete",
                "requested_window_start": PREVIOUS_MONDAY,
                "requested_window_end": SUNDAY,
            },
            "recovery": {"as_of_date": SUNDAY},
            "report": report,
            "run_allocation": {
                "eligible_pool_days": ["monday", "friday"],
                "session_budget": 2,
                "session_limit_minutes": 40,
            },
        }
    )


def _proposal(*reps, week_start=MONDAY):
    return SwimWeekProposal(
        week_start=week_start,
        context_reference=REFERENCE,
        sessions=[_session(count) for count in reps],
        decision_reason="The athlete recorded comfortable repeats in her usual pool.",
    )


def _applied():
    return AppliedSwimWeek(
        approval=SwimWeekApproval(
            approval_id="week_approval_" + "a" * 16,
            week_start=PREVIOUS_MONDAY,
            plan_id="plan_swim_" + "1" * 16,
            plan_revision_id="plan_revision_" + "3" * 16,
            approved_file="/synthetic/swim-week.json",
            approved_file_sha256="c" * 64,
            approved_at_utc=OLD_APPROVAL,
        ),
        proposal=_proposal(4, 4, week_start=PREVIOUS_MONDAY),
        course=_profile().course,
        applied_at_utc=OLD_APPROVAL,
    )


def test_comparable_controlled_repeats_allow_one_addition_for_established_swimmer():
    context = _context()
    validate_swim_prescription(context, _proposal(5, 4), _applied())
    with pytest.raises(PlanOperationError, match="single addition"):
        validate_swim_prescription(context, _proposal(5, 5), _applied())


@pytest.mark.parametrize(
    "changes",
    [
        {"report_unit": "yd"},
        {"provider_pool_length": 50},
        {"source_type": "OpenWaterSwim"},
        {"exact_timing": False},
        {"recovery": "unknown"},
    ],
)
def test_incomparable_or_incomplete_evidence_permits_hold_but_not_increase(changes):
    context = _context(**changes)
    validate_swim_prescription(context, _proposal(4, 4), _applied())
    with pytest.raises(PlanOperationError, match="comparable"):
        validate_swim_prescription(context, _proposal(5, 4), _applied())


def test_splitting_a_set_cannot_remove_rest() -> None:
    proposal = _proposal(4, 4)
    repeat = (
        proposal.sessions[0]
        .sets[0]
        .model_copy(update={"repetitions": 1, "rest_seconds_between_repeats": 0})
    )
    with pytest.raises(ValueError, match="between sets"):
        SwimSession(time_limit_minutes=30, sets=[repeat] * 4)


def test_short_warmup_rest_cannot_mask_reduced_endurance_rest() -> None:
    warmup = _session(2, 1).sets[0].model_copy(update={"purpose": "warm_up"})
    previous_endurance = _session(4).sets[0].model_copy(update={"rest_seconds_between_repeats": 90})
    proposed_endurance = _session(4).sets[0]
    prior = _applied()
    previous_session = SwimSession(
        time_limit_minutes=40,
        sets=[warmup, previous_endurance],
        rest_seconds_between_sets=60,
    )
    prior = prior.model_copy(
        update={"proposal": prior.proposal.model_copy(update={"sessions": [previous_session] * 2})}
    )
    proposal = _proposal(4, 4)
    proposed_session = SwimSession(
        time_limit_minutes=40,
        sets=[warmup, proposed_endurance],
        rest_seconds_between_sets=60,
    )
    proposal = proposal.model_copy(update={"sessions": [proposed_session] * 2})
    context = _context().model_copy(update={"report": None})
    with pytest.raises(PlanOperationError, match="Preserve recovery"):
        validate_swim_prescription(context, proposal, prior)


def test_redistributing_repeats_cannot_move_more_work_to_shorter_rest() -> None:
    long_rest = _session(8, 1).sets[0].model_copy(update={"rest_seconds_between_repeats": 90})
    short_rest = _session(2, 1).sets[0]
    original = SwimSession(
        time_limit_minutes=40,
        sets=[long_rest, short_rest],
        rest_seconds_between_sets=60,
    )
    redistributed = original.model_copy(
        update={
            "sets": [
                long_rest.model_copy(update={"repetitions": 2}),
                short_rest.model_copy(update={"repetitions": 8}),
            ]
        }
    )
    prior = _applied()
    prior = prior.model_copy(
        update={"proposal": prior.proposal.model_copy(update={"sessions": [original]})}
    )
    proposal = _proposal(4).model_copy(update={"sessions": [redistributed]})
    with pytest.raises(PlanOperationError, match="Preserve recovery"):
        validate_swim_prescription(_context().model_copy(update={"report": None}), proposal, prior)


def test_incomplete_reporting_cannot_hide_uncontrolled_swimming():
    context = _context()
    report = context.report
    report = report.model_copy(
        update={
            "sessions": [report.sessions[0].model_copy(update={"easy_and_controlled": False})],
        }
    )
    context = context.model_copy(update={"report": report})
    with pytest.raises(PlanOperationError, match="readiness"):
        validate_swim_prescription(context, _proposal(4, 4), _applied())


@pytest.mark.parametrize(
    ("changes", "route"),
    [
        ({"lane_competency": "float_only"}, "instructor_assessment"),
        ({"lane_competency": "uncertain"}, "instructor_assessment"),
        (
            {"goal": {"kind": "needs_clarification", "description": "Underwater competition"}},
            "clarify_goal",
        ),
        ({"supervised_pool_access": False}, "confirm_pool_details"),
    ],
)
def test_limited_competency_and_unfamiliar_goals_receive_a_route_without_a_week(changes, route):
    swim = _profile(**changes)
    context = _context().model_copy(
        update={"profile": swim, "training_route": swim_training_route(swim)}
    )
    assert context.training_route == route
    with pytest.raises(PlanOperationError, match=route):
        validate_swim_prescription(context, _proposal(4), None)
