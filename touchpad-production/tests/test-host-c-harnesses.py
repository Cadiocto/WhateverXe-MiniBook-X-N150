#!/usr/bin/env python3
"""Strict host C runs against the actual patched illumos header/source helpers."""
from pathlib import Path
import os
import shlex
import subprocess
import sys
import tempfile

if len(sys.argv) not in (2, 3):
    raise SystemExit("usage: test-host-c-harnesses.py EXACT_TARGET [HOST_SHIM]")
root=Path(sys.argv[1]).resolve()
shim=Path(sys.argv[2]).resolve() if len(sys.argv)==3 else Path(__file__).parent/"host-shim"
cc=shlex.split(os.environ.get("CC","cc"))
flags=["-std=c99","-Wall","-Wextra","-Werror","-pedantic"]
tests=[
    ("ABI_LAYOUT",
     Path(__file__).with_name("abi-v2-layout.c"),
     [*flags,"-I",str(root/"usr/src/uts/common"),"-I",str(shim)],
     None),
    ("I2CNEX_ERROR",
     Path(__file__).with_name("i2cnex-error-harness.c"),
     [*flags,"-I",str(root/"usr/src/uts/common/io/i2c/nexus")],
     None),
]
with tempfile.TemporaryDirectory(prefix="touchpad-host-c-") as tmp:
    for label, source, args, extra in tests:
        exe=Path(tmp)/(label.lower()+"-harness")
        compile_cmd=[*cc,*args,str(source),"-o",str(exe)]
        print("COMPILE_COMMAND="+shlex.join(compile_cmd))
        built=subprocess.run(compile_cmd,text=True,capture_output=True,check=False)
        if built.stdout: print("COMPILE_STDOUT_BEGIN\n"+built.stdout+"COMPILE_STDOUT_END")
        if built.stderr: print("COMPILE_STDERR_BEGIN\n"+built.stderr+"COMPILE_STDERR_END")
        print("COMPILE_EXIT="+str(built.returncode))
        if built.returncode:
            raise SystemExit(built.returncode)
        run_cmd=[str(exe)]
        print("RUN_COMMAND="+shlex.join(run_cmd))
        result=subprocess.run(run_cmd,text=True,capture_output=True,check=False)
        if result.stdout: print(result.stdout,end="" if result.stdout.endswith("\n") else "\n")
        if result.stderr: print(result.stderr,file=sys.stderr,end="" if result.stderr.endswith("\n") else "\n")
        print("RUN_EXIT="+str(result.returncode))
        if result.returncode:
            raise SystemExit(result.returncode)
print("HOST_C_HARNESSES=PASS")
