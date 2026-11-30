"""Netmask and subnet validators (SPEC §4)."""

from __future__ import annotations

from typing import Any, Optional, Sequence

from ._addr import PRIVATE_NETWORKS, AddressError, netmask_prefix, parse_subnet, parse_subnet_list, prefix_bounds
from ._core import Invalid, ValidationResult, Version, check_bool, check_common, check_version, run


def validate_netmask(value: Any) -> ValidationResult:
    """Validate a dotted IPv4 netmask such as ``255.255.255.0``."""

    def check() -> None:
        try:
            netmask_prefix(check_common(value))
        except AddressError:
            raise Invalid("netmask.invalid") from None
        except ValueError:
            raise Invalid("netmask.not_contiguous") from None

    return run(check)


def validate_subnet(
    value: Any,
    *,
    version: Version = "any",
    allow_netmask: bool = True,
    allow_host_bits: bool = True,
    min_prefix: Optional[int] = None,
    max_prefix: Optional[int] = None,
) -> ValidationResult:
    """Validate a subnet: ``10.0.0.0/8``, ``10.0.0.0/255.0.0.0``, ``10.0.0.0 255.0.0.0`` or ``2001:db8::/32``."""
    check_version(version)
    check_bool("allow_netmask", allow_netmask)
    check_bool("allow_host_bits", allow_host_bits)
    bounds = prefix_bounds(version, min_prefix, max_prefix)
    return run(
        lambda: parse_subnet(
            check_common(value),
            version=version,
            allow_netmask=allow_netmask,
            allow_host_bits=allow_host_bits,
            bounds=bounds,
        )
    )


def validate_private_subnet(
    value: Any,
    *,
    version: Version = "any",
    allow_netmask: bool = True,
    allow_host_bits: bool = True,
    min_prefix: Optional[int] = None,
    max_prefix: Optional[int] = None,
    additional_ranges: Sequence[str] = (),
) -> ValidationResult:
    """Validate that a whole subnet lies inside one private range or one of ``additional_ranges``."""
    check_version(version)
    check_bool("allow_netmask", allow_netmask)
    check_bool("allow_host_bits", allow_host_bits)
    bounds = prefix_bounds(version, min_prefix, max_prefix)
    allowed = PRIVATE_NETWORKS + parse_subnet_list("additional_ranges", additional_ranges)

    def check() -> None:
        net = parse_subnet(
            check_common(value),
            version=version,
            allow_netmask=allow_netmask,
            allow_host_bits=allow_host_bits,
            bounds=bounds,
        )
        if not any(
            r.version == net.version and r.first <= net.first and net.last <= r.last for r in allowed
        ):
            raise Invalid("subnet.not_private")

    return run(check)


def validate_ip_interface(
    value: Any,
    *,
    version: Version = "any",
    allow_netmask: bool = True,
    min_prefix: Optional[int] = None,
    max_prefix: Optional[int] = None,
) -> ValidationResult:
    """Validate an interface address such as ``10.0.0.5/24``: a usable host (SPEC §2.8) with its subnet."""
    check_version(version)
    check_bool("allow_netmask", allow_netmask)
    bounds = prefix_bounds(version, min_prefix, max_prefix)

    def check() -> None:
        net = parse_subnet(check_common(value), version=version, allow_netmask=allow_netmask, bounds=bounds)
        if net.version == 4 and net.prefix <= 30 or net.version == 6 and net.prefix <= 126:
            if net.address == net.first:
                raise Invalid("interface.network_address")
            if net.version == 4 and net.address == net.last:
                raise Invalid("interface.broadcast_address")

    return run(check)
