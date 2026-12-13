#!/usr/bin/env python3
"""Compile and exercise the exact DesignWare probe source plus PATCH 0022."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys
import tempfile

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
PATCHES = ROOT / "patches"
BOOT = PATCHES / "bootstrap" / "extracted" / "phaseh-production-patch-bundle" / "patches"
P4 = BOOT / "0004-intel-lpss-i2c-source.patch"
P5 = PATCHES / "0005-phase-e-provider-safety-and-timing.patch"
P10 = BOOT / "0010-intel-lpss-i2c-v1-raw-provider.patch"
P12 = BOOT / "0012-runtime-hid-config-register-acpi-dsm.patch"
P19 = PATCHES / "0019-fix-firmware-descriptor-version-and-attach-diagnostics.patch"
P22 = PATCHES / "0022-designware-probe-runtime-diagnostics.patch"
P23 = PATCHES / "0023-fix-lpss-init-before-designware-probe.patch"
TARGETS = [
    "usr/src/uts/intel/intel_lpss_i2c/dw_i2c_probe.c",
    "usr/src/uts/intel/intel_lpss_i2c/dw_i2c_probe.h",
    "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c",
]

def added_file(patch: str, target: str) -> str:
    lines = patch.splitlines()
    for i, line in enumerate(lines):
        if not line.startswith("diff --git a/"):
            continue
        m = re.match(r"diff --git a/(.+) b/(.+)", line)
        if not m or m.group(2) != target:
            continue
        j = i + 1
        while j < len(lines) and not lines[j].startswith("diff --git a/"):
            j += 1
        chunk = lines[i:j]
        assert "new file mode" in chunk[1], f"not a new-file preimage: {target}"
        h = next(k for k, item in enumerate(chunk) if item.startswith("@@"))
        body = []
        for item in chunk[h + 1:]:
            if item.startswith("+"):
                body.append(item[1:])
            elif item == "" or item.startswith("\\ No newline"):
                continue
            else:
                raise AssertionError(f"unexpected added-file patch line in {target}: {item!r}")
        return "\n".join(body) + "\n"
    raise AssertionError(f"file absent from PATCH 0004: {target}")

p4 = P4.read_text(encoding="utf-8")
with tempfile.TemporaryDirectory(prefix="dw-probe-diag-") as temp:
    work = Path(temp)
    for target in TARGETS:
        dest = work / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(added_file(p4, target), encoding="utf-8")
    for args in (
        ["git", "init", "-q"],
        ["git", "config", "user.email", "diag@example.invalid"],
        ["git", "config", "user.name", "DW Probe Test"],
        ["git", "add", "."],
        ["git", "commit", "-qm", "PATCH 0004 preimage"],
    ):
        subprocess.run(args, cwd=work, check=True)
    subprocess.run(["git", "apply", "--include=" + TARGETS[2], str(P5)], cwd=work, check=True)
    subprocess.run(["git", "add", "."], cwd=work, check=True)
    subprocess.run(["git", "commit", "-qm", "PATCH 0005 preimage"], cwd=work, check=True)
    # Reconstruct the LPSS translation unit through the remaining driver
    # patches in the production series before applying canonical PATCH 0022.
    for label, patch in (("0010", P10), ("0012", P12), ("0019", P19)):
        subprocess.run(["git", "apply", "--include=" + TARGETS[2], str(patch)], cwd=work, check=True)
        subprocess.run(["git", "diff", "--check"], cwd=work, check=True)
        print(f"PASS {label} LPSS driver source patch")

    subprocess.run(["git", "apply", "--check", str(P22)], cwd=work, check=True)
    subprocess.run(["git", "apply", str(P22)], cwd=work, check=True)
    subprocess.run(["git", "diff", "--check"], cwd=work, check=True)

    # Pin this reconstructed state to the actual exact-target post-0022 export.
    expected_post22 = {
        TARGETS[0]: "1f2055dd043e7258be8c6bf80e48b7b80a7a805e5ad813ce965e6f95464f1750",
        TARGETS[1]: "6d23edf427e5b34480c30abb8998264f47eef6c943f48f17a4df26858a83eb54",
        TARGETS[2]: "069f3927bd4248c44359c8146966f3363459c0e2ce29b8ceeb820217595c6498",
    }
    for target, expected in expected_post22.items():
        actual = hashlib.sha256((work / target).read_bytes()).hexdigest()
        assert actual == expected, f"post-0022 exact target source mismatch: {target}: {actual}"
    print("PASS exact post-0022 source fingerprints (3/3)")

    # Apply PATCH 0023 to the reconstructed post-0022 LPSS source. A textual
    # inspection of diff markers is not accepted as replay evidence.
    subprocess.run(["git", "apply", "--check", str(P23)], cwd=work, check=True)
    subprocess.run(["git", "apply", str(P23)], cwd=work, check=True)
    subprocess.run(["git", "diff", "--check"], cwd=work, check=True)
    driver_text = (work / TARGETS[2]).read_text(encoding="utf-8")

    reinit_start = driver_text.index("lpss_reinitialize_locked(lpss_i2c_t *sc)")
    reinit_end = driver_text.index("\nstatic i2c_ctrl_error_t", reinit_start)
    reinit = driver_text[reinit_start:reinit_end]
    assert reinit.index("lpss_init_private_block(sc)") < reinit.index("lpss_probe_component(sc)"), (
        "resume/recovery path still probes DesignWare before LPSS private-block initialization"
    )

    attach_start = driver_text.index("lpss_attach(dev_info_t *dip, ddi_attach_cmd_t cmd)")
    attach_end = driver_text.index("\nstatic int\nlpss_detach", attach_start)
    attach = driver_text[attach_start:attach_end]
    assert attach.index("lpss_init_private_block(sc)") < attach.index("lpss_probe_component(sc)"), (
        "initial attach still probes DesignWare before LPSS private-block initialization"
    )

    assert "DesignWare component probe rejected" in driver_text
    assert "read-mask=0x%x failed-offset=0x%x" in driver_text
    print("PASS PATCH 0023 applies to the post-0022 LPSS preimage")
    print("PASS initial attach initializes LPSS before DesignWare probe")
    print("PASS resume/recovery initializes LPSS before DesignWare probe")
    print("PASS PATCH 0022 diagnostics survive PATCH 0023")

    harness = work / "probe-test.c"
    harness.write_text(r'''#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "dw_i2c_probe.h"
typedef struct { uint32_t r[64], fail; unsigned n; } hw_t;
static bool rd(void *p, uint32_t o, uint32_t *v) {
 hw_t *h=p; h->n++; if (o==h->fail || o>=sizeof(h->r)) return false;
 *v=h->r[o/4]; return true;
}
#define C(n,x) do { if (!(x)) { fprintf(stderr,"FAIL %s\n",n); return 1; } puts("PASS " n); } while (0)
#define INIT() do { memset(&h,0,sizeof(h)); h.fail=UINT32_MAX; h.r[0xfc/4]=DW_I2C_PROBE_COMP_TYPE_VALUE; } while (0)
#define P(tx,rx) ((1U<<7)|((tx)<<16)|((rx)<<8)|(2U<<2)|2U)
int main(void) {
 hw_t h; dw_i2c_probe_io_t io={&h,rd}; dw_i2c_probe_info_t i; dw_i2c_probe_status_t s;
 INIT(); h.r[0xf8/4]=0x3131312a; h.r[0xf4/4]=P(7,7);
 s=dw_i2c_probe_readonly(&io,0x300,&i);
 C("success status",s==DW_I2C_PROBE_OK); C("success mask",i.read_valid_mask==7);
 C("success values",i.component_type==0x44570140 && i.component_version==0x3131312a && i.component_parameters==P(7,7));
 C("success FIFO",i.tx_fifo_depth==8 && i.rx_fifo_depth==8);
 INIT(); h.r[0xfc/4]=0x12345678; s=dw_i2c_probe_readonly(&io,0x300,&i);
 C("wrong component",s==DW_I2C_PROBE_WRONG_COMPONENT && i.component_type==0x12345678 && i.read_valid_mask==1 && h.n==1);
 INIT(); h.fail=0xfc; s=dw_i2c_probe_readonly(&io,0x300,&i);
 C("COMP_TYPE read failure",s==DW_I2C_PROBE_MMIO_READ_FAILED && i.failed_offset==0xfc && i.read_valid_mask==0);
 INIT(); h.fail=0xf8; s=dw_i2c_probe_readonly(&io,0x300,&i);
 C("COMP_VERSION read failure",s==DW_I2C_PROBE_MMIO_READ_FAILED && i.failed_offset==0xf8 && i.read_valid_mask==1);
 INIT(); h.fail=0xf4; h.r[0xf8/4]=0xabcdef01; s=dw_i2c_probe_readonly(&io,0x300,&i);
 C("COMP_PARAM_1 read failure",s==DW_I2C_PROBE_MMIO_READ_FAILED && i.failed_offset==0xf4 && i.read_valid_mask==3 && i.component_version==0xabcdef01);
 INIT(); h.r[0xf4/4]=P(0,0); s=dw_i2c_probe_readonly(&io,0x300,&i);
 C("invalid FIFO snapshot",s==DW_I2C_PROBE_INVALID_FIFO_DEPTH && i.read_valid_mask==7 && i.tx_fifo_depth==1 && i.rx_fifo_depth==1);
 INIT(); h.r[0xf4/4]=0; s=dw_i2c_probe_readonly(&io,0x300,&i);
 C("unavailable params snapshot",s==DW_I2C_PROBE_PARAMS_UNAVAILABLE && i.read_valid_mask==7 && i.component_parameters==0);
 INIT(); s=dw_i2c_probe_readonly(&io,0xff,&i);
 C("short BAR does not read MMIO",s==DW_I2C_PROBE_BAR_TOO_SMALL && h.n==0);
 return 0;
}
''', encoding="utf-8")
    cfile, hfile, driver = (work / target for target in TARGETS)
    subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-I", str(hfile.parent),
                    str(cfile), str(harness), "-o", str(work / "probe-test")], cwd=work, check=True)
    result = subprocess.run([str(work / "probe-test")], cwd=work, capture_output=True, text=True, check=True)
    print(result.stdout, end="")
    driver_text = driver.read_text(encoding="utf-8")
    for token in ("DesignWare component probe rejected", "dw_i2c_probe_status_name(ps)",
                  "read-mask=0x%x failed-offset=0x%x", "COMP_TYPE=0x%08x COMP_VERSION=0x%08x",
                  "COMP_PARAM_1=0x%08x"):
        assert token in driver_text, f"missing target diagnostic field: {token}"
    print("PASS target driver logs status, register snapshots and failed offset")
print("DW_I2C_PROBE_DIAGNOSTICS=PASS")
