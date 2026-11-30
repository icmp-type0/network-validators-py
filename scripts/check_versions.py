#!/usr/bin/env python3
"""Checks that every version string in the repo agrees.

Usage:
    python3 scripts/check_versions.py              # before a commit or in CI
    python3 scripts/check_versions.py --tag v0.1.0 # in the release workflow

Rules:
- The Python and npm package versions are the same version (in a public
  repository, which holds one package, its version strings agree). Python writes
  pre-releases the PEP 440 way (0.1.0.dev0, 0.1.0rc1) and npm the semver way
  (0.1.0-dev.0, 0.1.0-rc.1); they are compared after conversion.
- SPEC_VERSION in both packages and specVersion in spec/codes.json and
  spec/address-classes.json equal the version in spec/SPEC.md.
- The spec's X.Y.Z equals the packages' X.Y.Z, and a final package release
  cannot ship a draft spec.
- With --tag, the tag names the package version.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PRE_KINDS = {"dev": "dev", "a": "a", "alpha": "a", "b": "b", "beta": "b", "rc": "rc"}
PACKAGE_VERSION = re.compile(r"v?(\d+\.\d+\.\d+)(?:[.-]?(dev|alpha|beta|a|b|rc)\.?(\d+))?")
SPEC_VERSION = re.compile(r"(\d+\.\d+\.\d+)(-draft)?")


def grab(path: str, pattern: str) -> str:
    text = (ROOT / path).read_text(encoding="utf-8")
    match = re.search(pattern, text, re.MULTILINE)
    if not match:
        sys.exit(f"{path}: no version found (looked for {pattern!r})")
    return match.group(1)


def canonical(version: str) -> tuple[str, str | None, int | None] | None:
    """(release, pre-release kind, pre-release number), or None if unparseable."""
    match = PACKAGE_VERSION.fullmatch(version)
    if not match:
        return None
    release, kind, number = match.groups()
    return (release, PRE_KINDS[kind] if kind else None, int(number) if number is not None else None)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tag", help="release tag to check against, e.g. v0.1.0")
    args = parser.parse_args()

    # The Python package is in python/ and the TypeScript one in js/ here; a public
    # repository has one of them at its root.
    py = next((d for d in ("python", ".") if (ROOT / d / "src/network_validators/__init__.py").is_file()), None)
    js = next((d for d in ("js", ".") if (ROOT / d / "src/index.ts").is_file()), None)
    if py is None and js is None:
        sys.exit("no package found")

    def rel(d: str, path: str) -> str:
        return path if d == "." else f"{d}/{path}"

    packages: dict[str, str] = {}
    specs = {
        "spec/SPEC.md": grab("spec/SPEC.md", r"^\*\*Version:\*\* (\S+)"),
        "spec/codes.json (specVersion)": json.loads((ROOT / "spec/codes.json").read_text(encoding="utf-8"))["specVersion"],
    }
    classes = ROOT / "spec/address-classes.json"
    if classes.exists():
        specs["spec/address-classes.json (specVersion)"] = json.loads(classes.read_text(encoding="utf-8"))["specVersion"]
    if py is not None:
        init = rel(py, "src/network_validators/__init__.py")
        packages[f"{init} (__version__)"] = grab(init, r'^__version__ = "([^"]+)"')
        specs[f"{init} (SPEC_VERSION)"] = grab(init, r'^SPEC_VERSION = "([^"]+)"')
    if js is not None:
        lock = json.loads((ROOT / rel(js, "package-lock.json")).read_text(encoding="utf-8"))
        packages[rel(js, "package.json")] = json.loads((ROOT / rel(js, "package.json")).read_text(encoding="utf-8"))["version"]
        packages[rel(js, "package-lock.json")] = lock["version"]
        packages[rel(js, 'package-lock.json (packages[""])')] = lock["packages"][""]["version"]
        index = rel(js, "src/index.ts")
        specs[f"{index} (SPEC_VERSION)"] = grab(index, r'^export const SPEC_VERSION = "([^"]+)"')

    width = max(map(len, [*packages, *specs]))
    for name, version in [*packages.items(), *specs.items()]:
        print(f"  {name:<{width}}  {version}")

    problems: list[str] = []

    parsed = {name: canonical(v) for name, v in packages.items()}
    for name, value in parsed.items():
        if value is None:
            problems.append(f"{name}: {packages[name]!r} is not a version this script understands")
    package = next(iter(parsed.values()))
    if len({v for v in parsed.values()}) > 1:
        problems.append("the package versions disagree")

    spec_values = set(specs.values())
    if len(spec_values) > 1:
        problems.append("the spec versions disagree")
    spec_match = SPEC_VERSION.fullmatch(specs["spec/SPEC.md"])
    if not spec_match:
        problems.append(f"spec/SPEC.md: {specs['spec/SPEC.md']!r} is not X.Y.Z or X.Y.Z-draft")

    if package and spec_match:
        spec_release, draft = spec_match.groups()
        if spec_release != package[0]:
            problems.append(f"the spec is {spec_release} but the packages are {package[0]}")
        if package[1] is None and draft:
            problems.append("a final package release cannot ship a draft spec")

    if args.tag is not None:
        tag = canonical(args.tag) if args.tag.startswith("v") else None
        if tag is None:
            problems.append(f"tag {args.tag!r} is not v<version>")
        elif tag != package:
            problems.append(f"tag {args.tag} does not match the package version")

    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    if not problems:
        print("versions agree")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
