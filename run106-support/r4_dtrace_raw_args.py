#!/usr/bin/env python3
"""Validate and rewrite RUN153 SDT consumers to use raw, explicitly typed argN.

The target illumos SDT probe descriptions are unstable. DTrace args[] is
therefore forbidden even after provider/module/function/name qualification.
Raw argN values are retained and explicitly cast to the exact C DTRACE_PROBE
argument types before printf(), preserving the diagnostic fields.
"""
from __future__ import annotations
import re

PROBE_FUNCTIONS = {
    "iwx_rx_packet_header": "iwx_rx_pkt",
    "iwx_rx_packet_missing": "iwx_rx_pkt",
    "iwx_rx_packet_generation": "iwx_rx_pkt",
    "iwx_rx_packet_rejected": "iwx_rx_pkt",
    "iwx_rx_packet_bad_host_qid": "iwx_rx_pkt",
    "iwx_rx_packet_reserved_qid_bits": "iwx_rx_pkt",
    "iwx_notif_intr_rx_error": "iwx_notif_intr",
    "iwx_rx_packet_unknown": "iwx_rx_pkt",
    "iwx_firmware_context_info_result": "iwx_load_firmware",
    "iwx_firmware_alive_wait_begin": "iwx_load_firmware",
    "iwx_firmware_alive_wait_return": "iwx_load_firmware",
    "iwx_firmware_alive_dispatch": "iwx_rx_pkt",
    "iwx_firmware_alive_received": "iwx_rx_pkt",
    "iwx_firmware_alive_sc_uc_wake": "iwx_rx_pkt",
    "iwx_firmware_alive_sc_uc_wake_return": "iwx_rx_pkt",
}

# Keep this mapping deliberately narrow: an unexpected pointer/aggregate
# argument must stop preparation instead of receiving an unsafe generic cast.
DTRACE_TYPE_MAP = {
    "uint8_t": "uint8_t", "u_int8_t": "uint8_t", "int8_t": "int8_t",
    "uint16_t": "uint16_t", "u_int16_t": "uint16_t", "int16_t": "int16_t",
    "uint32_t": "uint32_t", "u_int32_t": "uint32_t", "int32_t": "int32_t",
    "uint64_t": "uint64_t", "u_int64_t": "uint64_t", "int64_t": "int64_t",
    "int": "int", "signed int": "int", "unsigned int": "uint32_t",
    "unsigned": "uint32_t", "uint_t": "uint32_t", "u_long": "uint64_t",
    "unsigned long": "uint64_t", "uintptr_t": "uintptr_t", "size_t": "size_t",
}


def _split_macro_args(source: str, start: int) -> tuple[list[str], int]:
    """Split C macro arguments at top-level commas, honoring nested syntax."""
    args: list[str] = []
    token_start = start
    paren = 1
    brace = bracket = 0
    quote = None
    escaped = False
    i = start
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if quote is not None:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            i += 1
            continue
        if ch == "/" and nxt == "*":
            end = source.find("*/", i + 2)
            if end < 0:
                raise ValueError("unterminated C comment in DTRACE_PROBE invocation")
            i = end + 2
            continue
        if ch == "/" and nxt == "/":
            end = source.find("\n", i + 2)
            i = len(source) if end < 0 else end + 1
            continue
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
            if paren == 0:
                args.append(source[token_start:i].strip())
                return args, i + 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket -= 1
        elif ch == "," and paren == 1 and brace == 0 and bracket == 0:
            args.append(source[token_start:i].strip())
            token_start = i + 1
        i += 1
    raise ValueError("unterminated DTRACE_PROBE invocation")


