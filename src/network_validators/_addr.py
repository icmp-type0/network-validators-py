"""Address and subnet parsing (SPEC §2, §4.2). No dependency on the stdlib ipaddress module,
so behavior matches the TypeScript implementation exactly."""

from __future__ import annotations

import string
from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, List, Literal, Optional, Sequence, Tuple, cast

from ._classes import ADDRESS_CLASSES, CLASS_RANGES, AddressClass
from ._codes import ErrorCode
from ._core import Invalid, is_ascii_digits

_HEX = frozenset("0123456789abcdefABCDEF")
_ZONE_CHARS = frozenset(string.ascii_letters + string.digits + "._~-")


class AddressError(Exception):
    """kind is 'invalid' or 'leading_zero'."""

    def __init__(self, kind: Literal["invalid", "leading_zero"] = "invalid") -> None:
        super().__init__(kind)
        self.kind = kind


@dataclass(frozen=True)
class Address:
    version: int
    value: int
    zone: Optional[str] = None


@dataclass(frozen=True)
class Network:
    version: int
    address: int  # as written, host bits included
    prefix: int

    @property
    def bits(self) -> int:
        return 32 if self.version == 4 else 128

    @property
    def mask(self) -> int:
        return ((1 << self.prefix) - 1) << (self.bits - self.prefix)

    @property
    def first(self) -> int:
        return self.address & self.mask

    @property
    def last(self) -> int:
        return self.first | (~self.mask & ((1 << self.bits) - 1))


# --- parsing -----------------------------------------------------------------


def parse_ipv4(s: str) -> int:
    parts = s.split(".")
    if len(parts) != 4:
        raise AddressError()
    value = 0
    leading_zero = False
    for part in parts:
        if not (1 <= len(part) <= 3) or not is_ascii_digits(part):
            raise AddressError()
        n = int(part)
        if n > 255:
            raise AddressError()
        if len(part) > 1 and part[0] == "0":
            leading_zero = True
        value = (value << 8) | n
    if leading_zero:
        raise AddressError("leading_zero")
    return value


def parse_ipv6(s: str) -> Address:
    zone: Optional[str] = None
    if "%" in s:
        s, zone = s.split("%", 1)
        if zone == "" or any(c not in _ZONE_CHARS for c in zone):
            raise AddressError()

    if "." in s:
        idx = s.rfind(":")
        if idx == -1:
            raise AddressError()
        try:
            v4 = parse_ipv4(s[idx + 1 :])
        except AddressError:
            raise AddressError() from None
        s = f"{s[: idx + 1]}{v4 >> 16:x}:{v4 & 0xFFFF:x}"

    if s.count("::") > 1:
        raise AddressError()
    if "::" in s:
        head, tail = s.split("::", 1)
        h = head.split(":") if head else []
        t = tail.split(":") if tail else []
        if len(h) + len(t) > 7:
            raise AddressError()
        groups = h + ["0"] * (8 - len(h) - len(t)) + t
    else:
        groups = s.split(":")
        if len(groups) != 8:
            raise AddressError()

    value = 0
    for g in groups:
        if not (1 <= len(g) <= 4) or any(c not in _HEX for c in g):
            raise AddressError()
        value = (value << 16) | int(g, 16)
    return Address(6, value, zone)


def parse_ip(s: str) -> Address:
    """SPEC §2.3. Raises AddressError."""
    if ":" in s:
        return parse_ipv6(s)
    return Address(4, parse_ipv4(s))


def netmask_prefix(s: str) -> int:
    """Prefix length of a dotted IPv4 netmask. Raises AddressError or ValueError (not contiguous)."""
    value = parse_ipv4(s)
    inverted = ~value & 0xFFFFFFFF
    if inverted & (inverted + 1):
        raise ValueError("netmask not contiguous")
    return 32 - inverted.bit_length()


# --- formatting (SPEC §2.4) ----------------------------------------------------


def format_address(version: int, value: int) -> str:
    if version == 4:
        return ".".join(str((value >> shift) & 0xFF) for shift in (24, 16, 8, 0))
    groups = [(value >> (16 * (7 - i))) & 0xFFFF for i in range(8)]
    best_start, best_len = -1, 0
    i = 0
    while i < 8:
        if groups[i] == 0:
            j = i
            while j < 8 and groups[j] == 0:
                j += 1
            if j - i > best_len:
                best_start, best_len = i, j - i
            i = j
        else:
            i += 1
    hexes = [f"{g:x}" for g in groups]
    if best_len < 2:
        return ":".join(hexes)
    head = ":".join(hexes[:best_start])
    tail = ":".join(hexes[best_start + best_len :])
    return f"{head}::{tail}"


def format_network(net: Network) -> str:
    return f"{format_address(net.version, net.first)}/{net.prefix}"


# --- subnets (SPEC §4.2) -------------------------------------------------------


_WRONG_VERSION: Dict[str, ErrorCode] = {"ip": "ip.wrong_version", "subnet": "subnet.wrong_version", "range": "range.wrong_version"}


def check_version_matches(prefix: Literal["ip", "subnet", "range"], version: Any, actual: int) -> None:
    if version != "any" and actual != version:
        raise Invalid(_WRONG_VERSION[prefix], {"version": actual})


