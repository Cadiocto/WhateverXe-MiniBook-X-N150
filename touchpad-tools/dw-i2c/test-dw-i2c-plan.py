#!/usr/bin/env python3
"""Compile/run DW I2C command planner and prove broken mutations fail."""
from __future__ import annotations

import os
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
SOURCE = ROOT / "dw_i2c_plan.c"
TEST = ROOT / "test_dw_i2c_plan.c"
HEADER = ROOT / "dw_i2c_plan.h"


def run(command: list[str], expected: int = 0) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(command, text=True, capture_output=True, check=False)
    if proc.returncode != expected:
        raise AssertionError(
            f"return={proc.returncode}, expected={expected}: {command}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def compile_test(cc: str, source: pathlib.Path, binary: pathlib.Path) -> None:
    run([
        cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
        "-I", str(ROOT), str(source), str(TEST), "-o", str(binary),
    ])


def main() -> int:
    cc = os.environ.get("CC", "cc")
    original = SOURCE.read_text()
    header = HEADER.read_text()
    for required in ("DW_IC_DATA_CMD_READ", "DW_IC_DATA_CMD_STOP",
                     "DW_IC_DATA_CMD_RESTART"):
        if required not in header:
            raise AssertionError(f"missing DesignWare command definition: {required}")

    with tempfile.TemporaryDirectory(prefix="dw-i2c-plan-") as temp:
        work = pathlib.Path(temp)
        baseline = work / "baseline"
        compile_test(cc, SOURCE, baseline)
        result = run([str(baseline)])
        if "DW_I2C_PLAN_TESTS=PASS" not in result.stdout:
            raise AssertionError("baseline C tests did not emit PASS marker")
        print("BASELINE=PASS")

        mutations = {
            "missing-restart": (
                "command |= DW_IC_DATA_CMD_RESTART;",
                "/* mutation: omit repeated START */",
            ),
            "missing-final-stop": (
                "if (next.read_issued + 1 == next.read_length)\n\t\t\tcommand |= DW_IC_DATA_CMD_STOP;",
                "if (next.read_issued + 1 == next.read_length)\n\t\t\tcommand |= UINT16_C(0); /* mutation: omit STOP */",
            ),
            "no-rx-fifo-backpressure": (
                "if (occupied >= next.rx_fifo_depth)\n\t\t\tbreak;",
                "if (occupied >= next.rx_fifo_depth)\n\t\t\t(void)occupied;",
            ),
            "data-nack-misclassified-as-address-nack": (
                "return (DW_I2C_ABORT_DATA_NACK);",
                "return (DW_I2C_ABORT_ADDR_NACK);",
            ),
            "arbitration-loss-misclassified": (
                "return (DW_I2C_ABORT_ARB_LOST);",
                "return (DW_I2C_ABORT_INTERNAL);",
            ),
        }
        for name, (old, new) in mutations.items():
            if original.count(old) != 1:
                raise AssertionError(f"mutation anchor is not unique: {name}")
            mutant = work / f"{name}.c"
            mutant.write_text(original.replace(old, new, 1))
            binary = work / name
            compile_test(cc, mutant, binary)
            mutated = subprocess.run([str(binary)], text=True,
                                     capture_output=True, check=False)
            if mutated.returncode == 0:
                raise AssertionError(f"negative control was not detected: {name}")
            print(f"NEGATIVE_CONTROL_{name.upper().replace('-', '_')}=CAUGHT")

    print("DW_I2C_PLAN_REGRESSION=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
