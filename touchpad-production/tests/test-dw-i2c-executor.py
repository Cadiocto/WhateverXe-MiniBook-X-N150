#!/usr/bin/env python3
"""Compile and run the real DesignWare executor/planner with deterministic mock MMIO."""
from __future__ import annotations

import argparse
from pathlib import Path
import shlex
import re
import subprocess
import sys
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel-root", required=True,
                        help="exact target root containing usr/src/uts/intel/intel_lpss_i2c")
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    root = Path(args.kernel_root).resolve()
    src = root / "usr/src/uts/intel/intel_lpss_i2c"
    tests = Path(__file__).resolve().parent
    provider = (src / "intel_lpss_i2c.c").read_text(encoding="utf-8")
    plan_header = (src / "dw_i2c_plan.h").read_text(encoding="utf-8")
    exec_header = (src / "dw_i2c_exec.h").read_text(encoding="utf-8")
    i2c_header = (root / "usr/src/uts/common/sys/i2c/i2c.h").read_text(
        encoding="utf-8")
    checks = {
        "DW limit is 256": r"(?m)^#define\s+DW_I2C_REQ_MAX\s+256U$",
        "LPSS write limit aliases DW limit":
            r"(?m)^#define LPSS_I2C_MAX_XFER\s+DW_I2C_REQ_MAX$",
        "DW long-read ceiling is declared":
            r"(?m)^#define\s+DW_I2C_TRANSFER_MAX\b",
        "global API limit remains 4096":
            r"(?m)^#define\s+I2C_RAW_REQ_MAX\s+4096U$",
    }
    for label, pattern in checks.items():
        haystack = ((plan_header + "\\n" + exec_header)
                    if label == "DW long-read ceiling is declared" else
                    plan_header if label == "DW limit is 256" else
                    i2c_header if label.startswith("global") else provider)
        if re.search(pattern, haystack) is None:
            print("SOURCE_CONTRACT_FAIL=" + label, file=sys.stderr)
            return 3
        print("SOURCE_CONTRACT_PASS=" + label)
    for label, pattern in {
        "LPSS max_write uses 256-byte cap":
            r"sc_exec_cfg\.max_write\s*=\s*LPSS_I2C_MAX_XFER",
        "LPSS max_read uses raw-v2 read ceiling":
            r"sc_exec_cfg\.max_read\s*=\s*LPSS_I2C_MAX_RAW_V2_READ",
        "raw provider enforces separate write/read limits":
            r"if \(wlen > limit \|\| rlen > read_limit\)",
        "LPSS raw-v1 callback preserves 256-byte read cap":
            r"req->irr_rlen, LPSS_I2C_MAX_XFER, LPSS_I2C_MAX_XFER,",
        "LPSS raw-v2 callback permits transfer max":
            r"req->irr_rlen, LPSS_I2C_MAX_XFER, LPSS_I2C_MAX_RAW_V2_READ,",
        "public max read/write property uses LPSS limit":
            r"case I2C_PROP_MAX_READ:\s*case I2C_PROP_MAX_WRITE:\s*value = LPSS_I2C_MAX_XFER",
    }.items():
        if re.search(pattern, provider, re.S) is None:
            print("SOURCE_CONTRACT_FAIL=" + label, file=sys.stderr)
            return 3
        print("SOURCE_CONTRACT_PASS=" + label)
    required = [src / "dw_i2c_exec.c", src / "dw_i2c_plan.c",
                src / "dw_i2c_exec.h", src / "dw_i2c_plan.h",
                tests / "dw-harness.c"]
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        print("HARNESS_INPUT_MISSING", *missing, sep="\n", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="dw-i2c-harness-") as temp:
        binary = Path(temp) / "dw-harness"
        command = [
            args.cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
            "-I", str(src), str(tests / "dw-harness.c"),
            str(src / "dw_i2c_exec.c"), str(src / "dw_i2c_plan.c"),
            "-o", str(binary),
        ]
        print("COMPILE_COMMAND=" + shlex.join(command))
        compiled = subprocess.run(command, text=True, capture_output=True)
        if compiled.stdout:
            print("COMPILE_STDOUT_BEGIN\n" + compiled.stdout + "COMPILE_STDOUT_END")
        if compiled.stderr:
            print("COMPILE_STDERR_BEGIN\n" + compiled.stderr + "COMPILE_STDERR_END",
                  file=sys.stderr)
        print(f"COMPILE_EXIT={compiled.returncode}")
        if compiled.returncode:
            return compiled.returncode

        run = subprocess.run([str(binary)], text=True, capture_output=True)
        print("RUN_COMMAND=" + shlex.join([str(binary)]))
        if run.stdout:
            print("HARNESS_STDOUT_BEGIN\n" + run.stdout + "HARNESS_STDOUT_END")
        if run.stderr:
            print("HARNESS_STDERR_BEGIN\n" + run.stderr + "HARNESS_STDERR_END",
                  file=sys.stderr)
        print(f"RUN_EXIT={run.returncode}")
        return run.returncode


if __name__ == "__main__":
    raise SystemExit(main())
