"""IP address validators (SPEC §3)."""

from __future__ import annotations

from typing import Any, Sequence

from ._addr import Address, AddressError, check_version_matches, in_network, is_private, parse_ip, parse_subnet_list
from ._core import Invalid, ValidationResult, Version, check_bool, check_common, check_version, run


def check_ip(value: str, version: Any, allow_zone_id: bool) -> Address:
    """Checks 1-4 of SPEC §3.1 on a value that already passed the common checks."""
    try:
        addr = parse_ip(value)
    except AddressError as e:
        raise Invalid("ip.leading_zero" if e.kind == "leading_zero" else "ip.invalid") from None
    check_version_matches("ip", version, addr.version)
    if addr.zone is not None and not allow_zone_id:
        raise Invalid("ip.zone_id_not_allowed")
    return addr


def validate_ip_address(
    value: Any,
    *,
    version: Version = "any",
    allow_zone_id: bool = False,
    allow_unspecified: bool = True,
    allow_private: bool = True,
) -> ValidationResult:
    """Validate an IPv4 or IPv6 address, e.g. ``192.0.2.1`` or ``2001:db8::1``."""
    check_version(version)
    check_bool("allow_zone_id", allow_zone_id)
    check_bool("allow_unspecified", allow_unspecified)
    check_bool("allow_private", allow_private)

    def check() -> None:
        addr = check_ip(check_common(value), version, allow_zone_id)
        if not allow_unspecified and addr.value == 0:
            raise Invalid("ip.unspecified")
        if not allow_private and is_private(addr):
            raise Invalid("ip.private")

    return run(check)


def validate_private_ip_address(
    value: Any,
    *,
    version: Version = "any",
    allow_zone_id: bool = False,
    additional_ranges: Sequence[str] = (),
) -> ValidationResult:
    """Validate that an address is private (RFC 1918 / RFC 4193) or in ``additional_ranges``."""
    check_version(version)
    check_bool("allow_zone_id", allow_zone_id)
    extra = parse_subnet_list("additional_ranges", additional_ranges)

    def check() -> None:
        addr = check_ip(check_common(value), version, allow_zone_id)
        if not is_private(addr) and not any(in_network(addr.version, addr.value, n) for n in extra):
            raise Invalid("ip.not_private")

    return run(check)
