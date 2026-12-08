#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
driver = root / "driver"
patches = root / "patches"
cfile = driver / "tp_iichid.c"
p14 = patches / "0014-tp-iichid-kernel-input-objects.patch"
p17 = patches / "0017-tp-iichid-streams-ioctl-and-recovery-fix.patch"
p18 = patches / "0018-intel-kernel-source-build-rules.patch"

src = cfile.read_text()
assert len(re.findall(r"^\s*tp_iichid_find_wqueue_locked\(queue_t \*wq\)$", src, re.M)) == 1
field_src = (driver / "tp_hid_field.c").read_text()
assert "#include <sys/null.h>" in field_src
assert src.count("nochpoll,") == 1
compat = (root / "build" / "fix-illumos-kernel-compile.py").read_text()
assert "#define DW_I2C_TRANSFER_MAX I2C_RAW_REQ_MAX" in compat
assert "#define DW_I2C_FIFO_MAX 256U" in compat
build_script = (root / "build" / "run-production-build.ksh").read_text()
assert "fix-illumos-kernel-compile.py" in build_script

text14 = p14.read_text()
plus = "\n".join(line[1:] for line in text14.splitlines() if line.startswith("+"))
objects = re.findall(r"\btp_[a-z0-9_]+\.o\b", plus)
expected = [
    "tp_iichid.o", "tp_ihid_wire.o", "tp_ihid_illumos_adapter.o",
    "tp_hid_layout.o", "tp_hid_field.o", "tp_hmt_core.o",
    "tp_pointer_core.o", "tp_iichid_input.o", "tp_vuid_map.o",
]
assert objects == expected, (objects, expected)
for line in text14.splitlines():
    if line.startswith("+") and line.rstrip().endswith("\\"):
        assert not line.rstrip().endswith("\\\\"), line

text17 = p17.read_text()
assert len(re.findall(r"^\+\s*tp_iichid_find_wqueue_locked\(queue_t \*wq\)$", text17, re.M)) == 1

dacf = root / "package" / "tp_iichid.dacf"
rules = dacf.read_text()
assert rules.count('driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config post-attach -') == 1
assert rules.count('driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config pre-detach -') == 1

p1 = patches / "0001-i2cnex-firmware-children.patch"
text1 = p1.read_text()

def has_unlocked_unmaterialize_wrapper(patch_text):
    return re.search(
        r"^\+static i2c_errno_t\n\+i2c_fw_unmaterialize\(i2c_fw_client_hdl_t \*hdl\)$",
        patch_text,
        re.M,
    ) is not None

assert not has_unlocked_unmaterialize_wrapper(text1), (
    "unused i2c_fw_unmaterialize wrapper reintroduced"
)
assert re.search(
    r"^\+static i2c_errno_t\n\+i2c_fw_unmaterialize_busy"
    r"\(i2c_fw_client_hdl_t \*hdl\)$",
    text1,
    re.M,
), "busy unmaterialize implementation missing"
busy_callers = re.findall(
    r"^\+\s*(?:ret|cleanup) = i2c_fw_unmaterialize_busy\(hdl\);$",
    text1,
    re.M,
)
assert len(busy_callers) == 3, (
    "expected three lifecycle/update callers of _busy helper, found "
    + str(len(busy_callers))
)
negative_control = (
    text1
    + "\n+static i2c_errno_t\n"
    + "+i2c_fw_unmaterialize(i2c_fw_client_hdl_t *hdl)\n"
    + "+{\n+        return (I2C_CORE_E_OK);\n+}"
)
assert has_unlocked_unmaterialize_wrapper(negative_control), (
    "negative control failed to detect the original unused wrapper"
)

text18 = p18.read_text()
assert text18.count("$(UTSBASE)/intel/intel_lpss_i2c/%.c") == 1
assert text18.count("$(UTSBASE)/intel/tp_iichid/%.c") == 1
assert text18.count("$(CTFCONVERT_O)") == 3
assert text18.count("$(COMPILE.c) -o $@ $<") == 3

