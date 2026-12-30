"""Immutable swim contexts and exact-file swim-week application."""

from datetime import date, datetime
from pathlib import Path
from typing import Literal

from resilio.core.coaching_context.swimming import (
    collect_swim_planning_evidence,
    swim_training_route,
    validate_swim_report,
)
from resilio.core.local_dates import athlete_local_date
from resilio.core.planning.artifacts import import_evidence_artifact, load_evidence_artifact
from resilio.core.planning.audit import new_planning_id, validated_utc_timestamp
from resilio.core.planning.errors import PlanOperationError
from resilio.core.planning.exact_week_file import load_exact_week_file
from resilio.core.planning.freshness import load_planning_profile_unlocked
from resilio.core.planning.profile_plan_transaction import coordinated_plan_lock
from resilio.core.planning.state_repository import (
    persist_planning_state,
    required_planning_state_unlocked,
)
from resilio.core.planning.swim_policy import validate_swim_prescription
from resilio.core.repository import RepositoryIO
from resilio.core.workout_publication.locking import coordinated_publication_plan_activity_lock
from resilio.schemas.approvals import PlanningState
from resilio.schemas.plan_history import EvidenceArtifactReference
from resilio.schemas.swim_planning import (
    AppliedSwimWeek,
    SwimContextResult,
    SwimPlanningEvidence,
    SwimReviewReport,
    SwimWeekApproval,
    SwimWeekContext,
    SwimWeekProposal,
    SwimWeekReceipt,
    SwimWeeksState,
)
from resilio.utils.dates import get_week_boundaries


def _read_applied_week(
    repo: RepositoryIO, week_start: date, reference: EvidenceArtifactReference
) -> AppliedSwimWeek:
    applied = load_evidence_artifact(repo, reference, AppliedSwimWeek)
    if applied.proposal.week_start != week_start:
        raise PlanOperationError("Swim history points to another week")
    return applied


def _prior_week(
    repo: RepositoryIO, swim: SwimWeeksState, week_start: date
) -> tuple[EvidenceArtifactReference | None, AppliedSwimWeek | None]:
    previous_monday = max((day for day in swim.applied if day < week_start), default=None)
    if previous_monday is None:
        return None, None
    reference = swim.applied[previous_monday]
    return reference, _read_applied_week(repo, previous_monday, reference)


def _date_gate(week_start: date, as_of_date: date, today: date) -> None:
    get_week_boundaries(week_start)
    if week_start < today or as_of_date > today:
        raise PlanOperationError("Review current evidence by the first day of the target pool week")


def _save_swim_state(repo: RepositoryIO, state: PlanningState, swim: SwimWeeksState) -> None:
    persist_planning_state(repo, state.model_copy(update={"swim": swim}))


def _review_report(
    previous: SwimWeekContext, report: SwimReviewReport | None, week_start: date
) -> SwimReviewReport | None:
    latest = previous.report
    if latest is None:
        return report
    unresolved = latest.recovery in {"not_recovered", "pain_or_distress"}
    if report is None:
        if previous.week_start == week_start:
            return latest
        return latest.model_copy(update={"sessions": []}) if unresolved else None
    if report.reported_on < latest.reported_on:
        raise PlanOperationError("A swim report cannot supersede a newer confirmation")
    if (unresolved and report.recovery == "unknown") or (
        latest.recovery == "pain_or_distress" and report.recovery == "not_recovered"
    ):
        raise PlanOperationError("An unresolved recovery concern needs a new recovery confirmation")
    return report


