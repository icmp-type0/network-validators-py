"""Port validators (SPEC §8)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from ._core import Invalid, ValidationResult, check_bool, check_common, is_ascii_digits, run

PORT_MAX = 65535


def _check_port(s: str, allow_zero: bool, position: Optional[str] = None) -> int:
    extra: Dict[str, Any] = {"position": position} if position else {}
    if not is_ascii_digits(s):
        raise Invalid("port.invalid", extra)
    if len(s) > 1 and s[0] == "0":
        raise Invalid("port.leading_zero", extra)
    minimum = 0 if allow_zero else 1
    n = int(s) if len(s) <= 5 else PORT_MAX + 1
    if not (minimum <= n <= PORT_MAX):
        raise Invalid("port.out_of_range", {"min": minimum, "max": PORT_MAX, **extra})
    return n


def _check_port_range(s: str, allow_zero: bool) -> None:
    if s.count("-") != 1:
        raise Invalid("port_range.invalid")
    low_s, _, high_s = s.partition("-")
    low_s, high_s = low_s.strip(" "), high_s.strip(" ")
    if low_s == "" or high_s == "":
        raise Invalid("port_range.invalid")
    low = _check_port(low_s, allow_zero, "start")
    high = _check_port(high_s, allow_zero, "end")
    if low > high:
        raise Invalid("port_range.descending")


def validate_port(value: Any, *, allow_zero: bool = False) -> ValidationResult:
    """Validate a TCP/UDP port number such as ``443``."""
    check_bool("allow_zero", allow_zero)
    return run(lambda: _check_port(check_common(value), allow_zero))


def validate_port_range(value: Any, *, allow_zero: bool = False) -> ValidationResult:
    """Validate a port range such as ``8000-8080``."""
    check_bool("allow_zero", allow_zero)
    return run(lambda: _check_port_range(check_common(value), allow_zero))


def validate_port_list(value: Any, *, allow_zero: bool = False, allow_ranges: bool = True) -> ValidationResult:
    """Validate a comma-separated list of ports and ranges such as ``80, 443, 8000-8080``."""
    check_bool("allow_zero", allow_zero)
    check_bool("allow_ranges", allow_ranges)

    def check() -> None:
        for index, raw in enumerate(check_common(value).split(",")):
            item = raw.strip(" ")
            if item == "":
                raise Invalid("port_list.empty_item", {"index": index})
            is_range = "-" in item
            if is_range and not allow_ranges:
                raise Invalid("port_list.range_not_allowed", {"index": index})
            try:
                if is_range:
                    _check_port_range(item, allow_zero)
                else:
                    _check_port(item, allow_zero)
            except Invalid as e:
                raise Invalid("port_list.invalid_item", {"index": index, "reason": e.code}) from None

    return run(check)
