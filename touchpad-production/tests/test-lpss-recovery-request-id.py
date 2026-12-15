#!/usr/bin/env python3
"""Guard the P31 LPSS recovery request-ID compile/scope contract."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: test-lpss-recovery-request-id.py ILLUMOS_ROOT")

source_path = (
    Path(sys.argv[1]).resolve()
    / "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c"
)
if not source_path.is_file():
    raise SystemExit(f"LPSS_SOURCE_MISSING={source_path}")

source = source_path.read_text(encoding="utf-8")
signature = re.compile(
    r"(?m)^lpss_dw_configure\\(lpss_i2c_t \\*sc,\\s*"
    r"uint64_t reqid,\\s*uint32_t bus_speed_hz,"
)
if len(signature.findall(source)) != 1:
    raise SystemExit("LPSS_DW_CONFIGURE_REQUEST_ID_PARAMETER=FAIL")

recovery = "lpss_dw_configure(sc, reqid, sc->sc_bus_speed_hz, &stage)"
attach = "lpss_dw_configure(sc, 0, sc->sc_client.endpoint.speed_hz,"
if source.count(recovery) != 1:
    raise SystemExit("LPSS_RECOVERY_REQUEST_ID_FORWARDING=FAIL")
if source.count(attach) != 1:
    raise SystemExit("LPSS_ATTACH_REQUEST_ID_ZERO=FAIL")

configure_start = source.index("lpss_dw_configure(lpss_i2c_t *sc,")
configure_end = source.index("\n}\n", configure_start) + 3
configure = source[configure_start:configure_end]
if configure.count("(u_longlong_t)reqid") != 2:
    raise SystemExit("LPSS_RECOVERY_S2_REQUEST_ID_DIAGNOSTICS=FAIL")

if source.count("lpss_dw_configure(") != 3:
    raise SystemExit("LPSS_DW_CONFIGURE_CALLSITE_COUNT=FAIL")

print("LPSS_DW_CONFIGURE_REQUEST_ID_PARAMETER=PASS")
print("LPSS_RECOVERY_REQUEST_ID_FORWARDING=PASS")
print("LPSS_ATTACH_REQUEST_ID_ZERO=PASS")
print("LPSS_RECOVERY_S2_REQUEST_ID_DIAGNOSTICS=PASS")
print("LPSS_DW_CONFIGURE_CALLSITE_COUNT=PASS")
print("LPSS_RECOVERY_REQUEST_ID_SCOPE=PASS")
