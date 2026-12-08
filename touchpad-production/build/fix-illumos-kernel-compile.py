#!/usr/bin/env python3
"""Fail-closed fixes for the first native illumos compile diagnostics."""
from pathlib import Path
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

if git_value("rev-parse", "HEAD") != EXPECTED_COMMIT:
    raise SystemExit("refusing fixes: illumos commit mismatch")
if git_value("rev-parse", "HEAD^{tree}") != EXPECTED_TREE:
    raise SystemExit("refusing fixes: illumos source tree mismatch")

changes = []

def replace_once(path, old, new, label):
    data = path.read_text()
    count = data.count(old)
    if count != 1:
        raise SystemExit(
            f"{label}: expected exactly one anchor in {path}, found {count}"
        )
    path.write_text(data.replace(old, new, 1))
    changes.append(f"{label}: {path}")

def fix_tp_iichid(base):
    field = base / "tp_hid_field.c"
    data = field.read_text()
    include = "#include <sys/null.h>"
    count = data.count(include)
    if count == 1:
        idx = data.index(include)
        start = data.rfind("#ifdef _KERNEL", 0, idx)
        end = data.find("#endif", start)
        if start < 0 or (end >= 0 and idx > end):
            raise SystemExit(f"kernel NULL header outside _KERNEL block in {field}")
        changes.append(f"ALREADY_OK kernel NULL header: {field}")
    elif count == 0:
        replace_once(
            field,
            "#ifdef _KERNEL\n#include <sys/stdint.h>",
            "#ifdef _KERNEL\n#include <sys/null.h>\n#include <sys/stdint.h>",
            "kernel NULL header",
        )
    else:
        raise SystemExit(f"kernel NULL header occurs {count} times in {field}")

    path = base / "tp_iichid.c"
    data = path.read_text()
    start = data.find("static struct cb_ops tp_iichid_cb_ops = {")
    if start < 0:
        raise SystemExit(f"cb_ops initializer missing in {path}")
    end = data.find("\n};", start)
    if end < 0:
        raise SystemExit(f"cb_ops initializer unterminated in {path}")
    block = data[start:end]
    callbacks = re.findall(
        r"(?m)^[ \t]*(nulldev|nodev|nochpoll|ddi_prop_op),[ \t]*$", block
    )

    if (callbacks[-2:] == ["nochpoll", "ddi_prop_op"] and
            callbacks.count("nochpoll") == 1 and
            callbacks.count("nodev") == 9):
        changes.append(f"ALREADY_OK cb_ops.cb_chpoll: {path}")
        return

    matches = list(re.finditer(r"(?m)^([ \t]*)nodev,[ \t]*$", block))
    if (callbacks[-2:] != ["nodev", "ddi_prop_op"] or
            callbacks.count("nochpoll") != 0 or
            callbacks.count("nodev") != 10 or len(matches) != 10):
        raise SystemExit(
            f"cb_ops layout mismatch in {path}: callbacks={callbacks}"
        )
    last = matches[-1]
    fixed = block[:last.start()] + last.group(1) + "nochpoll," + block[last.end():]
    path.write_text(data[:start] + fixed + data[end:])
    changes.append(f"cb_ops.cb_chpoll nodev->nochpoll: {path}")


fix_tp_iichid(overlay)
fix_tp_iichid(target / "usr/src/uts/intel/tp_iichid")

lpss = target / "usr/src/uts/intel/intel_lpss_i2c"
kernel_null_include = (
    "#ifdef _KERNEL\n"
    "#include <sys/null.h>\n"
    "#else\n"
    "#include <stddef.h>\n"
    "#endif"
)
for name in ("dw_i2c_probe.c", "dw_i2c_timing.c", "dw_i2c_retarget.c"):
    replace_once(
        lpss / name,
        "#include <stddef.h>",
        kernel_null_include,
        "kernel-safe NULL include",
    )

provider = lpss / "intel_lpss_i2c.c"
data = provider.read_text()
callback = re.compile(
    r"(?m)^([ \t]*static[ \t]+)boolean_t"
    r"([ \t]*\r?\n[ \t]*lpss_probe_read32[ \t]*\()"
)
data, count = callback.subn(r"\1bool\2", data, count=1)
if count != 1:
    raise SystemExit(
        "lpss_probe_read32 return type mismatch: expected one boolean_t "
        f"definition, found {count}"
    )
changes.append(f"lpss_probe_read32 return type boolean_t->bool: {provider}")

limit = re.compile(
    r"(?m)^([ \t]*#define[ \t]+LPSS_I2C_MAX_XFER"
    r"[ \t]+DW_I2C_TRANSFER_MAX[ \t]*)$"
)
match = limit.search(data)
if match is None:
    raise SystemExit("LPSS_I2C_MAX_XFER definition anchor missing")
bounds = (
    "\n\n"
    "/* Bound raw requests by the versioned I2C client API. */\n"
    "#ifndef DW_I2C_TRANSFER_MAX\n"
    "#define DW_I2C_TRANSFER_MAX I2C_RAW_REQ_MAX\n"
    "#endif\n"
    "/* Component-parameter FIFO depth is an 8-bit value plus one. */\n"
    "#ifndef DW_I2C_FIFO_MAX\n"
    "#define DW_I2C_FIFO_MAX 256U\n"
    "#endif"
)
data = data[:match.end()] + bounds + data[match.end():]
provider.write_text(data)
changes.append(f"Define I2C transfer and DesignWare FIFO bounds: {provider}")

log_path.parent.mkdir(parents=True, exist_ok=True)
log_path.write_text(
    "COMPILE_COMPAT_FIXES=PASS\n"
    f"ILLUMOS_COMMIT={EXPECTED_COMMIT}\n"
    f"ILLUMOS_TREE={EXPECTED_TREE}\n"
    + "\n".join(changes)
    + "\n"
)
print(f"COMPILE_COMPAT_FIXES=PASS ({len(changes)} edits)")
