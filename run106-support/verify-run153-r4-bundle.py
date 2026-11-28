#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

FIRMWARE_SHA = "bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8"
BUNDLE = "AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4.zip"

def fail(msg: str) -> None:
    raise SystemExit("RUN153 R4 BUNDLE VERIFY BLOCKED: " + msg)

def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: verify-run153-r4-bundle.py BUNDLE.zip")
    archive = Path(sys.argv[1])
    if not archive.is_file():
        fail("archive does not exist")
    with zipfile.ZipFile(archive) as zf:
        if zf.testzip() is not None:
            fail("ZIP CRC failure")
        infos = zf.infolist()
        names = [x.filename for x in infos]
        if len(names) != len(set(names)):
            fail("duplicate ZIP path")
        for name in names:
            p = PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or "\\" in name:
                fail("unsafe ZIP path: " + name)
        required = {
            "manifest.json", "SHA256SUMS", "build-provenance.txt",
            "payload/iwx", "payload/iwx-so-a0-hr-b0-77", "LICENSE.iwlwifi_firmware",
            "verify-bundle.sh", "preflight.sh", "install-manual.sh", "register-driver.sh",
            "install.sh", "rollback.sh", "diagnose-ax101.sh", "load-and-verify-attach.sh",
            "run153-firmware-alive.d", "physical-ax101-validation.sh", "physical-ax101-scan.d",
            "connect-wifi.py", "README-RU.md", "README-EN.md",
            "source/if_iwx.illumos.patch", "source/0030-run153-rx-qid-namespace.patch",
            "source/0031-run153-fw-alive-rx-diagnostics.patch", "source/if_iwx_illumos.RUN153-R4.c"
        }
        absent = sorted(required - set(names))
        if absent:
            fail("required ZIP entries missing: " + ", ".join(absent))
        read = lambda n: zf.read(n)
        manifest = json.loads(read("manifest.json"))
        if manifest.get("schema") != "ax101.run153.r4.offline-bundle.v1":
            fail("manifest schema mismatch")
        if manifest.get("bundle") != BUNDLE:
            fail("manifest bundle name mismatch")
        if manifest.get("target", {}).get("kernel") != "illumos-c893fd03ad":
            fail("kernel target mismatch")
        if manifest.get("target", {}).get("firmware_api") != 77:
            fail("firmware API is not pinned to 77")
        if manifest.get("firmware", {}).get("sha256") != FIRMWARE_SHA:
            fail("manifest firmware SHA mismatch")
        if manifest.get("hardware_acceptance", {}).get("firmware_alive") != "NOT_RUN":
            fail("physical ALIVE must remain NOT_RUN in a build-only candidate")
        canonical = read("source/if_iwx.illumos.patch")
        if hashlib.sha256(canonical).hexdigest() != manifest.get("patches", {}).get("canonical_patch_sha256"):
            fail("canonical illumos patch SHA mismatch")
        if b"IWX_RX_QID_RESERVED_MASK" not in canonical or b"iwx_firmware_alive_received" not in canonical:
            fail("canonical patch omits RUN153 R4 0030/0031")
        generated = read("source/if_iwx_illumos.RUN153-R4.c")
        if hashlib.sha256(generated).hexdigest() != "0621240a50f0a13358fe9ab508f52f66124e83dacd1fccb9f880fceb6a41fa76":
            fail("R4 generated C SHA mismatch")
        firmware = read("payload/iwx-so-a0-hr-b0-77")
        if hashlib.sha256(firmware).hexdigest() != FIRMWARE_SHA:
            fail("firmware payload SHA mismatch")
        module = read("payload/iwx")
        if len(module) < 64 or module[:4] != b"\x7fELF" or module[4] != 2 or module[5] != 1:
            fail("module is not ELF64 little-endian")
        if int.from_bytes(module[18:20], "little") != 62:
            fail("module is not x86_64 EM_X86_64")
        sums = {}
        for line in read("SHA256SUMS").decode("utf-8").splitlines():
            if not line.strip():
                continue
            parts = line.split("  ", 1)
            if len(parts) != 2:
                fail("malformed SHA256SUMS line")
            digest, rel = parts
            if rel in sums:
                fail("duplicate SHA256SUMS path: " + rel)
            sums[rel] = digest
        file_rows = {x["path"]: x for x in manifest.get("files", [])}
        if set(sums) != set(file_rows) | {"manifest.json"}:
            fail("SHA256SUMS coverage does not match manifest")
        for rel, want in sums.items():
            if rel not in names:
                fail("checksum path absent from ZIP: " + rel)
            actual = hashlib.sha256(read(rel)).hexdigest()
            if actual != want:
                fail("SHA256SUMS mismatch: " + rel)
        for rel, row in file_rows.items():
            data = read(rel)
            if len(data) != row["size"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
                fail("manifest content mismatch: " + rel)
        executable = {
            "verify-bundle.sh", "preflight.sh", "install-manual.sh", "register-driver.sh",
            "install.sh", "rollback.sh", "diagnose-ax101.sh", "load-and-verify-attach.sh",
            "physical-ax101-validation.sh", "connect-wifi.py"
        }
        for info in infos:
            mode = (info.external_attr >> 16) & 0o777
            if info.filename in executable and not (mode & 0o111):
                fail("executable bit missing: " + info.filename)
        print("ZIP_CRC=PASS")
        print("MANIFEST_FILES=" + str(len(file_rows)))
        print("SHA256SUMS_COVERAGE=PASS")
        print("FIRMWARE_API77_SHA256=PASS")
        print("MODULE_ELF64_X86_64=PASS")
        print("PHYSICAL_GATES=NOT_RUN (not asserted by build packaging)")
        print("RUN153_R4_OFFLINE_BUNDLE_VERIFY=PASS")

if __name__ == "__main__":
    main()
