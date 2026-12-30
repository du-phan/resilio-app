"""Presentation-neutral pool-week operations."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import TypeVar

from resilio.core.activity_sync.archive import ActivityArchiveError
from resilio.core.locking import OperationLockError
from resilio.core.planning.errors import PlanOperationError
from resilio.core.planning.swim_weeks import (
    apply_swim_week_file,
    approve_swim_week_file,
    create_swim_week_context,
    load_swim_week,
    validate_swim_week_file,
)
from resilio.core.repository import RepositoryIO
from resilio.schemas.swim_planning import (
    SwimContextResult,
    SwimReviewReport,
    SwimWeekApproval,
    SwimWeekProposal,
    SwimWeekReceipt,
)

T = TypeVar("T")


@dataclass(frozen=True)
class SwimPlanningError:
    error_type: str
    message: str


def _result(operation: Callable[[], T]) -> T | SwimPlanningError:
    try:
        return operation()
    except (
        ActivityArchiveError,
        OperationLockError,
        PlanOperationError,
        OSError,
        ValueError,
    ) as exc:
        return SwimPlanningError("validation", str(exc))


def create_pool_week_context(
    week_start: date, as_of_date: date, report: SwimReviewReport | None
) -> SwimContextResult | SwimPlanningError:
    return _result(
        lambda: create_swim_week_context(
            RepositoryIO(), week_start=week_start, as_of_date=as_of_date, report=report
        )
    )


def validate_pool_week(path: Path) -> SwimWeekProposal | SwimPlanningError:
    return _result(lambda: validate_swim_week_file(RepositoryIO(), path))


def approve_pool_week(path: Path) -> SwimWeekApproval | SwimPlanningError:
    return _result(lambda: approve_swim_week_file(RepositoryIO(), path))


def apply_pool_week(path: Path) -> SwimWeekReceipt | SwimPlanningError:
    return _result(lambda: apply_swim_week_file(RepositoryIO(), path))


def get_pool_week(week_start: date) -> SwimWeekReceipt | SwimPlanningError:
    return _result(lambda: load_swim_week(RepositoryIO(), week_start))
