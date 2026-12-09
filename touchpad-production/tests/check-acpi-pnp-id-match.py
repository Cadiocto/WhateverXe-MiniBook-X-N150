#!/usr/bin/env python3
"""Compile and test tp_acpi_id_match() extracted from the real patched source.

Run after build/prepare-patches.py has expanded the immutable bootstrap bundle:
  python3 tests/check-acpi-pnp-id-match.py touchpad-production
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
PATCHES = ROOT / "patches"
BOOT = PATCHES / "bootstrap" / "extracted" / "phaseh-production-patch-bundle" / "patches"
TARGET = "usr/src/uts/intel/intel_lpss_i2c/tp_acpi_i2c_acpica.c"
SERIES = [
    BOOT / "0004-intel-lpss-i2c-source.patch",
    PATCHES / "0008-phase-f-acpica-boundary-and-contract-fixes.patch",
    BOOT / "0011-allow-gpio-less-acpi-i2c-hid-polling.patch",
    BOOT / "0012-runtime-hid-config-register-acpi-dsm.patch",
    PATCHES / "0021-fix-acpica-pnp-id-length-match.patch",
]
for patch in SERIES:
    if not patch.is_file():
        raise SystemExit(f"required source patch missing: {patch}")

with tempfile.TemporaryDirectory(prefix="tp-acpi-pnp-id-") as temp:
    root = Path(temp)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    for patch in SERIES:
        subprocess.run(
            ["git", "apply", "--check", f"--include={TARGET}", str(patch)],
            cwd=root, check=True,
        )
        subprocess.run(
            ["git", "apply", f"--include={TARGET}", str(patch)],
            cwd=root, check=True,
        )

    source = (root / TARGET).read_text()
    match = re.search(
        r"(?m)^static\s+boolean_t\s*\ntp_acpi_id_match"
        r"\(const ACPI_PNP_DEVICE_ID \*id,\s*const char \*wanted\)\s*\n\{",
        source,
    )
    if not match:
        raise SystemExit("production tp_acpi_id_match() not found after source replay")
    start = match.start()
    brace = source.find("{", start)
    depth = 0
    end = None
    for pos in range(brace, len(source)):
        if source[pos] == "{":
            depth += 1
        elif source[pos] == "}":
            depth -= 1
            if depth == 0:
                end = pos + 1
                break
    if end is None:
        raise SystemExit("production function has unmatched braces")
    function = source[start:end]

    harness = r'''#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
typedef int boolean_t;
#define B_TRUE 1
#define B_FALSE 0
typedef struct acpi_pnp_device_id { uint32_t Length; char *String; } ACPI_PNP_DEVICE_ID;
''' + function + r'''
#define CHECK(n,v) do { if (!(v)) { fprintf(stderr, "FAIL: %s\n", n); return 1; } puts("PASS: " n); } while (0)
int main(void) {
 char hid[]="XXXX0000", cid[]="PNP0C50";
 char missing_nul[9]={'X','X','X','X','0','0','0','0','X'};
 char wrong[]="XXXX0001";
 ACPI_PNP_DEVICE_ID d;
 d.String=hid; d.Length=sizeof(hid); CHECK("valid HID XXXX0000",tp_acpi_id_match(&d,"XXXX0000"));
 d.String=cid; d.Length=sizeof(cid); CHECK("valid CID PNP0C50",tp_acpi_id_match(&d,"PNP0C50"));
 d.String=hid; d.Length=sizeof(hid)-1; CHECK("reject wrong Length",!tp_acpi_id_match(&d,"XXXX0000"));
 d.String=missing_nul; d.Length=sizeof(missing_nul); CHECK("reject missing NUL",!tp_acpi_id_match(&d,"XXXX0000"));
 d.String=wrong; d.Length=sizeof(wrong); CHECK("reject wrong string",!tp_acpi_id_match(&d,"XXXX0000"));
 CHECK("reject NULL descriptor",!tp_acpi_id_match(NULL,"XXXX0000"));
 d.String=NULL; d.Length=9; CHECK("reject NULL String",!tp_acpi_id_match(&d,"XXXX0000"));
 d.String=hid; d.Length=sizeof(hid); CHECK("reject empty requested ID",!tp_acpi_id_match(&d,""));
 return 0;
}
'''
    cfile = root / "test-tp-acpi-id-match.c"
    executable = root / "test-tp-acpi-id-match"
    cfile.write_text(harness)
    subprocess.run(
        ["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", str(cfile), "-o", str(executable)],
        check=True,
    )
    subprocess.run([str(executable)], check=True)

print("ACPI_PNP_ID_MATCH_COMPILED_TEST=PASS")
