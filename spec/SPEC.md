# Network Validators Specification

**Version:** 0.2.0

This document defines the behavior of every validator in the `network-validators` libraries. Each language implementation (currently Python and TypeScript) must follow it exactly. Conformance is checked by the shared test cases in [`cases/`](cases/).

The key words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.

---

## 1. General rules

### 1.1 Calling convention

Every validator takes a value and an optional set of options, and returns a **result**.

| Spec name | Python | TypeScript |
|---|---|---|
| `ip_address` | `validate_ip_address(value, *, version="any", ...)` | `validateIpAddress(value, { version: "any", ... })` |
| (boolean form) | `is_ip_address(value, **opts) -> bool` | `isIpAddress(value, opts): boolean` |

- Spec names and option names are `snake_case`. TypeScript uses `camelCase` for both (`allow_zone_id` → `allowZoneId`).
- Options are keyword-only in Python and an options object in TypeScript. Unknown option names MUST raise a configuration error (Python: `TypeError`; TypeScript: `TypeError`).
- The `is_*` form returns `result.valid` and nothing else.

### 1.2 Result

```json
{ "valid": false, "code": "ip.leading_zero", "details": {} }
```

- `valid` — boolean.
- `code` — `null` when valid, otherwise one error code from [`codes.json`](codes.json). A validator returns **only the first error** it finds, in the order this spec lists the checks.
- `details` — an object. Always `{}` when valid. When invalid it holds only the keys listed for that code in this spec (often none). Implementations MUST NOT add other keys.

Error codes are stable API. Renaming or removing a code is a breaking change. Error **messages** are not part of this library: callers map codes to their own text.

Each implementation exports every code in [`codes.json`](codes.json), in the same order, as `ERROR_CODES`, together with a type `ErrorCode` for them. Likewise, it exports the address classes of §2.7, in the order of [`address-classes.json`](address-classes.json), as `ADDRESS_CLASSES`, with a type `AddressClass`.

### 1.3 Configuration errors

Invalid options (an unknown `version`, a malformed entry in `subnets`, an unknown MAC format or address class, `min_prefix` without a fixed `version`, …) are programming errors, not validation failures. They MUST raise (Python: `ValueError` or `TypeError`; TypeScript: `TypeError` or `RangeError`). Configuration errors are raised even when the value itself would be rejected first.

### 1.4 Common checks

Every validator runs these checks first, in this order:

| # | Condition | Code |
|---|---|---|
| 1 | value is not a string (including `null`/`None`, numbers, booleans) | `not_string` |
| 2 | value is `""` | `empty` |
| 3 | first or last character is ASCII whitespace (space, `\t`, `\n`, `\r`, `\v`, `\f`) | `whitespace` |

Validators never trim. A required/optional field decision belongs to the caller: if an empty field is acceptable, the caller skips validation for `""`.

### 1.5 ASCII only

All digits and hex digits are **ASCII only**. `"١٢٣"` (Arabic-Indic digits) is never a number, even though some language runtimes would parse it. Hex digits are case-insensitive.

### 1.6 `version` option

Validators that accept `version` take `4`, `6` or `"any"` (default `"any"`). Any other value is a configuration error.

---

## 2. Shared definitions

### 2.1 IPv4 address syntax

A string is a valid IPv4 address when:

1. It splits on `.` into exactly 4 parts, and each part is 1–3 ASCII digits.
2. Each part's value is ≤ 255.

If 1 or 2 fails, the string is **not an IPv4 address**. If both hold but any part has a leading zero (length > 1 and starts with `0`, e.g. `010`), the string is an IPv4 address **with leading zeros**. Leading zeros are always rejected because different parsers read them as octal or decimal (CVE-2021-29921).

### 2.2 IPv6 address syntax

1. **Zone.** If the string contains `%`, the part after the first `%` is the zone ID. It MUST be 1 or more characters from `[A-Za-z0-9._~-]`. The part before is the address.
2. **Embedded IPv4.** If the address contains `.`, its last `:`-separated piece MUST be a valid IPv4 address (§2.1, leading zeros not allowed) and counts as 2 groups. A `.` anywhere else makes the string invalid.
3. **Groups.** Every other group is 1–4 hex digits.
4. **Compression.** `::` MAY appear at most once and stands for one or more zero groups. With `::`, the explicit groups (embedded IPv4 counting as 2) MUST number ≤ 7. Without it, they MUST number exactly 8.
5. A single leading or trailing `:` (not part of `::`) and `:::` are invalid.

