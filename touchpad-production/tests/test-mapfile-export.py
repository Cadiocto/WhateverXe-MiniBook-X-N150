#!/usr/bin/env python3
"""Verify the tagged I2C client export against illumos mapfile v2 rules."""
from pathlib import Path
import re
import sys

ROOT=Path(sys.argv[1]).resolve()
mapfile=(ROOT/"usr/src/uts/common/mapfiles/i2c.mapfile").read_text()
header=(ROOT/"usr/src/uts/common/sys/i2c/client.h").read_text()
client=(ROOT/"usr/src/uts/common/io/i2c/nexus/i2cnex_client.c").read_text()
adapter=(ROOT/"usr/src/uts/intel/tp_iichid/tp_ihid_illumos_adapter.c").read_text()
readme=(ROOT/"usr/src/uts/common/mapfiles/README").read_text()

def need(value,label):
    if not value:
        raise SystemExit("FAIL "+label)
    print("PASS "+label)

need("$mapfile_version 2" in mapfile,"mapfile-v2")
need("SYMBOL_SCOPE {" in mapfile and "global:" in mapfile,
     "symbol-scope-global-block")
need(re.search(r"(?m)^\s*i2c_client_transfer_tagged\s+\{\s*FLAGS\s*=\s*EXTERN\s*\};\s*$",
               mapfile) is not None,"tagged-api-exported-as-EXTERN")
need(mapfile.count("i2c_client_transfer_tagged")==1,
     "tagged-api-export-unique")
need("SYMBOL_VERSION" not in mapfile and "local:" not in mapfile,
     "kernel-mapfile-does-not-version-or-hide")
need("All symbols in these mapfiles should be marked 'EXTERN'" in readme,
     "mapfile-rule-confirmed-from-pinned-README")
need(re.search(r"(?s)bool\s+i2c_client_transfer_tagged\s*\(",header) is not None,
     "public-header-declaration")
need(re.search(r"(?s)bool\s+i2c_client_transfer_tagged\s*\(",client) is not None,
     "nexus-client-definition")
need("i2c_client_transfer_tagged(" in adapter,
     "HID-consumer-links-to-tagged-export")
print("I2C_MAPFILE_TAGGED_EXPORT=PASS")
