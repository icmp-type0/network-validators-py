"""Result type, common checks and option checks shared by all validators (SPEC §1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Literal, Optional, Union

from ._codes import ErrorCode

Version = Union[Literal[4], Literal[6], Literal["any"]]

ASCII_DIGITS = frozenset("0123456789")
_ASCII_WHITESPACE = frozenset(" \t\n\r\x0b\x0c")


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of a validation. Truthy when valid.

    ``code`` is None exactly when the result is valid. Type checkers can't narrow it from
    ``if not result``, so test ``if result.code is not None`` to get it typed as :data:`ErrorCode`.
    """

    valid: bool
    code: Optional[ErrorCode] = None
    details: Dict[str, Any] = field(default_factory=dict)

    def __bool__(self) -> bool:
        return self.valid


class Invalid(Exception):
    """Internal signal for a validation failure; converted to a ValidationResult."""

    def __init__(self, code: ErrorCode, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(code)
        self.code = code
        self.details = details or {}

    def result(self) -> ValidationResult:
        return ValidationResult(False, self.code, dict(self.details))


def run(check: Callable[[], Any]) -> ValidationResult:
    """Run a check that raises Invalid on failure and return the result."""
    try:
        check()
    except Invalid as e:
        return e.result()
    return ValidationResult(True)


def check_common(value: Any) -> str:
    """SPEC §1.4. Returns the value typed as str."""
    if not isinstance(value, str):
        raise Invalid("not_string")
    if value == "":
        raise Invalid("empty")
    if value[0] in _ASCII_WHITESPACE or value[-1] in _ASCII_WHITESPACE:
        raise Invalid("whitespace")
    return value


def is_ascii_digits(s: str) -> bool:
    return s != "" and all(c in ASCII_DIGITS for c in s)


# --- option checks (configuration errors, SPEC §1.3) -------------------------


def check_version(version: Any) -> None:
    if version == "any" and isinstance(version, str):
        return
    if type(version) is int and version in (4, 6):
        return
    raise ValueError(f"version must be 4, 6 or 'any', got {version!r}")


def check_bool(name: str, value: Any) -> None:
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a bool, got {value!r}")
