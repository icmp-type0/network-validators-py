"""Type-checked (mypy --strict), not run, against the installed package: the public
names are exported to type checkers and the types say what users rely on."""

from __future__ import annotations

from network_validators import (
    ADDRESS_CLASSES,
    ERROR_CODES,
    SPEC_VERSION,
    AddressClass,
    ErrorCode,
    ValidationResult,
    is_host,
    validate_ip_address,
    validate_ip_in_subnets,
    validate_ip_interface,
    validate_ip_range,
    validate_mac_address,
    validate_port_list,
    validate_public_ip_address,
    validate_subnet,
)

r: ValidationResult = validate_subnet("10.0.0.5/24", allow_host_bits=False)
ok: bool = bool(r) and r.valid and is_host("example.com")
spec: str = SPEC_VERSION
all_codes: tuple[ErrorCode, ...] = ERROR_CODES

messages: dict[ErrorCode, str] = {"empty": "Required.", "subnet.host_bits_set": "Did you mean {network}?"}
if r.code is not None:
    code: ErrorCode = r.code
    text: str = messages.get(r.code, "Invalid value.").format(**r.details)

validate_mac_address("001a2b3c4d5e", formats=["bare"])
validate_port_list("80, 443", allow_ranges=False)

all_classes: tuple[AddressClass, ...] = ADDRESS_CLASSES
validate_ip_address("127.0.0.1", reject_classes=["loopback", "multicast"])
validate_public_ip_address("8.8.8.8", version=4)
validate_subnet("10.0.0.0/24", version=4, min_prefix=16, max_prefix=30)
validate_ip_interface("10.0.0.5/24", version=4, allow_netmask=False, min_prefix=24)
validate_ip_range("10.0.0.1-50", allow_short=True, max_size=50)
validate_ip_in_subnets("10.0.0.1", subnets=["10.0.0.0/24"], require_usable=True, reject_classes=["loopback"])