def prefix_bounds(version: Any, min_prefix: Any, max_prefix: Any) -> Optional[Tuple[int, int]]:
    """SPEC §4.2 min_prefix / max_prefix: None when both are unset, else (min, max) with unset
    bounds filled in. Raises TypeError/ValueError for bad configuration."""
    if min_prefix is None and max_prefix is None:
        return None
    for name, v in (("min_prefix", min_prefix), ("max_prefix", max_prefix)):
        if v is not None and type(v) is not int:
            raise TypeError(f"{name} must be an integer, got {v!r}")
    if version not in (4, 6) or type(version) is not int:
        raise ValueError("min_prefix and max_prefix need version 4 or 6")
    bits = 32 if version == 4 else 128
    lo = 0 if min_prefix is None else min_prefix
    hi = bits if max_prefix is None else max_prefix
    for name, v in (("min_prefix", lo), ("max_prefix", hi)):
        if not 0 <= v <= bits:
            raise ValueError(f"{name} must be between 0 and {bits} for IPv{version}, got {v}")
    if lo > hi:
        raise ValueError(f"min_prefix ({lo}) is greater than max_prefix ({hi})")
    return (lo, hi)


def parse_subnet(
    value: str,
    *,
    version: Any = "any",
    allow_netmask: bool = True,
    allow_host_bits: bool = True,
    bounds: Optional[Tuple[int, int]] = None,
) -> Network:
    """Checks 1-8 of SPEC §4.2 on a value that already passed the common checks.
    ``bounds`` comes from prefix_bounds()."""
    if "/" in value:
        left, _, right = value.partition("/")
        if "/" in right:
            raise Invalid("subnet.invalid")
    elif value.count(" ") == 1:
        left, _, right = value.partition(" ")
        if "." not in right:
            raise Invalid("subnet.invalid")
    else:
        raise Invalid("subnet.invalid")
    if left == "" or right == "":
        raise Invalid("subnet.invalid")

    try:
        addr = parse_ip(left)
    except AddressError:
        raise Invalid("subnet.invalid_address") from None
    if addr.zone is not None:
        raise Invalid("subnet.invalid_address")
    check_version_matches("subnet", version, addr.version)

    if "." in right:
        if not allow_netmask:
            raise Invalid("subnet.netmask_not_allowed")
        if addr.version == 6:
            raise Invalid("subnet.invalid_netmask")
        try:
            prefix = netmask_prefix(right)
        except (AddressError, ValueError):
            raise Invalid("subnet.invalid_netmask") from None
    else:
        max_prefix = 32 if addr.version == 4 else 128
        if (
            not is_ascii_digits(right)
            or len(right) > 3
            or (len(right) > 1 and right[0] == "0")
            or int(right) > max_prefix
        ):
            raise Invalid("subnet.invalid_prefix")
        prefix = int(right)

    if bounds is not None and not bounds[0] <= prefix <= bounds[1]:
        raise Invalid("subnet.prefix_out_of_range", {"min": bounds[0], "max": bounds[1]})

    net = Network(addr.version, addr.value, prefix)
    if not allow_host_bits and net.address != net.first:
        raise Invalid("subnet.host_bits_set", {"network": format_network(net)})
    return net


def parse_subnet_list(name: str, entries: Any) -> List[Network]:
    """SPEC §2.6. Raises TypeError/ValueError for bad configuration."""
    if isinstance(entries, (str, bytes)) or not isinstance(entries, Sequence):
        raise TypeError(f"{name} must be a list of subnet strings")
    nets = []
    for entry in entries:
        if not isinstance(entry, str) or entry == "":
            raise ValueError(f"{name}: invalid subnet {entry!r}")
        try:
            nets.append(parse_subnet(entry))
        except Invalid as e:
            raise ValueError(f"{name}: invalid subnet {entry!r} ({e.code})") from None
    return nets


PRIVATE_NETWORKS = parse_subnet_list(
    "PRIVATE_NETWORKS", ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7"]
)


def in_network(version: int, value: int, net: Network) -> bool:
    return version == net.version and net.first <= value <= net.last


def is_usable_host(version: int, value: int, net: Network) -> bool:
    """SPEC §2.8."""
    if not in_network(version, value, net):
        return False
    if net.version == 4 and net.prefix <= 30:
        return value != net.first and value != net.last
    if net.version == 6 and net.prefix <= 126:
        return value != net.first
    return True


def is_private(addr: Address) -> bool:
    return any(in_network(addr.version, addr.value, n) for n in PRIVATE_NETWORKS)


# --- address classes (SPEC §2.7) -----------------------------------------------

CLASS_NETWORKS: List[Tuple[Network, AddressClass]] = [(parse_subnet(n), c) for n, c in CLASS_RANGES]


def address_class(addr: Address) -> Optional[AddressClass]:
    """The class of the first range containing the address; None for unspecified and unclassified addresses."""
    if addr.value == 0:
        return None
    for net, c in CLASS_NETWORKS:
        if in_network(addr.version, addr.value, net):
            return c
    return None


def parse_class_list(name: str, value: Any) -> FrozenSet[AddressClass]:
    """SPEC §2.7 reject_classes. Raises TypeError/ValueError for bad configuration."""
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise TypeError(f"{name} must be a list of address class names")
    for c in value:
        if not isinstance(c, str) or c not in ADDRESS_CLASSES:
            raise ValueError(f"{name}: unknown address class {c!r}; expected one of {', '.join(ADDRESS_CLASSES)}")
    return frozenset(cast(Sequence[AddressClass], value))
