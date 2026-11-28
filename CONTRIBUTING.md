# Contributing

Thanks for helping. Bug reports, questions and pull requests are welcome.

## How this repository works

This is the Python implementation of the network-validators specification. The TypeScript implementation is [network-validators-ts](https://github.com/icmp-type0/network-validators-ts). Both follow the same spec and pass the same test cases, and a differential fuzz test checks that they give the same result for the same input.

Development happens in a private upstream repository that holds the spec, both implementations and that fuzz test. This repository receives exports from it:

- `spec/` is a copy of the specification. It is the same in both implementation repositories.
- An accepted pull request is also applied upstream, so later exports keep it.

## Changing behavior

A change to what a validator accepts or returns is a change to the spec, and has to be made to both implementations. Please open an issue first and describe the input, the result you get and the result you expect. If you also send a pull request, include a test case in `spec/cases/`.

Fixes that make this package match the spec, documentation fixes and test improvements don't need an issue first.

## Running the tests

```sh
python3 -m venv .venv && .venv/bin/pip install -e '.[test]'
.venv/bin/pytest
```

`tests/test_spec.py` runs every case in `spec/cases/`. `package-test/python.sh .venv/bin/python` builds the package, installs it into a fresh environment and runs the cases against the installed copy (it needs `.venv/bin/pip install build`).
