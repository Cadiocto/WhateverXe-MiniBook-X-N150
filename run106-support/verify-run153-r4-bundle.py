#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
import sys
import zipfile

FIRMWARE_SHA = "bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8"
BUNDLE = "AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4.zip"


_DTRACE_PROBE_RE = re.compile(r"sdt:([^:\\s]+):([^:\\s]+):([^:\\s]+)")


def parse_dtrace_probe_declarations(dtrace: str) -> set[tuple[str, str, str, str]]:
    """Parse exact SDT provider:module:function:name declaration lines."""
    declarations = []
    for line_number, line in enumerate(dtrace.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("//"):
            continue
        if stripped.startswith("sdt:"):
            match = _DTRACE_PROBE_RE.fullmatch(stripped)
            if match is None:
                raise ValueError(f"malformed SDT probe description at line {line_number}")
            declarations.append(("sdt", match.group(1), match.group(2), match.group(3)))
    seen = set()
    duplicates = set()
    for declaration in declarations:
        if declaration in seen:
            duplicates.add(declaration)
        seen.add(declaration)
    if duplicates:
        names = ", ".join(sorted(item[3] for item in duplicates))
        raise ValueError("duplicate SDT probe declarations: " + names)
    return seen


def validate_dtrace_probe_consumers(dtrace: str, probe_functions: dict[str, str]) -> set[tuple[str, str, str, str]]:
    """Require the exact qualified consumer set; do not count substrings."""
    if "sdt:::" in dtrace:
        raise ValueError("wildcard SDT probe description is forbidden")
    if "args[" in dtrace:
        raise ValueError("args[] is forbidden for unstable SDT probes")
    expected = {("sdt", "iwx", function, name) for name, function in probe_functions.items()}
    actual = parse_dtrace_probe_declarations(dtrace)
    if actual != expected:
        missing = sorted(item[3] for item in expected - actual)
        unexpected = sorted(item[3] for item in actual - expected)
        raise ValueError("exact SDT probe set mismatch: missing=" + ",".join(missing) +
                         "; unexpected=" + ",".join(unexpected))
    return actual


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
            "source/0031-run153-fw-alive-rx-diagnostics.patch", "source/if_iwx_illumos.RUN153-R4.c",
            "source/apply-r4-dtrace-stability.py", "source/r4_dtrace_raw_args.py",
            "source/verify-run153-r4-bundle.py", "source/test_verify_run153_r4_bundle.py",
            "source/RUN153-R4-SOURCE-OVERLAY/ci-dtrace-stability-overlay.txt",
            "engineering/RUN153-R5-ENGINEERING-JOURNAL.md"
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
        dtrace_overlay = manifest.get("ci_overlays", {}).get("r4_dtrace_stability", {})
        if dtrace_overlay.get("status") != "PASS" or dtrace_overlay.get("argument_access") != "typed-raw-argN":
            fail("manifest does not record typed raw-argument DTrace overlay")
        journal = read("engineering/RUN153-R5-ENGINEERING-JOURNAL.md")
        journal_meta = manifest.get("engineering_journal", {})
        if journal_meta.get("path") != "engineering/RUN153-R5-ENGINEERING-JOURNAL.md":
            fail("engineering journal path missing from manifest")
        if hashlib.sha256(journal).hexdigest() != journal_meta.get("sha256"):
            fail("engineering journal SHA mismatch")
        if not all(token in journal for token in (b"RUN192", b"RUN193", b"RUN194", b"FIX-001", b"FIX-002")):
            fail("engineering journal lacks RUN192-RUN194 incident/fix history")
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
        dtrace = read("run153-firmware-alive.d").decode("utf-8")
        probe_functions = {
            "iwx_rx_packet_header": "iwx_rx_pkt",
            "iwx_rx_packet_missing": "iwx_rx_pkt",
            "iwx_rx_packet_generation": "iwx_rx_pkt",
            "iwx_rx_packet_rejected": "iwx_rx_pkt",
            "iwx_rx_packet_bad_host_qid": "iwx_rx_pkt",
            "iwx_rx_packet_reserved_qid_bits": "iwx_rx_pkt",
            "iwx_notif_intr_rx_error": "iwx_notif_intr",
            "iwx_rx_packet_unknown": "iwx_rx_pkt",
            "iwx_firmware_context_info_result": "iwx_load_firmware",
            "iwx_firmware_alive_wait_begin": "iwx_load_firmware",
            "iwx_firmware_alive_wait_return": "iwx_load_firmware",
            "iwx_firmware_alive_dispatch": "iwx_rx_pkt",
            "iwx_firmware_alive_received": "iwx_rx_pkt",
            "iwx_firmware_alive_sc_uc_wake": "iwx_rx_pkt",
            "iwx_firmware_alive_sc_uc_wake_return": "iwx_rx_pkt",
        }
        try:
            validate_dtrace_probe_consumers(dtrace, probe_functions)
        except ValueError as exc:
            fail("DTrace probe contract failed: " + str(exc))
        overlay_root = "source/RUN153-R4-SOURCE-OVERLAY/"
        overlay_manifest = json.loads(read(overlay_root + "manifest.json"))
        overlay_files = {x["path"]: x for x in overlay_manifest.get("files", [])}
        overlay_sums = {}
        for line in read(overlay_root + "SHA256SUMS").decode("utf-8").splitlines():
            digest, rel = line.split("  ", 1)
            if rel in overlay_sums:
                fail("duplicate extracted-overlay SHA256SUMS path: " + rel)
            overlay_sums[rel] = digest
        if set(overlay_sums) != set(overlay_files) | {"manifest.json"}:
            fail("extracted-overlay SHA256SUMS coverage mismatch")
        for rel, item in overlay_files.items():
            data = read(overlay_root + rel)
            if len(data) != item["size"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
                fail("extracted-overlay manifest mismatch: " + rel)
        if hashlib.sha256(read(overlay_root + "manifest.json")).hexdigest() != overlay_sums["manifest.json"]:
            fail("extracted-overlay manifest checksum mismatch")
        for rel, digest in overlay_sums.items():
            if hashlib.sha256(read(overlay_root + rel)).hexdigest() != digest:
                fail("extracted-overlay SHA256SUMS mismatch: " + rel)
        if read(overlay_root + "diagnostics/run153-firmware-alive.d") != read("run153-firmware-alive.d"):
            fail("bundle DTrace script differs from verified source overlay")
        contract = read(overlay_root + "tests/test-run153-dtrace-contract.py")
        if (b"DTRACE_STABILITY_NEGATIVE_CONTROL=PASS" not in contract
                or b"DTRACE_RAW_ARGUMENTS_NEGATIVE_CONTROL=PASS" not in contract
                or b"test_negative_unstable_probe_description" not in contract
                or b"test_negative_raw_arg_array" not in contract
                or b"test_negative_out_of_range_arg" not in contract
                or b"test_negative_wrong_raw_arg_cast" not in contract):
            fail("packaged DTrace contract test lacks raw-argument negative controls")
        overlay_helper = read(overlay_root + "tests/r4_dtrace_raw_args.py")
        if b"DTRACE_TYPE_MAP" not in overlay_helper or b"validate_dtrace_consumers" not in overlay_helper:
            fail("packaged overlay lacks typed raw-argument validator")
        if read("source/r4_dtrace_raw_args.py") != overlay_helper:
            fail("offline raw-argument helper differs from verified source overlay")
        stability_record = read(overlay_root + "ci-dtrace-stability-overlay.txt").decode("utf-8")
        if "status=PASS" not in stability_record or "source_archive_sha256=" not in stability_record:
            fail("post-overlay DTrace stability record is incomplete")
        apply_sha_match = re.search(r"^apply_script_sha256=([0-9a-f]{64})$", stability_record, re.M)
        if apply_sha_match is None or hashlib.sha256(read("source/apply-r4-dtrace-stability.py")).hexdigest() != apply_sha_match.group(1):
            fail("DTrace stability apply-script SHA mismatch")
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
