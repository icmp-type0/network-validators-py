"""Runs every case in spec/cases against this implementation.

The spec is found in ./spec next to the package (the public repository) or
../spec (the development repository). Set NV_SPEC_DIR to use another copy.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

import network_validators as nv

def _spec_dir() -> Path:
    if "NV_SPEC_DIR" in os.environ:
        return Path(os.environ["NV_SPEC_DIR"])
    for root in Path(__file__).resolve().parents[1:3]:
        if (root / "spec" / "codes.json").is_file():
            return root / "spec"
    raise RuntimeError("spec/ not found; set NV_SPEC_DIR")


SPEC_DIR = _spec_dir()
CODES_IN_ORDER = list(json.loads((SPEC_DIR / "codes.json").read_text(encoding="utf-8"))["codes"])
CODES = set(CODES_IN_ORDER)
CASE_FILES = sorted((SPEC_DIR / "cases").glob("*.json"))


def _load():
    for path in CASE_FILES:
        data = json.loads(path.read_text(encoding="utf-8"))
        for i, case in enumerate(data["cases"]):
            yield pytest.param(data["validator"], case, id=f"{path.stem}[{i}] {case['description']}")


def test_case_files_found():
    assert CASE_FILES, f"no case files in {SPEC_DIR / 'cases'}"


@pytest.mark.parametrize("validator,case", list(_load()))
def test_case(validator, case):
    fn = getattr(nv, f"validate_{validator}")
    options = case.get("options", {})

    if case.get("raises"):
        with pytest.raises((TypeError, ValueError)):
            fn(case["input"], **options)
        return

    result = fn(case["input"], **options)
    assert isinstance(result, nv.ValidationResult)
    assert result.valid is case["valid"], result
    if result.valid:
        assert result.code is None and result.details == {}
        return
    assert case["code"] in CODES, f"{case['code']} is not in codes.json"
    assert result.code == case["code"], result
    if "details" in case:
        assert result.details == case["details"]


def test_address_classes_match_address_classes_json():
    data = json.loads((SPEC_DIR / "address-classes.json").read_text(encoding="utf-8"))
    assert list(nv.ADDRESS_CLASSES) == list(data["classes"])


def test_error_codes_match_codes_json():
    assert list(nv.ERROR_CODES) == list(CODES_IN_ORDER)


def test_all_lists_every_public_name():
    public = {n for n in dir(nv) if n.startswith(("validate_", "is_"))} | {"ADDRESS_CLASSES", "AddressClass", "ERROR_CODES", "ErrorCode", "SPEC_VERSION", "ValidationResult"}
    assert set(nv.__all__) == public


def test_every_validator_has_is_form():
    for path in CASE_FILES:
        name = json.loads(path.read_text(encoding="utf-8"))["validator"]
        assert callable(getattr(nv, f"validate_{name}"))
        assert callable(getattr(nv, f"is_{name}"))
