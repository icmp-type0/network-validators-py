"""Validators for network-related input: IP addresses, subnets, ranges, hostnames, ports and MAC addresses.

Every ``validate_*`` function returns a :class:`ValidationResult` with a stable error ``code``;
every ``is_*`` function returns a plain ``bool``. Behavior is defined by the shared specification
(spec/SPEC.md) and matches the TypeScript package.
"""

from __future__ import annotations

from typing import Any

from ._classes import ADDRESS_CLASSES, AddressClass
from ._codes import ERROR_CODES, ErrorCode
from ._core import ValidationResult
from .domain import validate_fqdn, validate_host, validate_hostname
from .ip import validate_ip_address, validate_private_ip_address, validate_public_ip_address
from .ip_range import validate_ip_range
from .mac import validate_mac_address
from .port import validate_port, validate_port_list, validate_port_range
from .relations import (
    validate_ip_in_subnets,
    validate_ip_not_in_subnets,
    validate_ip_range_not_overlapping,
    validate_subnet_in_subnets,
    validate_subnet_not_overlapping,
)
from .subnet import validate_ip_interface, validate_netmask, validate_private_subnet, validate_subnet

__version__ = "0.2.0rc1"
SPEC_VERSION = "0.2.0"


def is_ip_address(value: Any, **options: Any) -> bool:
    return validate_ip_address(value, **options).valid


def is_private_ip_address(value: Any, **options: Any) -> bool:
    return validate_private_ip_address(value, **options).valid


def is_public_ip_address(value: Any, **options: Any) -> bool:
    return validate_public_ip_address(value, **options).valid


def is_netmask(value: Any) -> bool:
    return validate_netmask(value).valid


def is_subnet(value: Any, **options: Any) -> bool:
    return validate_subnet(value, **options).valid


def is_private_subnet(value: Any, **options: Any) -> bool:
    return validate_private_subnet(value, **options).valid


def is_ip_interface(value: Any, **options: Any) -> bool:
    return validate_ip_interface(value, **options).valid


def is_ip_range(value: Any, **options: Any) -> bool:
    return validate_ip_range(value, **options).valid


def is_ip_in_subnets(value: Any, **options: Any) -> bool:
    return validate_ip_in_subnets(value, **options).valid


def is_ip_not_in_subnets(value: Any, **options: Any) -> bool:
    return validate_ip_not_in_subnets(value, **options).valid


def is_subnet_in_subnets(value: Any, **options: Any) -> bool:
    return validate_subnet_in_subnets(value, **options).valid


def is_subnet_not_overlapping(value: Any, **options: Any) -> bool:
    return validate_subnet_not_overlapping(value, **options).valid


def is_ip_range_not_overlapping(value: Any, **options: Any) -> bool:
    return validate_ip_range_not_overlapping(value, **options).valid


def is_hostname(value: Any, **options: Any) -> bool:
    return validate_hostname(value, **options).valid


def is_fqdn(value: Any, **options: Any) -> bool:
    return validate_fqdn(value, **options).valid


def is_host(value: Any, **options: Any) -> bool:
    return validate_host(value, **options).valid


def is_port(value: Any, **options: Any) -> bool:
    return validate_port(value, **options).valid


def is_port_range(value: Any, **options: Any) -> bool:
    return validate_port_range(value, **options).valid


def is_port_list(value: Any, **options: Any) -> bool:
    return validate_port_list(value, **options).valid


def is_mac_address(value: Any, **options: Any) -> bool:
    return validate_mac_address(value, **options).valid


# Listed explicitly: type checkers can't read a computed __all__, and under
# mypy --strict they would treat every validator as not exported.
__all__ = [
    "ADDRESS_CLASSES",
    "AddressClass",
    "ERROR_CODES",
    "ErrorCode",
    "SPEC_VERSION",
    "ValidationResult",
    "is_fqdn",
    "is_host",
    "is_hostname",
    "is_ip_address",
    "is_ip_in_subnets",
    "is_ip_not_in_subnets",
    "is_ip_interface",
    "is_ip_range",
    "is_ip_range_not_overlapping",
    "is_mac_address",
    "is_netmask",
    "is_port",
    "is_port_list",
    "is_port_range",
    "is_private_ip_address",
    "is_private_subnet",
    "is_public_ip_address",
    "is_subnet",
    "is_subnet_in_subnets",
    "is_subnet_not_overlapping",
    "validate_fqdn",
    "validate_host",
    "validate_hostname",
    "validate_ip_address",
    "validate_ip_in_subnets",
    "validate_ip_not_in_subnets",
    "validate_ip_interface",
    "validate_ip_range",
    "validate_ip_range_not_overlapping",
    "validate_mac_address",
    "validate_netmask",
    "validate_port",
    "validate_port_list",
    "validate_port_range",
    "validate_private_ip_address",
    "validate_private_subnet",
    "validate_public_ip_address",
    "validate_subnet",
    "validate_subnet_in_subnets",
    "validate_subnet_not_overlapping",
]
