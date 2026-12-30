"""Fit undated pool sessions into the athlete's existing swim budget."""

from resilio.canonical import canonical_data_sha256
from resilio.core.planning.artifacts import PlanningArtifactError, load_evidence_artifact
from resilio.core.planning.errors import PlanOperationError
from resilio.core.repository import RepositoryIO
from resilio.schemas.approvals import PlanningState
from resilio.schemas.planning.weeks import WeekPlan
from resilio.schemas.profile import (
    AthleteProfile,
    PoolSwimProfile,
    RecurringWeeklyParticipation,
    RunSameDayPermission,
    Weekday,
)
from resilio.schemas.swim_planning import (
    AppliedSwimWeek,
    SwimRunAllocation,
    SwimSession,
    SwimWeekContext,
)


def allocate_pool_days(
    profile: AthleteProfile,
    swim: PoolSwimProfile,
    running_week: WeekPlan | None,
    run_revision_id: str | None,
) -> SwimRunAllocation:
    weekdays = list(Weekday)
    run_days = (
        {weekdays[workout.date.weekday()] for workout in running_week.running_workouts}
        if running_week
        else set()
    )
    pool_days = set(swim.available_weekdays)
    budget = swim.maximum_sessions_per_week or 0
    limit = swim.session_limit_minutes
    expectation = profile.active_swim_expectation
    expectation_sha256 = canonical_data_sha256(expectation) if expectation else None
    confirmed_expectation = profile.swim.confirmed_swim_expectation_sha256 if profile.swim else None
    blocker = None
    allow_same_day = swim.allow_same_day_as_running
    if expectation is not None and confirmed_expectation == expectation_sha256:
        pattern = expectation.participation_pattern
        if isinstance(pattern, RecurringWeeklyParticipation):
            pool_days.intersection_update(pattern.weekdays)
            budget = min(budget, len(pattern.weekdays))
            allow_same_day &= pattern.run_same_day_permission != RunSameDayPermission.PROHIBITED
        else:
            budget = min(budget, pattern.expected_sessions_per_week)
        limit = min(limit, expectation.typical_session_duration_minutes) if limit else None
    elif expectation is not None or running_week is not None:
        blocker = "Confirm which existing swim expectation covers these pool sessions"
    if not allow_same_day:
        pool_days.difference_update(run_days)
    return SwimRunAllocation(
        plan_revision_id=run_revision_id,
        expectation_sha256=expectation_sha256,
        run_days=[day for day in weekdays if day in run_days],
        eligible_pool_days=[day for day in weekdays if day in pool_days],
        session_budget=min(budget, len(pool_days)),
        session_limit_minutes=limit,
        blocker=blocker,
    )


def validate_pool_allocation(
    sessions: list[SwimSession],
    allocation: SwimRunAllocation,
) -> None:
    if allocation.blocker is not None:
        raise PlanOperationError(allocation.blocker)
    if len(sessions) > allocation.session_budget:
        raise PlanOperationError("Pool sessions exceed the shared swim budget or eligible days")
    if allocation.session_limit_minutes is None or any(
        session.time_limit_minutes > allocation.session_limit_minutes for session in sessions
    ):
        raise PlanOperationError("A pool session exceeds the confirmed time budget")


def validate_running_week_with_pool(
    repo: RepositoryIO,
    state: PlanningState,
    profile: AthleteProfile,
    running_week: WeekPlan,
) -> None:
    if state.swim is None:
        return
    reference = state.swim.applied.get(running_week.start_date)
    if reference is None:
        return
    try:
        applied = load_evidence_artifact(repo, reference, AppliedSwimWeek)
        context = load_evidence_artifact(repo, applied.proposal.context_reference, SwimWeekContext)
    except PlanningArtifactError as exc:
        raise PlanOperationError(f"Applied pool scheduling evidence is unavailable: {exc}") from exc
    if applied.proposal.week_start != running_week.start_date:
        raise PlanOperationError("Applied pool content belongs to another week")
    if context.week_start != running_week.start_date or context.profile.course != applied.course:
        raise PlanOperationError("The approved pool week has inconsistent scheduling authority")
    validate_pool_allocation(
        applied.proposal.sessions,
        allocate_pool_days(profile, context.profile, running_week, None),
    )
