"""Pool course and observed swim measurements."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PoolCourse(BaseModel):
    length: float = Field(gt=0, le=100, allow_inf_nan=False)
    unit: Literal["m", "yd"]

    model_config = ConfigDict(extra="forbid", strict=True)


class PoolObservation(BaseModel):
    """Source measurements whose native unit or counting basis is unspecified."""

    reported_pool_length: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    reported_length_count: int | None = Field(default=None, ge=0)

    model_config = ConfigDict(extra="forbid")


class SwimPublicationStatus(BaseModel):
    provider_acceptance: Literal["unavailable"] = "unavailable"
    device_receipt: Literal["unverified"] = "unverified"


class SwimSynchronizationCapabilities(SwimPublicationStatus):
    sport: Literal["swim"] = "swim"
    local_application: Literal["supported"] = "supported"
    limitations: tuple[str, ...] = (
        "swim_calendar_placement_unapproved",
        "swim_semantic_readback_unverified",
        "swim_provider_fulfillment_unverified",
    )
