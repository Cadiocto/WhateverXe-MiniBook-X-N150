#!/usr/bin/env python3
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile

TARGET = "illumos-c893fd03ad"
SOLNIX = "1cee7021091f3df92b7816ece2902ff59b37f1be"
ILLUMOS = "098e95820891f8a83fae679daece7fcf58b7b3a4"
BUILDER = "25a7144f849eec4c6c31303b41dfd2593ef59cfd"
FIRMWARE_SHA = "bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8"
R3_ARCHIVE_SHA = "f0a3fee1020c541f7582278b1449d79196026c83af5b5fc0d09ed09d943aee42"
R4_OVERLAY_SHA = "4b84c2d02476c5d7e4aedfc6a8d3ec2357d0a8f8a9111d4a612bfe319aba7076"
R4_BASE_C_SHA = "a493a71dcd61b7064dacce4d3faaceb3ef45c8b4a55f66f209bc121cd3344080"
R4_PROD_C_SHA = "16a23742792ee1caac3624574f498a3109ebd39a22d57f23573a721ca534ba62"
R4_FINAL_C_SHA = "0621240a50f0a13358fe9ab508f52f66124e83dacd1fccb9f880fceb6a41fa76"
PATCH30_SHA = "d22608305c90cca80bb994cdcb01baf5ac967937d0e6fe8000684637b71234bf"
PATCH31_SHA = "9bb0949799a802d9e6ce97b416049dbab6fe98f67869c23622b5e319062faff5"
BUNDLE = "AX101-OpenIndiana-Hipster-2026.10-CHUWI-N150-OFFLINE-INSTALL.zip"


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def git_blob_sha(path: Path) -> str:
    """Return Git's blob object ID (SHA-1), not a content SHA-256 digest."""
    data = path.read_bytes()
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()

def read(path: Path) -> str:
    return path.read_text(errors="replace") if path.is_file() else ""

def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit("RUN207 PACKAGING RECOVERY BLOCKED: " + message)


FIX011_R2_REQUIRED_MARKERS = (
    "OFFLINE_GATES_NEGATIVE_CONTROLS=5/5 PASS",
    "AX101_PRTCONF_NODE_SCOPE=PASS",
    "AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS",
    "AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS",
    "RUN153_OFFLINE_GATE_TESTS=PASS",
)


def fix011_r2_output_valid(return_code: int, output: str) -> bool:
    """Do not accept RUN153's retired 15/15 PCI parser marker as R2."""
    return return_code == 0 and all(marker in output for marker in FIX011_R2_REQUIRED_MARKERS)

def safe_extract_tar(archive: Path, destination: Path) -> None:
    with tarfile.open(archive, "r:gz") as tf:
        for member in tf.getmembers():
            p = PurePosixPath(member.name)
            require(not p.is_absolute() and ".." not in p.parts,
                    "unsafe guest tar path: " + member.name)
            require(member.isfile() or member.isdir(),
                    "non-regular guest tar member: " + member.name)
        tf.extractall(destination)

def add_copy(src: Path, dst: Path, executable: bool | None = None) -> None:
    require(src.is_file(), "required package input missing: " + str(src))
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    if executable is not None:
        dst.chmod(0o755 if executable else 0o644)


def package_regular_files(package: Path) -> list[Path]:
    """Return a deterministic regular-file inventory; reject links and special files."""
    supplied = Path(package)
    require(not supplied.is_symlink(), "package root must not be a symlink")
    root = supplied.resolve()
    require(root.is_dir(), "package root is not a directory: " + str(package))
    paths = []
    for path in root.rglob("*"):
        try:
            info = path.lstat()
        except OSError as exc:
            require(False, "cannot inspect package entry " + str(path) + ": " + str(exc))
        rel = path.relative_to(root).as_posix()
        if stat.S_ISLNK(info.st_mode):
            require(False, "symbolic link is forbidden in package: " + rel)
        if stat.S_ISDIR(info.st_mode):
            continue
        require(stat.S_ISREG(info.st_mode), "non-regular package entry: " + rel)
        posix = PurePosixPath(rel)
        require(not posix.is_absolute() and bool(posix.parts) and
                ".." not in posix.parts and posix.as_posix() == rel and
                "\\" not in rel and "\n" not in rel and "\r" not in rel,
                "unsafe package relative path: " + rel)
        paths.append(path)
    return sorted(paths, key=lambda item: item.relative_to(root).as_posix())


def build_manifest_files(package: Path) -> list[dict]:
    """Inventory payload files; exclude only root manifest/checksum control paths."""
    root = Path(package).resolve()
    root_manifest = root / "manifest.json"
    root_sums = root / "SHA256SUMS"
    rows = []
    for path in package_regular_files(root):
        if path == root_manifest or path == root_sums:
            continue
        info = path.stat()
        rows.append({
            "path": path.relative_to(root).as_posix(),
            "size": info.st_size,
            "sha256": sha_file(path),
            "mode": "0755" if (info.st_mode & 0o111) else "0644",
        })
    return rows


def write_package_manifest(package: Path, manifest: dict) -> None:
    root = Path(package).resolve()
    manifest["files"] = build_manifest_files(root)
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def write_root_sha256sums(package: Path) -> None:
    """Write root SHA256SUMS, excluding only that exact root file."""
    root = Path(package).resolve()
    root_sums = root / "SHA256SUMS"
    sum_lines = []
    for path in package_regular_files(root):
        if path == root_sums:
            continue
        sum_lines.append(sha_file(path) + "  " + path.relative_to(root).as_posix())
    root_sums.write_text("\n".join(sum_lines) + "\n", encoding="utf-8")


