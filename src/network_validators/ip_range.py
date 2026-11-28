"""IP range validator (SPEC §5)."""

from __future__ import annotations

from typing import Any, Tuple

from ._addr import Address, AddressError, check_version_matches, parse_ip
from ._core import Invalid, ValidationResult, Version, check_bool, check_common, check_version, run


def _range_address(s: str, position: str) -> Address:
    try:
        addr = parse_ip(s)
    except AddressError:
        raise Invalid("range.invalid_address", {"position": position}) from None
    if addr.zone is not None:
        raise Invalid("range.invalid_address", {"position": position})
    return addr


def parse_range(value: str, *, version: Any = "any", allow_single: bool = False) -> Tuple[Address, Address]:
    """Checks 1-6 of SPEC §5.1 on a value that already passed the common checks."""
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
    end = _range_address(end_s, "end")
    if start.version != end.version:
        raise Invalid("range.mixed_versions")
    check_version_matches("range", version, start.version)
    if start.value > end.value:
        raise Invalid("range.descending")
    return start, end


def validate_ip_range(value: Any, *, version: Version = "any", allow_single: bool = False) -> ValidationResult:
    """Validate an IP range such as ``10.0.0.1-10.0.0.50``."""
    check_version(version)
    check_bool("allow_single", allow_single)
    return run(lambda: parse_range(check_common(value), version=version, allow_single=allow_single))
