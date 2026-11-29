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

DTRACE_PROBE_FUNCTIONS = {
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



_DTRACE_PROBE_RE = re.compile(r"sdt:([^:\s]+):([^:\s]+):([^:\s]+)")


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


def _validate_inventory_path(rel: str, context: str) -> None:
    if (not isinstance(rel, str) or not rel or "\\" in rel or
            "\n" in rel or "\r" in rel):
        raise ValueError(context + ": invalid POSIX relative path")
    path = PurePosixPath(rel)
    if (path.is_absolute() or not path.parts or ".." in path.parts or
            path.as_posix() != rel):
        raise ValueError(context + ": unsafe or non-canonical path: " + rel)


def parse_sha256sums(payload: bytes) -> dict[str, str]:
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("SHA256SUMS is not UTF-8") from exc
    entries = {}
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2:
            raise ValueError("malformed SHA256SUMS line " + str(line_number))
        digest, rel = parts
        if re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ValueError("malformed SHA-256 digest at line " + str(line_number))
        _validate_inventory_path(rel, "SHA256SUMS line " + str(line_number))
        if rel in entries:
            raise ValueError("duplicate SHA256SUMS path: " + rel)
        entries[rel] = digest
    return entries


def verify_bundle_inventory(manifest: dict, sums_payload: bytes,
                            archive_names: list[str], read_bytes) -> dict:
    """Verify exact ZIP, manifest and SHA256SUMS coverage and all recorded bytes."""
    if len(archive_names) != len(set(archive_names)):
        raise ValueError("duplicate ZIP path")
    for rel in archive_names:
        _validate_inventory_path(rel, "ZIP")
    rows = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(rows, list):
        raise ValueError("manifest files field is not a list")

    file_rows = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("manifest file record is not an object")
        rel = row.get("path")
        _validate_inventory_path(rel, "manifest")
        if rel in ("manifest.json", "SHA256SUMS"):
            raise ValueError("manifest must not inventory root control file: " + rel)
        if rel in file_rows:
            raise ValueError("duplicate manifest path: " + rel)
        size = row.get("size")
        digest = row.get("sha256")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("invalid manifest size: " + rel)
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ValueError("invalid manifest SHA-256: " + rel)
        file_rows[rel] = row

    expected_zip = set(file_rows) | {"manifest.json", "SHA256SUMS"}
    actual_zip = set(archive_names)
    if actual_zip != expected_zip:
        missing = sorted(expected_zip - actual_zip)
        extra = sorted(actual_zip - expected_zip)
        raise ValueError("manifest ZIP coverage mismatch: missing=" + ",".join(missing) +
                         "; extra=" + ",".join(extra))

    sums = parse_sha256sums(sums_payload)
    expected_sums = set(file_rows) | {"manifest.json"}
    if set(sums) != expected_sums:
        missing = sorted(expected_sums - set(sums))
        extra = sorted(set(sums) - expected_sums)
        raise ValueError("SHA256SUMS coverage does not match manifest: missing=" +
                         ",".join(missing) + "; extra=" + ",".join(extra))

    for rel, wanted in sums.items():
        actual = hashlib.sha256(read_bytes(rel)).hexdigest()
        if actual != wanted:
            raise ValueError("SHA256SUMS mismatch: " + rel)
    for rel, row in file_rows.items():
        data = read_bytes(rel)
        if len(data) != row["size"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("manifest content mismatch: " + rel)
    return file_rows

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
            "verify-ax101-prtconf.py",
            "source/fix011/preflight.sh", "source/fix011/verify-ax101-prtconf.py",
            "source/fix011/README-RU.md", "source/fix011/README-EN.md",
            "source/fix011/tests/test-ax101-prtconf.py",
            "source/fix011/tests/fixtures/prtconf-ax101-node-000009.txt",
            "source/fix011/tests/fixtures/install.sh",
            "evidence/fix011-prtconf-regression.log",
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
        fix011_test_evidence = manifest.get("regression_tests", {}).get("FIX011_PRTCONF_NODE_PREFLIGHT")
        if not isinstance(fix011_test_evidence, str) or not fix011_test_evidence.startswith("PASS "):
            fail("manifest does not record verified FIX-011 Node-scoped preflight regression")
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
        probe_functions = DTRACE_PROBE_FUNCTIONS
        try:
            validate_dtrace_probe_consumers(dtrace, probe_functions)
        except ValueError as exc:
            fail("DTrace probe contract failed: " + str(exc))
        overlay_root = "source/RUN153-R4-SOURCE-OVERLAY/"
        if read("verify-ax101-prtconf.py") != read(overlay_root + "offline/verify-ax101-prtconf.py"):
            fail("installed AX101 Node identity parser differs from verified source overlay")
        fix011_pairs = (
            ("preflight.sh", "offline/preflight.sh"),
            ("verify-ax101-prtconf.py", "offline/verify-ax101-prtconf.py"),
            ("tests/test-ax101-prtconf.py", "tests/test-ax101-prtconf.py"),
            ("tests/fixtures/prtconf-ax101-node-000009.txt",
             "tests/fixtures/prtconf-ax101-node-000009.txt"),
            ("README-RU.md", "offline/README-RU.md"),
            ("README-EN.md", "offline/README-EN.md"),
        )
        for source_rel, overlay_rel in fix011_pairs:
            if read("source/fix011/" + source_rel) != read(overlay_root + overlay_rel):
                fail("FIX-011 source replay differs from verified overlay: " + source_rel)
        if read("source/fix011/tests/fixtures/install.sh") != read("install.sh"):
            fail("FIX-011 install fail-closed fixture is not the packaged production installer")
        fix011_log = read("evidence/fix011-prtconf-regression.log").decode("utf-8")
        for marker in (
            "OFFLINE_GATES_NEGATIVE_CONTROLS=5/5 PASS",
            "AX101_PRTCONF_NODE_SCOPE=PASS",
            "AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=15/15 PASS",
            "AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS",
            "RUN153_OFFLINE_GATE_TESTS=PASS",
        ):
            if marker not in fix011_log:
                fail("FIX-011 offline regression evidence missing: " + marker)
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
        try:
            file_rows = verify_bundle_inventory(manifest, read("SHA256SUMS"), names, read)
        except ValueError as exc:
            fail(str(exc))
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
