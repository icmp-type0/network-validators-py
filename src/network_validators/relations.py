"""Validators that compare a value against a list of subnets (SPEC §6)."""

from __future__ import annotations

from typing import Any, List, Sequence, Tuple

from ._addr import Network, in_network, parse_subnet, parse_subnet_list
from ._core import Invalid, ValidationResult, Version, check_common, check_version, run
from .ip import check_ip
from .ip_range import parse_range


def _entries(subnets: Sequence[str]) -> List[Tuple[str, Network]]:
    return list(zip(subnets, parse_subnet_list("subnets", subnets)))


def validate_ip_in_subnets(value: Any, *, subnets: Sequence[str], version: Version = "any") -> ValidationResult:
    """Validate that an address is inside at least one of ``subnets``."""
    check_version(version)
    entries = _entries(subnets)

    def check() -> None:
        addr = check_ip(check_common(value), version, False)
        if not any(in_network(addr.version, addr.value, net) for _, net in entries):
            raise Invalid("ip.not_in_subnets")

    return run(check)


def validate_ip_not_in_subnets(value: Any, *, subnets: Sequence[str], version: Version = "any") -> ValidationResult:
    """Validate that an address is in none of ``subnets``."""
    check_version(version)
    entries = _entries(subnets)

    def check() -> None:
        addr = check_ip(check_common(value), version, False)
        for text, net in entries:
            if in_network(addr.version, addr.value, net):
                raise Invalid("ip.in_subnet", {"subnet": text})

    return run(check)


def validate_subnet_in_subnets(value: Any, *, subnets: Sequence[str], version: Version = "any") -> ValidationResult:
    """Validate that a subnet lies entirely inside one of ``subnets``."""
    check_version(version)
    entries = _entries(subnets)

    def check() -> None:
        net = parse_subnet(check_common(value), version=version)
        if not any(
            e.version == net.version and e.first <= net.first and net.last <= e.last for _, e in entries
        ):
            raise Invalid("subnet.not_in_subnets")

    return run(check)


def validate_subnet_not_overlapping(value: Any, *, subnets: Sequence[str], version: Version = "any") -> ValidationResult:
    """Validate that a subnet shares no address with any of ``subnets``."""
    check_version(version)
    entries = _entries(subnets)

    def check() -> None:
        net = parse_subnet(check_common(value), version=version)
        for text, e in entries:
            if e.version == net.version and net.first <= e.last and e.first <= net.last:
                raise Invalid("subnet.overlaps", {"subnet": text})

    return run(check)


def validate_ip_range_not_overlapping(value: Any, *, subnets: Sequence[str], version: Version = "any") -> ValidationResult:
    """Validate that an IP range shares no address with any of ``subnets``."""
    check_version(version)
    entries = _entries(subnets)

    def check() -> None:
        start, end = parse_range(check_common(value), version=version)
        for text, e in entries:
            if e.version == start.version and start.value <= e.last and e.first <= end.value:
                raise Invalid("range.overlaps", {"subnet": text})

    return run(check)
