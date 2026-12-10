#!/usr/bin/env python3
from pathlib import Path
import re
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
DRIVER = ROOT / "driver"
PATCHES = ROOT / "patches"
BUILD = ROOT / "build"

source = (DRIVER / "tp_iichid.c").read_text()
field_source = (DRIVER / "tp_hid_field.c").read_text()
patch14 = (PATCHES / "0014-tp-iichid-kernel-input-objects.patch").read_text()
patch17 = (PATCHES / "0017-tp-iichid-streams-ioctl-and-recovery-fix.patch").read_text()
patch18 = (PATCHES / "0018-intel-kernel-source-build-rules.patch").read_text()
patch22 = (PATCHES / "0022-designware-probe-runtime-diagnostics.patch").read_text()
patch23 = (PATCHES / "0023-fix-lpss-init-before-designware-probe.patch").read_text()
patch24 = (PATCHES / "0024-log-i2c-controller-error-details.patch").read_text()
manifest = (PATCHES / "SHA256SUMS-PATCH-SERIES-0001-0024.txt").read_text()
adapter_source = (DRIVER / "tp_ihid_illumos_adapter.c").read_text()
patch1 = (PATCHES / "0001-i2cnex-firmware-children.patch").read_text()
build_script = (BUILD / "run-production-build.ksh").read_text()
series_helper = (BUILD / "apply-patch-series.py").read_text()
compat_script = (BUILD / "fix-illumos-kernel-compile.py").read_text()

# tp_iichid queue lookup and illumos cb_ops callback contract.
assert len(re.findall(
    r"^\s*tp_iichid_find_wqueue_locked\(queue_t \*wq\)$",
    source, re.M
)) == 1
assert "#include <sys/null.h>" in field_source
cb_start = source.index("static struct cb_ops tp_iichid_cb_ops = {")
cb_end = source.index("\n};", cb_start)
cb_block = source[cb_start:cb_end]
callbacks = re.findall(
    r"(?m)^\s*(nulldev|nodev|nochpoll|ddi_prop_op),\s*$", cb_block
)
assert callbacks[-2:] == ["nochpoll", "ddi_prop_op"], callbacks
assert callbacks.count("nochpoll") == 1

# The TP_IICHID object list is complete, ordered, and has valid continuations.
added14 = "\n".join(
    line[1:] for line in patch14.splitlines() if line.startswith("+")
)
objects = re.findall(r"\btp_[a-z0-9_]+\.o\b", added14)
expected_objects = [
    "tp_iichid.o", "tp_ihid_wire.o", "tp_ihid_illumos_adapter.o",
    "tp_hid_layout.o", "tp_hid_field.o", "tp_hmt_core.o",
    "tp_pointer_core.o", "tp_iichid_input.o", "tp_vuid_map.o",
]
assert objects == expected_objects, (objects, expected_objects)
for line in patch14.splitlines():
    if line.startswith("+") and line.rstrip().endswith("\\"):
        assert not line.rstrip().endswith("\\\\"), line
assert len(re.findall(
    r"^\+\s*tp_iichid_find_wqueue_locked\(queue_t \*wq\)$",
    patch17, re.M
)) == 1

# DACF registration is unique and symmetric.
dacf = (ROOT / "package" / "tp_iichid.dacf").read_text()
assert dacf.count(
    'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config post-attach -'
) == 1
assert dacf.count(
    'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config pre-detach -'
) == 1

# Firmware endpoint lifecycle negative control: no unlocked wrapper.
def has_unlocked_unmaterialize(patch_text):
    return re.search(
        r"^\+static i2c_errno_t\n"
        r"\+i2c_fw_unmaterialize\(i2c_fw_client_hdl_t \*hdl\)$",
        patch_text,
        re.M,
    ) is not None

assert not has_unlocked_unmaterialize(patch1)
assert re.search(
    r"^\+static i2c_errno_t\n"
    r"\+i2c_fw_unmaterialize_busy\(i2c_fw_client_hdl_t \*hdl\)$",
    patch1,
    re.M,
)
busy_callers = re.findall(
    r"^\+\s*(?:ret|cleanup) = i2c_fw_unmaterialize_busy\(hdl\);$",
    patch1,
    re.M,
)
assert len(busy_callers) == 3, busy_callers
negative_control = (
    patch1 + "\n+static i2c_errno_t\n"
    "+i2c_fw_unmaterialize(i2c_fw_client_hdl_t *hdl)\n"
    "+{\n+        return (I2C_CORE_E_OK);\n+}"
)
assert has_unlocked_unmaterialize(negative_control)

# The target replay must be driven by the same canonical manifest as host
# preflight; reject any reintroduction of the old hard-coded 0001-0018 list.
assert "apply-patch-series.py" in build_script
assert 'PATCHES="' not in build_script
assert "SHA256SUMS-PATCH-SERIES-0001-0024.txt" in series_helper
assert "REQUIRED_SERIES_COUNT = 24" in series_helper
assert 'replay "$TARGET"' in build_script

