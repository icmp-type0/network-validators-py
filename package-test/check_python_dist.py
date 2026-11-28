"""Checks the files inside a built sdist and wheel.

Usage: python check_python_dist.py <python project dir> <dist dir>
"""

from __future__ import annotations

import sys
import tarfile
import zipfile
from email.parser import Parser
from pathlib import Path

project, dist = Path(sys.argv[1]), Path(sys.argv[2])
problems: list[str] = []

src = project / "src"
modules = {p.relative_to(src).as_posix() for p in (src / "network_validators").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
if "network_validators/py.typed" not in modules:
    problems.append("source tree has no py.typed")

# Wheel
wheels = list(dist.glob("*.whl"))
if len(wheels) != 1:
    sys.exit(f"expected one wheel in {dist}, found {[w.name for w in wheels]}")
wheel = wheels[0]
print(f"wheel: {wheel.name}")
if not wheel.name.endswith("-py3-none-any.whl"):
    problems.append(f"{wheel.name} is not a pure-Python (py3-none-any) wheel")

with zipfile.ZipFile(wheel) as zf:
    names = set(zf.namelist())
    package_files = {n for n in names if not n.split("/")[0].endswith(".dist-info")}
    if package_files != modules:
        for n in sorted(modules - package_files):
            problems.append(f"wheel is missing {n}")
        for n in sorted(package_files - modules):
            problems.append(f"wheel has unexpected file {n}")

    dist_info = next((n.split("/")[0] for n in names if n.split("/")[0].endswith(".dist-info")), None)
    if dist_info is None:
        problems.append("wheel has no .dist-info directory")
    else:
        if f"{dist_info}/licenses/LICENSE" not in names:
            problems.append("wheel has no licenses/LICENSE")
        metadata = Parser().parsestr(zf.read(f"{dist_info}/METADATA").decode("utf-8"))
        expected = {
            "Name": "network-validators",
            "Requires-Python": ">=3.11",
            "License-Expression": "MIT",
            "Description-Content-Type": "text/markdown",
        }
        for key, value in expected.items():
            if metadata.get(key) != value:
                problems.append(f"METADATA {key} is {metadata.get(key)!r}, expected {value!r}")
        runtime_deps = [d for d in metadata.get_all("Requires-Dist") or [] if "extra ==" not in d]
        if runtime_deps:
            problems.append(f"wheel has runtime dependencies: {runtime_deps}")
        readme = (project / "README.md").read_text(encoding="utf-8")
        if (metadata.get_payload() or "").strip() != readme.strip():
            problems.append("METADATA long description is not README.md")

# Sdist
sdists = list(dist.glob("*.tar.gz"))
if len(sdists) != 1:
    sys.exit(f"expected one sdist in {dist}, found {[s.name for s in sdists]}")
sdist = sdists[0]
print(f"sdist: {sdist.name}")
with tarfile.open(sdist) as tf:
    members = {m.name.split("/", 1)[1] for m in tf.getmembers() if "/" in m.name and m.isfile()}
for required in ["pyproject.toml", "README.md", "LICENSE", *(f"src/{m}" for m in sorted(modules))]:
    if required not in members:
        problems.append(f"sdist is missing {required}")
for name in sorted(members):
    if any(part in {".venv", "__pycache__", ".pytest_cache", "dist", "build"} for part in name.split("/")):
        problems.append(f"sdist has unexpected file {name}")

for problem in problems:
    print(f"error: {problem}", file=sys.stderr)
if problems:
    sys.exit(1)
print(f"contents ok ({len(modules)} package files)")
