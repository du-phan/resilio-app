"""Athlete-confirmed profile contracts.

Provider observations do not live in this document. They remain in the
wellness and sport-settings archives and are exposed as read-only candidates.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
    model_validator,
)

from resilio.schemas.activity import SportType, is_running_sport
from resilio.schemas.swimming import PoolCourse
from resilio.schemas.weather import WeatherLocation


class Weekday(str, Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


class GoalType(str, Enum):
    FIVE_K = "5k"
    TEN_K = "10k"
    HALF_MARATHON = "half_marathon"
    MARATHON = "marathon"
    GENERAL_FITNESS = "general_fitness"


class DetailLevel(str, Enum):
    BRIEF = "brief"
    MODERATE = "moderate"
    DETAILED = "detailed"


class CoachingStyle(str, Enum):
    ANALYTICAL = "analytical"


class IntensityMetric(str, Enum):
    PACE = "pace"
    HEART_RATE = "heart_rate"
    RPE = "rpe"


class PauseReason(str, Enum):
    FOCUS_RUNNING = "focus_running"
    INJURY = "injury"
    ILLNESS = "illness"
    OFF_SEASON = "off_season"
    OTHER = "other"


class TypicalIntensity(str, Enum):
    EASY = "easy"
    MODERATE = "moderate"
    HARD = "hard"
    MODERATE_TO_HARD = "moderate_to_hard"


class Goal(BaseModel):
    type: GoalType
    target_date: date | None = None
    target_finish_time_seconds: int | None = Field(default=None, gt=0)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_goal(self) -> "Goal":
        if self.type == GoalType.GENERAL_FITNESS and self.target_finish_time_seconds:
            raise ValueError("general_fitness goals cannot have a target finish time")
        return self


class TrainingConstraints(BaseModel):
    unavailable_run_days: list[Weekday] = Field(default_factory=list)
    minimum_run_days_per_week: int = Field(ge=0, le=7)
    maximum_run_days_per_week: int = Field(ge=0, le=7)
    maximum_session_duration_minutes: int | None = Field(default=90, gt=0)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_availability(self) -> "TrainingConstraints":
        if self.minimum_run_days_per_week > self.maximum_run_days_per_week:
            raise ValueError("minimum_run_days_per_week cannot exceed maximum_run_days_per_week")
        if len(set(self.unavailable_run_days)) != len(self.unavailable_run_days):
            raise ValueError("unavailable_run_days cannot contain duplicates")
        available_days = 7 - len(self.unavailable_run_days)
        if self.minimum_run_days_per_week > available_days:
            raise ValueError("minimum_run_days_per_week exceeds the number of available days")
        return self


class RunSameDayPermission(str, Enum):
    ALLOWED = "allowed"
    PROHIBITED = "prohibited"


class FlexibleWeeklyParticipation(BaseModel):
    """Non-binding weekly expectation whose exact dates remain athlete-owned."""

    kind: Literal["flexible_weekly"] = "flexible_weekly"
    expected_sessions_per_week: int = Field(ge=1, le=7)

    model_config = ConfigDict(extra="forbid")


class RecurringWeeklyParticipation(BaseModel):
    """Athlete-owned sessions on durable weekdays used as run constraints."""

    kind: Literal["recurring_weekly"] = "recurring_weekly"
    weekdays: list[Weekday] = Field(min_length=1, max_length=7)
    run_same_day_permission: RunSameDayPermission

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def weekdays_are_unique(self) -> "RecurringWeeklyParticipation":
        if len(self.weekdays) != len(set(self.weekdays)):
            raise ValueError("recurring athlete-managed sport weekdays must be unique")
        return self


AthleteManagedParticipation = Annotated[
    FlexibleWeeklyParticipation | RecurringWeeklyParticipation,
    Field(discriminator="kind"),
]


class AthleteManagedSport(BaseModel):
    """Future participation context whose scheduling and execution belong to the athlete."""

    sport_name: str = Field(min_length=1)
    participation_pattern: AthleteManagedParticipation
    typical_session_duration_minutes: int = Field(default=60, gt=0)
    athlete_reported_typical_intensity: TypicalIntensity = TypicalIntensity.MODERATE
    active: bool = True
    pause_reason: PauseReason | None = None
    paused_on: date | None = None
    athlete_context_note: str | None = Field(default=None, max_length=2_000)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_pause_state(self) -> "AthleteManagedSport":
        cleaned_name = self.sport_name.strip()
        if not cleaned_name:
            raise ValueError("sport_name cannot be blank")
        try:
            canonical_sport = SportType(cleaned_name.casefold())
        except ValueError as exc:
            raise ValueError("sport_name must be a canonical Resilio sport type") from exc
        if is_running_sport(canonical_sport):
            raise ValueError("running variants cannot be athlete-managed sports")
        self.sport_name = canonical_sport.value
        has_pause_reason = self.pause_reason is not None
        has_pause_date = self.paused_on is not None
        if self.active and (has_pause_reason or has_pause_date):
            raise ValueError("active athlete-managed sport cannot carry pause metadata")
        if not self.active and not has_pause_reason:
            raise ValueError("inactive athlete-managed sports require a pause_reason")
        if not self.active and not has_pause_date:
            raise ValueError("inactive athlete-managed sports require a paused_on date")
        return self


class RunningFirstTrainingPriority(BaseModel):
    kind: Literal["running_first"] = "running_first"

    model_config = ConfigDict(extra="forbid")


class BalancedTrainingPriority(BaseModel):
    kind: Literal["balanced"] = "balanced"

    model_config = ConfigDict(extra="forbid")


class AthleteManagedSportFirstPriority(BaseModel):
    kind: Literal["athlete_managed_sport_first"] = "athlete_managed_sport_first"
    sport_name: str = Field(min_length=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("sport_name")
    @classmethod
    def sport_name_is_canonical_non_run(cls, value: str) -> str:
        try:
            sport = SportType(value.strip().casefold())
        except ValueError as exc:
            raise ValueError("priority sport_name must be a canonical Resilio sport type") from exc
        if is_running_sport(sport):
            raise ValueError("athlete-managed sport priority cannot reference running")
        return sport.value


TrainingPriority = Annotated[
    RunningFirstTrainingPriority | BalancedTrainingPriority | AthleteManagedSportFirstPriority,
    Field(discriminator="kind"),
]


class CommunicationPreferences(BaseModel):
    detail_level: DetailLevel = DetailLevel.MODERATE
    coaching_style: CoachingStyle = CoachingStyle.ANALYTICAL
    intensity_metric: IntensityMetric = IntensityMetric.PACE

    model_config = ConfigDict(extra="forbid")


WeatherPreferences = WeatherLocation


class PBEntry(BaseModel):
    elapsed_time_seconds: int = Field(gt=0)
    performance_date: date
    vdot: float = Field(ge=30.0, le=85.0)

    model_config = ConfigDict(extra="forbid")


class PoolSwimGoal(BaseModel):
    kind: Literal["freestyle_endurance", "needs_clarification"]
    description: str = Field(min_length=1, max_length=500)

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PoolSwimProfile(BaseModel):
    adult_confirmed: bool
    declared_level: Literal["beginner", "improver", "established", "unsure"]
    lane_competency: Literal[
        "float_only", "uncertain", "one_freestyle_length", "repeatable_freestyle"
    ]
    goal: PoolSwimGoal
    course: PoolCourse | None = None
    supervised_pool_access: bool | None = None
    available_weekdays: list[Weekday] = Field(default_factory=list)
    maximum_sessions_per_week: int | None = Field(default=None, ge=1, le=7, strict=True)
    session_limit_minutes: int | None = Field(default=None, gt=0, le=480, strict=True)
    comfortable_repeat_lengths: int | None = Field(default=None, gt=0, strict=True)
    comfortable_session_lengths: int | None = Field(default=None, gt=0, strict=True)
    comfortable_sessions_per_week: int | None = Field(default=None, ge=1, le=7, strict=True)
    allow_same_day_as_running: bool = False
    confirmed_swim_expectation_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    confirmation_reference: str = Field(min_length=1, max_length=500)

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="after")
    def validate_swim_availability(self) -> "PoolSwimProfile":
        if len(set(self.available_weekdays)) != len(self.available_weekdays):
            raise ValueError("Swim availability weekdays must be unique")
        if self.comfortable_repeat_lengths and self.comfortable_session_lengths:
            if self.comfortable_repeat_lengths > self.comfortable_session_lengths:
                raise ValueError("Comfortable repeat cannot exceed comfortable session distance")
        if self.lane_competency == "one_freestyle_length" and (
            (self.comfortable_repeat_lengths or 1) != 1
            or (self.comfortable_session_lengths or 1) != 1
        ):
            raise ValueError("A single comfortable length does not establish repeatability")
        return self


class PoolSwimConfirmation(BaseModel):
    swim: PoolSwimProfile
    athlete_name: str | None = None
    training_timezone: str | None = None
    existing_swim_expectation_covers_pool: bool = False

    model_config = ConfigDict(extra="forbid")


class AthleteProfile(BaseModel):
    schema_version: Literal[3] = 3
    athlete_name: str = Field(min_length=1)
    created_on: date
    training_timezone: str = Field(min_length=1)
    age_years: int | None = Field(default=None, ge=0, le=120)
    running_experience_years: float | None = Field(default=None, ge=0)
    personal_bests_by_distance: dict[str, PBEntry] = Field(default_factory=dict)
    constraints: TrainingConstraints
    athlete_managed_sports: list[AthleteManagedSport] = Field(default_factory=list)
    training_priority: TrainingPriority = Field(default_factory=BalancedTrainingPriority)
    goal: Goal = Field(default_factory=lambda: Goal(type=GoalType.GENERAL_FITNESS))
    preferences: CommunicationPreferences = Field(default_factory=CommunicationPreferences)
    weather_preferences: WeatherPreferences | None = None
    swim: PoolSwimProfile | None = None

    model_config = ConfigDict(extra="forbid")

    @model_serializer(mode="wrap")
    def serialize_confirmed_fields(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        payload: dict[str, Any] = handler(self)
        if self.swim is None:
            payload.pop("swim", None)
        return payload

    @field_validator("training_timezone")
    @classmethod
    def training_timezone_is_iana(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("training_timezone must be a recognized IANA timezone") from exc
        return value

    @model_validator(mode="after")
    def validate_profile(self) -> "AthleteProfile":
        cleaned_name = self.athlete_name.strip()
        if not cleaned_name:
            raise ValueError("athlete_name cannot be blank")
        self.athlete_name = cleaned_name
        if self.swim and self.swim.adult_confirmed and self.age_years is not None:
            if self.age_years < 18:
                raise ValueError("Adult swim confirmation conflicts with the athlete's age")
        normalized_sports = [sport.sport_name.casefold() for sport in self.athlete_managed_sports]
        if len(set(normalized_sports)) != len(normalized_sports):
            raise ValueError("athlete-managed sports must have unique sport names")
        if isinstance(self.training_priority, AthleteManagedSportFirstPriority):
            active_sports = {
                sport.sport_name for sport in self.athlete_managed_sports if sport.active
            }
            if self.training_priority.sport_name not in active_sports:
                raise ValueError(
                    "athlete-managed sport priority must reference an active "
                    "athlete-managed sport"
                )
        return self

    @property
    def peak_vdot(self) -> float | None:
        values = [entry.vdot for entry in self.personal_bests_by_distance.values()]
        return max(values, default=None)

    @property
    def active_swim_expectation(self) -> AthleteManagedSport | None:
        return next(
            (
                sport
                for sport in self.athlete_managed_sports
                if sport.active and sport.sport_name == "swim"
            ),
            None,
        )