# Kernel source make rules and the new exact-target fix hook.
assert patch18.count("$(UTSBASE)/intel/intel_lpss_i2c/%.c") == 1
assert patch18.count("$(UTSBASE)/intel/tp_iichid/%.c") == 1
assert patch18.count("$(CTFCONVERT_O)") == 3
assert patch18.count("$(COMPILE.c) -o $@ $<") == 3
assert "fix-illumos-kernel-compile.py" in build_script
assert 'if count == 1:' in compat_script
assert 'ALREADY_OK kernel NULL header' in compat_script
assert 'callbacks[-2:] == ["nochpoll", "ddi_prop_op"]' in compat_script
assert 'callbacks.count("nodev") != 10' in compat_script
assert 'ALREADY_OK cb_ops.cb_chpoll' in compat_script

assert "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67" in compat_script
assert "9d4100ed5e07833d4ccabb21341749c11dbfb6ee" in compat_script
assert "#define DW_I2C_TRANSFER_MAX I2C_RAW_REQ_MAX" in compat_script
assert "#define DW_I2C_FIFO_MAX 256U" in compat_script


# STREAMS publisher uses the normal UTS link path, like the existing ecpp
# driver; the strict DDI/I2C mapfile pair does not list its STREAMS symbols.
module_makefile = (DRIVER / "Makefile").read_text()
assert "LDFLAGS         += -N drv/i2cnex" in module_makefile
assert "MAPFILES        += ddi i2c" not in module_makefile
assert "include $(UTSBASE)/Makefile.mapfile" not in module_makefile

wire_source = (DRIVER / "tp_ihid_wire.c").read_text()
assert "bcopy(buffer + 2, buffer, (size_t)reported_length - 2U);" in wire_source
assert "memmove(" not in wire_source

# Use public DDI taskq operations; quiesce is tracked by ti_poll_active/cv.
assert "ddi_taskq_t *ti_taskq;" in source
assert "ddi_taskq_create(" in source
assert "ddi_taskq_dispatch(" in source
assert "ddi_taskq_destroy(" in source
assert re.search(r"(?<!ddi_)taskq_create\s*\(", source) is None
assert re.search(r"(?<!ddi_)taskq_dispatch\s*\(", source) is None
assert re.search(r"(?<!ddi_)taskq_destroy\s*\(", source) is None
assert re.search(r"(?<!ddi_)taskq_wait\s*\(", source) is None
assert "minclsyspri" not in source
assert "ddi_get_time()" in source
assert "gethrestime(" not in source

assert "fix_tp_iichid_stack(overlay)" in compat_script
assert "use exported DDI taskq dispatch" in compat_script
assert "use normal STREAMS kernel-module link model" in compat_script


# PATCH 0022 must preserve the read-only probe's partial register snapshot on every
# failing status and log the exact return code/register offset. It adds no MMIO
# operation and does not change controller initialization or I2C traffic.
for required in (
    "DW_I2C_PROBE_VALID_COMP_TYPE",
    "DW_I2C_PROBE_VALID_COMP_VERSION",
    "DW_I2C_PROBE_VALID_COMP_PARAM_1",
    "result.failed_offset = DW_I2C_PROBE_COMP_TYPE",
    "result.failed_offset = DW_I2C_PROBE_COMP_VERSION",
    "result.failed_offset = DW_I2C_PROBE_COMP_PARAM_1",
    "dw_i2c_probe_status_name(ps)",
    "COMP_TYPE=0x%08x COMP_VERSION=0x%08x",
    "COMP_PARAM_1=0x%08x",
):
    assert required in patch22, required
assert "lpss_mmio_write" not in patch22
assert "ddi_put32" not in patch22
assert "i2c_ctrl_register" not in patch22

# PATCH 0023 corrects both initial attach and the shared recovery/resume path.
# Its real application and both post-image call orders are tested by
# test-dw-i2c-probe-diagnostics.py against exact post-0022 source fingerprints.
assert "lpss_reinitialize_locked(lpss_i2c_t *sc)" in patch23
assert "lpss_attach(dev_info_t *dip, ddi_attach_cmd_t cmd)" in patch23
assert "lpss_init_private_block(sc) != DDI_SUCCESS" in patch23
assert "lpss_probe_component(sc) != DDI_SUCCESS" in patch23
assert "reset deassertion and bar remapping are prerequisites." in patch23.lower()

assert "MAPFILES" not in module_makefile
assert "Makefile.mapfile" not in module_makefile
assert module_makefile.splitlines()[23] == "include $(UTSBASE)/intel/Makefile.targ"

print("SOURCE_BLOCKER_REGRESSIONS=PASS")

# PATCH 0024 must log both framework error domains and preserve transfer failure.
assert "LATE/0024-log-i2c-controller-error-details.patch" in manifest
assert "#include <sys/cmn_err.h>" in adapter_source
assert "I2C_RAW_FAIL phase=%s addr=0x%02x write=%u" in adapter_source
assert "read=%u core=%d ctrl=%d" in adapter_source
assert adapter_source.count("tp_ihid_i2c_result(bus,") == 5
for phase in ("single-read", "single-write", "get-report-combined",
              "write-restart-read", "write-joined"):
    assert '"' + phase + '"' in adapter_source, phase
assert "error != NULL ? (int)error->i2c_ctrl : -1" in adapter_source
assert "if (error == NULL || error->i2c_error == I2C_CORE_E_OK)" in adapter_source
assert "        return (EIO);" in adapter_source
assert "tp_ihid_i2c_result(&error)" not in adapter_source
assert "I2C_RAW_FAIL" in patch24