def parse_probe_signatures(source: str, required_names: set[str] | None = None) -> dict[str, tuple[str, ...]]:
    """Read exact scalar argument types from the authoritative generated C."""
    required = set(PROBE_FUNCTIONS) if required_names is None else set(required_names)
    signatures: dict[str, tuple[str, ...]] = {}
    pattern = re.compile(r"\bDTRACE_PROBE([1-6])\s*\(")
    for match in pattern.finditer(source):
        nargs = int(match.group(1))
        args, _ = _split_macro_args(source, match.end())
        if not args:
            raise ValueError("DTRACE_PROBE invocation has no name")
        name = args[0]
        if name not in required:
            continue
        if len(args) != 1 + 2 * nargs:
            raise ValueError(f"{name}: expected {nargs} type/value pairs, found {len(args)-1}")
        types: list[str] = []
        for i in range(1, len(args), 2):
            c_type = " ".join(args[i].split())
            d_type = DTRACE_TYPE_MAP.get(c_type)
            if d_type is None:
                raise ValueError(f"{name}: unsupported/non-scalar DTRACE_PROBE type {c_type!r}")
            types.append(d_type)
        value = tuple(types)
        if name in signatures and signatures[name] != value:
            raise ValueError(f"{name}: inconsistent DTRACE_PROBE argument types")
        signatures[name] = value
    missing = sorted(required - set(signatures))
    if missing:
        raise ValueError("required DTRACE_PROBE signatures missing: " + ", ".join(missing))
    return signatures


def _consumer_matches(dtrace: str):
    pattern = re.compile(
        r"(?m)^[ \t]*(sdt:[^\r\n]+)[ \t]*\r?\n[ \t]*\{(.*?)^[ \t]*\}",
        re.S,
    )
    return list(pattern.finditer(dtrace))


def validate_dtrace_consumers(dtrace: str, probes: dict[str, int], source: str, required_names: set[str] | None = None) -> list:
    """Reject wildcard descriptions, args[], untyped argN and bad arity/types."""
    if "args[" in dtrace:
        raise ValueError("DTrace args[] is forbidden for unstable illumos SDT probes; use typed raw argN")
    consumers = _consumer_matches(dtrace)
    names_in_script = {m.group(1).strip().split(":")[-1] for m in consumers}
    required = set(PROBE_FUNCTIONS) if required_names is None else set(required_names)
    if names_in_script != required:
        raise ValueError("required DTrace consumer set mismatch")
    signatures = parse_probe_signatures(source, required)
    if not consumers:
        raise ValueError("no SDT consumers found in DTrace script")
    seen: list[str] = []
    for match in consumers:
        description, body = match.group(1).strip(), match.group(2)
        fields = description.split(":")
        if (len(fields) != 4 or fields[0] != "sdt" or fields[1] != "iwx"
                or not fields[2] or not fields[3] or "*" in description):
            raise ValueError("unstable/wildcard SDT probe description: " + description)
        name, function = fields[3], fields[2]
        expected_function = PROBE_FUNCTIONS.get(name)
        if expected_function is None or function != expected_function:
            raise ValueError(f"{name}: unexpected SDT function {function!r}")
        if name not in probes or name not in signatures:
            raise ValueError("DTrace consumer references unknown/missing probe " + name)
        if probes[name] != len(signatures[name]):
            raise ValueError(f"{name}: static arity differs from parsed C signature")
        if function == "iwx_rx_pkt":
            start = source.index("iwx_rx_pkt(struct iwx_softc *sc, struct iwx_rx_data *data")
            end = source.index("\niwx_notif_intr(struct iwx_softc *sc)", start)
        elif function == "iwx_notif_intr":
            start = source.index("\niwx_notif_intr(struct iwx_softc *sc)")
            end = source.index("\nint\niwx_intr(", start)
        else:
            start = source.index("iwx_load_firmware(struct iwx_softc *sc)")
            end = source.index("\nstatic ", start)
        if re.search(r"DTRACE_PROBE[1-6]\s*\(\s*" + re.escape(name) + r"\b", source[start:end]) is None:
            raise ValueError(f"{name}: qualified function {function} does not contain its DTRACE_PROBE call")
        refs = [int(x) for x in re.findall(r"\barg(\d+)\b", body)]
        if not refs:
            raise ValueError("DTrace consumer " + name + " does not read raw probe arguments")
        types = signatures[name]
        for index in refs:
            if index >= len(types):
                raise ValueError(f"{name}: arg{index} exceeds probe arity {len(types)}")
            d_type = types[index]
            cast = re.compile(r"\(\(\s*" + re.escape(d_type) + r"\s*\)\s*arg" + str(index) + r"\s*\)")
            if len(cast.findall(body)) != body.count(f"arg{index}"):
                raise ValueError(f"{name}: arg{index} must be explicitly cast to {d_type}")
        seen.append(name)
    if len(seen) != len(set(seen)):
        raise ValueError("duplicate DTrace consumer description")
    missing = sorted(required - set(seen))
    if missing:
        raise ValueError("required DTrace consumers missing: " + ", ".join(missing))
    return consumers


