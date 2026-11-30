"""IP range validator (SPEC §5)."""

from __future__ import annotations

from typing import Any, Optional, Tuple

from ._addr import Address, AddressError, check_version_matches, parse_ip
from ._core import Invalid, ValidationResult, Version, check_bool, check_common, check_version, is_ascii_digits, run


def _range_address(s: str, position: str) -> Address:
    try:
        addr = parse_ip(s)
    except AddressError:
        raise Invalid("range.invalid_address", {"position": position}) from None
    if addr.zone is not None:
        raise Invalid("range.invalid_address", {"position": position})
    return addr


def check_max_size(max_size: Any) -> None:
    """SPEC §5.1 max_size: None (unset) or a positive integer. Raises TypeError/ValueError."""
    if max_size is None:
        return
    if type(max_size) is not int:
        raise TypeError(f"max_size must be a positive integer, got {max_size!r}")
    if max_size < 1:
        raise ValueError(f"max_size must be a positive integer, got {max_size}")


def _short_end(start: Address, end_s: str) -> Address:
    """SPEC §5.1 short form: the end gives the start's last octet."""
    if len(end_s) > 3 or (len(end_s) > 1 and end_s[0] == "0") or int(end_s) > 255:
        raise Invalid("range.invalid_address", {"position": "end"})
    return Address(4, (start.value & ~0xFF) | int(end_s))


def parse_range(
    value: str,
    *,
    version: Any = "any",
    allow_single: bool = False,
    allow_short: bool = False,
    max_size: Optional[int] = None,
) -> Tuple[Address, Address]:
    """Checks 1-7 of SPEC §5.1 on a value that already passed the common checks.
    ``max_size`` must already have passed check_max_size()."""
    dashes = value.count("-")
    if dashes > 1 or (dashes == 0 and not allow_single):
        raise Invalid("range.invalid")
    if dashes == 0:
        start_s = end_s = value
    else:
        start_s, _, end_s = value.partition("-")
        start_s, end_s = start_s.strip(" "), end_s.strip(" ")
        if start_s == "" or end_s == "":
            raise Invalid("range.invalid")

    start = _range_address(start_s, "start")
    if allow_short and start.version == 4 and is_ascii_digits(end_s):
        end = _short_end(start, end_s)
    else:
        end = _range_address(end_s, "end")
    if start.version != end.version:
        raise Invalid("range.mixed_versions")
    check_version_matches("range", version, start.version)
    if start.value > end.value:
        raise Invalid("range.descending")
    if max_size is not None and end.value - start.value + 1 > max_size:
        raise Invalid("range.too_large", {"max": max_size})
    return start, end


def validate_ip_range(
    value: Any,
    *,
    version: Version = "any",
    allow_single: bool = False,
    allow_short: bool = False,
    max_size: Optional[int] = None,
) -> ValidationResult:
    """Validate an IP range such as ``10.0.0.1-10.0.0.50`` (or ``10.0.0.1-50`` with ``allow_short``)."""
    check_version(version)
    check_bool("allow_single", allow_single)
    check_bool("allow_short", allow_short)
    check_max_size(max_size)
    return run(
        lambda: parse_range(
            check_common(value),
            version=version,
            allow_single=allow_single,
            allow_short=allow_short,
            max_size=max_size,
        )
    )
