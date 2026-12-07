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

src = cfile.read_text()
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
print("SOURCE_BLOCKER_REGRESSIONS=PASS")
