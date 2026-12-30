"""Read and digest the exact byte snapshot used for weekly approval."""

from hashlib import sha256
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from resilio.core.planning.errors import PlanOperationError

T = TypeVar("T", bound=BaseModel)


def load_exact_week_file(path: Path, schema: type[T]) -> tuple[Path, T, str]:
    path = path.expanduser().absolute()
    if any(candidate.is_symlink() for candidate in [path, *path.parents]):
        raise PlanOperationError("Approved week file and ancestors cannot be symlinks")
    try:
        payload = path.read_bytes()
        return path.resolve(), schema.model_validate_json(payload), sha256(payload).hexdigest()
    except OSError as exc:
        raise PlanOperationError(f"Approved week file could not be read: {exc}") from exc
    except ValueError as exc:
        raise PlanOperationError(f"Approved week file is invalid: {exc}") from exc