### 2.3 Address family detection

When a validator needs "an IP address", a string containing `:` is parsed as IPv6 (§2.2) and any other string as IPv4 (§2.1).

### 2.4 Canonical text form

Used in `details` values:

- **IPv4:** dotted decimal without leading zeros.
- **IPv6:** RFC 5952 — lowercase hex, no leading zeros in a group, the longest run of 2 or more zero groups replaced by `::` (the first such run if there is a tie), no embedded-IPv4 notation, no zone.
- **Subnet:** `<canonical network address>/<prefix length>`.

### 2.5 Private ranges

| Family | Ranges |
|---|---|
| IPv4 | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` (RFC 1918) |
| IPv6 | `fc00::/7` (unique local, RFC 4193) |

Only these count as "private". Loopback, link-local, CGNAT and so on are address classes (§2.7), not private. IPv4-mapped IPv6 addresses (`::ffff:10.0.0.1`) are treated as IPv6 and are therefore not private.

### 2.6 Subnet list option (`subnets`, `additional_ranges`)

A list of strings, each a subnet in any form accepted by `subnet` (§4.2) with default options. Host bits are allowed and are masked off. An empty list is allowed. A non-list, an empty string or an unparseable entry is a configuration error.

### 2.7 Address classes

Special-purpose addresses are grouped into **classes**, used by the `reject_classes` option and by `public_ip_address`. The ranges and their order are defined in [`address-classes.json`](address-classes.json); this table is generated from it:

<!-- BEGIN address classes: generated from address-classes.json by scripts/gen_spec_data.py; do not edit -->

| Class | IPv4 | IPv6 |
|---|---|---|
| `loopback` | `127.0.0.0/8` | `::1/128` |
| `link_local` | `169.254.0.0/16` | `fe80::/10` |
| `multicast` | `224.0.0.0/4` | `ff00::/8` |
| `broadcast` | `255.255.255.255/32` | — |
| `cgnat` | `100.64.0.0/10` | — |
| `documentation` | `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` | `2001:db8::/32`, `3fff::/20` |
| `benchmarking` | `198.18.0.0/15` | `2001:2::/48` |
| `ipv4_mapped` | — | `::ffff:0:0/96` |
| `translation` | — | `64:ff9b::/96`, `64:ff9b:1::/48`, `2002::/16` |
| `reserved` | `0.0.0.0/8`, `192.0.0.0/24`, `192.88.99.0/24`, `240.0.0.0/4` | `::/8`, `100::/64`, `2001::/23`, `fec0::/10`, `5f00::/16` |

<!-- END address classes -->

- An address belongs to the class of the **first** range in `address-classes.json` that contains it. So `255.255.255.255` is `broadcast`, not `reserved`, and `2001:2::1` is `benchmarking`, not `reserved`. An address that is in no range has no class.
- The unspecified addresses `0.0.0.0` and `::` have no class, although `0.0.0.0` lies in `0.0.0.0/8`. They are governed by `allow_unspecified`.
- Private ranges (§2.5) are not classes.
- An IPv4-mapped address such as `::ffff:127.0.0.1` is in class `ipv4_mapped`. The IPv4 address inside it is not classified.
- `::/8` is reserved by the IETF (RFC 4291 §2.4). It includes the deprecated IPv4-compatible addresses such as `::127.0.0.1`, which some systems treat as the IPv4 address inside, so they are `reserved`, not public. The ranges in `::/8` listed earlier (`::1/128`, `::ffff:0:0/96`, `64:ff9b::/96`, `64:ff9b:1::/48`) keep their own classes.
- IPv6 space that IANA has not allocated (outside `2000::/3`, such as `4000::1`) has no class, as in the registries, so `public_ip_address` accepts it.
- A zone ID does not affect the class.
- The classes follow the IANA IPv4 and IPv6 Special-Purpose Address Registries (RFC 6890) but are coarser: a whole range has one class, regardless of the registries' per-entry flags such as "globally reachable". Adding a range or changing a range's class is a MINOR version (§11).

**`reject_classes` option.** A list of class names. The empty list (the default) rejects nothing. Duplicates are allowed. A non-list or an unknown class name is a configuration error.

### 2.8 Usable host

An address `a` is a **usable host** of a subnet with prefix length `p` when `a` is in the subnet and:

- IPv4 with `p` ≤ 30: `a` is neither the network address (the first address) nor the broadcast address (the last address);
- IPv6 with `p` ≤ 126: `a` is not the network address (the subnet-router anycast address).

Every address of an IPv4 `/31` or `/32` and of an IPv6 `/127` or `/128` subnet is a usable host (RFC 3021, RFC 6164).

---

## 3. IP addresses

### 3.1 `ip_address`

| Option | Default | Meaning |
|---|---|---|
| `version` | `"any"` | `4`, `6` or `"any"` |
| `allow_zone_id` | `false` | allow `fe80::1%eth0` |
| `allow_unspecified` | `true` | allow `0.0.0.0` and `::` |
| `allow_private` | `true` | allow addresses in §2.5 ranges |
| `reject_classes` | `[]` | address classes to reject (§2.7) |

Checks after §1.4:

| # | Condition | Code | Details |
|---|---|---|---|
| 1 | IPv4 with leading zeros | `ip.leading_zero` | |
| 2 | not a valid address (§2.3) | `ip.invalid` | |
| 3 | family ≠ `version` | `ip.wrong_version` | `{"version": 4 \| 6}` (the actual family) |
| 4 | has zone ID and `allow_zone_id` is false | `ip.zone_id_not_allowed` | |
| 5 | unspecified address and `allow_unspecified` is false | `ip.unspecified` | |
| 6 | private (§2.5) and `allow_private` is false | `ip.private` | |
| 7 | the address's class (§2.7) is in `reject_classes` | `ip.class_not_allowed` | `{"class": "<class>"}` |

### 3.2 `private_ip_address`

| Option | Default | Meaning |
|---|---|---|
| `version` | `"any"` | |
| `allow_zone_id` | `false` | |
| `additional_ranges` | `[]` | extra subnets (§2.6) that also count as private |
| `reject_classes` | `[]` | address classes to reject (§2.7) |

Checks 1–4 of `ip_address`, then:

| # | Condition | Code | Details |
|---|---|---|---|
| 5 | not in a §2.5 range and not in any `additional_ranges` entry | `ip.not_private` | |
| 6 | the address's class (§2.7) is in `reject_classes` | `ip.class_not_allowed` | `{"class": "<class>"}` |

### 3.3 `public_ip_address`

An address that is not unspecified, not private and in no address class: what a "public IP" or "WAN address" field needs.

| Option | Default | Meaning |
|---|---|---|
| `version` | `"any"` | |
| `allow_zone_id` | `false` | |

Checks 1–4 of `ip_address`, then:

| # | Condition | Code | Details |
|---|---|---|---|
| 5 | the address is unspecified, private (§2.5), or has a class (§2.7) | `ip.not_public` | `{"class": "unspecified" \| "private" \| "<class>"}`, the first that applies in that order |

---

## 4. Netmasks and subnets

### 4.1 `netmask`

An IPv4 dotted netmask such as `255.255.255.0`. No options.

| # | Condition | Code |
|---|---|---|
| 1 | not a valid IPv4 address, or has leading zeros | `netmask.invalid` |
| 2 | bits are not contiguous ones followed by zeros | `netmask.not_contiguous` |

`0.0.0.0` (/0) and `255.255.255.255` (/32) are valid.

### 4.2 `subnet`

Accepted forms: `10.0.0.0/8`, `10.0.0.0/255.0.0.0`, `10.0.0.0 255.0.0.0` (exactly one space, netmask only), `2001:db8::/32`.

| Option | Default | Meaning |
|---|---|---|
| `version` | `"any"` | |
| `allow_netmask` | `true` | allow dotted netmask notation (IPv4 only) |
| `allow_host_bits` | `true` | allow `10.0.0.5/24`; if false the address must be the network address |
| `min_prefix` | unset | smallest allowed prefix length |
| `max_prefix` | unset | largest allowed prefix length |

`min_prefix` and `max_prefix` are integers from 0 to 32 (`version` 4) or 128 (`version` 6). Setting either while `version` is `"any"`, a value outside that range, a boolean, or `min_prefix` > `max_prefix` is a configuration error.

Checks after §1.4:

| # | Condition | Code | Details |
|---|---|---|---|
| 1 | contains `/`: split on it; more than one `/` → fail. Otherwise contains exactly one space and no `/`: split on it, and the right side must contain `.`. Anything else → fail. An empty left or right side → fail. | `subnet.invalid` | |
| 2 | left side is not an IP address (§2.3; zone IDs and leading zeros are not allowed) | `subnet.invalid_address` | |
| 3 | family ≠ `version` | `subnet.wrong_version` | `{"version": 4 \| 6}` |
| 4 | right side contains `.` and `allow_netmask` is false | `subnet.netmask_not_allowed` | |
| 5 | right side contains `.` and (address is IPv6, or right side fails `netmask`) | `subnet.invalid_netmask` | |
| 6 | right side has no `.` and is not 1–3 ASCII digits without a leading zero (except `0` itself) with value ≤ 32 (IPv4) / 128 (IPv6) | `subnet.invalid_prefix` | |
| 7 | the prefix length (for a netmask, its number of one bits) is below `min_prefix` or above `max_prefix` | `subnet.prefix_out_of_range` | `{"min": n, "max": m}`; an unset bound is reported as 0, or as 32 / 128 |
| 8 | host bits set and `allow_host_bits` is false | `subnet.host_bits_set` | `{"network": "<canonical subnet>"}` |

### 4.3 `private_subnet`

Options of `subnet`, plus `additional_ranges` (default `[]`, §2.6). Checks of `subnet`, then:

| # | Condition | Code |
|---|---|---|
| 9 | the whole subnet (network to last address) is not inside a single §2.5 range or `additional_ranges` entry | `subnet.not_private` |

Note: `10.0.0.0/7` is not private even though its first address is.

### 4.4 `ip_interface`

An address together with its subnet, as configured on a network interface: `10.0.0.5/24`, `10.0.0.5 255.255.255.0`, `2001:db8::5/64`. The address must be a usable host (§2.8) of the subnet.

| Option | Default | Meaning |
|---|---|---|
| `version` | `"any"` | |
| `allow_netmask` | `true` | as `subnet` |
| `min_prefix`, `max_prefix` | unset | as `subnet` |

Checks 1–7 of `subnet`, with the same codes, then:

| # | Condition | Code |
|---|---|---|
| 8 | the address is the network address, and the subnet is IPv4 with prefix ≤ 30 or IPv6 with prefix ≤ 126 | `interface.network_address` |
| 9 | the address is the broadcast address, and the subnet is IPv4 with prefix ≤ 30 | `interface.broadcast_address` |

---

## 5. IP ranges

### 5.1 `ip_range`

Form: `<start>-<end>`, with optional spaces (U+0020) around the `-`. Example: `10.0.0.1 - 10.0.0.50`.

| Option | Default | Meaning |
|---|---|---|
| `version` | `"any"` | |
| `allow_single` | `false` | also accept a single address (treated as `a-a`) |
| `allow_short` | `false` | accept an IPv4 end given as its last octet only: `10.0.0.1-50` |
| `max_size` | unset | the largest allowed number of addresses, counting both ends |

`max_size` is a positive integer. Zero, a negative number or a boolean is a configuration error.

**Short form.** When `allow_short` is true, the start is an IPv4 address and the end consists only of ASCII digits, the end is the start with its last octet replaced. The end must then be 1–3 digits without a leading zero (except `0` itself) with value ≤ 255; otherwise check 3 fails. Short forms are IPv4 only.

Checks after §1.4:

| # | Condition | Code | Details |
|---|---|---|---|
| 1 | more than one `-`; or no `-` and `allow_single` is false; or an empty side after removing the spaces | `range.invalid` | |
| 2 | start is not an IP address (no zone, no leading zeros) | `range.invalid_address` | `{"position": "start"}` |
| 3 | end is not an IP address | `range.invalid_address` | `{"position": "end"}` |
| 4 | start and end are different families | `range.mixed_versions` | |
| 5 | family ≠ `version` | `range.wrong_version` | `{"version": 4 \| 6}` |
| 6 | start > end | `range.descending` | |
| 7 | the range has more than `max_size` addresses | `range.too_large` | `{"max": n}` |

---

## 6. Relationships

All take a required `subnets` option (§2.6), an optional `version` (default `"any"`), and the options of their base validator named below (for example `allow_private` and `reject_classes` for `ip_address`, `allow_host_bits` and `min_prefix` for `subnet`, `allow_short` and `max_size` for `ip_range`). The value is first validated by the base validator with those options, and its error is returned unchanged. Subnets of a different family than the value never match. "Matching subnet" in details is the entry **exactly as given** in `subnets`, and the first match in list order is reported.

| Validator | Base | Fails when | Code | Details |
|---|---|---|---|---|
| `ip_in_subnets` | `ip_address` | the address is in none of `subnets` | `ip.not_in_subnets` | |
| `ip_in_subnets` with `require_usable` | `ip_address` | the address is in at least one of `subnets`, but a usable host (§2.8) of none of them | `ip.not_usable_host` | `{"subnet": "<entry>"}`, the first entry that contains the address |
| `ip_not_in_subnets` | `ip_address` | the address is in one of `subnets` | `ip.in_subnet` | `{"subnet": "<entry>"}` |
| `subnet_in_subnets` | `subnet` | the value is not fully contained in a single entry | `subnet.not_in_subnets` | |
| `subnet_not_overlapping` | `subnet` | the value shares any address with an entry | `subnet.overlaps` | `{"subnet": "<entry>"}` |
| `ip_range_not_overlapping` | `ip_range` | the range shares any address with an entry | `range.overlaps` | `{"subnet": "<entry>"}` |

`ip_in_subnets` has one more option, `require_usable` (default `false`): the address must be a usable host (§2.8) of a matching subnet, for example a gateway, which must not be its subnet's network or broadcast address.

---

## 7. Domain names

### 7.1 `hostname` and `fqdn`

Both validate DNS names as LDH labels (RFC 1123). `hostname` allows a single label (`server1`); `fqdn` requires at least two labels (`server1.example.com`). Internationalized names must be converted to punycode (`xn--…`) by the caller first. All lengths are counted in Unicode code points, and `character` in details is one whole code point (never half of a UTF-16 surrogate pair).

| Option | Default | Meaning |
|---|---|---|
| `allow_wildcard` | `false` | allow `*` as the entire leftmost label (`*.example.com`) |
| `allow_underscore` | `false` | allow `_` anywhere in a label (`_sip._tcp.example.com`) |
| `allow_trailing_dot` | `true` | allow one trailing `.` (`example.com.`) |

Checks after §1.4:

| # | Condition | Code | Details |
|---|---|---|---|
| 1 | ends with `.` and `allow_trailing_dot` is false. (Otherwise one trailing `.` is removed before the next checks.) | `domain.trailing_dot_not_allowed` | |
| 2 | longer than 253 characters | `domain.too_long` | |
| 3 | for each `.`-separated label, left to right, the first failing rule of 3a–3e: | | |
| 3a | label is empty | `domain.empty_label` | |
| 3b | label contains `*` and is not (the leftmost label and exactly `*`) | `domain.invalid_wildcard` | |
| 3b′ | label is the leftmost `*` and `allow_wildcard` is false | `domain.wildcard_not_allowed` | |
| 3c | label longer than 63 characters | `domain.label_too_long` | |
| 3d | label contains a character other than ASCII letters, digits, `-` (and `_` if allowed) | `domain.invalid_character` | `{"character": "<first bad char>"}` |
| 3e | label starts or ends with `-` | `domain.hyphen_position` | |
| 4 | no labels left besides the wildcard (`*`) | `domain.invalid_wildcard` | |
| 5 | `fqdn` only: fewer than 2 labels besides the wildcard | `domain.single_label` | |
| 6 | last label is all digits | `domain.numeric_tld` | |

Rule 6 guarantees that no IPv4-like string is ever a valid hostname.

### 7.2 `host`

A hostname/FQDN **or** an IP address, as typed into a "server" field.

| Option | Default | Meaning |
|---|---|---|
| `version` | `"any"` | IP family, see `ip_address` |
| `allow_zone_id` | `false` | see `ip_address` |
| `allow_unspecified` | `true` | see `ip_address` |
| `allow_private` | `true` | see `ip_address` |
| `reject_classes` | `[]` | see `ip_address` |
| `allow_single_label` | `true` | if false, names are checked as `fqdn` instead of `hostname` |
| `allow_wildcard`, `allow_underscore`, `allow_trailing_dot` | as §7.1 | |

After §1.4: if the value contains `:` or consists only of ASCII digits and `.`, it is validated as `ip_address` with the IP options and that result is returned. Otherwise it is validated as `hostname` (or `fqdn`) with the name options and that result is returned.

---

## 8. Ports

`allow_zero` (default `false`) sets the minimum port to `0` instead of `1`. The maximum is always `65535`.

### 8.1 `port`

| # | Condition | Code | Details |
|---|---|---|---|
| 1 | not all ASCII digits | `port.invalid` | |
| 2 | leading zero (length > 1 and starts with `0`) | `port.leading_zero` | |
| 3 | value outside `[min, 65535]` | `port.out_of_range` | `{"min": 0 \| 1, "max": 65535}` |

### 8.2 `port_range`

Form: `<low>-<high>`, optional spaces (U+0020) around `-`. Option: `allow_zero`.

| # | Condition | Code | Details |
|---|---|---|---|
| 1 | not exactly one `-`, or an empty side after removing spaces | `port_range.invalid` | |
| 2 | low fails `port` | that port code | port details + `{"position": "start"}` |
| 3 | high fails `port` | that port code | port details + `{"position": "end"}` |
| 4 | low > high | `port_range.descending` | |

`80-80` is valid.

### 8.3 `port_list`

Comma-separated ports and (optionally) ranges: `80, 443, 8000-8080`. Spaces (U+0020) around each item are ignored.

| Option | Default | Meaning |
|---|---|---|
| `allow_zero` | `false` | |
| `allow_ranges` | `true` | allow `low-high` items |

Checks after §1.4, item by item (0-based `index`):

| # | Condition | Code | Details |
|---|---|---|---|
| 1 | item is empty | `port_list.empty_item` | `{"index": n}` |
| 2 | item contains `-` and `allow_ranges` is false | `port_list.range_not_allowed` | `{"index": n}` |
| 3 | item fails `port_range` (if it contains `-`) or `port` | `port_list.invalid_item` | `{"index": n, "reason": "<inner code>"}` |

---

## 9. MAC addresses

### 9.1 `mac_address`

| Format | Example |
|---|---|
| `colon` | `00:1a:2b:3c:4d:5e` |
| `hyphen` | `00-1A-2B-3C-4D-5E` |
| `dot` | `001a.2b3c.4d5e` |
| `bare` | `001a2b3c4d5e` |

Option `formats`: list of allowed formats, default `["colon", "hyphen", "dot"]`. An unknown or empty list is a configuration error. Hex digits are case-insensitive; mixed case is allowed.

| # | Condition | Code | Details |
|---|---|---|---|
| 1 | matches none of the four formats | `mac.invalid` | |
| 2 | format not in `formats` | `mac.format_not_allowed` | `{"format": "<format>"}` |

---

## 10. Test cases

Each file in `cases/` holds cases for one validator and follows [`cases.schema.json`](cases.schema.json):

```json
{
  "validator": "ip_address",
  "cases": [
    { "description": "plain IPv4", "input": "192.0.2.1", "valid": true },
    { "description": "leading zero", "input": "010.0.0.1", "valid": false, "code": "ip.leading_zero" },
    { "description": "bad version option", "input": "1.2.3.4", "options": { "version": 5 }, "raises": true }
  ]
}
```

- `options` are passed as given (converted to camelCase in TypeScript). Omitted means defaults.
- When `details` is present it MUST equal the result's details exactly. When it is absent, details are not compared.
- `raises: true` means the call MUST raise a configuration error.

## 11. Versioning

The spec and both packages share one version number, `MAJOR.MINOR.PATCH`. A package version names the spec version it implements (`SPEC_VERSION`); pre-releases such as `0.2.0-rc.1` implement the spec `0.2.0`.

- A **breaking change** removes or renames a validator, an option, an error code or a details key, changes an option's default, or changes the order of checks. From 1.0.0 on, breaking changes need a new MAJOR version. Before 1.0.0 they MAY appear in a MINOR version.
- A **MINOR** version adds validators, options or error codes, or changes the result for particular inputs (for example, rejecting a value that was accepted). Every such change is listed in the changelog.
- A **PATCH** version does not change the spec's behavior. It fixes an implementation that disagrees with the spec, or clarifies wording.

Changes are listed in [`CHANGELOG.md`](../CHANGELOG.md).
