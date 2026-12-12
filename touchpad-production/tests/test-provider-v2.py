#!/usr/bin/env python3
"""Source contract checks for real Provider V0/V1/V2 production implementation."""
from pathlib import Path
import re
import sys

def need(ok, label):
    if not ok:
        print("FAIL " + label, file=sys.stderr)
        raise SystemExit(1)
    print("PASS " + label)

root = Path(sys.argv[1]).resolve()
i2ch = (root / "usr/src/uts/common/sys/i2c/i2c.h").read_text()
ctrlh = (root / "usr/src/uts/common/sys/i2c/controller.h").read_text()
clienth = (root / "usr/src/uts/common/sys/i2c/client.h").read_text()
nexctrl = (root / "usr/src/uts/common/io/i2c/nexus/i2cnex_ctrl.c").read_text()
nexclient = (root / "usr/src/uts/common/io/i2c/nexus/i2cnex_client.c").read_text()
nexerr = (root / "usr/src/uts/common/io/i2c/nexus/i2cnex_error.h").read_text()
lpss = (root / "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c").read_text()
mapfile = (root / "usr/src/uts/common/mapfiles/i2c.mapfile").read_text()

raw = re.search(r"typedef struct i2c_raw_req\s*\{(.*?)\}\s*i2c_raw_req_t;", i2ch, re.S)
need(raw is not None, "legacy raw request type exists")
need("irr_request_id" not in raw.group(1) and
     "irr_provider_callback_entered" not in raw.group(1),
     "legacy raw request contains no V2 metadata")
need(re.search(r"#define\s+I2C_RAW_REQ_MAX\s+4096U", i2ch) is not None,
     "generic API limit remains 4096")
need("I2C_CTRL_PROVIDER_V0" in ctrlh and "I2C_CTRL_PROVIDER_V1" in ctrlh and
     "I2C_CTRL_PROVIDER_V2" in ctrlh, "V0/V1/V2 versions are named")
need("i2c_raw_req_v2_t" in ctrlh and "i2c_io_raw_v2_f" in ctrlh,
     "V2 uses an out-of-line context and callback")
need("i2c_client_transfer_tagged" in clienth and
     "i2c_ctrl_io_raw_tagged" in nexclient,
     "tagged client API routes through tagged nexus dispatcher")
need("tagged && ctrl->ic_vers != I2C_CTRL_PROVIDER_V2" in nexctrl,
     "tagged request rejects old provider versions")
need("i2cnex: I2C_RAW_FAIL req=%llu stage=nexus-provider-dispatch" in nexctrl,
     "tagged failures identify nexus/provider callback boundary")
need("provider_callback_entered=%u" in nexctrl and "provider_entered" in nexctrl,
     "provider callback entry state is preserved in diagnostics")
need("ctrl->ic_vers == I2C_CTRL_PROVIDER_V2" in nexctrl and
     "i2c_io_raw_v2_f" in nexctrl, "V2 provider callback is dispatched")
need("i2c_ctrl_register_alloc(I2C_CTRL_PROVIDER_V2" in lpss and
     ".i2c_io_raw_v2_f = lpss_i2c_io_raw_v2" in lpss,
     "LPSS provider registers the V2 callback")
need("i2c_client_transfer_tagged" in mapfile and
     "FLAGS = EXTERN" in mapfile.split("i2c_client_transfer_tagged",1)[1].splitlines()[0],
     "tagged client symbol is exported as EXTERN")
need("i2cnex_error_complete_field" in nexerr and
     "i2cnex_error_is_success" in nexerr,
     "production two-domain error completion helpers exist")
need("CTASSERT(sizeof (i2c_raw_req_t) == 40)" in nexclient and
     "CTASSERT(__alignof__ (i2c_raw_req_t) == 8)" in nexclient,
     "kernel compile-time ABI size/alignment assertions exist")
for field, offset in [("irr_error", 0), ("irr_flags", 8), ("irr_addr", 12),
                      ("irr_wdata", 16), ("irr_rdata", 24),
                      ("irr_wlen", 32), ("irr_rlen", 36)]:
    need(f"offsetof(i2c_raw_req_t, {field}) == {offset}" in nexclient,
         f"kernel compile-time offset assertion {field}={offset}")
need("return (i2cnex_error_is_success" in nexctrl,
     "nexus success requires both error domains to be OK")
need("i2cnex_error_complete_field" in nexctrl,
     "nexus preserves a concrete channel when the other is sentinel")
need("i2cnex_error_complete_field" in nexctrl[nexctrl.find("i2c_ctrl_io_smbus("):],
     "SMBus controller completion preserves partial errors")
need("I2C_CTRL_E_OK" in nexctrl[nexctrl.find("i2c_ctrl_io_smbus("):],
     "SMBus success requires controller channel to be OK")
print("PROVIDER_ABI_V2_CONTRACT=PASS")