def rewrite_dtrace_args(dtrace: str, source: str, required_names: set[str] | None = None) -> str:
    """Replace args[n] with a casted raw argN for each qualified R4 consumer."""
    consumers = _consumer_matches(dtrace)
    names = {m.group(1).strip().split(":")[-1] for m in consumers}
    required = set(PROBE_FUNCTIONS) if required_names is None else set(required_names)
    if names != required:
        raise ValueError("required DTrace consumer set mismatch")
    signatures = parse_probe_signatures(source, required)
    pieces: list[str] = []
    cursor = 0
    for match in consumers:
        description, body = match.group(1).strip(), match.group(2)
        fields = description.split(":")
        if len(fields) != 4 or fields[0] != "sdt" or fields[1] != "iwx":
            raise ValueError("DTrace consumer is not fully qualified: " + description)
        name = fields[3]
        if name not in signatures:
            raise ValueError("DTrace consumer has no parsed C signature: " + name)
        types = signatures[name]

        def replace_arg(m):
            index = int(m.group(1))
            if index >= len(types):
                raise ValueError(f"{name}: args[{index}] exceeds probe arity {len(types)}")
            return f"(({types[index]})arg{index})"

        rewritten = re.sub(r"args\[(\d+)\]", replace_arg, body)
        if "args[" in rewritten:
            raise ValueError("DTrace args[] remained after raw argument rewrite")
        pieces.append(dtrace[cursor:match.start(2)])
        pieces.append(rewritten)
        cursor = match.end(2)
    pieces.append(dtrace[cursor:])
    result = "".join(pieces)
    if "args[" in result:
        raise ValueError("DTrace script contains an args[] reference outside a consumer")
    return result


def _expect_rejected(mutant: str, probes: dict[str, int], source: str, expected: str, required_names: set[str] | None = None) -> int:
    try:
        validate_dtrace_consumers(mutant, probes, source, required_names)
    except ValueError as exc:
        if expected.lower() not in str(exc).lower():
            raise AssertionError(f"negative control failed for unrelated reason: {exc}") from exc
        return 1
    raise AssertionError("negative control accepted mutant: " + expected)


def test_negative_unstable_probe_description(dtrace: str, probes: dict[str, int], source: str, required_names: set[str] | None = None) -> int:
    anchor = "sdt:iwx:iwx_rx_pkt:iwx_rx_packet_header"
    if dtrace.count(anchor) != 1:
        raise AssertionError("stable RX header anchor is not unique")
    return _expect_rejected(dtrace.replace(anchor, "sdt:::iwx_rx_packet_header", 1), probes, source, "wildcard", required_names)


def test_negative_raw_arg_array(dtrace: str, probes: dict[str, int], source: str, required_names: set[str] | None = None) -> int:
    m = re.search(r"\(\(\s*\w+\s*\)\s*arg\d+\s*\)", dtrace)
    if m is None:
        raise AssertionError("typed raw arg anchor missing")
    mutant = dtrace[:m.start()] + "args[0]" + dtrace[m.end():]
    return _expect_rejected(mutant, probes, source, "args[]", required_names)


def test_negative_out_of_range_arg(dtrace: str, probes: dict[str, int], source: str, required_names: set[str] | None = None) -> int:
    m = re.search(r"\barg0\b", dtrace)
    if m is None:
        raise AssertionError("arg0 anchor missing")
    mutant = dtrace[:m.start()] + "arg99" + dtrace[m.end():]
    return _expect_rejected(mutant, probes, source, "exceeds probe arity", required_names)


def test_negative_wrong_raw_arg_cast(dtrace: str, probes: dict[str, int], source: str, required_names: set[str] | None = None) -> int:
    m = re.search(r"\(\(\s*uint8_t\s*\)\s*arg0\s*\)", dtrace)
    if m is None:
        raise AssertionError("uint8_t arg0 cast anchor missing")
    mutant = dtrace[:m.start()] + "((uint32_t)arg0)" + dtrace[m.end():]
    return _expect_rejected(mutant, probes, source, "explicitly cast", required_names)