def write_bundle_zip(package: Path, output: Path) -> None:
    """Write the package ZIP in deterministic POSIX path order."""
    root = Path(package).resolve()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as zf:
        for path in package_regular_files(root):
            rel = path.relative_to(root).as_posix()
            mode = 0o755 if (path.stat().st_mode & 0o111) else 0o644
            info = zipfile.ZipInfo(rel)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, path.read_bytes())

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--artifacts", type=Path, required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--branch", required=True)
    ap.add_argument("--runner-kernel", required=True)
    ap.add_argument("--builder-commit", required=True)
    args = ap.parse_args()
    repo = args.repo.resolve()
    art = args.artifacts.resolve()
    verifier_test = subprocess.run(
        [sys.executable, str(repo / "run106-support/tests/test_verify_run153_r4_bundle.py")],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    require(verifier_test.returncode == 0 and
            "R4_BUNDLE_VERIFIER_TESTS=PASS" in verifier_test.stdout,
            "bundle verifier regression suite failed: " + verifier_test.stdout)
    marker_test = subprocess.run(
        [sys.executable, str(repo / "run106-support/tests/test_run207_packager_markers.py")],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    require(marker_test.returncode == 0 and
            "RUN207_PACKAGER_MARKER_REGRESSION=PASS 4/4" in marker_test.stdout,
            "RUN207 R2 marker regression failed: " + marker_test.stdout)
    require(args.branch == "ax101-r5-integration-validation", "not the validation branch")
    require(args.run_id == "46269799298", "recovery input is not exact RUN207")
    require(args.commit == "ae16a9c3425b746359112784fb4f6ea39a7cab4a",
            "recovery source commit is not exact RUN207 commit")
    require(args.builder_commit == BUILDER, "builder pin mismatch")
    require(args.commit and re.fullmatch(r"[0-9a-f]{40}", args.commit), "invalid source commit")

    builder_prep = art / "builder-preparation.txt"
    guest_tar = art / "guest-artifacts.tar.gz"
    require(builder_prep.is_file(), "builder-preparation.txt missing")
    require(guest_tar.is_file(), "guest-artifacts.tar.gz missing")
    require(sha_file(guest_tar) ==
            "98069a3ced67c67e765591eb8ad6539804d013c7abd878476b748b29758fbcb1",
            "guest archive SHA differs from immutable RUN207 native output")
    builder_text = read(builder_prep)
    for marker in ("BUILDER_COMMIT=" + BUILDER,
                   "ISO_URL=https://dlc.openindiana.org/isos/hipster/20261030/OI-hipster-text-20261030.iso",
                   "ISO_SHA256=c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a",
                   "TARGET_KERNEL=" + TARGET,
                   "SOURCE_COMMIT=" + args.commit,
                   "RUN_ID=" + args.run_id):
        require(marker in builder_text, "builder provenance missing marker: " + marker)

    with tempfile.TemporaryDirectory(prefix="ax101-run153-r4-package-") as td:
        tmp = Path(td)
        extract = tmp / "guest"
        extract.mkdir()
        safe_extract_tar(guest_tar, extract)
        roots = list(extract.glob("ax101-run106-artifacts"))
        require(len(roots) == 1 and roots[0].is_dir(), "guest tar archive structure mismatch")
        guest = roots[0]
        def ev(name: str) -> Path:
            p = guest / name
            require(p.is_file(), "guest evidence missing: " + name)
            return p

        identity = read(ev("target-kernel-identity.txt"))
        build_identity = read(ev("BUILD-IDENTITY.txt"))
        build_status = read(ev("native-build-status.txt"))
        stage_status = read(ev("stage-status.tsv"))
        compile_status = read(ev("native-compile-exit.txt"))
        status = read(ev("STATUS.txt"))
        modload = read(ev("iwx-krtld-modload-status.txt"))
        modunload = read(ev("iwx-modunload-status.txt"))
        r4id = read(ev("run153-r4-source-identity.txt"))
        require("OPENINDIANA_GUEST_KERNEL=" + TARGET in identity and "KERNEL_MATCH=PASS" in identity,
                "guest kernel identity is not exact target")
        for marker in ("target_kernel=" + TARGET,
                       "solnix_commit=" + SOLNIX,
                       "illumos_gate_commit=" + ILLUMOS,
                       "firmware_api=77",
                       "firmware_filename=iwx-so-a0-hr-b0-77",
                       "r4_dtrace_stability_overlay=PASS",
                       "r4_dtrace_raw_arguments=PASS"):
            require(marker in build_identity, "guest BUILD-IDENTITY missing " + marker)
        require("exit_code=0" in build_status, "native diagnostics status did not exit 0")
        require(re.search(r"gmake_exit=0\b", compile_status) is not None, "native gmake did not pass")
        require("NATIVE_OPENINDIANA_BUILD=PASS" in status, "guest did not publish native build PASS")
        require(re.search(r"modload_exit=0\b", modload) is not None, "native krtld modload failed")
        require(re.search(r"modunload_exit=0\b", modunload) is not None, "native controlled modunload failed")
        for marker in (
            "RUN153_R4=PASS",
            "RUN153_R4_BASE_C_SHA256=" + R4_BASE_C_SHA,
            "RUN153_R4_GENERATED_C_SHA256=" + R4_FINAL_C_SHA,
            "RUN153_R4_PATCH_0030_SHA256=" + PATCH30_SHA,
            "RUN153_R4_PATCH_0031_SHA256=" + PATCH31_SHA,
            "RUN153_R4_DTRACE_STABILITY_OVERLAY=PASS",
            "RUN153_R4_DTRACE_CONTRACT_NEGATIVE_CONTROLS=6/6 PASS",
            "RUN153_R4_DTRACE_RAW_ARGUMENTS=PASS",
            "RUN153_R4_DTRACE_RAW_ARGUMENTS_NEGATIVE_CONTROL=PASS",
            "RUN153_R4_DTRACE_COMPILE=PASS",
            "RUN153_R4_OFFLINE_GATES=PASS",
            "RUN153_R4_CANONICAL_INTEGRATION=PASS",
            "RUN153_R4_HARDWARE_VALIDATION=NOT_RUN_IN_BUILD_VM"):
            require(marker in r4id, "R4 guest source identity missing: " + marker)
        canonical_patch = ev("run153-r4-if_iwx.illumos.patch")
        generated_c = ev("run153-r4-if_iwx_illumos.c")
        canonical_hash_match = re.search(r"^RUN153_R4_CANONICAL_PATCH_SHA256=([0-9a-f]{64})$", r4id, re.M)
        require(canonical_hash_match is not None, "R4 canonical patch SHA missing")
        canonical_sha = canonical_hash_match.group(1)
        require(sha_file(canonical_patch) == canonical_sha, "canonical patch hash differs from R4 identity")
        require(sha_file(generated_c) == R4_FINAL_C_SHA, "generated C differs from required R4 exact source")
        module = ev("iwx")
        firmware = ev("iwx-so-a0-hr-b0-77")
        license_file = ev("iwx-license")
        module_sha_record = read(ev("iwx.sha256")).split()
        require(module_sha_record and module_sha_record[0] == sha_file(module),
                "module SHA disagrees with guest checksum")
        require(sha_file(firmware) == FIRMWARE_SHA, "firmware SHA/API77 mismatch")
        require("redistribution" in read(license_file).lower(), "firmware redistribution license missing")
        hdr = module.read_bytes()[:64]
        require(len(hdr) >= 20 and hdr[:4] == b"\x7fELF", "module is not ELF")
        require(hdr[4] == 2 and hdr[5] == 1, "module is not ELF64 little endian")
        require(int.from_bytes(hdr[18:20], "little") == 62, "module is not EM_X86_64")
        dynamic = read(ev("iwx.dynamic-acceptance.txt"))
        require("misc/mac" in dynamic, "ELF misc/mac dependency not verified")

        # Stage records are emitted only after the commands wrapped by the native
        # diagnostics helper return zero. Preserve every exact log as evidence.
        required_stages = (
            "RUN87_HOST_REGRESSION", "SCANFIX_GENERATOR_REPLAY",
            "SCANFIX_HOST_REGRESSION", "SCANFIX_EXISTING_REGRESSION_REPLAY", "RUN153_R4_SOURCE_INTEGRATION",
            "SOURCE_STATIC_TESTS", "HOST_MODEL_TESTS", "EXACT_NATIVE_GMAKE",
            "NATIVE_COMPILATION", "NATIVE_LINKING", "ELF_MODULE_INSPECTION",
            "ARTIFACT_PACKAGING",
        )
        stage_rows = {}
        for row in stage_status.splitlines():
            fields = row.split("\t")
            if len(fields) >= 2:
                stage_rows[fields[0]] = fields[1]
        for stage in required_stages:
            require(stage_rows.get(stage) == "PASS", "native pipeline stage not PASS: " + stage)
        required_tests = {
            "run87-mbuf-regression.log": ("sabotages caught: 20/20", "CLEAN:"),
            "run87-dma-regression.log": ("sabotages caught: 3/3",),
            "run107-mbuf-regression.log": ("sabotages caught: 20/20", "CLEAN:"),
            "run107-dma-regression.log": ("sabotages caught: 3/3",),
            "scan-regression-final.log": ("Ran 35 tests", "OK"),
            "scanfix-negative-controls.log": ("SCAN_NEGATIVE_CONTROLS=10/10", "EXIT_CODE=0"),
            "connect-wifi-tests.txt": ("Ran 6 tests", "OK"),
            "run128-init-reason-scope.log": ("INIT_REASON_SCOPE_NEGATIVE_CONTROLS=3/3 PASS", "INIT_REASON_SCOPE=PASS"),
            "run128-init-reason-identity.txt": ("INIT_REASON_ENUM_SCOPE=PASS", "INIT_REASON_NEGATIVE_CONTROLS=3/3"),
            "scanfix-source-identity.txt": ("SCANFIX_REGRESSION=35/35", "SCANFIX_NEGATIVE_CONTROLS=10/10"),
        }
        test_evidence = {}
        for name, markers in required_tests.items():
            data = read(ev(name))
            require(bool(data), "empty regression evidence log: " + name)
            for marker in markers:
                require(marker in data, "regression evidence missing " + marker + " in " + name)
            test_evidence[name] = "PASS (native pipeline command exit zero; exact result markers verified)"
        scanlog = read(ev("scan-regression-final.log"))
        require("Ran 35 tests" in scanlog and "OK" in scanlog,
                "scanfix 35-test regression did not pass")
        scan_nc = read(ev("scanfix-negative-controls.log"))
        require("SCAN_NEGATIVE_CONTROLS=10/10" in scan_nc and "EXIT_CODE=0" in scan_nc,
                "scanfix negative controls did not pass 10/10")
        connectlog = read(ev("connect-wifi-tests.txt"))
        require("Ran 6 tests" in connectlog and "OK" in connectlog,
                "WPA2 helper regression suite did not pass 6/6")
        r4_logs = {
            "run153-r4-patch-replay.log": ("FULL_PATCH_REPLAY_EXACT=PASS",),
            "run153-r4-patch-separation.log": ("PATCH_0030_PRODUCTION_ONLY=PASS", "PATCH_0031_DIAGNOSTICS_ONLY=PASS", "PATCH_SEPARATION_NEGATIVE_CONTROLS=4/4 PASS"),
            "run153-r4-dtrace-contract.log": ("DTRACE_PROBE_SIGNATURES=37", "DTRACE_CONSUMERS=15", "NEGATIVE_CONTROLS=6/6 PASS", "DTRACE_STABILITY_NEGATIVE_CONTROL=PASS", "DTRACE_RAW_ARGUMENTS=PASS", "DTRACE_RAW_ARGUMENTS_NEGATIVE_CONTROL=PASS", "DTRACE_CONTRACT=PASS"),
            "run153-r4-rx-qid-regression.log": ("256/256", "RUN153_RX_QID_NEGATIVE_CONTROLS=12/12 PASS", "RUN153_RX_QID_TESTS=PASS"),
            "run153-r4-dtrace-compile.log": (),
            "run153-r4-canonical-integration.log": (
                "CANONICAL_PATCH_REPLAY=PASS",
                "CANONICAL_PATCH_INCLUDES_0030=PASS",
                "CANONICAL_PATCH_INCLUDES_0031=PASS",
                "CANONICAL_PATCH_NEGATIVE_CONTROLS=2/2 PASS",
                "RUN153_R4_CANONICAL_INTEGRATION=PASS"),
            "run153-r4-offline-gates.log": ("OFFLINE_GATES_NEGATIVE_CONTROLS=5/5 PASS", "RUN153_OFFLINE_GATE_TESTS=PASS"),
        }
        for name, markers in r4_logs.items():
            p = ev(name)
            data = read(p)
            for marker in markers:
                require(marker in data, "R4 test log missing " + marker + " in " + name)
            test_evidence[name] = "PASS (exit zero, source identity linked)"

        overlay_b64 = repo / "run153-r4/RUN153-R4-OVERLAY.zip.b64"
        require(overlay_b64.is_file(), "R4 overlay archive source missing")
        overlay_encoded = b"".join(overlay_b64.read_bytes().split())
        overlay_bytes = base64.b64decode(overlay_encoded, validate=True)
        require(sha_bytes(overlay_bytes) == R4_OVERLAY_SHA, "R4 overlay archive SHA mismatch")
        overlay_zip = tmp / "r4-overlay.zip"
        overlay_zip.write_bytes(overlay_bytes)
        source_root = tmp / "r4-source"
        source_root.mkdir()
        with zipfile.ZipFile(overlay_zip) as zf:
            require(zf.testzip() is None, "R4 source overlay ZIP CRC failure")
            zf.extractall(source_root)
        dtrace_overlay = subprocess.run(
            [sys.executable, str(repo / "run106-support/apply-r4-dtrace-stability.py"),
             str(source_root), "--source-archive-sha", R4_OVERLAY_SHA],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
        require(dtrace_overlay.returncode == 0 and
                "RUN153_R4_DTRACE_STABILITY_OVERLAY=PASS" in dtrace_overlay.stdout,
                "offline source overlay DTrace correction failed: " + dtrace_overlay.stdout)
        overlay_manifest = json.loads((source_root / "manifest.json").read_text())
        require(overlay_manifest.get("schema") == "ax101.run153.r4.source-overlay.v1", "overlay manifest schema mismatch")
        require(overlay_manifest.get("generated_c", {}).get("run153_r4_final_sha256") == R4_FINAL_C_SHA,
                "overlay generated C identity mismatch")
        require(overlay_manifest.get("patches", {}).get("0030_run153_rx_qid_sha256") == PATCH30_SHA,
                "overlay 0030 patch hash mismatch")
        require(overlay_manifest.get("patches", {}).get("0031_run153_alive_diagnostics_sha256") == PATCH31_SHA,
                "overlay 0031 patch hash mismatch")
        overlay_record = read(source_root / "ci-dtrace-stability-overlay.txt")
        require("status=PASS" in overlay_record and "source_archive_sha256=" + R4_OVERLAY_SHA in overlay_record,
                "post-overlay DTrace stability record missing or mismatched")
        dtrace_apply_match = re.search(r"^apply_script_sha256=([0-9a-f]{64})$", overlay_record, re.M)
        apply_script = repo / "run106-support/apply-r4-dtrace-stability.py"
        require(dtrace_apply_match is not None and sha_file(apply_script) == dtrace_apply_match.group(1),
                "DTrace stability apply-script SHA differs from overlay record")
        packaged_dtrace = read(source_root / "diagnostics/run153-firmware-alive.d")
        require("sdt:::" not in packaged_dtrace and "args[" not in packaged_dtrace,
                "wildcard or args[] DTrace consumer remains in packaged source overlay")
        require(ev("run153-r4-dtrace-stability-overlay.txt").read_text() == overlay_record,
                "guest and package DTrace stability records differ")
        require(ev("run153-r4-firmware-alive.d").read_bytes() ==
                (source_root / "diagnostics/run153-firmware-alive.d").read_bytes(),
                "guest-compiled DTrace script differs from packaged source overlay")
        actual_dtrace_test = subprocess.run(
            [sys.executable, str(repo / "run106-support/tests/test_verify_run153_r4_bundle.py"),
             str(source_root / "diagnostics/run153-firmware-alive.d")],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
        require(actual_dtrace_test.returncode == 0 and
                "R4_BUNDLE_DTRACE_EXACT_MATCH=PASS" in actual_dtrace_test.stdout,
                "actual post-overlay DTrace verifier regression failed: " + actual_dtrace_test.stdout)
        fix011_offline_test = subprocess.run(
            [sys.executable, str(source_root / "tests/test-run153-offline-gates.py")],
            cwd=str(source_root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, check=False)
        require(fix011_r2_output_valid(fix011_offline_test.returncode, fix011_offline_test.stdout),
                "FIX-011 R2 offline preflight/installer regression failed: " + fix011_offline_test.stdout)
        test_evidence["FIX011_PRTCONF_NODE_PREFLIGHT"] = (
            "PASS (FIX-011 R2: 21/21 parser negative controls; "
            "2/2 preflight/install fail-closed integration controls)"
        )
        test_evidence["FIX011_R2_ACTIVE_INSTALLER_CHAIN"] = (
            "PASS (root install.sh -> root preflight.sh -> canonical R2 parser; "
            "21/21 negative controls; 2/2 fail-closed controls; stale parser caught)"
        )
        require(ev("run153-r4-test-dtrace-contract.py").read_bytes() ==
                (source_root / "tests/test-run153-dtrace-contract.py").read_bytes(),
                "guest DTrace contract test differs from packaged source overlay")
        require(ev("run153-r4-test-raw-args.py").read_bytes() ==
                (source_root / "tests/r4_dtrace_raw_args.py").read_bytes(),
                "guest raw DTrace argument helper differs from packaged source overlay")
        require(ev("run153-r4-overlay-manifest.json").read_bytes() ==
                (source_root / "manifest.json").read_bytes(),
                "guest and package post-overlay manifest differ")
        require(ev("run153-r4-overlay-SHA256SUMS").read_bytes() ==
                (source_root / "SHA256SUMS").read_bytes(),
                "guest and package post-overlay SHA256SUMS differ")

        # Exact physical scan acceptance program from the preserved RUN128 scanfix path.
        physical = repo / "wifi-ax101/tests/run128-physical-ax101-validation.sh"
        physical_d = repo / "wifi-ax101/tests/run128-physical-ax101-scan.d"
        # These 40-hex values are Git blob object IDs (SHA-1), not SHA-256.
        require(physical.is_file() and git_blob_sha(physical) == "207014beb6b3babecccc2c1546780465e9b28546",
                "preserved physical scan script Git blob identity mismatch")
        require(physical_d.is_file() and git_blob_sha(physical_d) == "e51c4ed5417edfc8ec95ccbbd1b318caf7ae83f0",
                "preserved physical scan DTrace Git blob identity mismatch")
        subprocess.run(["bash", "-n", str(physical)], check=True)
        connect = repo / "wifi-ax101/connect-wifi.py"
        require(connect.is_file(), "connect-wifi.py missing")

        package = tmp / "bundle"
        (package / "payload").mkdir(parents=True)
        (package / "evidence").mkdir()
        (package / "source").mkdir()
        (package / "engineering").mkdir()
        # Binary payload and firmware license.
        add_copy(module, package / "payload/iwx", False)
        add_copy(firmware, package / "payload/iwx-so-a0-hr-b0-77", False)
        add_copy(license_file, package / "LICENSE.iwlwifi_firmware", False)
        add_copy(connect, package / "connect-wifi.py", True)
        add_copy(physical, package / "physical-ax101-validation.sh", True)
        add_copy(physical_d, package / "physical-ax101-scan.d", False)
        # Reviewed R4 operational scripts; the ALIVE DTrace source sits at bundle root.
        for name in ("README-RU.md", "README-EN.md", "preflight.sh", "install-manual.sh",
                     "register-driver.sh", "install.sh", "rollback.sh", "diagnose-ax101.sh",
                     "verify-bundle.sh", "load-and-verify-attach.sh"):
            add_copy(source_root / "offline" / name, package / name,
                     name.endswith(".sh") and name != "README-RU.md")
        add_copy(source_root / "offline/verify-ax101-prtconf.py",
                 package / "verify-ax101-prtconf.py", False)
        add_copy(source_root / "diagnostics/run153-firmware-alive.d", package / "run153-firmware-alive.d", False)
        add_copy(source_root / "diagnostics/run153-firmware-alive.d", package / "source/diagnostics/run153-firmware-alive.d", False)
        # Complete exact source overlay is retained so patches/tests/generator are auditable offline.
        overlay_copy = package / "source/RUN153-R4-SOURCE-OVERLAY"
        shutil.copytree(source_root, overlay_copy)
        add_copy(repo / "run106-support/package-run153-r4.py", package / "source/package-run153-r4.py", False)
        add_copy(repo / "run106-support/verify-run153-r4-bundle.py", package / "source/verify-run153-r4-bundle.py", False)
        add_copy(apply_script, package / "source/apply-r4-dtrace-stability.py", False)
        add_copy(repo / "run106-support/r4_dtrace_raw_args.py", package / "source/r4_dtrace_raw_args.py", False)
        fix011_sources = repo / "run106-support/fix011"
        require(fix011_sources.is_dir(), "FIX-011 source inputs missing")
        shutil.copytree(fix011_sources, package / "source/fix011")
        # FIX-011 Revision 2 is the live installer parser, not an audit-only copy.
        # Replace the R4 overlay's root preflight/parser with exact validation-tree files.
        add_copy(fix011_sources / "preflight.sh", package / "preflight.sh", True)
        add_copy(fix011_sources / "verify-ax101-prtconf.py",
                 package / "verify-ax101-prtconf.py", False)
        add_copy(repo / "run106-support/offline/verify-run207-bundle.sh",
                 package / "verify-bundle.sh", True)
        add_copy(repo / "run106-support/verify-run207-offline-bundle.py",
                 package / "verify-run207-offline-bundle.py", False)
        add_copy(repo / "run106-support/offline/README-INSTALL-RU.md",
                 package / "README-INSTALL-RU.md", False)
        add_copy(repo / "run106-support/tests/test-run207-packaging-recovery.py",
                 package / "source/test-run207-packaging-recovery.py", False)
        add_copy(repo / "run106-support/tests/test_run207_packager_markers.py",
                 package / "source/test_run207_packager_markers.py", False)
        add_copy(repo / "run106-support/tests/test_package_run153_r4_identity.py",
                 package / "source/test_package_run153_r4_identity.py", False)
        add_copy(repo / "run106-support/tests/test_verify_run153_r4_bundle.py",
                 package / "source/test_verify_run153_r4_bundle.py", False)
        journal = repo / "run106-support/RUN153-R5-ENGINEERING-JOURNAL.md"
        require(journal.is_file(), "append-only engineering journal missing")
        add_copy(journal, package / "engineering/RUN153-R5-ENGINEERING-JOURNAL.md", False)

        # Save the canonical replay artifacts from the OpenIndiana guest.
        add_copy(ev("run153-r4-if_iwx_illumos.c"), package / "source/if_iwx_illumos.RUN153-R4.c", False)
        add_copy(ev("run153-r4-if_iwx.illumos.patch"), package / "source/if_iwx.illumos.patch", False)
        add_copy(ev("run153-r4-0030.patch"), package / "source/0030-run153-rx-qid-namespace.patch", False)
        add_copy(ev("run153-r4-0031.patch"), package / "source/0031-run153-fw-alive-rx-diagnostics.patch", False)
        add_copy(ev("run153-r4-firmware-alive.d"), package / "source/run153-firmware-alive.d", False)
        add_copy(ev("run153-r4-overlay-manifest.json"), package / "source/run153-r4-overlay-manifest.json", False)
        add_copy(ev("run153-r4-overlay-SHA256SUMS"), package / "source/run153-r4-overlay-SHA256SUMS", False)

        # Preserve evidence logs, source identity and prior lifecycle/scan test results.
        copy_names = [
            "BUILD-IDENTITY.txt", "target-kernel-identity.txt", "runner-environment.txt",
            "native-build-status.txt", "native-compile-exit.txt", "stage-status.tsv",
            "native-openindiana-build.log", "command-journal.log", "compiler-output.log",
            "iwx.sha256", "iwx.file.txt", "iwx.elf-header.txt", "iwx.dynamic-acceptance.txt",
            "iwx.relocations.txt", "elf-symbol-reconciliation.txt", "elf-relocation-policy.txt",
            "iwx-krtld-modload.txt", "iwx-krtld-modload-status.txt", "iwx-modunload.txt",
            "iwx-modunload-status.txt", "iwx-module-id.txt", "iwx-modunload-dmesg-delta.txt",
            "modinfo-after-modload.txt", "modinfo-after-modunload.txt", "run87-mbuf-regression.log",
            "run87-dma-regression.log", "run107-mbuf-regression.log", "run107-dma-regression.log",
            "scan-regression-final.log", "scanfix-negative-controls.log", "scanfix-source-identity.txt",
            "run128-init-reason-scope.log", "run128-init-reason-patch.sha256",
            "run128-init-reason-identity.txt", "connect-wifi-tests.txt", "net80211-header-closure.txt",
            "run153-r4-source-identity.txt", "run153-r4-patch-replay.log",
            "run153-r4-patch-separation.log", "run153-r4-dtrace-contract.log",
            "run153-r4-rx-qid-regression.log", "run153-r4-dtrace-compile.log",
            "run153-r4-dtrace-stability-overlay.txt",
            "run153-r4-canonical-integration.log", "run153-r4-offline-gates.log",
            "run153-r4-test-canonical-integration.py", "run153-r4-generator-initial.log", "run153-r4-generator-update-1.log",
            "run153-r4-generator-replay-1.log", "run153-r4-generator-update-2.log",
            "run153-r4-generator-replay-2.log", "run153-r4-original-command-log.tsv",
            "run153-r3-original-command-log.tsv", "run153-r3-command-log-reconciliation.md",
            "run153-r4-generated-c.sha256", "run153-r4-canonical-patch.sha256",
        ]
        for name in copy_names:
            p = guest / name
            if p.is_file():
                add_copy(p, package / "evidence" / name, False)
        for optional in ("r5-integration-replay/final-result.txt", "scanfix-source/run128-if_iwx_illumos.c",
                         "scanfix-source/0028-scanfix.patch", "scanfix-source/SCAN-DISCOVERY-ROOT-CAUSE.md"):
            p = guest / optional
            if p.is_file(): add_copy(p, package / "evidence" / optional.replace("/", "__"), False)
        add_copy(builder_prep, package / "evidence/builder-preparation.txt", False)
        add_copy(guest_tar, package / "evidence/guest-artifacts.tar.gz", False)
        (package / "evidence/fix011-prtconf-regression.log").write_text(
            fix011_offline_test.stdout, encoding="utf-8")
        add_copy(overlay_zip, package / "source/AX101-RUN153-REVISION-4-SOURCE-OVERLAY.zip", False)

        # Execute FIX-011 R2 integration against the assembled root package tree.
        r2_test = repo / "run106-support/tests/test-run207-packaging-recovery.py"
        r2_result = subprocess.run(
            [sys.executable, str(r2_test), str(package)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
        require(r2_result.returncode == 0 and
                "RUN207_PACKAGING_RECOVERY_INSTALL_CHAIN=PASS" in r2_result.stdout and
                "AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS" in r2_result.stdout and
                "AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS" in r2_result.stdout,
                "RUN207 FIX-011 R2 package-tree integration failed: " + r2_result.stdout)
        (package / "evidence/run207-installer-chain-r2-regression.log").write_text(
            r2_result.stdout, encoding="utf-8")

        module_sha = sha_file(module)
        parser_sha = sha_file(package / "verify-ax101-prtconf.py")
        preflight_sha = sha_file(package / "preflight.sh")
        require(parser_sha == sha_file(fix011_sources / "verify-ax101-prtconf.py"),
                "active parser does not byte-match canonical FIX-011 R2 parser")
        require(preflight_sha == sha_file(fix011_sources / "preflight.sh"),
                "active preflight does not byte-match canonical FIX-011 R2 preflight")
        firmware_sha = sha_file(firmware)
        dynamic_textrel = "YES" if "TEXTREL" in dynamic else "NO"
        provenance = [
            "AX101_RUN=RUN207_PACKAGING_RECOVERY_R2",
            "NATIVE_BUILD_REUSED=YES",
            "NATIVE_BUILD_RUN_ID=46269799298",
            "NATIVE_BUILD_SOURCE_COMMIT=ae16a9c3425b746359112784fb4f6ea39a7cab4a",
            "RUN207_ARTIFACT_ID=15314273186",
            "RUN207_ARTIFACT_SHA256=3b7d643ba179dbe1716fb55962b5690257a93c5d067d6e8bdc7d2103e9dd30fa",
            "GUEST_ARCHIVE_SHA256=98069a3ced67c67e765591eb8ad6539804d013c7abd878476b748b29758fbcb1",
            "FIX011_REVISION=R2",
            "FIX011_R2_PARSER_SHA256=" + parser_sha,
            "FIX011_R2_PREFLIGHT_SHA256=" + preflight_sha,
            "FIX011_R2_PARSER_NEGATIVE_CONTROLS=21/21 PASS",
            "FIX011_R2_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS",
            "SOURCE_REPOSITORY=Cadiocto/WhateverXe-MiniBook-X-N150",
            "SOURCE_BRANCH=" + args.branch,
            "SOURCE_COMMIT=" + args.commit,
            "GITHUB_ACTIONS_RUN_ID=" + args.run_id,
            "RUNNER_HOST_KERNEL=" + args.runner_kernel.replace("\n", " "),
            "OPENINDIANA_GUEST_KERNEL=" + TARGET,
            "TARGET_LAPTOP_KERNEL=" + TARGET,
            "PINNED_SOLNIX_COMMIT=" + SOLNIX,
            "PINNED_ILLUMOS_GATE_COMMIT=" + ILLUMOS,
            "OPENINDIANA_BUILDER_COMMIT=" + BUILDER,
            "BASELINE_RUN106_ARTIFACT_ID=15229533467",
            "BASELINE_RUN106_ARTIFACT_SHA256=107ce8e4c2381d5c91dece0d0b2ea29539c49389d177af605882ee2a20880f11",
            "R3_RECOVERY_ARCHIVE_SHA256=" + R3_ARCHIVE_SHA,
            "R4_SOURCE_OVERLAY_ZIP_SHA256=" + R4_OVERLAY_SHA,
            "RUN138_BASE_GENERATED_C_SHA256=" + R4_BASE_C_SHA,
            "RUN153_R4_GENERATED_C_SHA256=" + R4_FINAL_C_SHA,
            "RUN153_R4_PRODUCTION_C_SHA256=" + R4_PROD_C_SHA,
            "PATCH_0030_SHA256=" + PATCH30_SHA,
            "PATCH_0031_SHA256=" + PATCH31_SHA,
            "R4_CANONICAL_PATCH_SHA256=" + canonical_sha,
            "R4_CANONICAL_PATCH_REPLAY=PASS",
            "PCI_VENDOR_DEVICE=8086:54F0",
            "PCI_SUBSYSTEM=8086:0244",
            "PCI_FUNCTION=00:14.3",
            "PCI_REVISION=0x370",
            "RF_ID=0x10c000",
            "MAC_FAMILY=SO",
            "RF_FAMILY=HR1",
            "IWX_CONFIGURATION=iwx_cfg_so_a0_hr_b0",
            "FIRMWARE_FILENAME=iwx-so-a0-hr-b0-77",
            "FIRMWARE_API=77",
            "PREFLIGHT_PCI_NODE_SCOPED=PASS",
            "PREFLIGHT_ACTIVE_PARSER=FIX-011-R2",
            "PREFLIGHT_ACTIVE_PARSER_SHA256=" + parser_sha,
            "PREFLIGHT_ACTIVE_PREFLIGHT_SHA256=" + preflight_sha,
            "PREFLIGHT_INSTALL_FAIL_CLOSED=PASS",
            "FIRMWARE_SHA256=" + firmware_sha,
            "MODULE_SHA256=" + module_sha,
            "MODULE_ELF_CLASS=ELF64",
            "MODULE_ELF_MACHINE=EM_X86_64",
            "MODULE_DYNAMIC_DEPENDENCY=misc/mac",
            "ELF_TEXTREL_PRESENT=" + dynamic_textrel,
            "NATIVE_COMPILATION=PASS",
            "MODULE_LINK=PASS",
            "ELF_INSPECTION=PASS",
            "NATIVE_MODLOAD=PASS",
            "NATIVE_MODUNLOAD=PASS",
            "R4_PATCH_REPLAY=PASS",
            "R4_PATCH_SEPARATION=PASS",
            "R4_DTRACE_STATIC_CONTRACT=PASS",
            "R4_DTRACE_STABILITY_OVERLAY=PASS",
            "R4_DTRACE_STABILITY_NEGATIVE_CONTROL=PASS",
            "R4_DTRACE_RAW_ARGUMENTS=PASS",
            "R4_DTRACE_RAW_ARGUMENTS_NEGATIVE_CONTROL=PASS",
            "R4_DTRACE_NATIVE_COMPILER=PASS",
            "R4_DTRACE_STABILITY_APPLY_SCRIPT_SHA256=" + dtrace_apply_match.group(1),
            "ENGINEERING_JOURNAL=INCLUDED",
            "ENGINEERING_JOURNAL_SHA256=" + sha_file(package / "engineering/RUN153-R5-ENGINEERING-JOURNAL.md"),
            "R4_CANONICAL_PATCH_INCLUDES_0030_0031=PASS",
            "R4_QID_REGRESSION=PASS",
            "SCANFIX_REGRESSION=35/35",
            "SCANFIX_NEGATIVE_CONTROLS=10/10",
            "MBUF_NEGATIVE_CONTROLS=20/20",
            "DMA_NEGATIVE_CONTROLS=3/3",
            "CONNECT_WIFI_TESTS=6/6",
            "PHYSICAL_FIRMWARE_ALIVE=NOT_RUN",
            "PHYSICAL_NVM=NOT_RUN",
            "PHYSICAL_PCI_ATTACH=NOT_RUN",
            "PHYSICAL_DEV_IWX0=NOT_RUN",
            "PHYSICAL_MAC_REGISTRATION=NOT_RUN",
            "PHYSICAL_GLDV3_LINK=NOT_RUN",
            "PHYSICAL_WIFI_SCAN=NOT_RUN",
            "PHYSICAL_ESSID_BSSID=NOT_RUN",
            "WPA2_DHCP_DNS_INTERNET=NOT_RUN",
            "ELF_TEXTREL_REVIEW=REQUIRED_IF_PRESENT",
        ]
        (package / "build-provenance.txt").write_text("\n".join(provenance) + "\n")

        # Root control files are generated after all payload has been staged.
        manifest = {
            "schema": "ax101.run207.offline-bundle.v1",
            "bundle": BUNDLE,
            "revision": "RUN207-PACKAGING-RECOVERY-R2",
            "status": "NATIVE_BUILD_VERIFIED_PHYSICAL_HARDWARE_NOT_RUN",
            "target": {"os": "OpenIndiana Hipster 2026.10", "kernel": TARGET, "architecture": "amd64",
                       "pci_vendor_device": "8086:54F0", "pci_subsystem": "8086:0244",
                       "pci_function": "00:14.3", "revision": "0x370", "rf_id": "0x10c000",
                       "mac_family": "SO", "rf_family": "HR1", "configuration": "iwx_cfg_so_a0_hr_b0",
                       "firmware": "iwx-so-a0-hr-b0-77", "firmware_api": 77},
            "pins": {"solnix": SOLNIX, "illumos_gate": ILLUMOS, "openindiana_builder": BUILDER},
            "firmware": {"api": 77, "filename": "iwx-so-a0-hr-b0-77", "sha256": firmware_sha},
            "module": {"sha256": module_sha, "elf_class": "ELF64", "machine": "EM_X86_64",
                       "dynamic_dependency": "misc/mac", "textrel_present": dynamic_textrel == "YES"},
            "patches": {"0030_sha256": PATCH30_SHA, "0031_sha256": PATCH31_SHA,
                        "canonical_patch_sha256": canonical_sha,
                        "run138_base_generated_c_sha256": R4_BASE_C_SHA,
                        "r4_production_generated_c_sha256": R4_PROD_C_SHA,
                        "r4_final_generated_c_sha256": R4_FINAL_C_SHA},
            "native_build": {"compilation": "PASS", "module_link": "PASS", "elf_inspection": "PASS",
                             "native_modload": "PASS", "native_modunload": "PASS", "dtrace_e_compile": "PASS",
                             "reused": True, "run_id": 46269799298,
                             "source_commit": "ae16a9c3425b746359112784fb4f6ea39a7cab4a",
                             "artifact_id": 15314273186},
            "fix011": {"revision": "R2",
                       "parser_path": "verify-ax101-prtconf.py",
                       "parser_sha256": parser_sha,
                       "canonical_source_path": "source/fix011/verify-ax101-prtconf.py",
                       "preflight_path": "preflight.sh",
                       "preflight_sha256": preflight_sha,
                       "preflight_parser_invocation": 'python3 "$ROOT/verify-ax101-prtconf.py" "$TMP"',
                       "identity_negative_controls": "21/21 PASS",
                       "preflight_install_fail_closed": "2/2 PASS"},
            "regression_tests": test_evidence,
            "hardware_acceptance": {k: "NOT_RUN" for k in (
                "firmware_alive", "nvm", "pci_attach", "dev_iwx0", "mac_registration",
                "gldv3_link", "wifi_scan", "essid_bssid", "wpa2", "dhcp", "dns", "internet")},
            "ci_overlays": {"r4_dtrace_stability": {
                "status": "PASS",
                "record": "source/RUN153-R4-SOURCE-OVERLAY/ci-dtrace-stability-overlay.txt",
                "apply_script_sha256": dtrace_apply_match.group(1),
                "argument_access": "typed-raw-argN",
                "negative_control": "wildcard SDT, args[], out-of-range and wrong-cast consumers rejected",
            }},
            "engineering_journal": {"path": "engineering/RUN153-R5-ENGINEERING-JOURNAL.md",
                                    "sha256": sha_file(package / "engineering/RUN153-R5-ENGINEERING-JOURNAL.md")},
            "provenance": {"branch": args.branch, "commit": args.commit, "run_id": args.run_id,
                           "native_build_run_id": 46269799298,
                           "native_build_source_commit": "ae16a9c3425b746359112784fb4f6ea39a7cab4a",
                           "artifact_id": 15314273186,
                           "artifact_sha256": "3b7d643ba179dbe1716fb55962b5690257a93c5d067d6e8bdc7d2103e9dd30fa",
                           "guest_archive_sha256": "98069a3ced67c67e765591eb8ad6539804d013c7abd878476b748b29758fbcb1",
                           "run106_baseline_artifact_id": 15229533467,
                           "run106_baseline_artifact_sha256": "107ce8e4c2381d5c91dece0d0b2ea29539c49389d177af605882ee2a20880f11",
                           "r3_recovery_sha256": R3_ARCHIVE_SHA, "r4_overlay_sha256": R4_OVERLAY_SHA},
            "files": [],
        }
        write_package_manifest(package, manifest)
        write_root_sha256sums(package)

        # Check no common secret patterns entered the evidence or source package.
        secret_patterns = [re.compile(rb"gh[pousr]_[A-Za-z0-9]{30,}"),
                           re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
                           re.compile(rb"AKIA[0-9A-Z]{16}")]
        for p in package_regular_files(package):
            for pattern in secret_patterns:
                    require(pattern.search(p.read_bytes()) is None,
                            "potential credential in bundle: " + p.relative_to(package).as_posix())

        out = art / BUNDLE
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists(): out.unlink()
        write_bundle_zip(package, out)
        verifier = repo / "run106-support/verify-run207-offline-bundle.py"
        verify = subprocess.run([sys.executable, str(verifier), str(out)],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, check=False)
        (art / "RUN207-OFFLINE-BUNDLE-VERIFY.txt").write_text(
            verify.stdout + "exit_code=" + str(verify.returncode) + "\n")
        require(verify.returncode == 0, "independent bundle verifier failed: " + verify.stdout)
        digest_report = (
            "NATIVE_BUILD_REUSED_FROM_RUN207=PASS\n"
            "RUN207_RUN_ID=46269799298\n"
            "RUN207_SOURCE_COMMIT=ae16a9c3425b746359112784fb4f6ea39a7cab4a\n"
            "RUN207_ARTIFACT_ID=15314273186\n"
            "RUN207_ARTIFACT_SHA256=3b7d643ba179dbe1716fb55962b5690257a93c5d067d6e8bdc7d2103e9dd30fa\n"
            "GUEST_ARCHIVE_SHA256=98069a3ced67c67e765591eb8ad6539804d013c7abd878476b748b29758fbcb1\n"
            "FIX011_R2_PARSER_SHA256=" + parser_sha + "\n" +
            "FIX011_R2_PREFLIGHT_SHA256=" + preflight_sha + "\n" +
            "MODULE_SHA256=" + module_sha + "\n" +
            "FIRMWARE_SHA256=" + firmware_sha + "\n" +
            "OFFLINE_BUNDLE=" + out.name + "\n" +
            "OFFLINE_BUNDLE_SHA256=" + sha_file(out) + "\n" +
            "OFFLINE_BUNDLE_SIZE=" + str(out.stat().st_size) + "\n" +
            "PHYSICAL_HARDWARE_ACCEPTANCE=NOT_RUN\n"
        )
        (art / "RUN207-OFFLINE-INSTALL-SHA256SUMS.txt").write_text(digest_report)
        (art / (BUNDLE + ".sha256")).write_text(
            sha_file(out) + "  " + BUNDLE + "\n", encoding="utf-8")
        print("RUN207_NATIVE_BUILD_REUSED=PASS")
        print("RUN207_RUN_ID=46269799298")
        print("RUN207_SOURCE_COMMIT=ae16a9c3425b746359112784fb4f6ea39a7cab4a")
        print("FIX011_R2_PARSER_SHA256=" + parser_sha)
        print("FIX011_R2_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS")
        print("FIX011_R2_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS")
        print("PHYSICAL_HARDWARE=NOT_RUN")
        print("MODULE_SHA256=" + module_sha)
        print("FIRMWARE_SHA256=" + firmware_sha)
        print("OFFLINE_BUNDLE=" + str(out))
        print("OFFLINE_BUNDLE_SHA256=" + sha_file(out))
        print("OFFLINE_BUNDLE_SIZE=" + str(out.stat().st_size))
        print("OFFLINE_BUNDLE_VERIFY=PASS")

if __name__ == "__main__":
    main()
