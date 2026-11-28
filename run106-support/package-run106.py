#!/usr/bin/env python3
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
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
FIRMWARE_SHA = "bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8"
ISO_SHA = "c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a"

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("RUN128 PACKAGE BLOCKED: " + message)

def read(path: Path) -> str:
    return path.read_text(errors="replace") if path.exists() else ""

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--artifacts", type=Path, required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--branch", required=True)
    ap.add_argument("--runner-kernel", required=True)
    ap.add_argument("--builder-commit", required=True)
    ap.add_argument("--iso-sha256", required=True)
    args = ap.parse_args()

    repo = args.repo.resolve()
    art = args.artifacts.resolve()
    require(args.branch == "ax101-r5-integration-validation",
            "source branch is not the validation branch")
    require(args.iso_sha256 == ISO_SHA,
            "October 30 ISO checksum does not match the official sidecar")
    require(args.builder_commit == "25a7144f849eec4c6c31303b41dfd2593ef59cfd",
            "OpenIndiana builder revision is not the reviewed pin")
    builder_prep = art / "builder-preparation.txt"
    require(builder_prep.is_file(), "builder preparation provenance is missing")
    builder_prep_text = read(builder_prep)
    require("POSTBUILD_ORIGINAL_GIT_BLOB=557c8e0217e5dc69612022d5b1e6c57cb13ca6ec" in builder_prep_text,
            "postBuild hook base blob did not match the reviewed builder")
    require("POSTBUILD_MODIFIED_SHA256=f014902780cae2a5c00f3309ed728c802cc664257d7a025e28432bcc000e4c26" in builder_prep_text,
            "postBuild modified SHA-256 does not match the pinned transformation")
    postbuild_proof = art / "postbuild-provenance-verified.txt"
    iso_proof = art / "iso-provenance-verified.txt"
    require(postbuild_proof.is_file() and iso_proof.is_file(),
            "verified postBuild/ISO provenance handoff is missing")
    postbuild_text = read(postbuild_proof)
    iso_text = read(iso_proof)
    pkg_decision_path = art / "evidence/pkg-update-decision.txt"
    require(pkg_decision_path.is_file(),
            "independent PKG_UPDATE decision evidence is missing")
    pkg_decision_text = read(pkg_decision_path)
    provenance_manifest_path = art / "evidence/run128-provenance-manifest.json"
    require(provenance_manifest_path.is_file(),
            "current-run RUN128 provenance manifest is missing")
    provenance_manifest = json.loads(read(provenance_manifest_path))
    require(provenance_manifest.get("schema") == "ax101.run128.provenance.v2" and
            provenance_manifest.get("status") == "VERIFIED",
            "current-run provenance manifest schema/status mismatch")
    for key, expected in (
        ("repository", "Cadiocto/WhateverXe-MiniBook-X-N150"),
        ("source_run_id", "46138157866"),
        ("source_run_number", 138),
        ("source_job_id", "140957989888"),
        ("source_artifact_id", "15260823876"),
        ("source_artifact_sha256", "71c31398a9dca4f2a7e6070a50d890189424d61f1db556f1d33b0704515f161c"),
        ("source_branch", "ax101-r5-integration-validation"),
        ("source_commit", "b1996d04a057f4ec056c781c12f22fdcf217a827"),
        ("builder_commit", "25a7144f849eec4c6c31303b41dfd2593ef59cfd"),
        ("target_kernel", TARGET),
        ("postbuild_original_git_blob", "557c8e0217e5dc69612022d5b1e6c57cb13ca6ec"),
        ("postbuild_modified_sha256", "f014902780cae2a5c00f3309ed728c802cc664257d7a025e28432bcc000e4c26"),
        ("iso_url", "https://dlc.openindiana.org/isos/hipster/20261030/OI-hipster-text-20261030.iso"),
        ("iso_expected_sha256", ISO_SHA),
    ):
        require(provenance_manifest.get(key) == expected,
                "current-run provenance manifest mismatch: " + key)
    iso_meta = provenance_manifest.get("iso_provenance") or {}
    for key, expected in (
        ("status", "VERIFIED_FROM_CURRENT_RUN_IMMUTABLE_LOG"),
        ("url", "https://dlc.openindiana.org/isos/hipster/20261030/OI-hipster-text-20261030.iso"),
        ("expected_sha256", ISO_SHA),
        ("actual_sha256", ISO_SHA),
        ("checksum_command", 'echo "$EXPECTED_SHA256  build/openindiana.iso.download" | sha256sum -c -'),
        ("checksum_stdout", "build/openindiana.iso.download: OK"),
        ("checksum_exit_code", 0),
        ("checksum_exit_code_basis", "sha256sum -c emitted OK under host_beforeBuild set -Eeuo pipefail; the script places mv immediately after the checksum command, and subsequent builder setup output plus native-build success confirms continuation"),
        ("actual_sha256_basis", "sha256sum -c compared the downloaded file against the pinned expected digest and emitted OK; the command does not print the digest value"),
        ("checksum_stderr_capture", "NOT_SEPARATELY_CAPTURED_IN_IMMUTABLE_GITHUB_JOB_LOG"),
    ):
        require(iso_meta.get(key) == expected,
                "current-run ISO provenance manifest mismatch: " + key)
    require(iso_text and "PKG_UPDATE=" not in iso_text,
            "ISO provenance receipt is coupled to a PKG_UPDATE decision")
    pkg_meta = provenance_manifest.get("pkg_update_decision") or {}
    for key, expected in (
        ("decision", "SKIPPED"),
        ("reason", "Preserve the verified OpenIndiana target kernel illumos-c893fd03ad; do not mutate the guest with pkg update."),
        ("declaration_observed", True),
        ("runtime_marker_observed", True),
        ("modified_postbuild_contains_pkg_update", False),
        ("evidence_file", "pkg-update-decision.txt"),
    ):
        require(pkg_meta.get(key) == expected,
                "current-run PKG_UPDATE decision manifest mismatch: " + key)
    for marker in (
        "PKG_UPDATE_DECISION=SKIPPED",
        "SOURCE_RUN_ID=46138157866",
        "SOURCE_COMMIT=b1996d04a057f4ec056c781c12f22fdcf217a827",
        "TARGET_KERNEL=illumos-c893fd03ad",
        "POSTBUILD_RUNTIME_MARKER=RUN106: pkg update intentionally skipped to preserve the verified October 30 kernel",
        "PKG_UPDATE_COMMAND_IN_MODIFIED_POSTBUILD=ABSENT",
    ):
        require(marker in pkg_decision_text,
                "independent PKG_UPDATE decision proof is missing: " + marker)
    require(provenance_manifest.get("source_job_log_sha256") and
            provenance_manifest.get("source_job_log_archive_sha256"),
            "immutable source job-log hashes are missing from the current-run manifest")
    for marker in ("PROVENANCE_STATUS=VERIFIED",
                   "RUN_ID=46138157866",
                   "SOURCE_COMMIT=b1996d04a057f4ec056c781c12f22fdcf217a827",
                   "SOURCE_ARTIFACT_ID=15260823876",
                   "POSTBUILD_HOOK_INVOKED=PASS",
                   "POSTBUILD_HOOK_EXECUTED=PASS",
                   "POSTBUILD_ORIGINAL_GIT_BLOB=557c8e0217e5dc69612022d5b1e6c57cb13ca6ec",
                   "POSTBUILD_MODIFIED_SHA256=f014902780cae2a5c00f3309ed728c802cc664257d7a025e28432bcc000e4c26"):
        require(marker in postbuild_text, "verified postBuild proof is missing: " + marker)
    for marker in ("ISO_PROVENANCE_STATUS=VERIFIED_FROM_CURRENT_RUN_IMMUTABLE_LOG",
                   "RUN_ID=46138157866",
                   "SOURCE_COMMIT=b1996d04a057f4ec056c781c12f22fdcf217a827",
                   "SOURCE_ARTIFACT_ID=15260823876",
                   "OPENINDIANA_ISO_VERIFICATION=PASS_FROM_TIMESTAMPED_SOURCE_JOB_LOG",
                   "ISO_CHECKSUM_STDOUT=build/openindiana.iso.download: OK",
                   "ISO_ACTUAL_SHA256=" + ISO_SHA,
                   "ISO_ACTUAL_SHA256_BASIS=sha256sum -c compared the downloaded file against the pinned expected digest and emitted OK; the command does not print the digest value",
                   "ISO_CHECKSUM_EXIT_CODE=0 (inferred from OK + strict-shell continuation; not separately printed)",
                   "ISO_CHECKSUM_EXIT_CODE_BASIS=sha256sum -c emitted OK under host_beforeBuild set -Eeuo pipefail; the script places mv immediately after the checksum command, and subsequent builder setup output plus native-build success confirms continuation",
                   "ISO_CHECKSUM_STDERR_CAPTURE=NOT_SEPARATELY_CAPTURED_IN_IMMUTABLE_GITHUB_JOB_LOG"):
        require(marker in iso_text, "verified ISO provenance is missing: " + marker)

    guest_tar = art / "guest-artifacts.tar.gz"
    require(guest_tar.is_file(), "guest-artifacts.tar.gz was not received")
    preflight_upload = art / "target-kernel-preflight.txt"
    require(preflight_upload.is_file(), "pre-tool guest preflight was not received")
    preflight_text = read(preflight_upload)
    require("illumos-c893fd03ad" in preflight_text,
            "pre-tool guest preflight does not identify the target kernel")
    require("SunOS" in preflight_text and "OpenIndiana" in preflight_text,
            "pre-tool guest preflight is missing uname or release evidence")

    with tempfile.TemporaryDirectory(prefix="ax101-run106-package-") as td:
        tmp = Path(td)
        try:
            with tarfile.open(guest_tar, "r:gz") as tf:
                members = tf.getmembers()
                for m in members:
                    p = Path(m.name)
                    require(not p.is_absolute() and ".." not in p.parts,
                            "unsafe path in guest evidence tar: " + m.name)
                    require(m.isfile() or m.isdir(),
                            "non-regular entry in guest evidence tar: " + m.name)
                tf.extractall(tmp, filter="data")
        except Exception as exc:
            raise SystemExit("RUN106 PACKAGE BLOCKED: cannot extract guest evidence: " + str(exc))
        roots = list(tmp.glob("ax101-run106-artifacts"))
        require(len(roots) == 1 and roots[0].is_dir(),
                "guest evidence archive has unexpected structure")
        guest = roots[0]

        def evidence(name: str) -> Path:
            p = guest / name
            require(p.is_file(), "required guest evidence is missing: " + name)
            return p

        before = read(evidence("target-kernel-preflight-before-tools.txt"))
        toolchain = read(evidence("toolchain-preflight.txt"))
        identity = read(evidence("target-kernel-identity.txt"))
        build_status = read(evidence("native-build-status.txt"))
        status = read(evidence("STATUS.txt"))
        compile_status = read(evidence("native-compile-exit.txt"))
        modload = read(evidence("iwx-krtld-modload-status.txt"))
        modunload = read(evidence("iwx-modunload-status.txt"))

        require("illumos-c893fd03ad" in before and "KERNEL_MATCH=PASS" in toolchain,
                "the pre-package or post-package target kernel gate did not pass")
        require("illumos-c893fd03ad" in identity and "KERNEL_MATCH=PASS" in identity,
                "the native-build guest kernel identity is not an exact target match")
        require("exit_code=0" in build_status,
                "native build diagnostics report a non-zero exit")
        require("NATIVE_OPENINDIANA_BUILD=PASS" in status,
                "native build did not publish PASS status")
        require(re.search(r"gmake_exit=0\b", compile_status) is not None,
                "native compilation did not pass")
        require(re.search(r"modload_exit=0\b", modload) is not None,
                "native modload did not pass")
        require(re.search(r"modunload_exit=0\b", modunload) is not None,
                "native modunload did not pass")

        for name in ("run87-mbuf-regression.log", "run87-dma-regression.log",
                     "run107-mbuf-regression.log", "run107-dma-regression.log",
                     "scan-regression-final.log", "scanfix-negative-controls.log",
                     "scanfix-source-identity.txt", "run128-init-reason-scope.log", "run128-init-reason-patch.sha256",
                     "run128-init-reason-identity.txt", "run128-generated-iwx-source.sha256",
                     "run128-if_iwx_illumos.c", "run128-if_iwx.illumos.patch",
                     "connect-wifi-tests.txt", "elf-symbol-reconciliation.txt",
                     "iwx.dynamic-acceptance.txt", "iwx.relocations.txt",
                     "iwx.elf-header.txt", "compiler-output.log"):
            evidence(name)
        scan_tests = read(evidence("scan-regression-final.log"))
        scan_identity = read(evidence("scanfix-source-identity.txt"))
        scan_negative = read(evidence("scanfix-negative-controls.log"))
        scan_negative_names = [line for line in scan_negative.splitlines()
                                if line.startswith("test_nc")]
        require("Ran 35 tests" in scan_tests and "OK" in scan_tests,
                "scan-fix regression suite is not 35/35 PASS")
        require("SCAN_NEGATIVE_CONTROLS=10/10" in scan_negative and
                "EXIT_CODE=0" in scan_negative and len(scan_negative_names) == 10,
                "scan-fix negative controls not independently counted 10/10")
        require("SCANFIX_NEGATIVE_CONTROLS=10/10" in scan_identity,
                "scanfix source identity omits scan negative-control result")
        require("SCANFIX_PATCH_SHA256=9d469589bc5397efa89199a5c2fa86654a62956ab6ff4e0c33807e52b8e91f80" in scan_identity,
                "scan-fix patch identity mismatch")
        reason_scope = read(evidence("run128-init-reason-scope.log"))
        reason_identity = read(evidence("run128-init-reason-identity.txt"))
        reason_patch_record = read(evidence("run128-init-reason-patch.sha256")).split()
        require("INIT_REASON_SCOPE=PASS" in reason_scope and
                "INIT_REASON_SCOPE_NEGATIVE_CONTROLS=3/3 PASS" in reason_scope,
                "RUN128 init-reason visibility or negative-control suite failed")
        require("INIT_REASON_ENUM_SCOPE=PASS" in reason_identity and
                "INIT_REASON_ENUMERATOR_COUNT=14" in reason_identity and
                "INIT_REASON_NEGATIVE_CONTROLS=3/3" in reason_identity,
                "RUN128 init-reason identity evidence is incomplete")
        require(bool(reason_patch_record) and
                reason_patch_record[0] == "265e25c861f17823113889e340a12321968a26e7d6023455c7aa28b473ce17aa",
                "RUN128 patch 0029 SHA-256 mismatch")
        require("INIT_REASON_PATCH_0029_SHA256=" + reason_patch_record[0] in scan_identity,
                "scanfix source identity omits RUN128 patch 0029")
        require("TARGET_KERNEL=illumos-c893fd03ad" in scan_identity,
                "scan-fix source evidence does not name the exact target kernel")

        mbuf_run107 = read(evidence("run107-mbuf-regression.log"))
        dma_run107 = read(evidence("run107-dma-regression.log"))
        require("sabotages caught: 20/20" in mbuf_run107,
                "post-scanfix mblk negative controls did not all pass")
        require("sabotages caught: 3/3" in dma_run107,
                "post-scanfix DMA negative controls did not all pass")

        module = evidence("iwx")
        firmware = evidence("iwx-so-a0-hr-b0-77")
        license_file = evidence("iwx-license")
        module_sha_record = read(evidence("iwx.sha256")).split()
        require(bool(module_sha_record) and module_sha_record[0] == sha256(module),
                "native module SHA-256 does not match the guest-produced checksum")
        require(sha256(firmware) == FIRMWARE_SHA,
                "firmware image hash differs from the fixed API-77 image")
        require("redistribution" in read(license_file).lower(),
                "firmware redistribution license does not contain the required permission text")
        with module.open("rb") as f:
            hdr = f.read(64)
        require(len(hdr) >= 20 and hdr[:4] == b"\x7fELF",
                "module is not ELF")
        require(hdr[4] == 2 and hdr[5] == 1,
                "module is not ELF64 little-endian")
        machine = int.from_bytes(hdr[18:20], "little")
        require(machine == 62, "module ELF machine is not EM_X86_64")
        dynamic = read(evidence("iwx.dynamic-acceptance.txt"))
        require("misc/mac" in dynamic,
                "module dynamic dependency on misc/mac was not observed")
        reloc = read(evidence("iwx.relocations.txt"))
        textrel_present = "TEXTREL" in dynamic
        (art / "textrel-status.txt").write_text(
            "ELF_TEXTREL_PRESENT=" + ("YES" if textrel_present else "NO") + "\n")

        package = Path(td) / "bundle"
        (package / "payload").mkdir(parents=True)
        (package / "evidence").mkdir()
        shutil.copy2(module, package / "payload/iwx")
        shutil.copy2(firmware, package / "payload/iwx-so-a0-hr-b0-77")
        shutil.copy2(license_file, package / "LICENSE.iwlwifi_firmware")
        shutil.copy2(repo / "wifi-ax101/connect-wifi.py", package / "connect-wifi.py")
        for source in sorted((repo / "run106-support/offline").glob("*.sh")):
            target = package / source.name
            shutil.copy2(source, target)
            target.chmod(0o755)
        (package / "connect-wifi.py").chmod(0o755)
        shutil.copy2(repo / "run106-support/offline/README.md", package / "README.md")
        physical_test = repo / "wifi-ax101/tests/run128-physical-ax101-validation.sh"
        require(physical_test.is_file(), "RUN128 consolidated physical validation script is missing")
        physical_text = read(physical_test)
        for marker in ("illumos-c893fd03ad", "8086:54F0", "8086:0244",
                       "iwx-so-a0-hr-b0-77", "iwx_cfg_so_a0_hr_b0",
                       "iwx_scan_complete_notification", "IWX_SCAN_COMPLETE_UMAC",
                       "GLDV3_ESS_SNAPSHOT_OBSERVED",
                       "ESSID_BSSID_COUNT"):
            require(marker in physical_text, "RUN128 physical validation script is missing marker: " + marker)
        subprocess.run(["bash", "-n", str(physical_test)], check=True)
        physical_dtrace = repo / "wifi-ax101/tests/run128-physical-ax101-scan.d"
        require(physical_dtrace.is_file() and sha256(physical_dtrace) == "f7ad0098ff6508c682dae64101eed6f9f12da287147472855f894dea61ec7522",
                "RUN128 physical DTrace program is missing or has the wrong SHA-256")
        physical_test_bytes = physical_test.read_bytes()
        physical_dtrace_bytes = physical_dtrace.read_bytes()
        physical_test_blob = hashlib.sha1(
            b"blob " + str(len(physical_test_bytes)).encode("ascii") +
            bytes([0]) + physical_test_bytes).hexdigest()
        physical_dtrace_blob = hashlib.sha1(
            b"blob " + str(len(physical_dtrace_bytes)).encode("ascii") +
            bytes([0]) + physical_dtrace_bytes).hexdigest()
        require(physical_test_blob == "207014beb6b3babecccc2c1546780465e9b28546",
                "RUN128 physical validation shell script Git blob identity mismatch")
        require(physical_dtrace_blob == "e51c4ed5417edfc8ec95ccbbd1b318caf7ae83f0",
                "RUN128 physical DTrace program Git blob identity mismatch")
        physical_test_sha256 = sha256(physical_test)
        physical_dtrace_sha256 = sha256(physical_dtrace)
        shutil.copy2(physical_test, package / "physical-ax101-validation.sh")
        (package / "physical-ax101-validation.sh").chmod(0o755)
        shutil.copy2(physical_dtrace, package / "physical-ax101-scan.d")
        physical_source_dir = package / "source/wifi-ax101/tests"
        physical_source_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(physical_test,
                     physical_source_dir / "run128-physical-ax101-validation.sh")
        shutil.copy2(physical_dtrace,
                     physical_source_dir / "run128-physical-ax101-scan.d")
        source_parts_dir = repo / "wifi-ax101/scanfix-archive-parts"
        source_parts = sorted(source_parts_dir.glob("*.b64"))
        require([p.name for p in source_parts] == [f"{i:02d}.b64" for i in range(8)],
                "scan-fix source archive parts are incomplete")
        source_bytes = __import__("base64").b64decode(
            "".join(p.read_text().strip() for p in source_parts), validate=True)
        source_archive = tmp / "scanfix-implementation.tar.gz"
        source_archive.write_bytes(source_bytes)
        require(sha256(source_archive) == "f108bbabc11e37457a4fc4b2a49308ef69f1aba384d933c916582b6267f342c2",
                "scan-fix source archive SHA-256 mismatch")
        (package / "source").mkdir(exist_ok=True)
        shutil.copy2(source_archive, package / "source/scanfix-implementation.tar.gz")
        with tarfile.open(source_archive, "r:gz") as sf:
            sf.extractall(package / "source", filter="data")
        reason_patch = repo / "wifi-ax101/patches/0029-iwx-init-task-reason-enum-scope.patch"
        require(reason_patch.is_file() and sha256(reason_patch) ==
                "265e25c861f17823113889e340a12321968a26e7d6023455c7aa28b473ce17aa",
                "RUN128 init-reason scope patch is missing or has the wrong SHA-256")
        reason_checker = repo / "wifi-ax101/tests/check-iwx-init-reason-scope.py"
        require(reason_checker.is_file() and sha256(reason_checker) ==
                "e109282fbbfdafc980eb41e697477562db3606d710709566d6d5afb1e83c0491",
                "RUN128 init-reason scope checker is missing or has the wrong SHA-256")
        (package / "source/patches").mkdir(parents=True, exist_ok=True)
        (package / "source/tests").mkdir(parents=True, exist_ok=True)
        shutil.copy2(reason_patch, package / "source/patches/0029-iwx-init-task-reason-enum-scope.patch")
        shutil.copy2(reason_checker, package / "source/tests/check-iwx-init-reason-scope.py")

        evidence_names = [
            "target-kernel-preflight-before-tools.txt", "toolchain-preflight.txt",
            "target-kernel-identity.txt", "runner-environment.txt", "source-revision.txt",
            "compiler-output.log", "native-compile-exit.txt", "native-build-status.txt",
            "iwx.sha256", "ax101-firmware.sha256", "iwx.file.txt",
            "iwx.elf-header.txt", "iwx.dynamic-acceptance.txt", "iwx.relocations.txt",
            "iwx.undefined.txt", "elf-symbol-reconciliation.txt",
            "elf-relocation-policy.txt", "iwx-krtld-modload.txt",
            "iwx-krtld-modload-status.txt", "iwx-modunload.txt",
            "iwx-modunload-status.txt", "iwx-module-id.txt", "iwx-modunload-dmesg-delta.txt",
            "modinfo-after-modload.txt", "modinfo-after-modunload.txt",
            "run87-mbuf-regression.log", "run87-dma-regression.log",
            "run107-mbuf-regression.log", "run107-dma-regression.log",
            "scan-regression-final.log", "scanfix-negative-controls.log",
            "scanfix-patch.sha256",
            "scanfix-source-identity.txt", "run107-if_iwx_illumos.c",
            "run107-if_iwx.illumos.patch", "run107-ieee80211_input.c",
            "run128-init-reason-scope.log", "run128-init-reason-patch.sha256",
            "run128-init-reason-identity.txt", "run128-generated-iwx-source.sha256",
            "run128-if_iwx_illumos.c", "run128-if_iwx.illumos.patch",
            "run107-ieee80211_input.illumos.patch",
            "connect-wifi-tests.txt", "net80211-header-closure.txt",
            "integration-replay-status.txt", "STATUS.txt"
        ]
        for name in evidence_names:
            src = guest / name
            if src.is_file():
                shutil.copy2(src, package / "evidence" / name)
        shutil.copy2(preflight_upload, package / "evidence/target-kernel-preflight-received.txt")
        shutil.copy2(art / "runner-host-kernel.txt", package / "evidence/runner-host-kernel.txt")
        shutil.copy2(builder_prep, package / "evidence/builder-preparation.txt")
        shutil.copy2(postbuild_proof, package / "evidence/postbuild-provenance-verified.txt")
        shutil.copy2(iso_proof, package / "evidence/iso-provenance-verified.txt")
        shutil.copy2(art / "evidence/job-log-provenance-excerpt.txt", package / "evidence/job-log-provenance-excerpt.txt")
        shutil.copy2(art / "evidence/vm_postBuild.original.sh", package / "evidence/vm_postBuild.original.sh")
        shutil.copy2(art / "evidence/vm_postBuild.modified.sh", package / "evidence/vm_postBuild.modified.sh")
        shutil.copy2(art / "target-kernel-provenance-verified.txt",
                     package / "evidence/target-kernel-provenance-verified.txt")
        for provenance_name in (
            "run128-provenance-manifest.json", "pkg-update-decision.txt",
            "source-workflow-run.json", "source-artifact-metadata.json",
            "source-jobs-metadata.json", "source-artifact.zip",
            "source-job-logs.zip", "original-run128-job.log",
            "run128-provenance-negative-controls.log",
            "guest-kernel-preflight-source.sh",
        ):
            provenance_source = art / "evidence" / provenance_name
            require(provenance_source.is_file(),
                    "current-run immutable provenance input is missing: " + provenance_name)
            shutil.copy2(provenance_source, package / "evidence" / provenance_name)
        shutil.copy2(evidence("BUILD-IDENTITY.txt"), package / "evidence/BUILD-IDENTITY.txt")
        shutil.copy2(evidence("r5-integration-replay/final-result.txt"),
                     package / "evidence/r5-integration-replay-final-result.txt")
        shutil.copy2(guest_tar, package / "evidence/guest-artifacts.tar.gz")

        mbuf_log = read(evidence("run87-mbuf-regression.log"))
        dma_log = read(evidence("run87-dma-regression.log"))
        wifi_log = read(evidence("connect-wifi-tests.txt"))
        replay_log = read(evidence("r5-integration-replay/final-result.txt"))
        require("exit_code=0" in mbuf_log and "sabotages caught: 20/20" in mbuf_log,
                "mbuf regression evidence is not PASS")
        require("exit_code=0" in dma_log and "sabotages caught: 3/3" in dma_log,
                "DMA regression evidence is not PASS")
        require("Ran 6 tests" in wifi_log and "OK" in wifi_log,
                "connect-wifi test evidence is not 6/6 PASS")
        require("RUN80_R5_INTEGRATION_REPLAY=PASS" in replay_log,
                "R5 integration replay evidence is not PASS")

        compiler = read(guest / "runner-environment.txt")
        provenance = [
            "AX101_RUN=RUN128",
            "SOURCE_REPOSITORY=Cadiocto/WhateverXe-MiniBook-X-N150",
            "SOURCE_BRANCH=" + args.branch,
            "SOURCE_COMMIT=" + args.commit,
            "SOURCE_BASELINE_COMMIT=c70455cdbdbfcf59baac087decb9ece519cf5700",
            "PINNED_SOLNIX_COMMIT=" + SOLNIX,
            "PINNED_ILLUMOS_GATE_COMMIT=" + ILLUMOS,
            "OPENINDIANA_BUILDER_COMMIT=" + args.builder_commit,
            "BASELINE_RUN106_TRANSFER_ARTIFACT_ID=15229533467",
            "BASELINE_RUN106_TRANSFER_ARTIFACT_SHA256=107ce8e4c2381d5c91dece0d0b2ea29539c49389d177af605882ee2a20880f11",
            "CURRENT_RUN_PROVENANCE=VERIFIED",
            "CURRENT_RUN_PROVENANCE_MANIFEST_SHA256=" + sha256(provenance_manifest_path),
            "CURRENT_SOURCE_ARTIFACT_ID=" + str(provenance_manifest["source_artifact_id"]),
            "CURRENT_SOURCE_ARTIFACT_SHA256=" + provenance_manifest["source_artifact_sha256"],
            "CURRENT_SOURCE_JOB_LOG_SHA256=" + provenance_manifest["source_job_log_sha256"],
            "CURRENT_SOURCE_JOB_LOG_ARCHIVE_SHA256=" + provenance_manifest["source_job_log_archive_sha256"],
            "PHYSICAL_VALIDATION_SCRIPT_GIT_BLOB=" + physical_test_blob,
            "PHYSICAL_VALIDATION_SCRIPT_SHA256=" + physical_test_sha256,
            "PHYSICAL_SCAN_DTRACE_GIT_BLOB=" + physical_dtrace_blob,
            "PHYSICAL_SCAN_DTRACE_SHA256=" + physical_dtrace_sha256,
            "SCANFIX_PATCH_SHA256=9d469589bc5397efa89199a5c2fa86654a62956ab6ff4e0c33807e52b8e91f80",
            "INIT_REASON_PATCH_0029_SHA256=265e25c861f17823113889e340a12321968a26e7d6023455c7aa28b473ce17aa",
            "INIT_REASON_CHECKER_SHA256=e109282fbbfdafc980eb41e697477562db3606d710709566d6d5afb1e83c0491",
            "POSTBUILD_HOOK_EXECUTED=PASS",
            "PKG_UPDATE_DECISION=SKIPPED",
            "BASELINE_RUN106_TRANSFER_INPUT=VERIFIED_AS_SOURCE_ANCESTRY",
            "SCANFIX_SOURCE_AND_REGRESSIONS=PASS",
            "PHYSICAL_SCAN_DISCOVERY=NOT_YET_VERIFIED",
            "PHYSICAL_PCI_ATTACH=USER_REPORTED_VERIFIED",
            "POSTBUILD_MODIFIED_SHA256=f014902780cae2a5c00f3309ed728c802cc664257d7a025e28432bcc000e4c26",
            "OPENINDIANA_ISO_VERIFICATION=PASS",
            "OPENINDIANA_ISO_SHA256=" + args.iso_sha256,
            "OPENINDIANA_INSTALL_MEDIA=OI-hipster-text-20261030.iso",
            "OPENINDIANA_INSTALL_MEDIA_SHA256=" + args.iso_sha256,
            "RUNNER_HOST_KERNEL=" + args.runner_kernel.replace("\n", " "),
            "OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad",
            "TARGET_LAPTOP_KERNEL=" + TARGET,
            "KERNEL_MATCH=PASS",
            "PCI_VENDOR_DEVICE=8086:54F0",
            "PCI_SUBSYSTEM=8086:0244",
            "PCI_FUNCTION=14,3",
            "MAC_FAMILY=SO",
            "RF_FAMILY=HR1",
            "RF_ID=0x10c000",
            "IWX_CONFIGURATION=iwx_cfg_so_a0_hr_b0",
            "FIRMWARE_API=77",
            "FIRMWARE_FILENAME=iwx-so-a0-hr-b0-77",
            "FIRMWARE_SHA256=" + FIRMWARE_SHA,
            "MODULE_SHA256=" + sha256(module),
            "MODULE_ELF_CLASS=ELF64",
            "MODULE_ELF_MACHINE=EM_X86_64",
            "MODULE_DYNAMIC_DEPENDENCY=misc/mac",
            "ELF_TEXTREL_PRESENT=" + ("YES" if textrel_present else "NO"),
            "NATIVE_COMPILATION=PASS",
            "MODULE_LINK=PASS",
            "ELF_INSPECTION=PASS",
            "MODLOAD=PASS",
            "MODUNLOAD=PASS",
            "REGRESSION_TESTS=PASS",
            "SCANFIX_REGRESSION_TESTS=35/35",
            "SCANFIX_NEGATIVE_CONTROLS=10/10",
            "SCANFIX_NEGATIVE_CONTROL_EVIDENCE=scanfix-negative-controls.log",
            "INIT_REASON_ENUM_SCOPE=PASS",
            "INIT_REASON_ENUMERATOR_COUNT=14",
            "INIT_REASON_NEGATIVE_CONTROLS=3/3",
            "INIT_REASON_PATCH_0029_SHA256=265e25c861f17823113889e340a12321968a26e7d6023455c7aa28b473ce17aa",
            "INIT_REASON_CHECKER_SHA256=e109282fbbfdafc980eb41e697477562db3606d710709566d6d5afb1e83c0491",
            "MBUF_NEGATIVE_CONTROLS=20/20",
            "DMA_NEGATIVE_CONTROLS=3/3",
            "GITHUB_ACTIONS_RUN_ID=" + args.run_id,
            "GITHUB_ACTIONS_RUN_NUMBER=138",
            "GITHUB_ACTIONS_JOB_ID=140957989888",
            "GITHUB_ACTIONS_SOURCE_ARTIFACT_ID=15260823876",
            "",
            "=== COMPILER AND LINKER ===",
            compiler.rstrip(),
            "",
            "=== TARGET KERNEL IDENTITY ===",
            identity.rstrip(),
            "",
            "=== PRE-PACKAGE KERNEL PREFLIGHT ===",
            before.rstrip(),
            ""
        ]
        (package / "build-provenance.txt").write_text("\n".join(provenance))

        manifest_entries = []
        for p in sorted(x for x in package.rglob("*") if x.is_file()):
            rel = p.relative_to(package).as_posix()
            manifest_entries.append({
                "path": rel,
                "size": p.stat().st_size,
                "sha256": sha256(p),
                "mode": "0755" if (p.stat().st_mode & 0o111) else "0644"
            })
        manifest = {
            "bundle": "AX101-OpenIndiana-RUN128-OFFLINE.zip",
            "target_kernel": TARGET,
            "hardware": {"vendor_device": "8086:54F0", "subsystem": "8086:0244"},
            "firmware": {"api": 77, "filename": "iwx-so-a0-hr-b0-77", "sha256": FIRMWARE_SHA},
            "module": {"sha256": sha256(module), "elf_class": "ELF64", "machine": "EM_X86_64"},
            "physical_validation": {
                "source_path": "source/wifi-ax101/tests/run128-physical-ax101-validation.sh",
                "git_blob": physical_test_blob,
                "sha256": physical_test_sha256,
            },
            "physical_scan_dtrace": {
                "source_path": "source/wifi-ax101/tests/run128-physical-ax101-scan.d",
                "git_blob": physical_dtrace_blob,
                "sha256": physical_dtrace_sha256,
            },
            "patch_stack": [
                "RUN80 base patches 0001-0024 plus R5 integration 0027",
                "0028 scan discovery fix sha256=9d469589bc5397efa89199a5c2fa86654a62956ab6ff4e0c33807e52b8e91f80",
                "0029 init reason enum scope sha256=265e25c861f17823113889e340a12321968a26e7d6023455c7aa28b473ce17aa",
            ],
            "baseline_transfer_artifact_id": 15229533467,
            "baseline_transfer_artifact_sha256": "107ce8e4c2381d5c91dece0d0b2ea29539c49389d177af605882ee2a20880f11",
            "source_github_artifact_id": int(provenance_manifest["source_artifact_id"]),
            "source_github_artifact_sha256": provenance_manifest["source_artifact_sha256"],
            "source_job_log_sha256": provenance_manifest["source_job_log_sha256"],
            "source_job_log_archive_sha256": provenance_manifest["source_job_log_archive_sha256"],
            "provenance_manifest_sha256": sha256(provenance_manifest_path),
            "postbuild_kernel_preservation_verified": True,
            "iso_sha256_verified_in_current_source_job_log": True,
            "guest_evidence_archive_sha256": sha256(guest_tar),
            "source_commit": args.commit,
            "run_id": args.run_id,
            "textrel_present": textrel_present,
            "files": manifest_entries
        }
        (package / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        sums = []
        for p in sorted(x for x in package.rglob("*")
                         if x.is_file() and
                         p.relative_to(package).as_posix() != "SHA256SUMS"):
            sums.append(sha256(p) + "  " + p.relative_to(package).as_posix())
        (package / "SHA256SUMS").write_text("\n".join(sums) + "\n")

        secret_patterns = [
            re.compile(rb"gh[pousr]_[A-Za-z0-9]{30,}"),
            re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
            re.compile(rb"AKIA[0-9A-Z]{16}")
        ]
        for p in (x for x in package.rglob("*") if x.is_file()):
            data = p.read_bytes()
            for pattern in secret_patterns:
                require(pattern.search(data) is None, "possible secret detected in " + p.relative_to(package).as_posix())

        out = art / "AX101-OpenIndiana-RUN128-OFFLINE.zip"
        if out.exists():
            out.unlink()
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for p in sorted(x for x in package.rglob("*") if x.is_file()):
                rel = p.relative_to(package).as_posix()
                mode = 0o755 if (p.stat().st_mode & 0o111) else 0o644
                info = zipfile.ZipInfo(rel)
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | mode) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(info, p.read_bytes())
        with zipfile.ZipFile(out, "r") as zf:
            require(zf.testzip() is None, "ZIP CRC check failed")
            names = set(zf.namelist())
            for required in ("payload/iwx", "payload/iwx-so-a0-hr-b0-77",
                             "preflight.sh", "install-manual.sh", "register-driver.sh",
                             "diagnose-ax101.sh", "rollback.sh", "SHA256SUMS",
                             "manifest.json", "build-provenance.txt"):
                require(required in names, "bundle entry missing after zip: " + required)
            operational_scripts = {
                "verify-bundle.sh", "preflight.sh", "install-manual.sh",
                "register-driver.sh", "diagnose-ax101.sh", "rollback.sh",
                "connect-wifi.py", "physical-ax101-validation.sh"
            }
            for zi in zf.infolist():
                mode = (zi.external_attr >> 16) & 0o777
                if zi.filename in operational_scripts:
                    require(mode & 0o111, "executable bit missing in ZIP: " + zi.filename)
        verify_result = subprocess.run(
            [sys.executable, str(repo / "run106-support/verify-offline-bundle.py"), str(out)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
        verify_text = verify_result.stdout + "exit_code=" + str(verify_result.returncode) + "\n"
        (art / "RUN128-OFFLINE-VERIFY.txt").write_text(verify_text)
        require(verify_result.returncode == 0,
                "independent offline-bundle verification failed: " + verify_text)
        (art / "RUN128-ARTIFACT-SHA256SUMS.txt").write_text(
            "MODULE_SHA256=" + sha256(module) + "\n" +
            "FIRMWARE_SHA256=" + FIRMWARE_SHA + "\n" +
            "OFFLINE_ZIP_SHA256=" + sha256(out) + "\n"
        )
        print("KERNEL_MATCH=PASS")
        print("NATIVE_BUILD=PASS")
        print("MODULE_LINK=PASS")
        print("ELF_INSPECTION=PASS")
        print("MODLOAD=PASS")
        print("MODUNLOAD=PASS")
        print("REGRESSION_TESTS=PASS")
        print("INIT_REASON_ENUM_SCOPE=PASS")
        print("INIT_REASON_NEGATIVE_CONTROLS=3/3")
        print("ELF_TEXTREL_PRESENT=" + ("YES" if textrel_present else "NO"))
        print("MODULE_SHA256=" + sha256(module))
        print("FIRMWARE_SHA256=" + FIRMWARE_SHA)
        print("OFFLINE_BUNDLE=" + str(out))
        print("OFFLINE_BUNDLE_SHA256=" + sha256(out))
        print("OFFLINE_BUNDLE_SIZE=" + str(out.stat().st_size))
        print("OFFLINE_BUNDLE_VERIFY=PASS")

if __name__ == "__main__":
    main()
