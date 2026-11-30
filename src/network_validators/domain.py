"""Hostname, FQDN and host validators (SPEC §7)."""

from __future__ import annotations

import string
from typing import Any, Sequence

from ._addr import parse_class_list
from ._classes import AddressClass
from ._core import ASCII_DIGITS, Invalid, ValidationResult, Version, check_bool, check_common, check_version, run, is_ascii_digits
from .ip import validate_ip_address

_LDH = frozenset(string.ascii_letters + string.digits + "-")
_LDH_UNDERSCORE = _LDH | {"_"}
_IP_CHARS = ASCII_DIGITS | {"."}


def _check_name(
    value: str,
    *,
    require_two_labels: bool,
    allow_wildcard: bool,
    allow_underscore: bool,
    allow_trailing_dot: bool,
) -> None:
    name = value
    if name.endswith("."):
        if not allow_trailing_dot:
            raise Invalid("domain.trailing_dot_not_allowed")
        name = name[:-1]
    if len(name) > 253:
        raise Invalid("domain.too_long")

    allowed = _LDH_UNDERSCORE if allow_underscore else _LDH
    labels = name.split(".")
    for i, label in enumerate(labels):
        if label == "":
            raise Invalid("domain.empty_label")
        if "*" in label:
            if i == 0 and label == "*":
                if not allow_wildcard:
                    raise Invalid("domain.wildcard_not_allowed")
                continue
            raise Invalid("domain.invalid_wildcard")
        if len(label) > 63:
            raise Invalid("domain.label_too_long")
        for c in label:
            if c not in allowed:
                raise Invalid("domain.invalid_character", {"character": c})
        if label[0] == "-" or label[-1] == "-":
            raise Invalid("domain.hyphen_position")

    real = labels[1:] if labels[0] == "*" else labels
    if not real:
        raise Invalid("domain.invalid_wildcard")
    if require_two_labels and len(real) < 2:
        raise Invalid("domain.single_label")
    if is_ascii_digits(real[-1]):
        raise Invalid("domain.numeric_tld")


def _validate_name(value: Any, require_two_labels: bool, **opts: bool) -> ValidationResult:
    for name, v in opts.items():
        check_bool(name, v)
    return run(lambda: _check_name(check_common(value), require_two_labels=require_two_labels, **opts))


def validate_hostname(
    value: Any,
    *,
    allow_wildcard: bool = False,
    allow_underscore: bool = False,
    allow_trailing_dot: bool = True,
) -> ValidationResult:
    """Validate a hostname (RFC 1123); a single label such as ``server1`` is allowed."""
    return _validate_name(
        value,
        False,
        allow_wildcard=allow_wildcard,
        allow_underscore=allow_underscore,
        allow_trailing_dot=allow_trailing_dot,
    )


def validate_fqdn(
    value: Any,
    *,
    allow_wildcard: bool = False,
    allow_underscore: bool = False,
    allow_trailing_dot: bool = True,
) -> ValidationResult:
    """Validate a fully qualified domain name with at least two labels, e.g. ``www.example.com``."""
    return _validate_name(
        value,
        True,
        allow_wildcard=allow_wildcard,
        allow_underscore=allow_underscore,
        allow_trailing_dot=allow_trailing_dot,
    )


def validate_host(
    value: Any,
    *,
    version: Version = "any",
    allow_zone_id: bool = False,
    allow_unspecified: bool = True,
    allow_private: bool = True,
    reject_classes: Sequence[AddressClass] = (),
    allow_single_label: bool = True,
    allow_wildcard: bool = False,
    allow_underscore: bool = False,
    allow_trailing_dot: bool = True,
) -> ValidationResult:
    """Validate a hostname/FQDN or an IP address, as typed into a "server" field."""
    check_version(version)
    check_bool("allow_single_label", allow_single_label)
    parse_class_list("reject_classes", reject_classes)  # a configuration error raises even for names
    ip_opts = dict(
        version=version,
        allow_zone_id=allow_zone_id,
        allow_unspecified=allow_unspecified,
        allow_private=allow_private,
    )
    name_opts = dict(
        allow_wildcard=allow_wildcard,
        allow_underscore=allow_underscore,
        allow_trailing_dot=allow_trailing_dot,
    )
    for name, v in {**ip_opts, **name_opts}.items():
        if name != "version":
            check_bool(name, v)

    common = run(lambda: check_common(value))
    if not common.valid:
        return common
    if ":" in value or all(c in _IP_CHARS for c in value):
        return validate_ip_address(value, **ip_opts, reject_classes=reject_classes)  # type: ignore[arg-type]
    if allow_single_label:
        return validate_hostname(value, **name_opts)
    return validate_fqdn(value, **name_opts)
