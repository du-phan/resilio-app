"""Coaching evidence assembled from the canonical swim and recovery archives."""

from datetime import date, timedelta
from math import isclose

from resilio.core.activity_sync.archive import ActivityArchive
from resilio.core.activity_sync.evidence_identity import activity_performance_evidence_sha256
from resilio.core.coaching_context.coverage import build_sync_evidence_coverage
from resilio.core.coaching_context.recovery import build_recovery_context
from resilio.core.paths import get_activities_dir
from resilio.core.planning.errors import PlanOperationError
from resilio.core.planning.swim_allocation import allocate_pool_days
from resilio.core.repository import RepositoryIO
from resilio.core.training_state_repository import load_sport_settings, load_wellness
from resilio.schemas.activity import ActivityStatus, SportType
from resilio.schemas.approvals import PlanningState
from resilio.schemas.profile import AthleteProfile, PoolSwimProfile
from resilio.schemas.swim_planning import (
    CompletedSwim,
    SwimPlanningEvidence,
    SwimReviewReport,
    SwimRoute,
    SwimSessionReport,
)


def swim_training_route(swim: PoolSwimProfile) -> SwimRoute:
    if not swim.adult_confirmed or swim.lane_competency in {"float_only", "uncertain"}:
        return "instructor_assessment"
    if swim.goal.kind == "needs_clarification":
        return "clarify_goal"
    if not all(
        (
            swim.course,
            swim.supervised_pool_access,
            swim.available_weekdays,
            swim.maximum_sessions_per_week,
            swim.session_limit_minutes,
            swim.comfortable_repeat_lengths,
            swim.comfortable_session_lengths,
        )
    ):
        return "confirm_pool_details"
    return "pool_week"


def collect_swim_planning_evidence(
    repo: RepositoryIO,
    *,
    profile: AthleteProfile,
    state: PlanningState,
    week_start: date,
    as_of_date: date,
    through_date: date,
) -> tuple[SwimPlanningEvidence, bool]:
    """Return a reviewed evidence slice and whether newer dated facts exist."""
    swim = profile.swim
    if swim is None:
        raise PlanOperationError("Confirm the athlete's swim profile first")
    evidence_start = as_of_date - timedelta(weeks=4) + timedelta(days=1)
    archive = ActivityArchive(repo.resolve_path(get_activities_dir(repo.repo_root)))
    completed: list[CompletedSwim] = []
    newer_swim = False
    for activity in archive.load_all():
        if activity.sport != SportType.SWIM or activity.status != ActivityStatus.ACTIVE:
            continue
        day = activity.occurrence.local_date
        if as_of_date < day <= through_date:
            newer_swim = True
        if evidence_start <= day <= as_of_date:
            completed.append(
                CompletedSwim(
                    local_activity_id=activity.local_activity_id,
                    local_date=day,
                    performance_evidence_sha256=activity_performance_evidence_sha256(activity),
                    source_sport_type=activity.source_sport_type,
                    pool_observation=activity.pool_observation,
                    distance_meters=activity.distance_meters,
                    duration=activity.duration,
                    recorded_segments=activity.segments,
                )
            )
    active = state.active_plan
    running_week = (
        next((week for week in active.plan.weeks if week.start_date == week_start), None)
        if active is not None
        else None
    )
    run_revision_id = active.plan.plan_revision_id if active and running_week is not None else None
    allocation = allocate_pool_days(profile, swim, running_week, run_revision_id)
    settings = load_sport_settings(repo)
    wellness = load_wellness(repo)
    coverage = build_sync_evidence_coverage(
        repo,
        requested_window_start=min(as_of_date, week_start - timedelta(weeks=1)),
        requested_window_end=min(as_of_date, week_start - timedelta(days=1)),
    )
    evidence = SwimPlanningEvidence(
        completed_swims=completed,
        coverage=coverage,
        recovery=build_recovery_context(wellness, as_of_date=as_of_date),
        swim_settings=[
            item
            for item in (settings.settings if settings else ())
            if "Swim" in item.source_sport_types
        ],
        run_allocation=allocation,
    )
    return evidence, newer_swim or any(as_of_date < day <= through_date for day in wellness)


def validate_swim_report(
    report: SwimReviewReport,
    completed: list[CompletedSwim],
    as_of_date: date,
) -> None:
    if report.reported_on > as_of_date:
        raise PlanOperationError("A swim recovery report cannot come from after the evidence date")
    activities = {item.local_activity_id: item for item in completed}
    for record in report.sessions:
        activity = activities.get(record.local_activity_id)
        if (
            activity is None
            or activity.source_sport_type == "OpenWaterSwim"
            or activity.performance_evidence_sha256 != record.performance_evidence_sha256
        ):
            raise PlanOperationError("Swim report requires current, exact pool activity evidence")
        if (
            activity.local_date > report.reported_on
            or sum(
                (repeat.swimming_seconds or 0) + (repeat.rest_seconds_after or 0)
                for repeat in record.repeats
            )
            > activity.duration.elapsed_seconds
        ):
            raise PlanOperationError("Reported repeat timing exceeds or predates the activity")


def unconflicted_pool_distance(record: SwimSessionReport, activity: CompletedSwim) -> bool:
    meters_per_yard = 0.9144
    course_meters = record.course.length * (1 if record.course.unit == "m" else meters_per_yard)
    recorded_course = (
        activity.pool_observation.reported_pool_length if activity.pool_observation else None
    )
    if recorded_course is not None and not any(
        isclose(reported_length, recorded_course, rel_tol=0, abs_tol=0.05)
        for reported_length in (course_meters, course_meters / meters_per_yard)
    ):
        return False
    # A course conversion checks tape distance only. It never makes courses comparable.
    meters = record.completed_lengths * course_meters
    return activity.distance_meters is None or isclose(
        meters, activity.distance_meters, rel_tol=0, abs_tol=0.05
    )