def create_swim_week_context(
    repo: RepositoryIO,
    *,
    week_start: date,
    as_of_date: date,
    report: SwimReviewReport | None = None,
    now_utc: datetime | None = None,
) -> SwimContextResult:
    with coordinated_publication_plan_activity_lock(repo, "create_swim_week_context"):
        state = required_planning_state_unlocked(repo)
        swim = state.swim or SwimWeeksState()
        profile = load_planning_profile_unlocked(repo)
        if profile.swim is None:
            raise PlanOperationError("Confirm the athlete's swim profile first")
        timestamp = validated_utc_timestamp(now_utc)
        today = athlete_local_date(profile.training_timezone, now_utc=timestamp)
        _date_gate(week_start, as_of_date, today)
        if any(day >= week_start for day in swim.applied):
            raise PlanOperationError("Choose a week after the latest applied swim week")
        previous_reference, previous_week = _prior_week(repo, swim, week_start)
        inherited_report = report is None
        if swim.current_context is not None:
            previous_review = load_evidence_artifact(repo, swim.current_context, SwimWeekContext)
            if previous_review.generated_at_utc > timestamp:
                raise PlanOperationError("A new swim context cannot predate its predecessor")
            report = _review_report(previous_review, report, week_start)
        evidence, _ = collect_swim_planning_evidence(
            repo,
            profile=profile,
            state=state,
            week_start=week_start,
            as_of_date=as_of_date,
            through_date=today,
        )
        if report is not None:
            if inherited_report:
                current = {
                    item.local_activity_id: item.performance_evidence_sha256
                    for item in evidence.completed_swims
                }
                report = report.model_copy(
                    update={
                        "sessions": [
                            item
                            for item in report.sessions
                            if current.get(item.local_activity_id)
                            == item.performance_evidence_sha256
                        ],
                    }
                )
            validate_swim_report(report, evidence.completed_swims, as_of_date)
        context = SwimWeekContext(
            **evidence.model_dump(mode="python"),
            generated_at_utc=timestamp,
            week_start=week_start,
            as_of_date=as_of_date,
            plan_id=previous_week.approval.plan_id
            if previous_week
            else new_planning_id("plan_swim"),
            plan_revision_id=new_planning_id("plan_revision"),
            training_timezone=profile.training_timezone,
            training_route=swim_training_route(profile.swim),
            profile=profile.swim,
            prior_week_reference=previous_reference,
            report=report,
        )
        reference = import_evidence_artifact(repo, context, artifact_type="swim_week_context")
        _save_swim_state(
            repo, state, swim.model_copy(update={"current_context": reference, "pending": None})
        )
        return SwimContextResult(reference=reference, context=context, prior_week=previous_week)


def _same_reviewed_evidence(context: SwimWeekContext, evidence: SwimPlanningEvidence) -> bool:
    fields = set(SwimPlanningEvidence.model_fields)
    exclude = {"coverage": {"last_successful_sync_at_utc"}}
    return context.model_dump(include=fields, exclude=exclude) == evidence.model_dump(
        exclude=exclude
    )


def _validate_proposal(
    repo: RepositoryIO,
    state: PlanningState,
    swim: SwimWeeksState,
    proposal: SwimWeekProposal,
    timestamp: datetime,
) -> SwimWeekContext:
    if proposal.week_start in swim.applied or proposal.context_reference != swim.current_context:
        raise PlanOperationError("Swim proposal requires the current unapplied evidence review")
    context = load_evidence_artifact(repo, proposal.context_reference, SwimWeekContext)
    profile = load_planning_profile_unlocked(repo)
    today = athlete_local_date(profile.training_timezone, now_utc=timestamp)
    _date_gate(proposal.week_start, context.as_of_date, today)
    if (
        context.week_start != proposal.week_start
        or context.generated_at_utc > timestamp
        or context.profile != profile.swim
        or context.training_timezone != profile.training_timezone
    ):
        raise PlanOperationError("Swim profile, target week, or review timing changed")
    reference, prior = _prior_week(repo, swim, proposal.week_start)
    if reference != context.prior_week_reference:
        raise PlanOperationError("Previously applied swim evidence changed")
    evidence, newer_facts = collect_swim_planning_evidence(
        repo,
        profile=profile,
        state=state,
        week_start=proposal.week_start,
        as_of_date=context.as_of_date,
        through_date=today,
    )
    if newer_facts or not _same_reviewed_evidence(context, evidence):
        raise PlanOperationError("Swim training or recovery evidence changed since review")
    validate_swim_prescription(context, proposal, prior)
    return context


