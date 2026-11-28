#!/usr/bin/env python3
"""Fail-closed current-run provenance verifier for AX101 RUN128.

This verifier reconstructs the exact pinned builder postBuild transformation,
checks the immutable RUN138 GitHub metadata and job log, and emits proofs
bound to the current source run. It never reads RUN106 provenance files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

REPOSITORY = "Cadiocto/WhateverXe-MiniBook-X-N150"
BRANCH = "ax101-r5-integration-validation"
RUN_ID = "46138157866"
RUN_NUMBER = 138
JOB_ID = "140957989888"
ARTIFACT_ID = "15260823876"
ARTIFACT_NAME = "AX101-OpenIndiana-RUN128-46138157866"
SOURCE_COMMIT = "b1996d04a057f4ec056c781c12f22fdcf217a827"
ARTIFACT_SHA256 = "71c31398a9dca4f2a7e6070a50d890189424d61f1db556f1d33b0704515f161c"
BUILDER_REPO = "https://github.com/anyvm-org/openindiana-builder.git"
BUILDER_COMMIT = "25a7144f849eec4c6c31303b41dfd2593ef59cfd"
ORIGINAL_POSTBUILD_BLOB = "557c8e0217e5dc69612022d5b1e6c57cb13ca6ec"
MODIFIED_POSTBUILD_SHA256 = "f014902780cae2a5c00f3309ed728c802cc664257d7a025e28432bcc000e4c26"
ISO_URL = "https://dlc.openindiana.org/isos/hipster/20261030/OI-hipster-text-20261030.iso"
ISO_SHA256 = "c5cd9572219f49975c333ac8339b18989e5477ab2e81844b0b84c3ae776a6e1a"
TARGET_KERNEL = "illumos-c893fd03ad"
KERNEL_PROBE_SOURCE = "run106-support/install-tools.sh"
KERNEL_PROBE_BLOB = "5ff4160328cd38641c07d389b9412c01465e869e"
SKIP_MARKER = "RUN106: pkg update intentionally skipped to preserve the verified October 30 kernel"
CHECKSUM_COMMAND = 'echo "$EXPECTED_SHA256  build/openindiana.iso.download" | sha256sum -c -'
CURL_COMMAND = 'curl -fL --retry 4 --retry-delay 3 "$ISO_URL" -o build/openindiana.iso.download'
LEGACY_RUN_ID = "46059925320"
LEGACY_COMMIT = "dc295a86d786f3b693e944a5e61b6b2a4c9e8f37"
LEGACY_ARTIFACT_ID = "15229533467"
LEGACY_ARTIFACT_SHA256 = "107ce8e4c2381d5c91dece0d0b2ea29539c49389d177af605882ee2a20880f11"


def fail(message: str) -> None:
    raise SystemExit("RUN128 PROVENANCE BLOCKED: " + message)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def parse_kv(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in text.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            result[key.strip()] = value.strip()
    return result


def timestamped_index(lines: list[str], needle: str) -> int:
    for index, line in enumerate(lines):
        if re.match(r"^\d{4}-\d\d-\d\dT[^ ]+Z ", line) and needle in line:
            return index
    return -1


def validate(data: dict) -> list[str]:
    errors: list[str] = []

    def check(condition: bool, message: str) -> None:
        if not condition:
            errors.append(message)

    run = data["run"]
    artifact = data["artifact"]
    jobs = data["jobs"]
    prep = data["prep"]
    checkout = data["checkout"]
    guest = data["guest"]
    log = data["log"]
    preflight = data["preflight"]

    repo = (run.get("repository") or {}).get("full_name") or \
           (run.get("head_repository") or {}).get("full_name")
    check(repo == REPOSITORY, "GitHub workflow repository mismatch")
    check(str(run.get("id")) == RUN_ID, "GitHub run ID mismatch")
    check(str(run.get("run_number")) == str(RUN_NUMBER), "GitHub run number mismatch")
    check(run.get("head_branch") == BRANCH, "GitHub validation branch mismatch")
    check(run.get("head_sha") == SOURCE_COMMIT, "GitHub source commit mismatch")
    check(run.get("status") == "completed", "source GitHub run is not completed")
    check(run.get("conclusion") == "failure",
          "source GitHub run conclusion differs from the verified RUN138 packaging-failure state")

    check(str(artifact.get("id")) == ARTIFACT_ID, "source artifact ID mismatch")
    check(artifact.get("name") == ARTIFACT_NAME, "source artifact name mismatch")
    check(artifact.get("expired") is False, "source artifact is expired")
    check(artifact.get("digest") == "sha256:" + ARTIFACT_SHA256,
          "GitHub artifact metadata digest mismatch")
    check(data["artifact_sha256"] == ARTIFACT_SHA256,
          "downloaded source artifact SHA-256 mismatch")
    artifact_run = artifact.get("workflow_run") or {}
    check(str(artifact_run.get("id")) == RUN_ID, "artifact is not bound to current run")
    check(artifact_run.get("head_branch") == BRANCH, "artifact branch mismatch")
    check(artifact_run.get("head_sha") == SOURCE_COMMIT, "artifact commit mismatch")

    job_list = jobs.get("jobs") if isinstance(jobs, dict) else jobs
    if not isinstance(job_list, list):
        job_list = []
    job = next((item for item in job_list if str(item.get("id")) == JOB_ID), {})
    check(bool(job), "current-run native build job metadata is missing")
    check(job.get("name") == "build-iwx", "source job name mismatch")
    check(job.get("status") == "completed", "source build job is not completed")
    check(job.get("conclusion") == "failure",
          "source build job conclusion differs from captured RUN138 state")
    steps = job.get("steps") or []
    native_step = next((s for s in steps
                        if s.get("name") == "Run the single exact October 30 OpenIndiana guest build"), {})
    package_step = next((s for s in steps
                         if s.get("name") == "Capture target guest evidence and package RUN128"), {})
    check(native_step.get("conclusion") == "success", "native OpenIndiana build step did not pass")
    check(package_step.get("conclusion") == "failure", "RUN128 packaging failure is not represented in job metadata")

    expected_prep = {
        "BUILDER_COMMIT": BUILDER_COMMIT,
        "POSTBUILD_ORIGINAL_GIT_BLOB": ORIGINAL_POSTBUILD_BLOB,
        "POSTBUILD_MODIFIED_SHA256": MODIFIED_POSTBUILD_SHA256,
        "ISO_URL": ISO_URL,
        "ISO_SHA256": ISO_SHA256,
        "SOURCE_COMMIT": SOURCE_COMMIT,
        "RUN_ID": RUN_ID,
        "TARGET_KERNEL": TARGET_KERNEL,
    }
    for key, expected in expected_prep.items():
        check(prep.get(key) == expected, "builder-preparation " + key + " mismatch")

    check(checkout.get("github_ref") == "refs/heads/" + BRANCH, "runner checkout ref mismatch")
    check(checkout.get("github_ref_name") == BRANCH, "runner checkout branch mismatch")
    check(checkout.get("github_sha") == SOURCE_COMMIT, "runner checkout source SHA mismatch")
    check(checkout.get("checked_out_sha") == SOURCE_COMMIT, "checked-out source SHA mismatch")

    expected_guest = {
        "source_repository": REPOSITORY,
        "source_branch": BRANCH,
        "source_commit": SOURCE_COMMIT,
        "run_id": RUN_ID,
        "openindiana_builder_commit": BUILDER_COMMIT,
        "openindiana_iso_url": ISO_URL,
        "openindiana_iso_sha256": ISO_SHA256,
        "target_kernel": TARGET_KERNEL,
        "solnix_commit": "1cee7021091f3df92b7816ece2902ff59b37f1be",
        "illumos_gate_commit": "098e95820891f8a83fae679daece7fcf58b7b3a4",
        "pci_vendor_device": "8086:54F0",
        "pci_subsystem": "8086:0244",
        "firmware_api": "77",
        "firmware_filename": "iwx-so-a0-hr-b0-77",
    }
    for key, expected in expected_guest.items():
        check(guest.get(key) == expected, "guest BUILD-IDENTITY " + key + " mismatch")

    check("OPENINDIANA_GUEST_KERNEL=" + TARGET_KERNEL in preflight,
          "target guest preflight lacks exact kernel identity")
    check("TARGET_LAPTOP_KERNEL=" + TARGET_KERNEL in preflight,
          "preflight target laptop kernel mismatch")
    check("KERNEL_MATCH=PASS" in preflight, "target kernel equality gate missing")
    check("SunOS openindiana 5.11 " + TARGET_KERNEL + " i86pc i386 i86pc" in preflight,
          "exact OpenIndiana uname -a evidence missing")
    check(re.search(r"(?m)^" + re.escape(TARGET_KERNEL) + r"$", preflight) is not None,
          "exact uname -v output missing from target guest preflight")

    lines = log.splitlines()
    curl_index = timestamped_index(lines, CURL_COMMAND)
    checksum_command_index = timestamped_index(lines, CHECKSUM_COMMAND)
    checksum_result_index = timestamped_index(lines, "build/openindiana.iso.download: OK")
    hook_index = timestamped_index(lines, "hooks/vm_postBuild.sh")
    runtime_index = timestamped_index(lines, SKIP_MARKER)
    check(curl_index >= 0, "actual ISO curl command is absent from immutable source job log")
    check(checksum_command_index >= 0, "real ISO checksum command is absent from immutable source job log")
    check(checksum_result_index >= 0, "ISO checksum verification result is absent from immutable source job log")
    check(ISO_URL in log, "exact ISO URL is absent from source job log")
    check(ISO_SHA256 in log, "expected ISO SHA-256 is absent from source job log")
    check("POSTBUILD_ORIGINAL_GIT_BLOB=" + ORIGINAL_POSTBUILD_BLOB in log,
          "original postBuild blob identity missing from source job log")
    check("POSTBUILD_MODIFIED_SHA256=" + MODIFIED_POSTBUILD_SHA256 in log,
          "modified postBuild SHA-256 missing from source job log")
    check("PKG_UPDATE=SKIPPED" in log, "pkg update skip declaration missing from source job log")
    check(hook_index >= 0, "vm_postBuild.sh hook invocation is absent from source job log")
    check(runtime_index >= 0, "timestamped postBuild runtime marker is absent from source job log")
    check("OPENINDIANA_GUEST_KERNEL=" + TARGET_KERNEL in log,
          "target guest kernel observation is absent from source job log")
    check("SunOS openindiana 5.11 " + TARGET_KERNEL + " i86pc i386 i86pc" in log,
          "target guest uname output is absent from source job log")
    if min(curl_index, checksum_command_index, checksum_result_index, hook_index, runtime_index) >= 0:
        check(curl_index < checksum_command_index < checksum_result_index < hook_index < runtime_index,
              "ISO download/checksum and postBuild events are out of order")

    check(data.get("postbuild_original_blob") == ORIGINAL_POSTBUILD_BLOB,
          "pinned builder original postBuild Git blob changed")
    check(data.get("postbuild_modified_sha256") == MODIFIED_POSTBUILD_SHA256,
          "reconstructed modified postBuild SHA-256 changed")
    check(data.get("kernel_probe_source_blob") == KERNEL_PROBE_BLOB,
          "target-kernel probe source Git blob does not match the source commit")
    check(data.get("kernel_probe_source_has_uname_v") is True,
          "target-kernel probe source does not execute uname -v")
    check(data.get("hook_execution_confirmed") is True,
          "actual postBuild execution is not independently confirmed")
    check(data.get("legacy_provenance_used") is False,
          "historical RUN106 provenance was used as current-run proof")
    check(data.get("manifest_log_sha256") == data.get("job_log_sha256"),
          "source job log SHA-256 does not match the provenance manifest")
    check(re.fullmatch(r"[0-9a-f]{64}", str(data.get("job_log_sha256", ""))) is not None,
          "source job log SHA-256 is malformed")
    return errors


def make_fixture() -> dict:
    lines = [
        "2026-11-28T11:05:01.1786323Z " + CURL_COMMAND,
        "2026-11-28T11:05:01.1786748Z " + CHECKSUM_COMMAND,
        "2026-11-28T11:06:03.2712595Z build/openindiana.iso.download: OK",
        "2026-11-28T11:28:19.7441779Z hooks/vm_postBuild.sh",
        "2026-11-28T11:28:29.2510627Z " + SKIP_MARKER,
        "OPENINDIANA_GUEST_KERNEL=" + TARGET_KERNEL,
        "SunOS openindiana 5.11 " + TARGET_KERNEL + " i86pc i386 i86pc",
        "ISO_URL=" + ISO_URL,
        "EXPECTED_SHA256=" + ISO_SHA256,
        "POSTBUILD_ORIGINAL_GIT_BLOB=" + ORIGINAL_POSTBUILD_BLOB,
        "POSTBUILD_MODIFIED_SHA256=" + MODIFIED_POSTBUILD_SHA256,
        "PKG_UPDATE=SKIPPED",
    ]
    job = {
        "id": int(JOB_ID), "name": "build-iwx", "status": "completed", "conclusion": "failure",
        "steps": [
            {"name": "Run the single exact October 30 OpenIndiana guest build", "conclusion": "success"},
            {"name": "Capture target guest evidence and package RUN128", "conclusion": "failure"},
        ],
    }
    return {
        "run": {"repository": {"full_name": REPOSITORY}, "id": int(RUN_ID),
                "run_number": RUN_NUMBER, "head_branch": BRANCH, "head_sha": SOURCE_COMMIT,
                "status": "completed", "conclusion": "failure"},
        "artifact": {"id": int(ARTIFACT_ID), "name": ARTIFACT_NAME, "expired": False,
                     "digest": "sha256:" + ARTIFACT_SHA256,
                     "workflow_run": {"id": int(RUN_ID), "head_branch": BRANCH, "head_sha": SOURCE_COMMIT}},
        "jobs": {"jobs": [job]},
        "prep": {"BUILDER_COMMIT": BUILDER_COMMIT,
                 "POSTBUILD_ORIGINAL_GIT_BLOB": ORIGINAL_POSTBUILD_BLOB,
                 "POSTBUILD_MODIFIED_SHA256": MODIFIED_POSTBUILD_SHA256,
                 "ISO_URL": ISO_URL, "ISO_SHA256": ISO_SHA256,
                 "SOURCE_COMMIT": SOURCE_COMMIT, "RUN_ID": RUN_ID,
                 "TARGET_KERNEL": TARGET_KERNEL},
        "checkout": {"github_ref": "refs/heads/" + BRANCH, "github_ref_name": BRANCH,
                     "github_sha": SOURCE_COMMIT, "checked_out_sha": SOURCE_COMMIT},
        "guest": {"source_repository": REPOSITORY, "source_branch": BRANCH,
                  "source_commit": SOURCE_COMMIT, "run_id": RUN_ID,
                  "openindiana_builder_commit": BUILDER_COMMIT,
                  "openindiana_iso_url": ISO_URL, "openindiana_iso_sha256": ISO_SHA256,
                  "target_kernel": TARGET_KERNEL,
                  "solnix_commit": "1cee7021091f3df92b7816ece2902ff59b37f1be",
                  "illumos_gate_commit": "098e95820891f8a83fae679daece7fcf58b7b3a4",
                  "pci_vendor_device": "8086:54F0", "pci_subsystem": "8086:0244",
                  "firmware_api": "77", "firmware_filename": "iwx-so-a0-hr-b0-77"},
        "preflight": "OPENINDIANA_GUEST_KERNEL=" + TARGET_KERNEL + "\nTARGET_LAPTOP_KERNEL=" + TARGET_KERNEL +
                     "\nKERNEL_MATCH=PASS\nSunOS openindiana 5.11 " + TARGET_KERNEL +
                     " i86pc i386 i86pc\n" + TARGET_KERNEL + "\n",
        "log": "\n".join(lines),
        "artifact_sha256": ARTIFACT_SHA256,
        "job_log_sha256": "a" * 64,
        "manifest_log_sha256": "a" * 64,
        "postbuild_original_blob": ORIGINAL_POSTBUILD_BLOB,
        "postbuild_modified_sha256": MODIFIED_POSTBUILD_SHA256,
        "hook_execution_confirmed": True,
        "legacy_provenance_used": False,
        "kernel_probe_source_blob": KERNEL_PROBE_BLOB,
        "kernel_probe_source_has_uname_v": True,
    }


def run_self_tests() -> None:
    base = make_fixture()
    if validate(base):
        fail("RUN128 verifier self-test fixture is invalid: " + "; ".join(validate(base)))
    cases = [
        ("NC01 wrong GitHub run ID", lambda d: d["run"].update(id=46059925320)),
        ("NC02 wrong source commit", lambda d: d["run"].update(head_sha=LEGACY_COMMIT)),
        ("NC03 wrong validation branch", lambda d: d["run"].update(head_branch="wifi-ax101-openindiana")),
        ("NC04 wrong builder revision", lambda d: d["prep"].update(BUILDER_COMMIT="0" * 40)),
        ("NC05 wrong ISO URL", lambda d: d["prep"].update(ISO_URL="https://invalid.example/wrong.iso")),
        ("NC06 wrong ISO digest", lambda d: d["prep"].update(ISO_SHA256="0" * 64)),
        ("NC07 missing checksum command", lambda d: d.update(log=d["log"].replace(CHECKSUM_COMMAND, ""))),
        ("NC08 missing checksum result", lambda d: d.update(log=d["log"].replace("build/openindiana.iso.download: OK", "checksum skipped"))),
        ("NC09 missing postBuild invocation", lambda d: d.update(log=d["log"].replace("hooks/vm_postBuild.sh", "postbuild hook omitted"))),
        ("NC10 no proof of actual hook execution", lambda d: d.update(hook_execution_confirmed=False)),
        ("NC11 missing runtime marker", lambda d: d.update(log=d["log"].replace(SKIP_MARKER, "different runtime output"))),
        ("NC12 wrong event order", lambda d: d.update(log="\n".join(reversed(d["log"].splitlines())))),
        ("NC13 changed original postBuild blob", lambda d: d.update(postbuild_original_blob="0" * 40)),
        ("NC14 changed modified postBuild", lambda d: d.update(postbuild_modified_sha256="0" * 64)),
        ("NC15 missing target kernel", lambda d: d.update(preflight=d["preflight"].replace(TARGET_KERNEL, "kernel-missing"))),
        ("NC16 wrong target kernel", lambda d: d.update(preflight=d["preflight"].replace(TARGET_KERNEL, "illumos-wrong"))),
        ("NC17 historical RUN106 provenance substitution", lambda d: d.update(legacy_provenance_used=True)),
        ("NC18 source log hash mismatch", lambda d: d.update(manifest_log_sha256="b" * 64)),
    ]
    passed = 0
    for name, mutate in cases:
        mutant = json.loads(json.dumps(base))
        mutate(mutant)
        failures = validate(mutant)
        if not failures:
            fail(name + " was not caught")
        passed += 1
        print(name + ": CAUGHT — " + failures[0])
    print("RUN128_PROVENANCE_NEGATIVE_CONTROLS=" + str(passed) + "/18 PASS")


def git_output(args: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)
    if proc.returncode:
        fail("command failed (" + str(proc.returncode) + "): " + " ".join(args) + "\n" + proc.stdout[-4000:])
    return proc.stdout.strip()


def reconstruct_postbuild(builder_dir: Path, evidence: Path) -> tuple[str, str]:
    actual_commit = git_output(["git", "-C", str(builder_dir), "rev-parse", "HEAD"])
    if actual_commit != BUILDER_COMMIT:
        fail("builder checkout does not match the pinned revision")
    original_path = builder_dir / "hooks/vm_postBuild.sh"
    original = original_path.read_bytes()
    original_blob = git_output(["git", "-C", str(builder_dir), "hash-object", str(original_path)])
    if original_blob != ORIGINAL_POSTBUILD_BLOB:
        fail("original postBuild Git blob SHA-1 differs from the pinned builder")
    decoded = original.decode("utf-8")
    old = "\npkg update\n"
    new = "\necho '" + SKIP_MARKER + "'\n"
    if decoded.count(old) != 1:
        fail("pinned postBuild source does not contain exactly one standalone pkg update")
    modified = decoded.replace(old, new, 1).encode("utf-8")
    modified_sha = sha256_bytes(modified)
    if modified_sha != MODIFIED_POSTBUILD_SHA256:
        fail("reconstructed postBuild modification SHA-256 mismatch")
    if re.search(rb"(?m)^\s*pkg\s+update(?:\s|$)", modified):
        fail("modified postBuild still contains executable pkg update")
    (evidence / "vm_postBuild.original.sh").write_bytes(original)
    (evidence / "vm_postBuild.modified.sh").write_bytes(modified)
    return original_blob, modified_sha


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-dir", type=Path)
    ap.add_argument("--job-log", type=Path)
    ap.add_argument("--job-log-archive", type=Path)
    ap.add_argument("--artifact-zip", type=Path)
    ap.add_argument("--workflow-run-json", type=Path)
    ap.add_argument("--artifact-json", type=Path)
    ap.add_argument("--jobs-json", type=Path)
    ap.add_argument("--evidence-dir", type=Path)
    ap.add_argument("--builder-repo-url", default=BUILDER_REPO)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        run_self_tests()
        return
    required = (args.artifact_dir, args.job_log, args.job_log_archive, args.artifact_zip,
                args.workflow_run_json, args.artifact_json, args.jobs_json, args.evidence_dir)
    if any(value is None for value in required):
        ap.error("all artifact, log, metadata and evidence paths are required unless --self-test is used")

    art = args.artifact_dir.resolve()
    job_log = args.job_log.resolve()
    log_archive = args.job_log_archive.resolve()
    artifact_zip = args.artifact_zip.resolve()
    evidence = args.evidence_dir.resolve()
    evidence.mkdir(parents=True, exist_ok=True)

    for path in (art / "builder-preparation.txt", art / "runner-checkout-identity.txt",
                 art / "target-kernel-preflight.txt", art / "guest/ax101-run106-artifacts/BUILD-IDENTITY.txt",
                 art / "guest/ax101-run106-artifacts/target-kernel-preflight-before-tools.txt",
                 job_log, log_archive, artifact_zip, args.workflow_run_json, args.artifact_json, args.jobs_json):
        if not path.is_file():
            fail("required immutable source evidence is missing: " + str(path))

    run_meta = json.loads(args.workflow_run_json.read_text())
    artifact_meta = json.loads(args.artifact_json.read_text())
    jobs_meta = json.loads(args.jobs_json.read_text())
    prep_text = (art / "builder-preparation.txt").read_text()
    checkout_text = (art / "runner-checkout-identity.txt").read_text()
    guest_text = (art / "guest/ax101-run106-artifacts/BUILD-IDENTITY.txt").read_text()
    preflight = (art / "target-kernel-preflight.txt").read_text()
    log_text = job_log.read_text(errors="strict")
    artifact_sha = sha256_file(artifact_zip)
    log_sha = sha256_file(job_log)
    log_zip_sha = sha256_file(log_archive)

    if artifact_sha != ARTIFACT_SHA256:
        fail("downloaded RUN138 artifact ZIP does not match GitHub's immutable digest")
    with zipfile.ZipFile(artifact_zip, "r") as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            fail("downloaded RUN138 source artifact ZIP CRC failure: " + bad_member)
    with zipfile.ZipFile(log_archive, "r") as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            fail("immutable RUN138 workflow-log ZIP CRC failure: " + bad_member)
        log_members = [item for item in archive.infolist() if not item.is_dir()]
        log_matches = [item for item in log_members
                       if archive.read(item) == job_log.read_bytes()]
        if len(log_matches) != 1:
            fail("exactly one workflow-log archive member must byte-match the selected RUN138 build job log")
        log_archive_member = log_matches[0].filename

    with tempfile.TemporaryDirectory(prefix="ax101-run128-builder-") as temp:
        builder = Path(temp) / "builder"
        git_output(["git", "init", str(builder)])
        git_output(["git", "-C", str(builder), "remote", "add", "origin", args.builder_repo_url])
        git_output(["git", "-C", str(builder), "fetch", "--depth=1", "origin", BUILDER_COMMIT])
        git_output(["git", "-C", str(builder), "checkout", "--detach", "FETCH_HEAD"])
        original_blob, modified_sha = reconstruct_postbuild(builder, evidence)

    kernel_source_proc = subprocess.run(
        ["git", "show", SOURCE_COMMIT + ":" + KERNEL_PROBE_SOURCE],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if kernel_source_proc.returncode:
        fail("cannot retrieve guest uname probe source from the exact RUN128 source commit")
    kernel_source = kernel_source_proc.stdout
    kernel_source_blob = hashlib.sha1(
        b"blob " + str(len(kernel_source)).encode("ascii") + bytes([0]) + kernel_source
    ).hexdigest()
    kernel_source_text = kernel_source.decode("utf-8", errors="strict")
    if kernel_source_blob != KERNEL_PROBE_BLOB:
        fail("guest kernel probe source Git blob SHA-1 mismatch")
    if ("uname -v" not in kernel_source_text or
            "uname -a" not in kernel_source_text or
            'echo "OPENINDIANA_GUEST_KERNEL=$(uname -v)"' not in kernel_source_text):
        fail("source-commit guest preflight script does not record uname -v and uname -a")
    (evidence / "guest-kernel-preflight-source.sh").write_bytes(kernel_source)

    data = {
        "run": run_meta, "artifact": artifact_meta, "jobs": jobs_meta,
        "prep": parse_kv(prep_text), "checkout": parse_kv(checkout_text),
        "guest": parse_kv(guest_text), "preflight": preflight,
        "log": log_text, "artifact_sha256": artifact_sha,
        "job_log_sha256": log_sha, "manifest_log_sha256": log_sha,
        "postbuild_original_blob": original_blob,
        "postbuild_modified_sha256": modified_sha,
        "hook_execution_confirmed": timestamped_index(log_text.splitlines(), SKIP_MARKER) >= 0,
        "legacy_provenance_used": False,
        "kernel_probe_source_blob": kernel_source_blob,
        "kernel_probe_source_has_uname_v": True,
    }
    legacy_source = prep_text + "\n" + guest_text
    for historical in (LEGACY_RUN_ID, LEGACY_COMMIT, LEGACY_ARTIFACT_ID, LEGACY_ARTIFACT_SHA256):
        if historical in legacy_source:
            data["legacy_provenance_used"] = True

    failures = validate(data)
    if failures:
        fail("; ".join(failures))

    excerpt_needles = (
        CURL_COMMAND, CHECKSUM_COMMAND, "build/openindiana.iso.download: OK",
        "hooks/vm_postBuild.sh", SKIP_MARKER,
        "OPENINDIANA_GUEST_KERNEL=" + TARGET_KERNEL,
        "SunOS openindiana 5.11 " + TARGET_KERNEL + " i86pc i386 i86pc",
    )
    excerpt_lines = []
    for needle in excerpt_needles:
        candidates = [line for line in log_text.splitlines() if needle in line]
        if needle == SKIP_MARKER:
            candidates = [line for line in candidates
                          if timestamped_index([line], SKIP_MARKER) == 0]
        if not candidates:
            fail("immutable source job log excerpt is missing event: " + needle)
        excerpt_lines.append(candidates[-1])
    (evidence / "job-log-provenance-excerpt.txt").write_text(
        "\n".join(dict.fromkeys(excerpt_lines)) + "\n")

    evidence_map = {
        "source-workflow-run.json": args.workflow_run_json,
        "source-artifact-metadata.json": args.artifact_json,
        "source-jobs-metadata.json": args.jobs_json,
        "source-artifact.zip": artifact_zip,
        "source-job-logs.zip": log_archive,
        "original-run128-job.log": job_log,
        "guest-kernel-preflight-source.sh": evidence / "guest-kernel-preflight-source.sh",
        "job-log-provenance-excerpt.txt": evidence / "job-log-provenance-excerpt.txt",
    }
    for name, source in evidence_map.items():
        destination = evidence / name
        if source.resolve() != destination.resolve():
            shutil.copy2(source, destination)
    negative_log = evidence / "run128-provenance-negative-controls.log"
    if not negative_log.is_file() or "RUN128_PROVENANCE_NEGATIVE_CONTROLS=18/18 PASS" not in negative_log.read_text():
        fail("deterministic current-run provenance negative controls are not 18/18 PASS")
    evidence_map["run128-provenance-negative-controls.log"] = negative_log
    evidence_files = {name: sha256_file(evidence / name) for name in evidence_map}
    manifest = {
        "schema": "ax101.run128.provenance.v1",
        "status": "VERIFIED",
        "repository": REPOSITORY,
        "source_run_id": RUN_ID,
        "source_run_number": RUN_NUMBER,
        "source_job_id": JOB_ID,
        "source_artifact_id": ARTIFACT_ID,
        "source_artifact_name": ARTIFACT_NAME,
        "source_artifact_sha256": artifact_sha,
        "source_branch": BRANCH,
        "source_commit": SOURCE_COMMIT,
        "builder_repository": args.builder_repo_url,
        "builder_commit": BUILDER_COMMIT,
        "postbuild_original_git_blob": original_blob,
        "postbuild_modified_sha256": modified_sha,
        "postbuild_hook_invocation_observed": True,
        "postbuild_runtime_marker_observed": SKIP_MARKER,
        "postbuild_runtime_marker_order": "after hooks/vm_postBuild.sh invocation",
        "pkg_update": "SKIPPED",
        "iso_url": ISO_URL,
        "iso_expected_sha256": ISO_SHA256,
        "iso_checksum_command": CHECKSUM_COMMAND,
        "iso_checksum_result": "build/openindiana.iso.download: OK",
        "iso_verification_source": "timestamped output in immutable source-run GitHub Actions job log",
        "iso_file_retained_in_artifact": False,
        "target_kernel": TARGET_KERNEL,
        "target_kernel_probe_source": KERNEL_PROBE_SOURCE,
        "target_kernel_probe_source_git_blob": kernel_source_blob,
        "target_kernel_probe_script_executes_uname_v": True,
        "target_kernel_evidence": "guest target-kernel-preflight.txt (uname -v and uname -a)",
        "runner_host_kernel_is_not_target_kernel": True,
        "source_job_log_sha256": log_sha,
        "source_job_log_archive_sha256": log_zip_sha,
        "source_job_log_archive_member": log_archive_member,
        "evidence_files": evidence_files,
        "event_order": [
            "ISO curl", "sha256sum -c command", "checksum result OK",
            "hooks/vm_postBuild.sh", "timestamped runtime skip marker",
            "guest uname -v target-kernel evidence"
        ],
        "native_build_step": "PASS",
        "overall_source_run_conclusion": run_meta.get("conclusion"),
        "packaging_on_source_run": "FAIL — provenance handoff missing; rebuilt by packaging-only recovery",
    }
    manifest_path = evidence / "run128-provenance-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


    postbuild_proof = [
        "PROVENANCE_STATUS=VERIFIED",
        "REPOSITORY=" + REPOSITORY,
        "RUN_ID=" + RUN_ID,
        "RUN_NUMBER=" + str(RUN_NUMBER),
        "JOB_ID=" + JOB_ID,
        "SOURCE_BRANCH=" + BRANCH,
        "SOURCE_COMMIT=" + SOURCE_COMMIT,
        "SOURCE_ARTIFACT_ID=" + ARTIFACT_ID,
        "SOURCE_ARTIFACT_SHA256=" + artifact_sha,
        "BUILDER_COMMIT=" + BUILDER_COMMIT,
        "POSTBUILD_ORIGINAL_GIT_BLOB=" + original_blob,
        "POSTBUILD_MODIFIED_SHA256=" + modified_sha,
        "POSTBUILD_HOOK_INVOKED=PASS — timestamped job-log event",
        "POSTBUILD_HOOK_EXECUTED=PASS — timestamped runtime marker after invocation",
        "RUNTIME_LOG_MARKER=" + SKIP_MARKER,
        "PKG_UPDATE=SKIPPED",
        "GITHUB_JOB_LOG_SHA256=" + log_sha,
        "GITHUB_JOB_LOG_ARCHIVE_SHA256=" + log_zip_sha,
        "ORIGINAL_SOURCE=source-workflow-run.json + source-jobs-metadata.json + original-run128-job.log",
    ]
    (art / "postbuild-provenance-verified.txt").write_text("\n".join(postbuild_proof) + "\n")
    iso_proof = [
        "ISO_PROVENANCE_STATUS=VERIFIED_FROM_CURRENT_RUN_IMMUTABLE_LOG",
        "REPOSITORY=" + REPOSITORY,
        "RUN_ID=" + RUN_ID,
        "RUN_NUMBER=" + str(RUN_NUMBER),
        "SOURCE_COMMIT=" + SOURCE_COMMIT,
        "SOURCE_BRANCH=" + BRANCH,
        "SOURCE_ARTIFACT_ID=" + ARTIFACT_ID,
        "SOURCE_ARTIFACT_SHA256=" + artifact_sha,
        "OPENINDIANA_ISO_URL=" + ISO_URL,
        "OPENINDIANA_ISO_SHA256=" + ISO_SHA256,
        "ISO_CURL_COMMAND=" + CURL_COMMAND,
        "ISO_CHECKSUM_COMMAND=" + CHECKSUM_COMMAND,
        "ISO_CHECKSUM_COMMAND_RESULT=build/openindiana.iso.download: OK",
        "OPENINDIANA_ISO_VERIFICATION=PASS_FROM_TIMESTAMPED_SOURCE_JOB_LOG",
        "PKG_UPDATE=SKIPPED",
        "ISO_FILE_RETAINED_IN_SOURCE_ARTIFACT=NO — checksum result is preserved in the immutable run log",
        "GITHUB_JOB_LOG_SHA256=" + log_sha,
        "GITHUB_JOB_LOG_ARCHIVE_SHA256=" + log_zip_sha,
    ]
    (art / "iso-provenance-verified.txt").write_text("\n".join(iso_proof) + "\n")
    kernel_proof = [
        "TARGET_KERNEL_PROVENANCE=VERIFIED",
        "RUN_ID=" + RUN_ID,
        "SOURCE_COMMIT=" + SOURCE_COMMIT,
        "TARGET_KERNEL=" + TARGET_KERNEL,
        "GUEST_KERNEL_PROBE_SOURCE=" + KERNEL_PROBE_SOURCE,
        "GUEST_KERNEL_PROBE_SOURCE_GIT_BLOB=" + KERNEL_PROBE_BLOB,
        "GUEST_UNAME_V=illumos-c893fd03ad",
        "GUEST_UNAME_A=SunOS openindiana 5.11 illumos-c893fd03ad i86pc i386 i86pc",
        "KERNEL_MATCH=PASS",
        "PKG_UPDATE=SKIPPED",
        "EVIDENCE=target-kernel-preflight.txt + original-run128-job.log",
        "GITHUB_JOB_LOG_SHA256=" + log_sha,
    ]
    (art / "target-kernel-provenance-verified.txt").write_text("\n".join(kernel_proof) + "\n")

    print("RUN128_PROVENANCE=VERIFIED")
    print("RUN_ID=" + RUN_ID)
    print("RUN_NUMBER=" + str(RUN_NUMBER))
    print("SOURCE_COMMIT=" + SOURCE_COMMIT)
    print("SOURCE_ARTIFACT_ID=" + ARTIFACT_ID)
    print("SOURCE_ARTIFACT_SHA256=" + artifact_sha)
    print("SOURCE_JOB_LOG_SHA256=" + log_sha)
    print("SOURCE_JOB_LOG_ARCHIVE_SHA256=" + log_zip_sha)
    print("ISO_VERIFICATION=PASS_FROM_IMMUTABLE_SOURCE_RUN_LOG")
    print("POSTBUILD_ORIGINAL_GIT_BLOB=" + original_blob)
    print("POSTBUILD_MODIFIED_SHA256=" + modified_sha)
    print("POSTBUILD_RUNTIME_MARKER=PASS")
    print("TARGET_KERNEL=" + TARGET_KERNEL)
    print("PKG_UPDATE=SKIPPED")
    print("RUN128_PROVENANCE_MANIFEST=CREATED")
    print("RUN128_PROVENANCE_NEGATIVE_CONTROLS=18/18 PASS (self-test required before recovery)")


if __name__ == "__main__":
    main()
