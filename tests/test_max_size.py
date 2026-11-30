"""max_size limits above 2^53, which the JSON spec cases can't express exactly in JavaScript.
js/test/max-size.test.ts checks the same limits in TypeScript (as bigints)."""

from __future__ import annotations

import pytest

from network_validators import validate_ip_range

SLASH_64 = "2001:db8::-2001:db8::ffff:ffff:ffff:ffff"  # 2^64 addresses


def test_large_limit_and_details() -> None:
    assert validate_ip_range(SLASH_64, max_size=2**64).valid
    r = validate_ip_range(SLASH_64, max_size=2**64 - 1)
    assert (r.valid, r.code, r.details) == (False, "range.too_large", {"max": 2**64 - 1})


def test_non_positive_limit() -> None:
    with pytest.raises(ValueError):
        validate_ip_range("10.0.0.1-10.0.0.2", max_size=0)
