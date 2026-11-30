"""Validators that compare a value against a list of subnets (SPEC §6).

Each one first runs its base validator's checks with the base options it was given."""

from __future__ import annotations

from typing import Any, List, Optional, Sequence, Tuple

from ._addr import Network, in_network, is_usable_host, parse_class_list, parse_subnet, parse_subnet_list, prefix_bounds
from ._classes import AddressClass
from ._core import Invalid, ValidationResult, Version, check_bool, check_common, check_version, run
from .ip import check_ip_address
from .ip_range import check_max_size, parse_range


def _entries(subnets: Sequence[str]) -> List[Tuple[str, Network]]:
    return list(zip(subnets, parse_subnet_list("subnets", subnets)))


def _check_bools(**flags: Any) -> None:
    for name, v in flags.items():
        check_bool(name, v)


def validate_ip_in_subnets(
    value: Any,
    *,
    subnets: Sequence[str],
    version: Version = "any",
    allow_zone_id: bool = False,
    allow_unspecified: bool = True,
    allow_private: bool = True,
    reject_classes: Sequence[AddressClass] = (),
    require_usable: bool = False,
) -> ValidationResult:
    """Validate that an address is inside at least one of ``subnets`` (as a usable host, with ``require_usable``)."""
    check_version(version)
    _check_bools(
        allow_zone_id=allow_zone_id,
        allow_unspecified=allow_unspecified,
        allow_private=allow_private,
        require_usable=require_usable,
    )
    rejected = parse_class_list("reject_classes", reject_classes)
    entries = _entries(subnets)

    def check() -> None:
        addr = check_ip_address(check_common(value), version, allow_zone_id, allow_unspecified, allow_private, rejected)
        containing = [(text, net) for text, net in entries if in_network(addr.version, addr.value, net)]
        if not containing:
            raise Invalid("ip.not_in_subnets")
        if require_usable and not any(is_usable_host(addr.version, addr.value, net) for _, net in containing):
            raise Invalid("ip.not_usable_host", {"subnet": containing[0][0]})

    return run(check)


def validate_ip_not_in_subnets(
    value: Any,
    *,
    subnets: Sequence[str],
    version: Version = "any",
    allow_zone_id: bool = False,
    allow_unspecified: bool = True,
    allow_private: bool = True,
    reject_classes: Sequence[AddressClass] = (),
) -> ValidationResult:
    """Validate that an address is in none of ``subnets``."""
    check_version(version)
    _check_bools(allow_zone_id=allow_zone_id, allow_unspecified=allow_unspecified, allow_private=allow_private)
    rejected = parse_class_list("reject_classes", reject_classes)
    entries = _entries(subnets)

    def check() -> None:
        addr = check_ip_address(check_common(value), version, allow_zone_id, allow_unspecified, allow_private, rejected)
        for text, net in entries:
            if in_network(addr.version, addr.value, net):
                raise Invalid("ip.in_subnet", {"subnet": text})

    return run(check)


def _subnet_parser(
    version: Any,
    allow_netmask: bool,
    allow_host_bits: bool,
    min_prefix: Optional[int],
    max_prefix: Optional[int],
) -> Any:
    _check_bools(allow_netmask=allow_netmask, allow_host_bits=allow_host_bits)
    bounds = prefix_bounds(version, min_prefix, max_prefix)
    return lambda s: parse_subnet(
        s, version=version, allow_netmask=allow_netmask, allow_host_bits=allow_host_bits, bounds=bounds
    )


def validate_subnet_in_subnets(
    value: Any,
    *,
    subnets: Sequence[str],
    version: Version = "any",
    allow_netmask: bool = True,
    allow_host_bits: bool = True,
    min_prefix: Optional[int] = None,
    max_prefix: Optional[int] = None,
) -> ValidationResult:
    """Validate that a subnet lies entirely inside one of ``subnets``."""
    check_version(version)
    parse = _subnet_parser(version, allow_netmask, allow_host_bits, min_prefix, max_prefix)
    entries = _entries(subnets)

    def check() -> None:
        net = parse(check_common(value))
        if not any(
            e.version == net.version and e.first <= net.first and net.last <= e.last for _, e in entries
        ):
            raise Invalid("subnet.not_in_subnets")

    return run(check)


def validate_subnet_not_overlapping(
    value: Any,
    *,
    subnets: Sequence[str],
    version: Version = "any",
    allow_netmask: bool = True,
    allow_host_bits: bool = True,
    min_prefix: Optional[int] = None,
    max_prefix: Optional[int] = None,
) -> ValidationResult:
    """Validate that a subnet shares no address with any of ``subnets``."""
    check_version(version)
    parse = _subnet_parser(version, allow_netmask, allow_host_bits, min_prefix, max_prefix)
    entries = _entries(subnets)

    def check() -> None:
        net = parse(check_common(value))
        for text, e in entries:
            if e.version == net.version and net.first <= e.last and e.first <= net.last:
                raise Invalid("subnet.overlaps", {"subnet": text})

    return run(check)


def validate_ip_range_not_overlapping(
    value: Any,
    *,
    subnets: Sequence[str],
    version: Version = "any",
    allow_single: bool = False,
    allow_short: bool = False,
    max_size: Optional[int] = None,
) -> ValidationResult:
    """Validate that an IP range shares no address with any of ``subnets``."""
    check_version(version)
    _check_bools(allow_single=allow_single, allow_short=allow_short)
    check_max_size(max_size)
    entries = _entries(subnets)

    def check() -> None:
        start, end = parse_range(
            check_common(value),
            version=version,
            allow_single=allow_single,
            allow_short=allow_short,
            max_size=max_size,
        )
        for text, e in entries:
            if e.version == start.version and start.value <= e.last and e.first <= end.value:
                raise Invalid("range.overlaps", {"subnet": text})

    return run(check)
