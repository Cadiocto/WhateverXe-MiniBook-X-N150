#!/usr/bin/env python3
"""P32 conditional LPSS forensic snapshot publication regression."""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile


def require(condition: bool, label: str) -> None:
    if not condition:
        raise SystemExit("FAIL " + label)
    print("PASS " + label)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel-root", required=True)
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    root = Path(args.kernel_root).resolve()
    src = root / "usr/src/uts/intel/intel_lpss_i2c"
    provider_path = src / "intel_lpss_i2c.c"
    policy_path = src / "dw_i2c_snapshot_policy.h"
    retarget_path = src / "dw_i2c_retarget.c"
    harness = Path(__file__).with_name("test-lpss-snapshot-policy.c")
    for path in (provider_path, policy_path, retarget_path, harness):
        require(path.is_file(), f"required input exists: {path.name}")
    provider = provider_path.read_text(encoding="utf-8")
    policy = policy_path.read_text(encoding="utf-8")
    retarget = retarget_path.read_text(encoding="utf-8")
    require('#include "dw_i2c_snapshot_policy.h"' in provider,
            "provider includes conditional snapshot policy")
    require("dw_i2c_retarget_snapshot_should_publish(&diag," in provider,
            "S2 publication uses conditional policy")
    require("status != DW_I2C_RETARGET_OK" in provider,
            "failed retarget forces S2 publication")
    require("request_failed" in policy and
            "dw_i2c_exec_snapshot_should_publish" in provider,
            "failed request forces captured S0/S1")
    require("s->raw_intr_stat & s->intr_mask" in policy and
            "d->s2_raw_intr_stat & d->s2_intr_mask" in policy,
            "RAW interrupt only publishes when corresponding mask is active")
    require("s->intr_stat != 0" in policy and
            "d->s2_intr_stat != 0" in policy,
            "nonzero INTR_STAT publishes")
    require("s->enable != 1U" in policy and "d->s2_enable != 1U" in policy,
            "unexpected IC_ENABLE publishes")
    require("s->status != 0x6U" in policy and
            "d->s2_status != 0x6U" in policy,
            "unexpected IC_STATUS publishes")
    require("s->txflr != 0" in policy and "s->rxflr != 0" in policy and
            "s->tx_abort_source != 0" in policy,
            "FIFO levels and TX abort publish")
    require("d->s2_txflr != 0" in policy and "d->s2_rxflr != 0" in policy and
            "d->s2_tx_abort_source != 0" in policy,
            "S2 FIFO levels and TX abort publish")
    require(all(token in policy for token in (
        "raw_intr_valid", "intr_stat_valid", "intr_mask_valid",
        "enable_valid", "status_valid", "txflr_valid", "rxflr_valid",
        "tx_abort_source_valid")),
        "each snapshot register validity participates in policy")
    error_check = provider.index("if (ddi_check_acc_handle(sc->sc_reg_handle)")
    s0_log = provider.index('lpss_log_stop_snapshot(sc, reqid, "S0"')
    s1_log = provider.index('lpss_log_stop_snapshot(sc, reqid, "S1"')
    req_clear = provider.index("sc->sc_active_request_id = 0;", error_check)
    require(error_check < s0_log < s1_log < req_clear,
            "S0/S1 logged after final MMIO status and before reqid clear")
    require(provider.count('lpss_log_stop_snapshot(sc, reqid, "S0"') == 1 and
            provider.count('lpss_log_stop_snapshot(sc, reqid, "S1"') == 1,
            "S0/S1 request correlation callsites remain singular")
    log_start = provider.index("lpss_log_stop_snapshot(lpss_i2c_t")
    log_end = provider.index("\n}\n", log_start) + 3
    log_helper = provider[log_start:log_end]
    require("req=%llu" in log_helper and "(u_longlong_t)reqid" in log_helper,
            "snapshot log records preserve request ID")
    fail_start = provider.index("lpss_log_exec_failure(")
    fail_end = provider.index("\n}\n", fail_start) + 3
    fail_helper = provider[fail_start:fail_end]
    require("LPSS_EXEC_FAIL" in fail_helper and
            "LPSS_EXEC_LAST_SAMPLE" in fail_helper and
            "LPSS_EXEC_FINAL_SNAPSHOT" in fail_helper,
            "existing error diagnostics remain present")
    require("DW_I2C_RETARGET_INTR_STALE_MASK" in retarget,
            "P28 START_DET stale-interrupt policy remains unchanged")
    require("LPSS_I2C_POLL_LIMIT" in provider,
            "existing LPSS polling budget remains unchanged")
    with tempfile.TemporaryDirectory(prefix="p32-snapshot-policy-") as temp:
        binary = Path(temp) / "snapshot-policy"
        command = [args.cc, "-std=c99", "-Wall", "-Wextra", "-Werror",
                   "-pedantic", "-I", str(src), str(harness), "-o", str(binary)]
        print("COMPILE_COMMAND=" + " ".join(command))
        compiled = subprocess.run(command, text=True, capture_output=True)
        if compiled.stdout:
            print(compiled.stdout, end="")
        if compiled.stderr:
            print(compiled.stderr, file=sys.stderr, end="")
        require(compiled.returncode == 0, "C snapshot policy harness compiles")
        run = subprocess.run([str(binary)], text=True, capture_output=True)
        if run.stdout:
            print(run.stdout, end="")
        if run.stderr:
            print(run.stderr, file=sys.stderr, end="")
        require(run.returncode == 0, "C snapshot policy harness passes")
    print("P32_SNAPSHOT_POLICY=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