def validate_swim_week_file(repo: RepositoryIO, path: Path) -> SwimWeekProposal:
    _, proposal, _ = load_exact_week_file(path, SwimWeekProposal)
    with coordinated_publication_plan_activity_lock(repo, "validate_swim_week"):
        state = required_planning_state_unlocked(repo)
        _validate_proposal(
            repo, state, state.swim or SwimWeeksState(), proposal, validated_utc_timestamp(None)
        )
        return proposal


def approve_swim_week_file(
    repo: RepositoryIO, path: Path, *, now_utc: datetime | None = None
) -> SwimWeekApproval:
    resolved, proposal, digest = load_exact_week_file(path, SwimWeekProposal)
    with coordinated_publication_plan_activity_lock(repo, "approve_swim_week"):
        state = required_planning_state_unlocked(repo)
        swim = state.swim or SwimWeeksState()
        timestamp = validated_utc_timestamp(now_utc)
        context = _validate_proposal(repo, state, swim, proposal, timestamp)
        approval = SwimWeekApproval(
            approval_id=new_planning_id("week_approval"),
            week_start=proposal.week_start,
            plan_id=context.plan_id,
            plan_revision_id=context.plan_revision_id,
            approved_file=str(resolved),
            approved_file_sha256=digest,
            approved_at_utc=timestamp,
        )
        _save_swim_state(repo, state, swim.model_copy(update={"pending": approval}))
        return approval


def _receipt(
    week: AppliedSwimWeek,
    reference: EvidenceArtifactReference,
    status: Literal["applied", "already_applied", "recorded"],
) -> SwimWeekReceipt:
    return SwimWeekReceipt(
        status=status,
        reference=reference,
        week=week,
        workout_ids=[
            f"swim_{week.approval.plan_revision_id}_{index}"
            for index in range(1, len(week.proposal.sessions) + 1)
        ],
    )


def apply_swim_week_file(
    repo: RepositoryIO, path: Path, *, now_utc: datetime | None = None
) -> SwimWeekReceipt:
    resolved, proposal, digest = load_exact_week_file(path, SwimWeekProposal)
    with coordinated_publication_plan_activity_lock(repo, "apply_swim_week"):
        state = required_planning_state_unlocked(repo)
        swim = state.swim or SwimWeeksState()
        existing_reference = swim.applied.get(proposal.week_start)
        if existing_reference is not None:
            existing = _read_applied_week(repo, proposal.week_start, existing_reference)
            if (existing.approval.approved_file, existing.approval.approved_file_sha256) != (
                str(resolved),
                digest,
            ):
                raise PlanOperationError("This swim week already has another applied file")
            return _receipt(existing, existing_reference, "already_applied")
        approval = swim.pending
        if approval is None or (
            approval.week_start,
            approval.approved_file,
            approval.approved_file_sha256,
        ) != (proposal.week_start, str(resolved), digest):
            raise PlanOperationError("Swim application requires the exact approved file and bytes")
        timestamp = validated_utc_timestamp(now_utc)
        context = _validate_proposal(repo, state, swim, proposal, timestamp)
        if (approval.plan_id, approval.plan_revision_id) != (
            context.plan_id,
            context.plan_revision_id,
        ) or not (context.generated_at_utc <= approval.approved_at_utc <= timestamp):
            raise PlanOperationError("Swim approval does not match the reviewed planning revision")
        course = context.profile.course
        assert course is not None
        applied = AppliedSwimWeek(
            approval=approval, proposal=proposal, course=course, applied_at_utc=timestamp
        )
        reference = import_evidence_artifact(repo, applied, artifact_type="applied_swim_week")
        _save_swim_state(
            repo, state, SwimWeeksState(applied={**swim.applied, proposal.week_start: reference})
        )
        return _receipt(applied, reference, "applied")


def load_swim_week(repo: RepositoryIO, week_start: date) -> SwimWeekReceipt:
    with coordinated_plan_lock(repo, "read_swim_week"):
        state = required_planning_state_unlocked(repo)
        reference = state.swim.applied.get(week_start) if state.swim else None
        if reference is None:
            raise PlanOperationError("There is no applied pool plan for that week")
        week = _read_applied_week(repo, week_start, reference)
        return _receipt(week, reference, "recorded")