print("SOURCE_BLOCKER_REGRESSIONS=PASS")
,
    src[cb_start:cb_end],
)
assert cb_entries[-2:] == ['nochpoll', 'ddi_prop_op'], cb_entries[-2:]
compat = (root / 'build' / 'fix-illumos-kernel-compile.py').read_text()
assert '#define DW_I2C_TRANSFER_MAX I2C_RAW_REQ_MAX' in compat
assert '#define DW_I2C_FIFO_MAX 256U' in compat
build_script = (root / 'build' / 'run-production-build.ksh').read_text()
assert 'fix-illumos-kernel-compile.py' in build_script
assert len(re.findall(r"^\s*tp_iichid_find_wqueue_locked\(queue_t \*wq\)$", src, re.M)) == 1

text14 = p14.read_text()
plus = "\n".join(line[1:] for line in text14.splitlines() if line.startswith("+"))
objects = re.findall(r"\btp_[a-z0-9_]+\.o\b", plus)
expected = [
    "tp_iichid.o", "tp_ihid_wire.o", "tp_ihid_illumos_adapter.o",
    "tp_hid_layout.o", "tp_hid_field.o", "tp_hmt_core.o",
    "tp_pointer_core.o", "tp_iichid_input.o", "tp_vuid_map.o",
]
assert objects == expected, (objects, expected)
for line in text14.splitlines():
    if line.startswith("+") and line.rstrip().endswith("\\"):
        assert not line.rstrip().endswith("\\\\"), line

text17 = p17.read_text()
assert len(re.findall(r"^\+\s*tp_iichid_find_wqueue_locked\(queue_t \*wq\)$", text17, re.M)) == 1

dacf = root / "package" / "tp_iichid.dacf"
rules = dacf.read_text()
assert rules.count('driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config post-attach -') == 1
assert rules.count('driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config pre-detach -') == 1

p1 = patches / "0001-i2cnex-firmware-children.patch"
text1 = p1.read_text()

def has_unlocked_unmaterialize_wrapper(patch_text):
    return re.search(
        r"^\+static i2c_errno_t\n\+i2c_fw_unmaterialize\(i2c_fw_client_hdl_t \*hdl\)$",
        patch_text,
        re.M,
    ) is not None

assert not has_unlocked_unmaterialize_wrapper(text1), (
    "unused i2c_fw_unmaterialize wrapper reintroduced"
)
assert re.search(
    r"^\+static i2c_errno_t\n\+i2c_fw_unmaterialize_busy"
    r"\(i2c_fw_client_hdl_t \*hdl\)$",
    text1,
    re.M,
), "busy unmaterialize implementation missing"
busy_callers = re.findall(
    r"^\+\s*(?:ret|cleanup) = i2c_fw_unmaterialize_busy\(hdl\);$",
    text1,
    re.M,
)
assert len(busy_callers) == 3, (
    "expected three lifecycle/update callers of _busy helper, found "
    + str(len(busy_callers))
)
negative_control = (
    text1
    + "\n+static i2c_errno_t\n"
    + "+i2c_fw_unmaterialize(i2c_fw_client_hdl_t *hdl)\n"
    + "+{\n+        return (I2C_CORE_E_OK);\n+}"
)
assert has_unlocked_unmaterialize_wrapper(negative_control), (
    "negative control failed to detect the original unused wrapper"
)

text18 = p18.read_text()
assert text18.count("$(UTSBASE)/intel/intel_lpss_i2c/%.c") == 1
assert text18.count("$(UTSBASE)/intel/tp_iichid/%.c") == 1
assert text18.count("$(CTFCONVERT_O)") == 3
assert text18.count("$(COMPILE.c) -o $@ $<") == 3

print("SOURCE_BLOCKER_REGRESSIONS=PASS")
