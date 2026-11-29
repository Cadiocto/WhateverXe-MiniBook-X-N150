#!/usr/bin/env python3
"""Independent verifier for the RUN207 FIX-011 R2 offline installer."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import zipfile

BUNDLE = "AX101-OpenIndiana-Hipster-2026.10-CHUWI-N150-OFFLINE-INSTALL.zip"
RUN_ID = "46269799298"
COMMIT = "ae16a9c3425b746359112784fb4f6ea39a7cab4a"
ARTIFACT_ID = 15314273186
ARTIFACT_SHA = "3b7d643ba179dbe1716fb55962b5690257a93c5d067d6e8bdc7d2103e9dd30fa"
GUEST_SHA = "98069a3ced67c67e765591eb8ad6539804d013c7abd878476b748b29758fbcb1"
KERNEL = "illumos-c893fd03ad"
MODULE_SHA = "95b88ff0311f5b1fe4d2731d1274037613dcf963bbded57ad3df37db268d2a19"
FIRMWARE_SHA = "bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8"
LICENSE_SHA = "16d5040c7cf851fc693b7542e20870935b99802533ea1bfd231c377a2305e5c5"
PARSER_PATH = "verify-ax101-prtconf.py"
PARSER_CALL = 'python3 "$ROOT/verify-ax101-prtconf.py" "$TMP"'
REQUIRED = {
    "manifest.json", "SHA256SUMS", "build-provenance.txt", "README-INSTALL-RU.md",
    "payload/iwx", "payload/iwx-so-a0-hr-b0-77", "LICENSE.iwlwifi_firmware",
    "install.sh", "preflight.sh", "verify-ax101-prtconf.py",
    "verify-run207-offline-bundle.py", "verify-bundle.sh", "install-manual.sh",
    "register-driver.sh", "load-and-verify-attach.sh", "rollback.sh",
    "diagnose-ax101.sh", "physical-ax101-validation.sh", "physical-ax101-scan.d",
    "run153-firmware-alive.d", "connect-wifi.py",
    "source/fix011/preflight.sh", "source/fix011/verify-ax101-prtconf.py",
    "source/fix011/tests/test-ax101-prtconf.py",
    "source/fix011/tests/fixtures/prtconf-ax101-node-000009.txt",
    "source/fix011/tests/fixtures/install.sh",
    "source/test-run207-packaging-recovery.py", "source/fix011/README-RU.md",
    "evidence/fix011-prtconf-regression.log",
    "evidence/run207-installer-chain-r2-regression.log",
    "evidence/guest-artifacts.tar.gz", "evidence/BUILD-IDENTITY.txt",
    "evidence/target-kernel-identity.txt",
    "engineering/RUN153-R5-ENGINEERING-JOURNAL.md",
    "source/if_iwx.illumos.patch", "source/0030-run153-rx-qid-namespace.patch",
    "source/0031-run153-fw-alive-rx-diagnostics.patch",
    "source/if_iwx_illumos.RUN153-R4.c",
    "source/verify-run153-r4-bundle.py", "source/test_verify_run153_r4_bundle.py",
    "source/RUN153-R4-SOURCE-OVERLAY/ci-dtrace-stability-overlay.txt",
}
EXECUTABLE = {
    "install.sh", "preflight.sh", "verify-bundle.sh", "install-manual.sh",
    "register-driver.sh", "load-and-verify-attach.sh", "rollback.sh",
    "diagnose-ax101.sh", "physical-ax101-validation.sh",
}

def fail(message):
    raise SystemExit("RUN207 OFFLINE VERIFY BLOCKED: " + message)

def valid_rel(path):
    if not isinstance(path, str) or not path or "\\" in path or "\n" in path or "\r" in path:
        raise ValueError("invalid relative path")
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or p.as_posix() != path:
        raise ValueError("unsafe/noncanonical path: " + path)

def parse_sums(data):
    text = data.decode("utf-8")
    result = {}
    for line_no, line in enumerate(text.splitlines(), 1):
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or not re.fullmatch(r"[0-9a-f]{64}", parts[0]):
            raise ValueError("malformed SHA256SUMS line " + str(line_no))
        digest, path = parts
        valid_rel(path)
        if path in result:
            raise ValueError("duplicate SHA256SUMS path: " + path)
        result[path] = digest
    return result

def verify_content(read_bytes, names, modes):
    if len(names) != len(set(names)):
        raise ValueError("duplicate package path")
    for name in names:
        valid_rel(name)
    missing = sorted(REQUIRED - set(names))
    if missing:
        raise ValueError("required paths missing: " + ", ".join(missing))

    manifest = json.loads(read_bytes("manifest.json").decode("utf-8"))
    if manifest.get("schema") != "ax101.run207.offline-bundle.v1":
        raise ValueError("manifest schema mismatch")
    if manifest.get("bundle") != BUNDLE or manifest.get("revision") != "RUN207-PACKAGING-RECOVERY-R2":
        raise ValueError("bundle/revision identity mismatch")

    provenance = manifest.get("provenance", {})
    native = manifest.get("native_build", {})
    if provenance.get("native_build_run_id") != int(RUN_ID):
        raise ValueError("RUN207 native run ID mismatch")
    if provenance.get("native_build_source_commit") != COMMIT:
        raise ValueError("RUN207 source commit mismatch")
    if provenance.get("artifact_id") != ARTIFACT_ID or provenance.get("artifact_sha256") != ARTIFACT_SHA:
        raise ValueError("RUN207 artifact provenance mismatch")
    if provenance.get("guest_archive_sha256") != GUEST_SHA:
        raise ValueError("RUN207 guest tar provenance mismatch")
    if native.get("reused") is not True or native.get("run_id") != int(RUN_ID):
        raise ValueError("native build must be explicitly marked reused from RUN207")
    if native.get("source_commit") != COMMIT or native.get("artifact_id") != ARTIFACT_ID:
        raise ValueError("native build reuse identity mismatch")

    target = manifest.get("target", {})
    if target.get("kernel") != KERNEL or target.get("architecture") != "amd64":
        raise ValueError("target kernel/architecture mismatch")
    if target.get("pci_vendor_device") != "8086:54F0" or target.get("pci_subsystem") != "8086:0244":
        raise ValueError("AX101 PCI identity mismatch")
    if target.get("pci_function") != "00:14.3" or target.get("firmware_api") != 77:
        raise ValueError("AX101 function/firmware API mismatch")

    module = read_bytes("payload/iwx")
    firmware = read_bytes("payload/iwx-so-a0-hr-b0-77")
    license_data = read_bytes("LICENSE.iwlwifi_firmware")
    if hashlib.sha256(module).hexdigest() != MODULE_SHA:
        raise ValueError("module bytes are not the immutable RUN207 iwx binary")
    if hashlib.sha256(firmware).hexdigest() != FIRMWARE_SHA:
        raise ValueError("firmware bytes are not the immutable RUN207 API-77 image")
    if hashlib.sha256(license_data).hexdigest() != LICENSE_SHA:
        raise ValueError("firmware license bytes changed")
    if b"redistribution" not in license_data.lower():
        raise ValueError("firmware redistribution license text missing")
    if len(module) < 64 or module[:4] != b"\x7fELF" or module[4] != 2 or module[5] != 1:
        raise ValueError("module is not ELF64 little endian")
    if int.from_bytes(module[18:20], "little") != 62:
        raise ValueError("module is not AMD64 EM_X86_64")

    fix = manifest.get("fix011", {})
    if fix.get("revision") != "R2":
        raise ValueError("manifest does not identify FIX-011 Revision 2")
    parser = read_bytes(PARSER_PATH)
    canonical_parser = read_bytes("source/fix011/verify-ax101-prtconf.py")
    if parser != canonical_parser:
        raise ValueError("active parser differs from canonical source/fix011 parser")
    parser_sha = hashlib.sha256(parser).hexdigest()
    if fix.get("parser_path") != PARSER_PATH or fix.get("parser_sha256") != parser_sha:
        raise ValueError("active parser SHA/path does not match manifest")
    preflight = read_bytes("preflight.sh")
    if preflight != read_bytes("source/fix011/preflight.sh"):
        raise ValueError("active preflight differs from canonical FIX-011 R2 preflight")
    preflight_sha = hashlib.sha256(preflight).hexdigest()
    if fix.get("preflight_sha256") != preflight_sha or fix.get("preflight_path") != "preflight.sh":
        raise ValueError("active preflight SHA/path does not match manifest")
    if fix.get("preflight_parser_invocation") != PARSER_CALL or PARSER_CALL.encode() not in preflight:
        raise ValueError("preflight does not invoke the root-level R2 parser")
    if fix.get("identity_negative_controls") != "21/21 PASS":
        raise ValueError("manifest does not require 21/21 R2 parser controls")
    if fix.get("preflight_install_fail_closed") != "2/2 PASS":
        raise ValueError("manifest does not require 2/2 preflight/install controls")

    install = read_bytes("install.sh").decode("utf-8", "replace")
    install_preflight = install.find('"$ROOT/preflight.sh"')
    install_manual = install.find('"$ROOT/install-manual.sh"')
    if install_preflight < 0 or install_manual < 0 or install_preflight > install_manual:
        raise ValueError("install.sh does not gate install-manual.sh behind preflight.sh")

    installer_test = read_bytes("evidence/run207-installer-chain-r2-regression.log").decode("utf-8")
    for marker in (
        "RUN207_PACKAGING_RECOVERY_INSTALL_CHAIN=PASS",
        "AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS",
        "AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS",
        "R2_ACTIVE_PARSER_SHA256=" + parser_sha,
        "STALE_PARSER_NEGATIVE_CONTROL=CAUGHT",
    ):
        if marker not in installer_test:
            raise ValueError("package-tree integration evidence missing: " + marker)

    fixlog = read_bytes("evidence/fix011-prtconf-regression.log").decode("utf-8", "replace")
    for marker in (
        "AX101_PRTCONF_NODE_SCOPE=PASS",
        "AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS",
        "AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS",
    ):
        if marker not in fixlog:
            raise ValueError("FIX-011 regression evidence missing: " + marker)

    build_id = read_bytes("evidence/BUILD-IDENTITY.txt").decode("utf-8", "replace")
    for marker in (
        "source_commit=" + COMMIT, "run_id=" + RUN_ID, "target_kernel=" + KERNEL,
        "solnix_commit=1cee7021091f3df92b7816ece2902ff59b37f1be",
        "illumos_gate_commit=098e95820891f8a83fae679daece7fcf58b7b3a4",
        "openindiana_builder_commit=25a7144f849eec4c6c31303b41dfd2593ef59cfd",
        "firmware_api=77",
    ):
        if marker not in build_id:
            raise ValueError("native guest BUILD-IDENTITY missing: " + marker)
    if hashlib.sha256(read_bytes("evidence/guest-artifacts.tar.gz")).hexdigest() != GUEST_SHA:
        raise ValueError("embedded native guest archive SHA mismatch")
    if not read_bytes("README-INSTALL-RU.md"):
        raise ValueError("Russian installation guide is empty")

    ops = (
        "install.sh", "preflight.sh", "install-manual.sh", "register-driver.sh",
        "load-and-verify-attach.sh", "rollback.sh", "verify-bundle.sh", "diagnose-ax101.sh",
    )
    banned = re.compile(r"(?im)^\s*(?:curl|wget|fetch)\b|^\s*pkg\s+(?:update|install|refresh)\b|^\s*pip\s+install\b")
    for rel in ops:
        if banned.search(read_bytes(rel).decode("utf-8", "replace")):
            raise ValueError("network/package manager dependency in offline installer script: " + rel)

    rows = manifest.get("files")
    if not isinstance(rows, list):
        raise ValueError("manifest files inventory missing")
    file_rows = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("malformed manifest file record")
        rel = row.get("path")
        valid_rel(rel)
        if rel in ("manifest.json", "SHA256SUMS") or rel in file_rows:
            raise ValueError("duplicate/root-control manifest path: " + str(rel))
        if not isinstance(row.get("size"), int) or not isinstance(row.get("sha256"), str):
            raise ValueError("invalid manifest size/SHA record: " + str(rel))
        file_rows[rel] = row

    expected_names = set(file_rows) | {"manifest.json", "SHA256SUMS"}
    if set(names) != expected_names:
        raise ValueError("ZIP/manifest inventory mismatch; missing=%s extra=%s" %
                         (sorted(expected_names-set(names)), sorted(set(names)-expected_names)))
    sums = parse_sums(read_bytes("SHA256SUMS"))
    expected_sums = set(file_rows) | {"manifest.json"}
    if set(sums) != expected_sums:
        raise ValueError("SHA256SUMS does not have exact manifest coverage")
    for rel, wanted in sums.items():
        if hashlib.sha256(read_bytes(rel)).hexdigest() != wanted:
            raise ValueError("SHA256SUMS mismatch: " + rel)
    for rel, row in file_rows.items():
        data = read_bytes(rel)
        if len(data) != row["size"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("manifest byte mismatch: " + rel)
    for rel in EXECUTABLE:
        if rel in modes and not (modes[rel] & 0o111):
            raise ValueError("executable permission missing: " + rel)
    return parser_sha, preflight_sha, len(file_rows)

def verify(source):
    source = Path(source)
    if source.is_dir():
        files = {}
        modes = {}
        for p in source.rglob("*"):
            if p.is_symlink():
                raise ValueError("symlink forbidden: " + str(p))
            if p.is_file():
                rel = p.relative_to(source).as_posix()
                files[rel] = p.read_bytes()
                modes[rel] = stat.S_IMODE(p.stat().st_mode)
        read_bytes = lambda name: files[name]
        result = verify_content(read_bytes, sorted(files), modes)
        prefix = "DIRECTORY_INVENTORY=PASS\n"
    else:
        with zipfile.ZipFile(str(source), "r") as zf:
            bad = zf.testzip()
            if bad:
                raise ValueError("ZIP CRC failure at " + bad)
            infos = zf.infolist()
            names = [x.filename for x in infos]
            files = {x.filename: zf.read(x.filename) for x in infos}
            modes = {x.filename: (x.external_attr >> 16) & 0o777 for x in infos}
            read_bytes = lambda name: files[name]
            result = verify_content(read_bytes, names, modes)
            prefix = "ZIP_CRC=PASS\n"
    print(prefix.rstrip())
    print("MANIFEST_FILES=" + str(result[2]))
    print("SHA256SUMS_COVERAGE=PASS")
    print("FIX011_R2_PARSER_SHA256=" + result[0])
    print("FIX011_R2_ACTIVE_INSTALLER_CHAIN=PASS")
    print("OFFLINE_DEPENDENCIES=PASS")
    print("RUN207_OFFLINE_BUNDLE_VERIFY=PASS")

def main():
    if len(sys.argv) != 2:
        fail("usage: verify-run207-offline-bundle.py BUNDLE.zip|EXTRACTED_DIRECTORY")
    try:
        verify(sys.argv[1])
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, json.JSONDecodeError) as exc:
        fail(str(exc))

if __name__ == "__main__":
    main()
