#!/usr/bin/env python3
from __future__ import annotations
import importlib.util
from pathlib import Path
import sys


def load_verifier():
    here = Path(__file__).resolve().parent
    candidates = (
        here / "verify-run153-r4-bundle.py",
        here.parent / "verify-run153-r4-bundle.py",
    )
    verifier_path = next((path for path in candidates if path.is_file()), None)
    if verifier_path is None:
        raise SystemExit("cannot locate verify-run153-r4-bundle.py")
    spec = importlib.util.spec_from_file_location("r4_bundle_verifier", verifier_path)
    if spec is None or spec.loader is None:
        raise SystemExit("cannot load bundle verifier module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def valid_fixture(module):
    return "\n\n".join(
        f"sdt:iwx:{function}:{name}\n{{\n}}"
        for name, function in module.DTRACE_PROBE_FUNCTIONS.items()
    ) + "\n"



def test_parser_accepts_literal_s(module):
    source = "\n".join((
        "sdt:iwx:iwx_rx_pkt:iwx_rx_packet_missing",
        "{",
        "}",
    )) + "\n"
    if source.splitlines() != [
        "sdt:iwx:iwx_rx_pkt:iwx_rx_packet_missing", "{", "}"
    ]:
        raise SystemExit("literal-s regression fixture must contain three physical lines")
    expected = {("sdt", "iwx", "iwx_rx_pkt", "iwx_rx_packet_missing")}
    parsed = module.parse_dtrace_probe_declarations(source)
    if parsed != expected:
        raise SystemExit("parser rejected or altered literal s in SDT probe name")

def rejected(module, source):
    try:
        module.validate_dtrace_probe_consumers(source, module.DTRACE_PROBE_FUNCTIONS)
    except ValueError:
        return True
    return False


def main():
    module = load_verifier()
    probe_map = getattr(module, "DTRACE_PROBE_FUNCTIONS", None)
    if not isinstance(probe_map, dict) or len(probe_map) != 15:
        raise SystemExit("verifier must export exactly 15 DTRACE_PROBE_FUNCTIONS")
    test_parser_accepts_literal_s(module)
    source = valid_fixture(module)
    parsed = module.validate_dtrace_probe_consumers(source, module.DTRACE_PROBE_FUNCTIONS)
    if len(parsed) != 15:
        raise SystemExit("expected exactly 15 unique SDT declarations")

    prefix = "sdt:iwx:iwx_rx_pkt:iwx_firmware_alive_sc_uc_wake"
    if source.count(prefix) != 2:
        raise SystemExit("prefix-collision fixture no longer reproduces the old substring bug")
    names = [item[3] for item in parsed]
    if names.count("iwx_firmware_alive_sc_uc_wake") != 1:
        raise SystemExit("short ALIVE wake probe was not parsed exactly once")
    if names.count("iwx_firmware_alive_sc_uc_wake_return") != 1:
        raise SystemExit("ALIVE wake-return probe was not parsed exactly once")

    if len(sys.argv) > 2:
        raise SystemExit("usage: test_verify_run153_r4_bundle.py [actual-dtrace-script]")
    if len(sys.argv) == 2:
        actual = Path(sys.argv[1]).read_text(encoding="utf-8")
        actual_parsed = module.validate_dtrace_probe_consumers(
            actual, module.DTRACE_PROBE_FUNCTIONS
        )
        if len(actual_parsed) != 15:
            raise SystemExit("actual DTrace script does not contain 15 exact consumers")

    first_name, first_function = next(iter(module.DTRACE_PROBE_FUNCTIONS.items()))
    first_line = f"sdt:iwx:{first_function}:{first_name}"
    mutations = (
        source.replace(first_line + "\n{\n}", "", 1),
        source + "\n" + first_line + "\n{\n}\n",
        source.replace(first_line, f"sdt:iwx:wrong_function:{first_name}", 1),
        source.replace(first_line, "sdt:::iwx_rx_packet_header", 1),
        source + "\nargs[0]\n",
        source.replace(first_line, "sdt:iwx:iwx_rx_pkt:", 1),
    )
    caught = sum(1 for mutant in mutations if rejected(module, mutant))
    if caught != len(mutations):
        raise SystemExit(f"DTrace verifier negative controls caught {caught}/{len(mutations)}")
    print("R4_BUNDLE_DTRACE_LITERAL_S=PASS")
    print("R4_BUNDLE_DTRACE_EXACT_MATCH=PASS")
    print(f"R4_BUNDLE_DTRACE_NEGATIVE_CONTROLS=PASS {caught}/{len(mutations)}")
    print("R4_BUNDLE_VERIFIER_TESTS=PASS")


if __name__ == "__main__":
    main()
