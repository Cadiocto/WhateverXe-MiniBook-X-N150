#!/usr/bin/env python3
"""Prove the ABI, 4096/256, and two-domain-error regressions are detected.

Every mutant is created under a temporary directory. The real source tree is
read-only and is never modified by this test.
"""
from pathlib import Path
import os
import shlex
import subprocess
import sys
import tempfile

if len(sys.argv)!=2:
    raise SystemExit("usage: test-negative-controls.py EXACT_PATCHED_TARGET")
root=Path(sys.argv[1]).resolve()
cc=shlex.split(os.environ.get("CC","cc"))
flags=["-std=c99","-Wall","-Wextra","-Werror","-pedantic"]
tests=Path(__file__).parent
inc_common=root/"usr/src/uts/common"
dw=root/"usr/src/uts/intel/intel_lpss_i2c"
nex=root/"usr/src/uts/common/io/i2c/nexus"

def run(cmd):
    print("COMMAND="+shlex.join(cmd))
    r=subprocess.run(cmd,text=True,capture_output=True,check=False)
    if r.stdout:
        print("STDOUT_BEGIN\n"+r.stdout+"STDOUT_END")
    if r.stderr:
        print("STDERR_BEGIN\n"+r.stderr+"STDERR_END")
    print("EXIT="+str(r.returncode))
    return r

with tempfile.TemporaryDirectory(prefix="touchpad-negative-controls-") as tmp:
    temp=Path(tmp)

    # ABI mutant: insert the old diagnostic fields into the public request.
    abi_header=(inc_common/"sys/i2c/i2c.h").read_text()
    marker="\ti2c_error_t irr_error;\n"
    assert abi_header.count(marker)==1
    abi_header=abi_header.replace(
        marker, marker+"\tuint64_t irr_request_id;\n"
        "\tuint64_t irr_provider_callback_entered;\n",1)
    fake_i2c=temp/"abi-include/sys/i2c/i2c.h"
    fake_i2c.parent.mkdir(parents=True)
    fake_i2c.write_text(abi_header)
    abi_exe=temp/"abi-negative"
    compile_abi=run([*cc,*flags,"-I",str(temp/"abi-include"),
        "-I",str(inc_common),"-I",str(tests/"host-shim"),
        str(tests/"abi-v2-layout.c"),"-o",str(abi_exe)])
    assert compile_abi.returncode!=0
    assert "raw_req_size_40" in compile_abi.stderr
    assert "irr_flags_offset_8" in compile_abi.stderr
    print("NEGATIVE_CONTROL_ABI_BREAK=DETECTED")

    # 4096/256 mutant: emulate the Build #39 mistake by permitting a 4096-byte
    # max_write/max_read configuration in the real executor validator.
    exec_source=(dw/"dw_i2c_exec.c").read_text()
    # Keep the read side at its intentional 4096-byte ceiling; the
    # historical Build #39 bug was widening max_write beyond the 256-byte FIFO.
    needle="if (cfg->max_write > DW_I2C_REQ_MAX)"
    replacement="if (cfg->max_write > 4096U)"
    assert exec_source.count(needle)==1
    exec_source=exec_source.replace(needle,replacement,1)
    assert "if (cfg->max_read > DW_I2C_TRANSFER_MAX)" in exec_source
    mutant_exec=temp/"dw_i2c_exec-4096-mutant.c"
    mutant_exec.write_text(exec_source)
    dw_exe=temp/"dw-limit-negative"
    compile_dw=run([*cc,*flags,"-I",str(dw),str(tests/"dw-harness.c"),
        str(mutant_exec),str(dw/"dw_i2c_plan.c"),"-o",str(dw_exe)])
    assert compile_dw.returncode==0
    run_dw=run([str(dw_exe)])
    assert run_dw.returncode!=0
    assert "FAIL build39-config-4096-rejected-before-planner-or-mmio" in run_dw.stderr
    print("NEGATIVE_CONTROL_BUILD39_4096_LIMIT=DETECTED")

    # Error mutant: make success depend only on i2c_error, ignoring i2c_ctrl.
    err_header=(nex/"i2cnex_error.h").read_text()
    needle="return (core_error == core_ok && ctrl_error == ctrl_ok);"
    assert err_header.count(needle)==1
    err_header=err_header.replace(
        needle,"(void)ctrl_error; (void)ctrl_ok; return (core_error == core_ok);",1)
    fake_err=temp/"error-include/i2cnex_error.h"
    fake_err.parent.mkdir(parents=True)
    fake_err.write_text(err_header)
    err_exe=temp/"error-propagation-negative"
    compile_err=run([*cc,*flags,"-I",str(temp/"error-include"),
        "-I",str(nex),str(tests/"i2cnex-error-harness.c"),"-o",str(err_exe)])
    assert compile_err.returncode==0
    run_err=run([str(err_exe)])
    assert run_err.returncode!=0
    assert "FAIL core-ok-controller-fail" in run_err.stderr
    print("NEGATIVE_CONTROL_SINGLE_DOMAIN_SUCCESS=DETECTED")

print("NEGATIVE_CONTROLS=PASS")
