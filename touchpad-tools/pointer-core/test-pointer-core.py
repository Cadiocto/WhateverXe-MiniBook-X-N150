#!/usr/bin/env python3
"""Compile/run the pointer core and prove selected broken mutations fail."""
from __future__ import annotations

import os
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
SOURCE = ROOT / "tp_pointer_core.c"
TEST = ROOT / "test_tp_pointer_core.c"
HEADER = ROOT / "tp_pointer_core.h"


def run(command: list[str], *, expect: int = 0) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(command, text=True, capture_output=True, check=False)
    if proc.returncode != expect:
        raise AssertionError(
            f"command returned {proc.returncode}, expected {expect}: {command}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def compile_binary(cc: str, source: pathlib.Path, out: pathlib.Path) -> None:
    run([
        cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
        "-I", str(ROOT), str(source), str(TEST), "-o", str(out),
    ])


def run_binary(out: pathlib.Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(out)], text=True, capture_output=True, check=False)


def main() -> int:
    cc = os.environ.get("CC", "cc")
    original = SOURCE.read_text()
    interface = HEADER.read_text()
    if "TP_POINTER_EVENT_REL_X" not in interface or "TP_POINTER_EVENT_REL_Y" not in interface:
        raise AssertionError("relative event definitions are missing")
    if "ABSOLUTE" in original + interface or "LOC_X_ABSOLUTE" in original + interface or "LOC_Y_ABSOLUTE" in original + interface:
        raise AssertionError("absolute pointer output must not exist in the core")

    with tempfile.TemporaryDirectory(prefix="tp-pointer-core-") as temp:
        work = pathlib.Path(temp)
        baseline_path = work / "baseline"
        compile_binary(cc, SOURCE, baseline_path)
        baseline = run_binary(baseline_path)
        if baseline.returncode != 0:
            raise AssertionError(f"baseline C test failed: {baseline.stdout} {baseline.stderr}")
        if "TP_POINTER_CORE_TESTS=PASS" not in baseline.stdout:
            raise AssertionError("baseline C tests did not emit the required PASS marker")
        print("BASELINE=PASS")

        mutations = {
            "absolute-x-regression": (
                "dx = (int64_t)sample->x - (int64_t)next.last_x;",
                "dx = (int64_t)sample->x;",
            ),
            "absolute-y-regression": (
                "dy = (int64_t)sample->y - (int64_t)next.last_y;",
                "dy = (int64_t)sample->y;",
            ),
            "duplicate-button-edge": (
                "(next.buttons & TP_POINTER_BUTTON_LEFT) !=\n\t    (sample->buttons & TP_POINTER_BUTTON_LEFT)",
                "1",
            ),
            "stale-contact-baseline": (
                "next.have_position = 0;",
                "next.have_position = 1;",
            ),
        }
        for name, (old, new) in mutations.items():
            if original.count(old) != 1:
                raise AssertionError(f"mutation anchor is not unique: {name}")
            mutant = work / f"{name}.c"
            mutant.write_text(original.replace(old, new, 1))
            mutant_binary = work / name
            compile_binary(cc, mutant, mutant_binary)
            result = run_binary(mutant_binary)
            if result.returncode == 0:
                raise AssertionError(f"negative control was not detected: {name}")
            print(f"NEGATIVE_CONTROL_{name.upper().replace('-', '_')}=CAUGHT")

    print("TP_POINTER_CORE_REGRESSION=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
