#!/usr/bin/env python3
"""Prove the Build65 RXFLR inter-snapshot race against exact production C."""
from __future__ import annotations

import argparse
import difflib
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile


def compile_and_run(cc: str, src: Path, plan: Path, harness: Path,
                    output: Path, fixed: bool) -> subprocess.CompletedProcess[str]:
    command = [
        cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
        "-I", str(src.parent), "-I", str(plan.parent),
        *(["-DDW_EXPECT_FIXED=1"] if fixed else []),
        str(harness), str(src), str(plan), "-o", str(output),
    ]
    print("COMPILE_COMMAND=" + shlex.join(command))
    compiled = subprocess.run(command, text=True, capture_output=True)
    if compiled.stdout:
        print("COMPILE_STDOUT_BEGIN\n" + compiled.stdout + "COMPILE_STDOUT_END")
    if compiled.stderr:
        print("COMPILE_STDERR_BEGIN\n" + compiled.stderr + "COMPILE_STDERR_END",
              file=sys.stderr)
    print("COMPILE_EXIT=" + str(compiled.returncode))
    if compiled.returncode != 0:
        raise RuntimeError("C harness compilation failed")
    run = subprocess.run([str(output)], text=True, capture_output=True)
    if run.stdout:
        print("RUN_STDOUT_BEGIN\n" + run.stdout + "RUN_STDOUT_END")
    if run.stderr:
        print("RUN_STDERR_BEGIN\n" + run.stderr + "RUN_STDERR_END",
              file=sys.stderr)
    print("RUN_EXIT=" + str(run.returncode))
    if run.returncode != 0:
        raise RuntimeError("C harness assertions failed")
    return run


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel-root", required=True)
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--patch-out", required=True)
    args = parser.parse_args()

    src_root = Path(args.kernel_root).resolve() / \
        "usr/src/uts/intel/intel_lpss_i2c"
    tests = Path(__file__).resolve().parent
    exec_source = src_root / "dw_i2c_exec.c"
    plan_source = src_root / "dw_i2c_plan.c"
    harness = tests / "dw-harness-fifo-race.c"
    for path in (exec_source, plan_source, harness):
        if not path.is_file():
            raise SystemExit("required source missing: " + str(path))

    original = exec_source.read_text(encoding="utf-8")
    pattern = re.compile(
        r"\t\t/\* Re-read RXFLR after draining; pending reads remain accounted in plan\. \*/\n"
        r"\t\tif \(!dw_read_reg\(io, result, cfg->regs\.rxflr, &rx_level\)\) \{\n"
        r"\t\t\terror = DW_I2C_EXEC_ECONTROLLER;\n"
        r"\t\t\tgoto fail;\n"
        r"\t\t\}\n"
        r"\t\tresult->last_rxflr = rx_level;\n"
        r"\t\tresult->rxflr_valid = true;"
    )
    candidate, count = pattern.subn(
        "\t\t/*\n"
        "\t\t * The first RXFLR snapshot was accounted and drained above.\n"
        "\t\t * Bytes arriving after it remain represented in read_pending\n"
        "\t\t * until the next poll; do not combine a newer hardware level\n"
        "\t\t * with planner counters from the earlier snapshot.\n"
        "\t\t */\n"
        "\t\trx_level = 0;",
        original,
    )
    if count != 1:
        raise SystemExit(
            "candidate fix anchor mismatch: expected exactly one second-RXFLR "
            f"block, replaced {count}; source left unchanged"
        )

    patch_path = Path(args.patch_out).resolve()
    patch_path.parent.mkdir(parents=True, exist_ok=True)
    relative_source = "usr/src/uts/intel/intel_lpss_i2c/dw_i2c_exec.c"
    unified = difflib.unified_diff(
        original.splitlines(keepends=True),
        candidate.splitlines(keepends=True),
        fromfile="a/" + relative_source,
        tofile="b/" + relative_source,
        n=5,
    )
    patch_text = "diff --git a/" + relative_source + " b/" + relative_source + "\\n"
    patch_text += "".join(unified)
    if patch_text == "diff --git a/" + relative_source + " b/" + relative_source + "\\n":
        raise SystemExit("candidate produced an empty patch")
    patch_path.write_text(patch_text, encoding="utf-8")
    print("CANDIDATE_PATCH=" + str(patch_path))

    with tempfile.TemporaryDirectory(prefix="dw-fifo-race-") as temp_name:
        temp = Path(temp_name)
        baseline_bin = temp / "dw-fifo-before"
        fixed_bin = temp / "dw-fifo-after"
        fixed_source = temp / "dw_i2c_exec-fixed.c"
        fixed_source.write_text(candidate, encoding="utf-8")

        print("=== BASELINE: exact Build65 post-P26 production sources ===")
        baseline = compile_and_run(
            args.cc, exec_source, plan_source, harness, baseline_bin, False
        )
        if "CAPTURED_FAILURE" not in baseline.stdout:
            raise RuntimeError("baseline did not emit captured failure evidence")

        print("=== CANDIDATE: one local executor change, planner unchanged ===")
        fixed = compile_and_run(
            args.cc, fixed_source, plan_source, harness, fixed_bin, True
        )
        if "FIXED_RESULT" not in fixed.stdout:
            raise RuntimeError("candidate did not emit full-transfer evidence")

    print("DW_I2C_RXFLR_INTERSNAPSHOT_REPRO=PASS")
    print("BASELINE_EXPECTED=DW_I2C_PLAN_FIFO_STATE_INVALID")
    print("CANDIDATE_EXPECTED=686_BYTE_SINGLE_TRANSACTION_SUCCESS")
    print("CANDIDATE_SOURCE_MUTATED=NO (temporary copy only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
