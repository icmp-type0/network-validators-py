"""Type-checked (mypy --strict), not run, against the installed package: the public
names are exported to type checkers and the types say what users rely on."""

from __future__ import annotations

from network_validators import (
    ERROR_CODES,
    SPEC_VERSION,
    ErrorCode,
    ValidationResult,
    is_host,
    validate_mac_address,
    validate_port_list,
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
