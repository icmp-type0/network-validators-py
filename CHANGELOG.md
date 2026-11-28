# Changelog

All notable changes to the specification and both packages, which share one version number. [SPEC.md §11](https://github.com/icmp-type0/network-validators-py/blob/main/spec/SPEC.md#11-versioning) explains what each kind of version change means. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-11-27

First release of the specification and both packages: 18 validators for IP addresses, subnets, IP ranges, relationships between them, hostnames, ports and MAC addresses, with 50 stable error codes ([codes.json](https://github.com/icmp-type0/network-validators-py/blob/main/spec/codes.json)). Both packages follow [SPEC.md](https://github.com/icmp-type0/network-validators-py/blob/main/spec/SPEC.md), pass the same 432 test cases, and are checked against each other by a differential fuzz test. The full list is in the 0.1.0-rc.1 section of the [changelog](https://github.com/icmp-type0/network-validators-py/blob/main/CHANGELOG.md); these are the changes since then.

### Added

- `ErrorCode`, a type listing every error code (a `Literal` in Python, a string union in TypeScript), and `ERROR_CODES`, the same list at runtime, in both packages.

### Changed

- TypeScript: `ValidationResult` is now a discriminated union. After checking `valid`, `code` is an `ErrorCode` (when invalid) or `null` (when valid), so it no longer needs a `!` or a cast.
- Python: `ValidationResult.code` is typed `Optional[ErrorCode]`. Test `result.code is not None` to have type checkers treat it as an `ErrorCode`.

### Fixed

- Python: `from network_validators import validate_subnet` (or any validator) failed under `mypy --strict` with "does not explicitly export". `__all__` is now a plain list that type checkers can read.

### Behavior to know when switching from other validators

These are deliberate, and each has a stable error code:

- Validators never trim. Surrounding whitespace fails with `whitespace`, and an empty string fails with `empty`; skip validation for empty optional fields.
- IPv4 octets with leading zeros (`010.0.0.1`) fail with `ip.leading_zero`, since they are read as octal by some parsers (CVE-2021-29921).
- Port `0` needs `allow_zero`, and ports with leading zeros (`080`) fail with `port.leading_zero`.
- `_` in names needs `allow_underscore`, and a wildcard is only `*` as the whole leftmost label (`*.example.com`), with `allow_wildcard`.
- Only RFC 1918 and `fc00::/7` count as private. Loopback, link-local and CGNAT addresses don't.

## [0.1.0-rc.1] - 2026-11-27

First release candidate of the specification and both packages.

### Added

- Specification 0.1.0 ([SPEC.md](https://github.com/icmp-type0/network-validators-py/blob/main/spec/SPEC.md)), with 50 stable error codes ([codes.json](https://github.com/icmp-type0/network-validators-py/blob/main/spec/codes.json)) and 432 shared test cases ([cases/](https://github.com/icmp-type0/network-validators-py/tree/main/spec/cases)) that both packages pass.
- 18 validators. Each has a `validate_*` / `validate*` form that returns `{valid, code, details}` and an `is_*` / `is*` form that returns a boolean.
  - IP addresses: `ip_address`, `private_ip_address`, `netmask`
  - Subnets and ranges: `subnet`, `private_subnet`, `ip_range`
  - Relationships: `ip_in_subnets`, `ip_not_in_subnets`, `subnet_in_subnets`, `subnet_not_overlapping`, `ip_range_not_overlapping`
  - Names: `hostname`, `fqdn`, `host`
  - Ports: `port`, `port_range`, `port_list`
  - MAC addresses: `mac_address`
- Python package `network-validators`: Python 3.11+, no dependencies, type hints included.
- npm package `network-validators`: ESM with TypeScript types, Node 22+, no dependencies.

[Unreleased]: https://github.com/icmp-type0/network-validators-py/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/icmp-type0/network-validators-py/releases/tag/v0.1.0
[0.1.0-rc.1]: https://github.com/icmp-type0/network-validators-py/releases/tag/v0.1.0-rc.1
