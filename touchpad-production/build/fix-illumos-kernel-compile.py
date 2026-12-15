#!/usr/bin/env python3
"""Read-only, fail-closed validation of exact-target compile compatibility.

All kernel-source changes must already be present in the canonical P1-P30 patch series.
This helper intentionally never writes to TARGET or OVERLAY.
"""
from pathlib import Path
import hashlib
import re
import subprocess
import sys

EXPECTED_COMMIT = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
EXPECTED_TREE = "9d4100ed5e07833d4ccabb21341749c11dbfb6ee"

if len(sys.argv) != 4:
    raise SystemExit("usage: fix-illumos-kernel-compile.py TARGET OVERLAY LOG")

target = Path(sys.argv[1]).resolve()
overlay = Path(sys.argv[2]).resolve()
log_path = Path(sys.argv[3]).resolve()

def git_value(*args):
    return subprocess.check_output(
        ["git", "-C", str(target), *args], text=True
    ).strip()

def need(condition, message):
    if not condition:
        raise SystemExit("SOURCE_COMPAT_CHECK=FAIL: " + message)
    checks.append(message)

def read(path):
    if not path.is_file():
        raise SystemExit("SOURCE_COMPAT_CHECK=FAIL: missing " + str(path))
    return path.read_text(encoding="utf-8")

checks = []
if git_value("rev-parse", "HEAD") != EXPECTED_COMMIT:
    raise SystemExit("SOURCE_COMPAT_CHECK=FAIL: illumos commit mismatch")
if git_value("rev-parse", "HEAD^{tree}") != EXPECTED_TREE:
    raise SystemExit("SOURCE_COMPAT_CHECK=FAIL: illumos source tree mismatch")
need(True, "exact pinned commit and tree")

driver = target / "usr/src/uts/intel/tp_iichid"
for name in ("tp_iichid.c", "tp_hid_field.c", "tp_ihid_wire.c", "Makefile"):
    target_text = read(driver / name)
    overlay_text = read(overlay / name)
    need(target_text == overlay_text, name + " matches canonical driver overlay")

field = read(driver / "tp_hid_field.c")
need(re.search(
    r"#ifdef _KERNEL\s*\n\s*#include <sys/null\.h>\s*\n\s*#include <sys/stdint\.h>\s*\n#else\s*\n\s*#include <limits\.h>\s*\n#endif",
    field) is not None, "kernel NULL/stdint headers are confined to _KERNEL block")

tp = read(driver / "tp_iichid.c")
need("#include <sys/taskq.h>" not in tp, "private taskq header absent")
need("ddi_taskq_t *ti_taskq;" in tp and "ddi_taskq_create(" in tp and
     "ddi_taskq_dispatch(" in tp and "ddi_taskq_destroy(" in tp,
     "exported DDI taskq API is used")
need(re.search(r"(?<!ddi_)taskq_(?:create|dispatch|destroy|wait)\s*\(", tp) is None and
     re.search(r"\b(?:taskq_t|taskqid_t|minclsyspri)\b", tp) is None,
     "private taskq operations and types are absent")
cb_start = tp.find("static struct cb_ops tp_iichid_cb_ops = {")
if cb_start < 0:
    raise SystemExit("SOURCE_COMPAT_CHECK=FAIL: cb_ops initializer missing")
cb_end = tp.find("\n};", cb_start)
if cb_end < 0:
    raise SystemExit("SOURCE_COMPAT_CHECK=FAIL: cb_ops initializer unterminated")
cb = tp[cb_start:cb_end]
callbacks = re.findall(r"(?m)^\s*(nulldev|nodev|nochpoll|ddi_prop_op),\s*$", cb)
need(callbacks[-2:] == ["nochpoll", "ddi_prop_op"] and
     callbacks.count("nochpoll") == 1 and callbacks.count("nodev") == 9,
     "cb_ops poll callback uses nochpoll")
need("ddi_get_time()" in tp and "gethrestime(" not in tp,
     "STREAMS event time uses exported DDI time API")

wire = read(driver / "tp_ihid_wire.c")
need("bcopy(buffer + 2, buffer, (size_t)reported_length - 2U);" in wire and
     re.search(r"\bmemmove\s*\(", wire) is None,
     "kernel wire decoder uses bcopy instead of unavailable memmove")

makefile = read(driver / "Makefile")
need("MAPFILES" not in makefile and "Makefile.mapfile" not in makefile and
     "include $(UTSBASE)/intel/Makefile.targ" in makefile,
     "STREAMS module uses normal UTS link path")

lpss_dir = target / "usr/src/uts/intel/intel_lpss_i2c"
null_include = (
    "#ifdef _KERNEL\n#include <sys/null.h>\n#else\n#include <stddef.h>\n#endif"
)
for name in ("dw_i2c_probe.c", "dw_i2c_timing.c"):
    source = read(lpss_dir / name)
    need(null_include in source, name + " has kernel-safe NULL include")

# P29 deliberately moved retarget.c to sys/systm.h for kernel bcopy support.
# Keep that production change and validate its paired host include separately.
retarget = read(lpss_dir / "dw_i2c_retarget.c")
need(re.search(
    r"#ifdef _KERNEL\\s*\\n\\s*#include <sys/systm\\.h>\\s*\\n#else\\s*\\n\\s*#include <string\\.h>\\s*\\n#endif",
    retarget) is not None,
    "dw_i2c_retarget.c uses sys/systm.h in kernel and string.h in host harness")

provider = read(lpss_dir / "intel_lpss_i2c.c")
need(re.search(r"(?m)^#define\s+LPSS_I2C_MAX_XFER\s+DW_I2C_REQ_MAX\s*$",
               provider) is not None,
     "LPSS transfer ceiling aliases the DesignWare ceiling")
need(re.search(r"(?m)^#define\s+LPSS_I2C_MAX_RAW_V2_READ\s+DW_I2C_TRANSFER_MAX\s*$",
               provider) is not None,
     "LPSS raw-v2 read limit uses the existing DesignWare transfer ceiling")
need(re.search(r"(?m)^static\s+bool\s*\n\s*lpss_probe_read32\s*\(", provider)
     is not None, "LPSS probe read callback has bool return type")

plan_header = read(lpss_dir / "dw_i2c_plan.h")
i2c_header = read(target / "usr/src/uts/common/sys/i2c/i2c.h")
need(re.search(r"(?m)^#define\s+DW_I2C_REQ_MAX\s+256U\s*$", plan_header)
     is not None, "DesignWare request limit is 256")
need(re.search(r"(?m)^#define\s+I2C_RAW_REQ_MAX\s+4096U\s*$", i2c_header)
     is not None, "generic I2C API request limit remains 4096")

lines = [
    "SOURCE_COMPAT_CHECK=PASS",
    "SOURCE_COMPAT_MUTATIONS=0",
    "ILLUMOS_COMMIT=" + EXPECTED_COMMIT,
    "ILLUMOS_TREE=" + EXPECTED_TREE,
]
for item in checks:
    lines.append("PASS " + item)
for path in (driver / "tp_iichid.c", driver / "tp_hid_field.c",
             driver / "tp_ihid_wire.c", driver / "Makefile",
             lpss_dir / "intel_lpss_i2c.c"):
    lines.append("SHA256 " + hashlib.sha256(path.read_bytes()).hexdigest() +
                 " " + str(path))
log_path.parent.mkdir(parents=True, exist_ok=True)
log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("SOURCE_COMPAT_CHECK=PASS")
print("SOURCE_COMPAT_MUTATIONS=0")
print("SOURCE_COMPAT_ASSERTIONS=" + str(len(checks)))
