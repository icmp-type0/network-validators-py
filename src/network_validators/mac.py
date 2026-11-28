"""MAC address validator (SPEC §9)."""

from __future__ import annotations

import re
from typing import Any, Sequence

from ._core import Invalid, ValidationResult, check_common, run

_H = "[0-9A-Fa-f]"
MAC_FORMATS = {
    "colon": re.compile(f"{_H}{{2}}(?::{_H}{{2}}){{5}}"),
    "hyphen": re.compile(f"{_H}{{2}}(?:-{_H}{{2}}){{5}}"),
    "dot": re.compile(f"{_H}{{4}}(?:\\.{_H}{{4}}){{2}}"),
    "bare": re.compile(f"{_H}{{12}}"),
}
DEFAULT_MAC_FORMATS = ("colon", "hyphen", "dot")


def validate_mac_address(value: Any, *, formats: Sequence[str] = DEFAULT_MAC_FORMATS) -> ValidationResult:
    """Validate a MAC address such as ``00:1a:2b:3c:4d:5e``. ``formats`` limits the accepted notations."""
    if isinstance(formats, (str, bytes)) or not isinstance(formats, Sequence) or len(formats) == 0:
        raise TypeError("formats must be a non-empty list")
    for f in formats:
        if f not in MAC_FORMATS:
            raise ValueError(f"unknown MAC format {f!r}; expected one of {sorted(MAC_FORMATS)}")

    def check() -> None:
        s = check_common(value)
        for name, pattern in MAC_FORMATS.items():
            if pattern.fullmatch(s):
                if name not in formats:
                    raise Invalid("mac.format_not_allowed", {"format": name})
                return
        raise Invalid("mac.invalid")

    return run(check)
