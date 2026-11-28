#!/usr/bin/env python3
"""Independent verification of the AX101 RUN128 offline installer and provenance."""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import re
from pathlib import Path
import stat
import subprocess
import zipfile

EXPECTED_FIRMWARE = "bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8"

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def need(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit("OFFLINE ZIP VERIFY FAIL: " + message)

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", type=Path)
    args = ap.parse_args()
    with zipfile.ZipFile(args.archive) as z:
        bad = z.testzip()
        need(bad is None, "ZIP CRC failure: " + str(bad))
        entries = {x.filename: x for x in z.infolist()}
        provenance = z.read("build-provenance.txt").decode("utf-8", errors="strict")
        required = (
            "payload/iwx",
            "payload/iwx-so-a0-hr-b0-77",
            "LICENSE.iwlwifi_firmware",
            "verify-bundle.sh",
            "preflight.sh",
            "install-manual.sh",
            "register-driver.sh",
            "diagnose-ax101.sh",
            "rollback.sh",
            "connect-wifi.py",
            "physical-ax101-validation.sh",
            "physical-ax101-scan.d",
            "source/wifi-ax101/tests/run128-physical-ax101-validation.sh",
            "source/wifi-ax101/tests/run128-physical-ax101-scan.d",
            "build-provenance.txt",
            "manifest.json",
            "SHA256SUMS",
            "evidence/guest-artifacts.tar.gz",
            "evidence/postbuild-provenance-verified.txt",
            "evidence/iso-provenance-verified.txt",
            "evidence/target-kernel-provenance-verified.txt",
            "evidence/run128-provenance-manifest.json",
            "evidence/source-workflow-run.json",
            "evidence/source-artifact-metadata.json",
            "evidence/source-jobs-metadata.json",
            "evidence/source-artifact.zip",
            "evidence/source-job-logs.zip",
            "evidence/original-run128-job.log",
            "evidence/run128-provenance-negative-controls.log",
            "evidence/guest-kernel-preflight-source.sh",
            "evidence/vm_postBuild.original.sh",
            "evidence/vm_postBuild.modified.sh",
            "evidence/job-log-provenance-excerpt.txt",
            "source/scanfix-implementation.tar.gz",
            "source/scanfix-implementation/patches/0028-ax101-scan-notification-rx-fix.patch",
            "source/scanfix-implementation/tests/scan-regression.py",
            "source/scanfix-implementation/diagnostics/ax101-scan.d",
            "source/scanfix-implementation/tests/run-ax101-scan-validation.sh",
            "source/patches/0029-iwx-init-task-reason-enum-scope.patch",
            "source/tests/check-iwx-init-reason-scope.py",
            "evidence/scan-regression-final.log",
            "evidence/scanfix-negative-controls.log",
            "evidence/scanfix-source-identity.txt",
            "evidence/run128-init-reason-scope.log",
            "evidence/run128-init-reason-patch.sha256",
        )
        for name in required:
            need(name in entries, "required entry missing: " + name)
        sums = z.read("SHA256SUMS").decode().splitlines()
        seen = set()
        for line in sums:
            if not line.strip():
                continue
            expected, rel = line.split("  ", 1)
            need(rel in entries, "SHA256SUMS references absent member: " + rel)
            actual = sha(z.read(rel))
            need(actual == expected, "SHA-256 mismatch: " + rel)
            seen.add(rel)
        need(seen == set(entries) - {"SHA256SUMS"},
             "SHA256SUMS coverage does not equal all non-manifest members")
        source_archive = z.read("source/scanfix-implementation.tar.gz")
        need(sha(source_archive) == "f108bbabc11e37457a4fc4b2a49308ef69f1aba384d933c916582b6267f342c2",
             "scanfix source archive SHA-256 mismatch")
        scan_patch = z.read("source/scanfix-implementation/patches/0028-ax101-scan-notification-rx-fix.patch")
        need(sha(scan_patch) == "9d469589bc5397efa89199a5c2fa86654a62956ab6ff4e0c33807e52b8e91f80",
             "scanfix patch SHA-256 mismatch")
        reason_patch = z.read("source/patches/0029-iwx-init-task-reason-enum-scope.patch")
        need(sha(reason_patch) == "265e25c861f17823113889e340a12321968a26e7d6023455c7aa28b473ce17aa",
             "RUN128 init-reason scope patch SHA-256 mismatch")
        reason_checker = z.read("source/tests/check-iwx-init-reason-scope.py")
        need(sha(reason_checker) == "e109282fbbfdafc980eb41e697477562db3606d710709566d6d5afb1e83c0491",
             "RUN128 init-reason scope checker SHA-256 mismatch")
        physical_script = z.read("physical-ax101-validation.sh").decode(errors="replace")
        for marker in ("illumos-c893fd03ad", "8086:54F0", "8086:0244",
                       "iwx-so-a0-hr-b0-77", "iwx_cfg_so_a0_hr_b0",
                       "iwx_scan_complete_notification", "IWX_SCAN_COMPLETE_UMAC",
                       "GLDV3_ESS_SNAPSHOT_OBSERVED",
                       "ESSID_BSSID_COUNT"):
            need(marker in physical_script,
                 "RUN128 physical validation script missing marker: " + marker)
        physical_dtrace = z.read("physical-ax101-scan.d")
        source_physical_test = z.read("source/wifi-ax101/tests/run128-physical-ax101-validation.sh")
        source_physical_dtrace = z.read("source/wifi-ax101/tests/run128-physical-ax101-scan.d")
        need(source_physical_test == z.read("physical-ax101-validation.sh"),
             "packaged RUN128 physical validation script differs from its exact source path")
        need(source_physical_dtrace == physical_dtrace,
             "packaged RUN128 DTrace file differs from its exact source path")
        script_blob = hashlib.sha1(
            b"blob " + str(len(source_physical_test)).encode("ascii") + bytes([0]) +
            source_physical_test).hexdigest()
        dtrace_blob = hashlib.sha1(
            b"blob " + str(len(source_physical_dtrace)).encode("ascii") + bytes([0]) +
            source_physical_dtrace).hexdigest()
        need(script_blob == "207014beb6b3babecccc2c1546780465e9b28546",
             "RUN128 physical validation source Git blob SHA-1 mismatch")
        need(dtrace_blob == "e51c4ed5417edfc8ec95ccbbd1b318caf7ae83f0",
             "RUN128 physical DTrace source Git blob SHA-1 mismatch")
        build_markers = {
            "PHYSICAL_VALIDATION_SCRIPT_SHA256=" + sha(source_physical_test),
            "PHYSICAL_SCAN_DTRACE_SHA256=" + sha(source_physical_dtrace),
            "PHYSICAL_VALIDATION_SCRIPT_GIT_BLOB=" + script_blob,
            "PHYSICAL_SCAN_DTRACE_GIT_BLOB=" + dtrace_blob,
        }
        need(build_markers.issubset(set(provenance.splitlines())),
             "physical validation source hashes are missing from build provenance")
        need(sha(physical_dtrace) == "f7ad0098ff6508c682dae64101eed6f9f12da287147472855f894dea61ec7522",
             "RUN128 physical DTrace program SHA-256 mismatch")
        reason_log = z.read("evidence/run128-init-reason-scope.log").decode(errors="replace")
        need("INIT_REASON_SCOPE=PASS" in reason_log and
             "INIT_REASON_SCOPE_NEGATIVE_CONTROLS=3/3 PASS" in reason_log,
             "RUN128 init-reason scope validation evidence missing or failed")
        source_identity = z.read("evidence/scanfix-source-identity.txt").decode(errors="replace")
        need("INIT_REASON_ENUM_SCOPE=PASS" in source_identity and
             "INIT_REASON_ENUMERATOR_COUNT=14" in source_identity and
             "INIT_REASON_NEGATIVE_CONTROLS=3/3" in source_identity,
             "RUN128 enum visibility evidence missing from source identity")
        need("INIT_REASON_PATCH_0029_SHA256=265e25c861f17823113889e340a12321968a26e7d6023455c7aa28b473ce17aa" in source_identity,
             "RUN128 patch 0029 hash missing from source identity")
        need("SCANFIX_NEGATIVE_CONTROLS=10/10" in source_identity,
             "source identity does not show all scanfix negative controls")
        negative_controls = z.read("evidence/run128-provenance-negative-controls.log").decode(errors="replace")
        need("RUN128_PROVENANCE_NEGATIVE_CONTROLS=23/23 PASS" in negative_controls,
             "current-run provenance negative controls are not independently preserved 23/23")
        need("ISO_PKG_UPDATE_DECISION_MATRIX=4/4 PASS" in negative_controls,
             "ISO/PKG_UPDATE independence decision matrix evidence is missing")
        need(all(("NC%02d " % i) in negative_controls for i in range(1, 24)),
             "one or more current-run provenance negative-control cases are missing")
        provenance_manifest = json.loads(z.read(
            "evidence/run128-provenance-manifest.json").decode("utf-8"))
        expected_provenance = {
            "schema": "ax101.run128.provenance.v2",
            "status": "VERIFIED",
            "repository": "Cadiocto/WhateverXe-MiniBook-X-N150",
            "source_run_id": "46138157866",
            "source_run_number": 138,
            "source_job_id": "140957989888",
            "source_artifact_id": "15260823876",
            "source_artifact_sha256": "71c31398a9dca4f2a7e6070a50d890189424d61f1db556f1d33b0704515f161c",
            "source_branch": "ax101-r5-integration-validation",
            "source_commit": "b1996d04a057f4ec056c781c12f22fdcf217a827",
            "builder_commit": "25a7144f849eec4c6c31303b41dfd2593ef59cfd",
            "postbuild_original_git_blob": "557c8e0217e5dc69612022d5b1e6c57cb13ca6ec",
            "postbuild_modified_sha256": "f014902780cae2a5c00f3309ed728c802cc664257d7a025e28432bcc000e4c26",
            "iso_url": "https://dlc.openindiana.org/isos/hipster/20261030/OI-hipster-text-20261030.iso",
            "iso_expected_sha256": "c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a",
            "target_kernel": "illumos-c893fd03ad",
            "target_kernel_probe_source": "run106-support/install-tools.sh",
            "target_kernel_probe_source_git_blob": "5ff4160328cd38641c07d389b9412c01465e869e",
            "target_kernel_probe_script_executes_uname_v": True,
        }
        for key, value in expected_provenance.items():
            need(provenance_manifest.get(key) == value,
                 "current-run provenance manifest mismatch: " + key)
        iso_meta = provenance_manifest.get("iso_provenance", {})
        for key, value in {
            "status": "VERIFIED_FROM_CURRENT_RUN_IMMUTABLE_LOG",
            "url": "https://dlc.openindiana.org/isos/hipster/20261030/OI-hipster-text-20261030.iso",
            "expected_sha256": "c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a",
            "actual_sha256": "c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a",
            "checksum_command": 'echo "$EXPECTED_SHA256  build/openindiana.iso.download" | sha256sum -c -',
            "checksum_stdout": "build/openindiana.iso.download: OK",
            "checksum_exit_code": 0,
            "checksum_exit_code_basis": "sha256sum -c emitted OK under host_beforeBuild set -Eeuo pipefail; the script places mv immediately after the checksum command, and subsequent builder setup output plus native-build success confirms continuation",
            "actual_sha256_basis": "sha256sum -c compared the downloaded file against the pinned expected digest and emitted OK; the command does not print the digest value",
            "checksum_stderr_capture": "NOT_SEPARATELY_CAPTURED_IN_IMMUTABLE_GITHUB_JOB_LOG",
            "source_job_log_sha256": provenance_manifest.get("source_job_log_sha256"),
        }.items():
            need(iso_meta.get(key) == value,
                 "nested ISO provenance manifest mismatch: " + key)
        need("PKG_UPDATE" not in json.dumps(iso_meta),
             "ISO provenance metadata is coupled to the PKG_UPDATE decision")
        pkg_meta = provenance_manifest.get("pkg_update_decision", {})
        for key, value in {
            "decision": "SKIPPED",
            "reason": "Preserve the verified OpenIndiana target kernel illumos-c893fd03ad; do not mutate the guest with pkg update.",
            "declaration_observed": True,
            "runtime_marker_observed": True,
            "modified_postbuild_contains_pkg_update": False,
            "evidence_file": "pkg-update-decision.txt",
        }.items():
            need(pkg_meta.get(key) == value,
                 "separate PKG_UPDATE decision manifest mismatch: " + key)
        original_job_log = z.read("evidence/original-run128-job.log")
        source_artifact_zip = z.read("evidence/source-artifact.zip")
        need(sha(original_job_log) == provenance_manifest.get("source_job_log_sha256"),
             "immutable source job-log SHA-256 does not match provenance manifest")
        source_job_log_archive = z.read("evidence/source-job-logs.zip")
        need(sha(source_job_log_archive) == provenance_manifest.get("source_job_log_archive_sha256"),
             "immutable source job-log archive SHA-256 does not match provenance manifest")
        with zipfile.ZipFile(io.BytesIO(source_job_log_archive), "r") as log_archive:
            need(log_archive.testzip() is None, "immutable source workflow-log archive has a CRC failure")
            log_members = [item for item in log_archive.infolist() if not item.is_dir()]
            matching_log_members = [item for item in log_members
                                    if log_archive.read(item) == original_job_log]
            need(len(matching_log_members) == 1,
                 "exactly one workflow-log member must byte-match the selected RUN138 build job log")
            need(matching_log_members[0].filename ==
                 provenance_manifest.get("source_job_log_archive_member"),
                 "selected RUN138 source log archive member path differs from provenance manifest")
        need(sha(source_artifact_zip) == provenance_manifest.get("source_artifact_sha256"),
             "immutable current-run source artifact SHA-256 does not match provenance manifest")
        workflow_run_meta = json.loads(z.read("evidence/source-workflow-run.json").decode("utf-8"))
        artifact_meta = json.loads(z.read("evidence/source-artifact-metadata.json").decode("utf-8"))
        jobs_meta = json.loads(z.read("evidence/source-jobs-metadata.json").decode("utf-8"))
        need(str(workflow_run_meta.get("id")) == "46138157866" and
             str(workflow_run_meta.get("run_number")) == "138" and
             workflow_run_meta.get("repository", {}).get("full_name") ==
             "Cadiocto/WhateverXe-MiniBook-X-N150" and
             workflow_run_meta.get("head_sha") == "b1996d04a057f4ec056c781c12f22fdcf217a827" and
             workflow_run_meta.get("head_branch") == "ax101-r5-integration-validation" and
             workflow_run_meta.get("status") == "completed" and
             workflow_run_meta.get("conclusion") == "failure",
             "immutable GitHub workflow-run metadata mismatch")
        need(str(artifact_meta.get("id")) == "15260823876" and
             artifact_meta.get("name") == "AX101-OpenIndiana-RUN128-46138157866" and
             artifact_meta.get("expired") is False and
             artifact_meta.get("digest") == "sha256:71c31398a9dca4f2a7e6070a50d890189424d61f1db556f1d33b0704515f161c" and
             str((artifact_meta.get("workflow_run") or {}).get("id")) == "46138157866" and
             (artifact_meta.get("workflow_run") or {}).get("head_sha") == "b1996d04a057f4ec056c781c12f22fdcf217a827" and
             (artifact_meta.get("workflow_run") or {}).get("head_branch") == "ax101-r5-integration-validation",
             "immutable GitHub artifact metadata mismatch")
        jobs = jobs_meta.get("jobs", [])
        source_job = next((item for item in jobs if str(item.get("id")) == "140957989888"), None)
        need(source_job is not None and source_job.get("name") == "build-iwx" and
             str(source_job.get("run_id")) == "46138157866" and
             source_job.get("head_sha") == "b1996d04a057f4ec056c781c12f22fdcf217a827" and
             source_job.get("head_branch") == "ax101-r5-integration-validation" and
             source_job.get("status") == "completed" and
             source_job.get("conclusion") == "failure",
             "immutable GitHub source-job metadata missing or mismatched")
        source_steps = source_job.get("steps", [])
        native_step = next((x for x in source_steps
                            if x.get("name") == "Run the single exact October 30 OpenIndiana guest build"), None)
        package_step = next((x for x in source_steps
                             if x.get("name") == "Capture target guest evidence and package RUN128"), None)
        need(native_step is not None and native_step.get("conclusion") == "success",
             "immutable GitHub metadata does not show native guest build PASS")
        need(package_step is not None and package_step.get("conclusion") == "failure",
             "immutable GitHub metadata does not show the observed RUN128 packaging failure")
        evidence_map = provenance_manifest.get("evidence_files", {})
        for name, expected_hash in evidence_map.items():
            member = "evidence/" + name
            need(member in entries, "manifest evidence file missing: " + member)
            need(sha(z.read(member)) == expected_hash,
                 "manifest evidence file SHA-256 mismatch: " + member)
        postbuild_proof = z.read("evidence/postbuild-provenance-verified.txt").decode(errors="replace")
        iso_proof = z.read("evidence/iso-provenance-verified.txt").decode(errors="replace")
        kernel_proof = z.read("evidence/target-kernel-provenance-verified.txt").decode(errors="replace")
        pkg_decision_proof = z.read("evidence/pkg-update-decision.txt").decode(errors="replace")
        for marker in ("PROVENANCE_STATUS=VERIFIED", "RUN_ID=46138157866",
                       "SOURCE_COMMIT=b1996d04a057f4ec056c781c12f22fdcf217a827",
                       "POSTBUILD_HOOK_INVOKED=PASS", "POSTBUILD_HOOK_EXECUTED=PASS",
                       "POSTBUILD_ORIGINAL_GIT_BLOB=557c8e0217e5dc69612022d5b1e6c57cb13ca6ec",
                       "POSTBUILD_MODIFIED_SHA256=f014902780cae2a5c00f3309ed728c802cc664257d7a025e28432bcc000e4c26"):
            need(marker in postbuild_proof, "current-run postBuild proof marker missing: " + marker)
        need("PKG_UPDATE=" not in postbuild_proof,
             "postBuild proof must not carry the independent PKG_UPDATE decision")
        for marker in ("ISO_PROVENANCE_STATUS=VERIFIED_FROM_CURRENT_RUN_IMMUTABLE_LOG",
                       "RUN_ID=46138157866", "OPENINDIANA_ISO_URL=https://dlc.openindiana.org/isos/hipster/20261030/OI-hipster-text-20261030.iso",
                       "OPENINDIANA_ISO_SHA256=c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a",
                       "ISO_CHECKSUM_STDOUT=build/openindiana.iso.download: OK",
                       "ISO_ACTUAL_SHA256=c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a",
                       "ISO_ACTUAL_SHA256_BASIS=sha256sum -c compared the downloaded file against the pinned expected digest and emitted OK; the command does not print the digest value",
                       "ISO_CHECKSUM_EXIT_CODE=0 (inferred from OK + strict-shell continuation; not separately printed)",
                       "ISO_CHECKSUM_EXIT_CODE_BASIS=sha256sum -c emitted OK under host_beforeBuild set -Eeuo pipefail; the script places mv immediately after the checksum command, and subsequent builder setup output plus native-build success confirms continuation",
                       "ISO_CHECKSUM_STDERR_CAPTURE=NOT_SEPARATELY_CAPTURED_IN_IMMUTABLE_GITHUB_JOB_LOG",
                       "OPENINDIANA_ISO_VERIFICATION=PASS_FROM_TIMESTAMPED_SOURCE_JOB_LOG"):
            need(marker in iso_proof, "current-run ISO proof marker missing: " + marker)
        need("PKG_UPDATE=" not in iso_proof,
             "ISO proof must not carry the independent PKG_UPDATE decision")
        for marker in ("PKG_UPDATE_DECISION=SKIPPED",
                       "SOURCE_RUN_ID=46138157866",
                       "SOURCE_COMMIT=b1996d04a057f4ec056c781c12f22fdcf217a827",
                       "TARGET_KERNEL=illumos-c893fd03ad",
                       "POSTBUILD_RUNTIME_MARKER=RUN106: pkg update intentionally skipped to preserve the verified October 30 kernel",
                       "PKG_UPDATE_COMMAND_IN_MODIFIED_POSTBUILD=ABSENT"):
            need(marker in pkg_decision_proof,
                 "independent PKG_UPDATE decision proof marker missing: " + marker)
        for marker in ("TARGET_KERNEL_PROVENANCE=VERIFIED", "RUN_ID=46138157866",
                       "TARGET_KERNEL=illumos-c893fd03ad", "KERNEL_MATCH=PASS",
                       "GUEST_KERNEL_PROBE_SOURCE=run106-support/install-tools.sh",
                       "GUEST_KERNEL_PROBE_SOURCE_GIT_BLOB=5ff4160328cd38641c07d389b9412c01465e869e"):
            need(marker in kernel_proof, "current-run kernel proof marker missing: " + marker)
        kernel_probe_source = z.read("evidence/guest-kernel-preflight-source.sh")
        kernel_probe_blob = hashlib.sha1(
            b"blob " + str(len(kernel_probe_source)).encode("ascii") + bytes([0]) +
            kernel_probe_source).hexdigest()
        need(kernel_probe_blob == "5ff4160328cd38641c07d389b9412c01465e869e",
             "exact source-commit guest uname probe Git blob mismatch")
        need(b"uname -v" in kernel_probe_source and b"uname -a" in kernel_probe_source,
             "included guest kernel probe does not run uname -v and uname -a")
        original_postbuild = z.read("evidence/vm_postBuild.original.sh")
        modified_postbuild = z.read("evidence/vm_postBuild.modified.sh")
        original_blob = hashlib.sha1(b"blob " + str(len(original_postbuild)).encode() +
                                     b"\0" + original_postbuild).hexdigest()
        need(original_blob == "557c8e0217e5dc69612022d5b1e6c57cb13ca6ec",
             "pinned original postBuild Git blob identity mismatch")
        need(sha(modified_postbuild) == "f014902780cae2a5c00f3309ed728c802cc664257d7a025e28432bcc000e4c26",
             "modified postBuild SHA-256 mismatch")
        old_postbuild = bytes([10]) + b"pkg update" + bytes([10])
        new_postbuild = (bytes([10]) +
                         b"echo 'RUN106: pkg update intentionally skipped to preserve the verified October 30 kernel'" +
                         bytes([10]))
        need(original_postbuild.count(old_postbuild) == 1 and
             modified_postbuild == original_postbuild.replace(old_postbuild, new_postbuild, 1),
             "modified postBuild is not the exact reviewed pinned-source transformation")
        log_text = original_job_log.decode("utf-8", errors="replace")
        for marker in ('echo "$EXPECTED_SHA256  build/openindiana.iso.download" | sha256sum -c -',
                       "build/openindiana.iso.download: OK",
                       "hooks/vm_postBuild.sh",
                       "RUN106: pkg update intentionally skipped to preserve the verified October 30 kernel",
                       "OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad"):
            need(marker in log_text, "immutable source job log missing provenance event: " + marker)
        event_needles = (
            'curl -fL --retry 4 --retry-delay 3 "$ISO_URL" -o build/openindiana.iso.download',
            'echo "$EXPECTED_SHA256  build/openindiana.iso.download" | sha256sum -c -',
            "build/openindiana.iso.download: OK", "hooks/vm_postBuild.sh",
            "RUN106: pkg update intentionally skipped to preserve the verified October 30 kernel",
        )
        event_positions = []
        for needle in event_needles:
            positions = [i for i, line in enumerate(log_text.splitlines())
                         if re.match(r"^\d{4}-\d\d-\d\dT[^ ]+Z ", line) and needle in line]
            need(bool(positions), "timestamped source log event missing: " + needle)
            event_positions.append(positions[0])
        need(event_positions == sorted(event_positions),
             "timestamped ISO and postBuild source-log events are out of order")
        install_script = z.read("install-manual.sh").decode("utf-8", errors="strict")
        register_script = z.read("register-driver.sh").decode("utf-8", errors="strict")
        rollback_script = z.read("rollback.sh").decode("utf-8", errors="strict")
        bundle_verify_script = z.read("verify-bundle.sh").decode("utf-8", errors="strict")
        operational_shell = {
            "install-manual.sh": install_script,
            "register-driver.sh": register_script,
            "rollback.sh": rollback_script,
            "verify-bundle.sh": bundle_verify_script,
        }
        for filename, script_text in operational_shell.items():
            need("/var/adm/ax101-run106.state" not in script_text and
                 "/var/adm/ax101-run106-backup-" not in script_text,
                 filename + " still uses the conflicting historical RUN106 install state")
            syntax = subprocess.run(
                ["sh", "-n"], input=script_text, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
            need(syntax.returncode == 0,
                 filename + " shell syntax failed: " + syntax.stderr.strip())
        need('/var/adm/ax101-run128.state' in install_script and
             '/var/adm/ax101-run128-backup-' in install_script,
             "RUN128 installer does not create a RUN128-specific state and backup")
        need('/etc/name_to_major' in install_script and
             'modinfo -c' in install_script and
             'ERROR: iwx is already registered' in install_script and
             'ERROR: iwx is currently loaded' in install_script,
             "RUN128 installer does not fail closed when an earlier iwx is registered or loaded")
        need('/var/adm/ax101-run128.state' in register_script and
             'REGISTERED=NO' in register_script and
             'REGISTERED=YES' in register_script,
             "RUN128 registration script is not bound to the RUN128 install state")
        need('rem_drv iwx' in register_script,
             "RUN128 registration script lacks partial-registration rollback")
        need('/var/adm/ax101-run128.state' in rollback_script and
             '/var/adm/ax101-run128-backup-' in rollback_script,
             "RUN128 rollback does not use the RUN128 state and backup namespace")
        need('AX101_RUN128_BUNDLE_VERIFY=PASS' in bundle_verify_script and
             'AX101_RUN106_BUNDLE_VERIFY=PASS' not in bundle_verify_script,
             "offline bundle verifier does not identify the RUN128 package")
        module = z.read("payload/iwx")
        firmware = z.read("payload/iwx-so-a0-hr-b0-77")
        provenance = z.read("build-provenance.txt").decode()
        module_hash_marker = next((x.split("=", 1)[1] for x in provenance.splitlines()
                                   if x.startswith("MODULE_SHA256=")), None)
        need(module_hash_marker is not None and sha(module) == module_hash_marker,
             "module SHA-256 does not match build provenance")
        need(sha(firmware) == EXPECTED_FIRMWARE, "firmware SHA-256 mismatch")
        scan_log = z.read("evidence/scan-regression-final.log").decode(errors="replace")
        need("Ran 35 tests" in scan_log and "OK" in scan_log,
             "scan regression result is not 35/35 PASS")
        need("SCANFIX_REGRESSION_TESTS=35/35" in provenance,
             "scan regression result missing from provenance")
        need("SCANFIX_NEGATIVE_CONTROLS=10/10" in provenance,
             "scanfix negative controls missing from provenance")
        scan_negative = z.read("evidence/scanfix-negative-controls.log").decode(errors="replace")
        scan_negative_names = [line for line in scan_negative.splitlines()
                               if line.startswith("test_nc")]
        need("SCAN_NEGATIVE_CONTROLS=10/10" in scan_negative and
             "EXIT_CODE=0" in scan_negative and len(scan_negative_names) == 10,
             "scan negative controls not independently verified 10/10")
        need(module[:4] == b"\x7fELF" and module[4] == 2 and module[5] == 1,
             "module is not ELF64 little-endian")
        need(int.from_bytes(module[18:20], "little") == 62,
             "module is not EM_X86_64")
        rollback = z.read("rollback.sh").decode()
        need("print $1; exit" in rollback,
             "rollback does not select the actual module ID from modinfo column 1")
        need("print $2; exit" not in rollback,
             "rollback incorrectly uses modinfo Loadcnt as module ID")
        operational_scripts = {
            "verify-bundle.sh", "preflight.sh", "install-manual.sh",
            "register-driver.sh", "diagnose-ax101.sh", "rollback.sh",
            "connect-wifi.py", "physical-ax101-validation.sh"
        }
        for name, zi in entries.items():
            mode = (zi.external_attr >> 16) & 0o777
            if name in operational_scripts:
                need(bool(mode & stat.S_IXUSR), "executable bit missing: " + name)
        p = provenance
        need(any(x in p for x in ("ELF_TEXTREL_PRESENT=YES", "ELF_TEXTREL_PRESENT=NO")),
             "ELF_TEXTREL inspection result is missing")
        for marker in (
            "OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad",
            "TARGET_LAPTOP_KERNEL=illumos-c893fd03ad",
            "KERNEL_MATCH=PASS",
            "FIRMWARE_API=77",
            "PKG_UPDATE_DECISION=SKIPPED",
            "CURRENT_RUN_PROVENANCE=VERIFIED",
            "CURRENT_SOURCE_ARTIFACT_ID=15260823876",
            "GITHUB_ACTIONS_RUN_NUMBER=138",
            "PHYSICAL_PCI_ATTACH=USER_REPORTED_VERIFIED",
            "PHYSICAL_SCAN_DISCOVERY=NOT_YET_VERIFIED",
        ):
            need(marker in p, "build provenance missing: " + marker)
    print("ZIP_CRC=PASS")
    print("SHA256SUMS=PASS")
    print("FILE_MODES=PASS")
    print("MODULE_SHA256=PASS")
    print("FIRMWARE_SHA256=PASS")
    print("ELF_FORMAT=PASS")
    print("KERNEL_PROVENANCE=PASS")
    print("ROLLBACK_SCRIPT_INCLUDED=PASS")
    print("PHYSICAL_VALIDATION_SCRIPT=PASS")
    print("SCANFIX_SOURCE_AND_TESTS=PASS")
    print("SCANFIX_REGRESSION=35/35 PASS")
    print("OFFLINE_BUNDLE_VERIFY=PASS")

if __name__ == "__main__":
    main()
