"""Exact pool-week proposals and their completed evidence."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from resilio.schemas.activity import ActivitySegment
from resilio.schemas.activity_measurements import ActivityDuration
from resilio.schemas.coaching import SyncEvidenceCoverage
from resilio.schemas.plan_history import EvidenceArtifactReference
from resilio.schemas.profile import PoolSwimProfile, Weekday
from resilio.schemas.recovery_context import RecoveryContext
from resilio.schemas.swimming import PoolCourse, PoolObservation, SwimPublicationStatus
from resilio.schemas.training_state import SportSettings

PositiveCount = Annotated[int, Field(gt=0, strict=True)]
Sha256 = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
SwimRoute = Literal["pool_week", "instructor_assessment", "clarify_goal", "confirm_pool_details"]


class SwimRepeatReport(BaseModel):
    lengths: PositiveCount
    swimming_seconds: PositiveCount | None = None
    rest_seconds_after: int | None = Field(default=None, ge=0, strict=True)

    model_config = ConfigDict(extra="forbid")


class SwimSessionReport(BaseModel):
    local_activity_id: str
    performance_evidence_sha256: Sha256
    course: PoolCourse
    stroke: Literal["freestyle", "other", "mixed"]
    completed_lengths: PositiveCount
    easy_and_controlled: bool
    timing_source: Literal["wall_clock", "coach_timed", "device"] | None = None
    start_type: Literal["push", "dive", "in_water"] | None = None
    equipment: Literal["none", "assisted"] | None = None
    repeats: list[SwimRepeatReport] = Field(default_factory=list, max_length=100)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def repeat_lengths_fit_session(self) -> "SwimSessionReport":
        if sum(repeat.lengths for repeat in self.repeats) > self.completed_lengths:
            raise ValueError("Reported repeat lengths exceed the reported session distance")
        if self.timing_source is None and any(rep.swimming_seconds for rep in self.repeats):
            raise ValueError("A reported repeat time requires its timing source")
        return self


class SwimReviewReport(BaseModel):
    reported_on: date
    recovery: Literal["recovered", "not_recovered", "pain_or_distress", "unknown"]
    sessions: list[SwimSessionReport] = Field(default_factory=list, max_length=28)
    confirmation_reference: str = Field(min_length=1, max_length=500)

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="after")
    def session_reports_are_unique(self) -> "SwimReviewReport":
        if len({item.local_activity_id for item in self.sessions}) != len(self.sessions):
            raise ValueError("Each swim activity can be reported once")
        return self


class CompletedSwim(BaseModel):
    local_activity_id: str
    local_date: date
    performance_evidence_sha256: Sha256
    source_sport_type: str
    pool_observation: PoolObservation | None
    distance_meters: float | None
    duration: ActivityDuration
    recorded_segments: list[ActivitySegment]

    model_config = ConfigDict(extra="forbid")


class SwimRunAllocation(BaseModel):
    plan_revision_id: str | None = None
    expectation_sha256: Sha256 | None = None
    run_days: list[Weekday] = Field(default_factory=list)
    eligible_pool_days: list[Weekday]
    session_budget: int = Field(ge=0, le=7)
    session_limit_minutes: PositiveCount | None = None
    blocker: str | None = None

    model_config = ConfigDict(extra="forbid")


class SwimPlanningEvidence(BaseModel):
    completed_swims: list[CompletedSwim]
    coverage: SyncEvidenceCoverage
    recovery: RecoveryContext
    swim_settings: list[SportSettings]
    run_allocation: SwimRunAllocation

    model_config = ConfigDict(extra="forbid")


class SwimWeekContext(SwimPlanningEvidence):
    schema_version: Literal[1] = 1
    generated_at_utc: AwareDatetime
    week_start: date
    as_of_date: date
    plan_id: str = Field(pattern=r"^plan_swim_[a-f0-9]{16}$")
    plan_revision_id: str = Field(pattern=r"^plan_revision_[a-f0-9]{16}$")
    training_timezone: str
    training_route: SwimRoute
    profile: PoolSwimProfile
    prior_week_reference: EvidenceArtifactReference | None
    report: SwimReviewReport | None


class SwimContextResult(BaseModel):
    reference: EvidenceArtifactReference
    context: SwimWeekContext
    prior_week: AppliedSwimWeek | None


class SwimSet(BaseModel):
    purpose: Literal["warm_up", "technique", "endurance", "cool_down"]
    stroke: Literal["freestyle"]
    repeat_lengths: PositiveCount
    repetitions: int = Field(gt=0, le=100, strict=True)
    rest_seconds_between_repeats: int = Field(ge=0, le=600, strict=True)
    effort: Literal["easy"]
    cue: Literal["relaxed_exhale", "easy_breathing", "body_alignment"] | None = None

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="after")
    def rest_is_between_repeats(self) -> "SwimSet":
        if (self.repetitions > 1) != (self.rest_seconds_between_repeats > 0):
            raise ValueError("Multiple repeats require explicit rest between repeats")
        return self


class SwimSession(BaseModel):
    time_limit_minutes: PositiveCount
    sets: list[SwimSet] = Field(min_length=1, max_length=10)
    rest_seconds_between_sets: int = Field(default=0, ge=0, le=600, strict=True)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def rest_fits_time_limit(self) -> "SwimSession":
        if (len(self.sets) > 1) != (self.rest_seconds_between_sets > 0):
            raise ValueError("Multiple sets require explicit rest between sets")
        planned_rest = (
            sum((block.repetitions - 1) * block.rest_seconds_between_repeats for block in self.sets)
            + (len(self.sets) - 1) * self.rest_seconds_between_sets
        )
        if planned_rest >= self.time_limit_minutes * 60:
            raise ValueError("Planned rest leaves no swimming time within the pool booking")
        return self

    @property
    def total_lengths(self) -> int:
        return sum(block.repeat_lengths * block.repetitions for block in self.sets)


class SwimWeekProposal(BaseModel):
    schema_version: Literal[1] = 1
    week_start: date
    context_reference: EvidenceArtifactReference
    sessions: list[SwimSession] = Field(min_length=1, max_length=7)
    decision_reason: str = Field(min_length=1, max_length=1000)

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="after")
    def correct_context_type(self) -> "SwimWeekProposal":
        if self.week_start.weekday() != 0:
            raise ValueError("Swim training weeks begin on Monday")
        if self.context_reference.artifact_type != "swim_week_context":
            raise ValueError("Swim proposals require immutable swim-week context")
        return self


class SwimWeekApproval(BaseModel):
    approval_id: str = Field(pattern=r"^week_approval_[a-f0-9]{16}$")
    week_start: date
    plan_id: str
    plan_revision_id: str
    approved_file: str = Field(min_length=1)
    approved_file_sha256: Sha256
    approved_at_utc: AwareDatetime

    model_config = ConfigDict(extra="forbid")


class AppliedSwimWeek(BaseModel):
    approval: SwimWeekApproval
    proposal: SwimWeekProposal
    course: PoolCourse
    applied_at_utc: AwareDatetime

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def approval_matches_applied_week(self) -> "AppliedSwimWeek":
        if (
            self.approval.week_start != self.proposal.week_start
            or self.applied_at_utc < self.approval.approved_at_utc
        ):
            raise ValueError("Swim week application must match and follow its approval")
        return self


class SwimWeeksState(BaseModel):
    current_context: EvidenceArtifactReference | None = None
    pending: SwimWeekApproval | None = None
    applied: dict[date, EvidenceArtifactReference] = Field(default_factory=dict)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def applied_weeks_have_exact_authority(self) -> "SwimWeeksState":
        if self.current_context and self.current_context.artifact_type != "swim_week_context":
            raise ValueError("Current swim evidence requires a swim-week context")
        if self.pending is not None and self.current_context is None:
            raise ValueError("Pending swim approval requires a current swim-week context")
        if any(day.weekday() != 0 for day in self.applied):
            raise ValueError("Applied swim weeks must begin on Monday")
        if any(ref.artifact_type != "applied_swim_week" for ref in self.applied.values()):
            raise ValueError("Applied swim state requires applied-week artifacts")
        if self.pending is not None and self.pending.week_start in self.applied:
            raise ValueError("An applied swim week may not also have a pending approval")
        return self


class SwimWeekReceipt(SwimPublicationStatus):
    status: Literal["applied", "already_applied", "recorded"]
    reference: EvidenceArtifactReference
    week: AppliedSwimWeek
    workout_ids: list[str]
