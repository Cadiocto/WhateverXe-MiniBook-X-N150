#!/usr/bin/env python3
"""Regression for fail-closed FIX-011 R2 packaging markers."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PACKAGER_PATH = ROOT / "run106-support/package-run153-r4.py"
spec = importlib.util.spec_from_file_location("run207_packager", str(PACKAGER_PATH))
if spec is None or spec.loader is None:
    raise SystemExit("cannot load RUN207 packager")
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)

BASE = (
    "OFFLINE_GATES_NEGATIVE_CONTROLS=5/5 PASS\n"
    "AX101_PRTCONF_NODE_SCOPE=PASS\n"
    "AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS\n"
    "RUN153_OFFLINE_GATE_TESTS=PASS\n"
)

def main():
    valid = BASE + "AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS\n"
    stale = BASE + "AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=15/15 PASS\n"
    absent = BASE
    if not packager.fix011_r2_output_valid(0, valid):
        raise SystemExit("current FIX-011 R2 21/21 output was rejected")
    if packager.fix011_r2_output_valid(0, stale):
        raise SystemExit("stale 15/15 marker was accepted as FIX-011 R2")
    if packager.fix011_r2_output_valid(0, absent):
        raise SystemExit("missing 21/21 marker was accepted")
    if packager.fix011_r2_output_valid(1, valid):
        raise SystemExit("failed parser test exit code was accepted")
    print("PACKAGER_FIX011_R2_21_OF_21=PASS")
    print("PACKAGER_STALE_15_OF_15_REJECTED=PASS")
    print("PACKAGER_MISSING_MARKER_REJECTED=PASS")
    print("PACKAGER_FAILED_TEST_EXIT_REJECTED=PASS")
    print("RUN207_PACKAGER_MARKER_REGRESSION=PASS 4/4")

if __name__ == "__main__":
    main()
