"""Input validation shared by the CLI, GUI and privileged helper."""

from __future__ import annotations

import math

from .constants import FACTOR_MAX, FACTOR_MIN


class ValidationError(ValueError):
    """Raised when a user supplied value is not valid."""


def validate_factor(value: object) -> float:
    """Return a validated animation slow-down factor."""
    try:
        factor = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Faktor animasi tidak valid: {value!r}") from exc

    if not math.isfinite(factor):
        raise ValidationError("Faktor animasi harus berupa angka finite.")

    if factor < FACTOR_MIN or factor > FACTOR_MAX:
        raise ValidationError(
            f"Faktor animasi harus antara {FACTOR_MIN:g} dan {FACTOR_MAX:g}."
        )

    return round(factor, 3)


def validate_threads(value: object) -> int:
    """Validate the optional llvmpipe thread count (0 = auto)."""
    try:
        threads = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Jumlah thread tidak valid: {value!r}") from exc

    if threads < 0 or threads > 32:
        raise ValidationError("Jumlah thread harus antara 0 dan 32.")

    return threads


def parse_bool(value: object) -> bool:
    """Parse common truthy/falsey CLI values."""
    if isinstance(value, bool):
        return value

    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on", "ya"}:
        return True
    if text in {"0", "false", "no", "off", "tidak"}:
        return False

    raise ValidationError(f"Nilai boolean tidak valid: {value!r}")
