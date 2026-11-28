#!/usr/bin/env bash
# Builds the Python sdist and wheel the way a release would, checks what is
# inside them, installs the wheel into a fresh venv and runs the spec tests
# against the installed copy (not the source tree).
#
# Usage: package-test/python.sh [python [dist-dir]]
# Without a dist dir, builds one (that Python needs the "build" package). With
# one (e.g. the files a release will publish), tests those files instead.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
pkg="$root/python"; [ -d "$pkg" ] || pkg="$root" # python/ here, the root in the public repository
py="${1:-python3}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

if [ $# -ge 2 ]; then
  dist="$(cd "$2" && pwd)"
  echo "== testing $dist"
else
  dist="$work/dist"
  echo "== build sdist and wheel (the wheel is built from the sdist)"
  "$py" -m build --outdir "$dist" "$pkg"
fi

echo "== check contents"
"$py" -I "$root/package-test/check_python_dist.py" "$pkg" "$dist"

echo "== install the wheel into a fresh venv"
"$py" -m venv "$work/venv"
"$work/venv/bin/python" -m pip install --quiet --disable-pip-version-check "$dist/"*.whl pytest mypy
location="$(cd "$work" && "$work/venv/bin/python" -I -c 'import network_validators; print(network_validators.__file__)')"
case "$location" in
  "$work/venv/"*) echo "imported from $location" ;;
  *) echo "error: network_validators was imported from $location, not the venv" >&2; exit 1 ;;
esac

echo "== run the spec tests against the installed package"
mkdir "$work/tests"
cp "$pkg/tests/test_spec.py" "$work/tests/"
(cd "$work" && NV_SPEC_DIR="$root/spec" "$work/venv/bin/python" -I -m pytest -q -p no:cacheprovider tests)

echo "== type-check code that uses the installed package (mypy --strict)"
cp "$root/package-test/py/typed_usage.py" "$work/"
(cd "$work" && "$work/venv/bin/python" -I -m mypy --strict --no-incremental typed_usage.py)
