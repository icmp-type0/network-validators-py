# Changelog

All notable changes to the specification and both packages, which share one version number. [SPEC.md §11](https://github.com/icmp-type0/network-validators-py/blob/main/spec/SPEC.md#11-versioning) explains what each kind of version change means. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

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

[Unreleased]: https://github.com/icmp-type0/network-validators-py/compare/v0.1.0-rc.1...HEAD
[0.1.0-rc.1]: https://github.com/icmp-type0/network-validators-py/releases/tag/v0.1.0-rc.1
