#!/usr/bin/env python3
"""Prove AX101 identity from one prtconf -pv Node block.

Supports both illumos' direct `property: value` rendering and the older
`name='property'` followed by `value=...` property representation. Values from
separate Node blocks are never combined.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

TARGET = {
    "vendor-id": 0x8086,
    "device-id": 0x54F0,
    "subsystem-vendor-id": 0x8086,
    "subsystem-id": 0x0244,
}
NODE_RE = re.compile(r"^\s*Node\s+(0x[0-9a-f]+)(?:\s.*)?$", re.IGNORECASE)
DIRECT_RE = re.compile(r"^\s*([a-z][a-z0-9_-]*)\s*:\s*(.*?)\s*$", re.IGNORECASE)
NAME_RE = re.compile(r"\bname\s*=\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
VALUE_RE = re.compile(r"\bvalue\s*=\s*(.*?)\s*$", re.IGNORECASE)
COMPAT_RE = re.compile(
    r"(?:^|[^a-z0-9])pciex8086,54f0\.8086\.244\.0(?:$|[^a-z0-9])",
    re.IGNORECASE,
)


def _quoted_text(value: str) -> str:
    value = value.strip()
    # prtconf normally uses ASCII single quotes; accept typographic quotes in
    # captured diagnostics, too, without weakening the identifier comparison.
    quote_pairs = (("'", "'"), ('"', '"'), ("‘", "’"), ("“", "”"))
    for left, right in quote_pairs:
        if value.startswith(left):
            pos = value.find(right, len(left))
            if pos >= 0:
                return value[len(left):pos]
    return value.split(" + ", 1)[0].strip()


def parse_nodes(text: str) -> list[dict[str, object]]:
    nodes: list[dict[str, object]] = []
    current: Optional[dict[str, object]] = None
    pending_name: Optional[str] = None

    for line in text.splitlines():
        match = NODE_RE.match(line)
        if match:
            current = {"node": match.group(1).lower(), "properties": {}}
            nodes.append(current)
            pending_name = None
            continue
        if current is None:
            continue

        properties = current["properties"]
        assert isinstance(properties, dict)

        direct = DIRECT_RE.match(line)
        if direct:
            key = direct.group(1).lower()
            value = direct.group(2).strip()
            properties.setdefault(key, []).append(value)
            pending_name = None
            continue

        name_match = NAME_RE.search(line)
        if name_match:
            pending_name = name_match.group(1).lower()
            inline_value = VALUE_RE.search(line)
            if inline_value:
                properties.setdefault(pending_name, []).append(inline_value.group(1).strip())
                pending_name = None
            continue

        value_match = VALUE_RE.search(line)
        if value_match and pending_name:
            properties.setdefault(pending_name, []).append(value_match.group(1).strip())
            pending_name = None

    return nodes


def _property_values(node: dict[str, object], key: str) -> list[str]:
    props = node.get("properties", {})
    if not isinstance(props, dict):
        return []
    raw = props.get(key, [])
    if not isinstance(raw, list):
        return []
    return [_quoted_text(str(value)) for value in raw]


def _numeric_property_matches(node: dict[str, object], key: str, expected: int) -> bool:
    values = _property_values(node, key)
    if not values:
        return False
    parsed: list[int] = []
    for value in values:
        token = value.strip().rstrip(",;")
        if token.lower().startswith("0x"):
            token = token[2:]
        if re.fullmatch(r"[0-9a-fA-F]{1,8}", token) is None:
            return False
        parsed.append(int(token, 16))
    # Conflicting duplicate properties are ambiguous and therefore fail closed.
    return len(set(parsed)) == 1 and parsed[0] == expected


def _compatible_matches(node: dict[str, object]) -> bool:
    values = _property_values(node, "compatible")
    # Conflicting duplicate compatible properties are ambiguous; reject closed.
    return (bool(values) and len(set(values)) == 1 and
            bool(COMPAT_RE.search(values[0])))


def _unit_address_matches(node: dict[str, object]) -> bool:
    values = [value.strip().lower() for value in _property_values(node, "unit-address")]
    return bool(values) and len(set(values)) == 1 and values[0] == "14,3"


def find_ax101_node(text: str) -> Optional[dict[str, object]]:
    matches = []
    for node in parse_nodes(text):
        if not _unit_address_matches(node) or not _compatible_matches(node):
            continue
        if not all(_numeric_property_matches(node, key, value)
                   for key, value in TARGET.items()):
            continue
        matches.append(node)
    # Multiple matching nodes are ambiguous. Do not silently select one.
    return matches[0] if len(matches) == 1 else None


def main() -> int:
    if len(sys.argv) != 2:
        print("AX101_IDENTITY=NOT_PROVEN: usage: verify-ax101-prtconf.py prtconf-output", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        output = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print("AX101_IDENTITY=NOT_PROVEN: cannot read prtconf output: " + str(exc), file=sys.stderr)
        return 2
    node = find_ax101_node(output)
    if node is None:
        print(
            "AX101_IDENTITY=NOT_PROVEN: no single prtconf Node proves vendor/device "
            "8086:54F0, subsystem 8086:0244, compatible pciex8086,54f0.8086.244.0 "
            "and unit-address 14,3",
            file=sys.stderr,
        )
        return 2
    print("AX101_NODE=" + str(node["node"]))
    print("AX101_PCI=8086:54F0")
    print("AX101_SUBSYSTEM=8086:0244")
    print("AX101_FUNCTION=00:14.3")
    print("AX101_IDENTITY=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
