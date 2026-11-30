# Changelog

All notable changes to the specification and both packages, which share one version number. [SPEC.md §11](https://github.com/icmp-type0/network-validators-py/blob/main/spec/SPEC.md#11-versioning) explains what each kind of version change means. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.2.0] - 2026-11-29

Version 0.2: addresses and subnets. Everything new is behind new options or validators, so existing calls give the same results as in 0.1. The specification is 0.2.0, with 57 error codes and 864 shared test cases that both packages pass. There are no changes since 0.2.0-rc.1; its section of the [changelog](https://github.com/icmp-type0/network-validators-py/blob/main/CHANGELOG.md) lists everything in detail. In short:

- **Address classes** ([SPEC §2.7](https://github.com/icmp-type0/network-validators-py/blob/main/spec/SPEC.md#27-address-classes)) such as `loopback`, `link_local`, `multicast`, `documentation` and `reserved`, exported as `ADDRESS_CLASSES`. Reject them with the new `reject_classes` option on `ip_address`, `private_ip_address` and `host`.
- `public_ip_address`: not unspecified, not private and in no class. The error says which class the address is in.
- `ip_interface` for `10.0.0.5/24`, which rejects the network and broadcast addresses, and `min_prefix` / `max_prefix` on the subnet validators.
- Short IPv4 ranges (`10.0.0.1-50`, with `allow_short`) and `max_size` on `ip_range`.
- The relationship validators take the options of their base validator, and `ip_in_subnets` has `require_usable`.

## [0.2.0-rc.1] - 2026-11-29

First release candidate of version 0.2: addresses and subnets. Everything new is behind new options or validators, so existing calls give the same results as in 0.1. The specification is now 0.2.0, with 57 error codes and 864 shared test cases that both packages pass.

### Added

- **Address classes** ([SPEC §2.7](https://github.com/icmp-type0/network-validators-py/blob/main/spec/SPEC.md#27-address-classes)): `loopback`, `link_local`, `multicast`, `broadcast`, `cgnat`, `documentation`, `benchmarking`, `ipv4_mapped`, `translation` and `reserved`, defined in `address-classes.json` from the IANA special-purpose registries. Exported as `ADDRESS_CLASSES` with type `AddressClass`. `::/8` is `reserved`, so IPv4-compatible addresses such as `::127.0.0.1` are not public.
- `reject_classes` option on `ip_address`, `private_ip_address` and `host` → `ip.class_not_allowed` with `{"class": …}`.
- `public_ip_address` validator: not unspecified, not private and in no class → otherwise `ip.not_public` with `{"class": …}`.
- `min_prefix` / `max_prefix` options on `subnet` and `private_subnet` (they need `version` 4 or 6) → `subnet.prefix_out_of_range` with `{"min": …, "max": …}`.
- `ip_interface` validator for `10.0.0.5/24`: the address must be a usable host → `interface.network_address`, `interface.broadcast_address`. `/31`, `/32`, `/127` and `/128` are always usable.
- `allow_short` option on `ip_range` for `10.0.0.1-50` (IPv4 only).
- `max_size` option on `ip_range` → `range.too_large` with `{"max": …}`. TypeScript also accepts a `bigint`.
- The relationship validators (`ip_in_subnets`, `ip_not_in_subnets`, `subnet_in_subnets`, `subnet_not_overlapping`, `ip_range_not_overlapping`) take the options of their base validator, such as `allow_private`, `reject_classes`, `allow_host_bits`, `min_prefix`, `allow_short` and `max_size`.
- `require_usable` option on `ip_in_subnets` → `ip.not_usable_host` with `{"subnet": …}`.
- TypeScript: options types `PublicIpAddressOptions`, `IpInterfaceOptions`, `IpInSubnetsOptions`, `IpNotInSubnetsOptions`, `SubnetRelationOptions` and `IpRangeNotOverlappingOptions`. `SubnetListOptions` is still exported.

### Changed

- SPEC check numbers: `subnet.host_bits_set` is now check 8 of `subnet` (after the new prefix check), and `subnet.not_private` check 9 of `private_subnet`. The order of the existing checks is unchanged.

### Fixed

- TypeScript: an option named like an `Object` property, such as `constructor` or `toString`, was accepted and ignored. It now throws `TypeError: unknown option`, like any other unknown option.
- TypeScript: configuration error messages showed `NaN` and `Infinity` as `null`, and a `bigint` option value (for example `version: 4n`) threw "Do not know how to serialize a BigInt" instead of the intended error. They now name the value, as in `got 4n`.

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

[Unreleased]: https://github.com/icmp-type0/network-validators-py/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/icmp-type0/network-validators-py/releases/tag/v0.2.0
[0.2.0-rc.1]: https://github.com/icmp-type0/network-validators-py/releases/tag/v0.2.0-rc.1
[0.1.0]: https://github.com/icmp-type0/network-validators-py/releases/tag/v0.1.0
[0.1.0-rc.1]: https://github.com/icmp-type0/network-validators-py/releases/tag/v0.1.0-rc.1
