#!/usr/bin/env python3
"""Prints the CHANGELOG.md section for a release, for the GitHub Release notes.

Usage: python3 scripts/release_notes.py v0.1.0 [CHANGELOG.md]

The section is the one headed "## [0.1.0]" (optionally followed by " - date"),
up to the next "## " heading. Fails if it is missing or empty, so a release
cannot go out without its changelog entry.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def notes(changelog: str, version: str) -> str | None:
    heading = re.compile(rf"^## \[?{re.escape(version)}\]?(?:\s+-\s+.*)?$")
    lines = changelog.splitlines()
    for i, line in enumerate(lines):
        if heading.match(line):
            body = []
            for rest in lines[i + 1 :]:
                if rest.startswith("## ") or re.match(r"^\[[^\]]+\]:\s", rest):
                    break
                body.append(rest)
            text = "\n".join(body).strip()
            return text or None
    return None


def main() -> int:
    if len(sys.argv) not in (2, 3) or not sys.argv[1].startswith("v"):
        print(__doc__, file=sys.stderr)
        return 2
    version = sys.argv[1][1:]
    path = Path(sys.argv[2]) if len(sys.argv) == 3 else Path(__file__).resolve().parents[1] / "CHANGELOG.md"
    if not path.is_file():
        print(f"error: {path} not found", file=sys.stderr)
        return 1
    text = notes(path.read_text(encoding="utf-8"), version)
    if text is None:
        print(f"error: {path.name} has no non-empty section for {version}", file=sys.stderr)
        return 1
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
