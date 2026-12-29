#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read the original CI ZIPs. No extraction, execution or device access.

Usage: python3 -IB tl13/iris/verify_runs789.py /path/to/ART
ART/<run id>/ must contain artifacts.json and the original <artifact id>.zip.
The pinned run metadata was checked against GitHub's runs/jobs/artifacts API.
"""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[4]
REPO = "Cadiocto/WhateverXe-MiniBook-X-N150"
BRANCH = "agent/oi-intel-n150-gpu"
REQUEST = "gpu-n150/run012/tl12/iris/request.txt"
MESA = ("b69adc2adfbfe3eb985bd66cd06c61ca719ae9ae",
        "5d72cf386d359199ed991d1da2930d82620e30e8")
# Run, job, artifact, result, request, parent, ZIP SHA256, size, SDK SHA256.
# Run attempt 1; workflow 471409553, repo identity 1455406919.
SPECS = {
    7: (52460657649, 162288517101, 18119227827, "success",
        "02d403ae4f809639f72f30a8bfa6931cdd94945f",
        "a5bc635d71fa4058ac66dca3f31612f8fd500ca7",
        "559a6880d90c5ec10ddcd303d86b2042c1f543d0dbe9d7cb5162cc9054b11dbc", 79561,
        "0513c1a3b1d775676977ea3e6832231ce28f7701a0638433c1a5289bbd301d1a"),
    8: (52478832386, 162348066009, 18127107788, "failure",
        "d91efc496a709d0e571f02c14982aaa33be868b8",
        "c669c7c282b59eac78a1c265c3762759cb8412bb",
        "7435846950f8e84b5169b27775f19f80623948dbb5b96cce0f0ce967b8b627e5", 77741,
        "7ad5ddfed8f764480527ee9dfe193fa5dd2090a551674911c7552f6fb7bdc375"),
    9: (52479960940, 162351788881, 18127531585, "success",
        "6e31a5ebe83ff4d4ca06119255c8178c89849f53",
        "f22ce270a98c2d4b1b02db8ffac69ad5531c4c69",
        "a3113ed7b427bf2de013d67622ff818eb46ccb90c925a3f6ba02b392406d83bb", 80963,
        "31ac7bc881557a2e822f49fdd983adf60e7a18ed32b0c4bd4923559b4523fbb6"),
}
MEMBERS = {"input", "mesa", "sdk", "iris.log", "setup.log", "stage.log"}
TRANSPORT = ("nominal", "refusal", "revision", "close", "copyout", "slab",
             "context", "othergem", "nofence", "swap", "early", "stale",
             "rcs1", "reset", "repeat", "drain", "busy")
WITNESSES = ("end", "reopen", "replace", "no-dup")
GOOD = "Private Mesa and noop replay completed. No GPU execution."
MATCH = "CPU replay byte match. All three writers identified. No GPU execution."
ADMISSION = "CPU shim Iris admission matched 9 objects, 768 bytes, one signal. Wrong access and duplicate refused. No execution."
MISSING = "CPU shim replay: pages=0 missing=1 verify=0 capture=-5. No emission."
COMPLETE = "CPU shim replay: pages=725 missing=0 verify=1 capture=-95. No emission."
REVIEW_PREFIXES = ("TL13_RECORD ", "TL13_BATCH ", "TL13_STATE ", "TL13_RO ", "TL13_TARGET_SLOTS ", "TL13_AUX_VERIFIED ")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True)


def lines_with(lines, prefix):
    return [line for line in lines if line.startswith(prefix)]


def verify_one(art, number):
    run, job, ident, result, head, parent, digest, size, sdk = SPECS[number]
    folder = art / str(run)
    meta = json.loads((folder / "artifacts.json").read_text())
    require(meta["total_count"] == 1 and len(meta["artifacts"]) == 1, "artifact count")
    artifact = meta["artifacts"][0]
    require((artifact["id"], artifact["name"], artifact["digest"], artifact["size_in_bytes"]) ==
            (ident, f"TL12-Iris-{run}-1", "sha256:" + digest, size), "artifact metadata")
    require(artifact["workflow_run"] == dict(id=run, repository_id=1455406919,
                head_repository_id=1455406919, head_branch=BRANCH, head_sha=head), "artifact source")
    require(git("rev-parse", head + "^").strip() == parent and
            git("diff", "--name-only", parent, head).splitlines() == [REQUEST] and
            git("show", head + ":" + REQUEST).splitlines() == [parent], "commit source")

    path = folder / f"{ident}.zip"
    require(path.stat().st_size == size and sha(path.read_bytes()) == digest, "ZIP identity")
    with zipfile.ZipFile(path) as archive:
        require(len(archive.infolist()) == len(MEMBERS) and
                set(archive.namelist()) == MEMBERS and archive.testzip() is None, "ZIP members/CRC")
        require(archive.read("input").decode().splitlines() == [head, parent], "input commit")
        require(archive.read("mesa").decode().splitlines() == list(MESA), "Mesa pin")
        require(archive.read("sdk").decode().strip() == "sha256:" + sdk, "SDK image")
        lines = archive.read("iris.log").decode().splitlines()
        stage = archive.read("stage.log")
        stage_hash = sha(stage)
        profiles = [json.loads(line) for line in stage.decode().splitlines() if line.startswith('{"gate_cppflags"')]
        require(len(profiles) == 1, "stage profile count")
        profile = profiles[0]
        expected_trees = {name: after for name, _, after in (
            line.split() for line in git("show", head + ":gpu-n150/run012/tl11/trees.txt").splitlines())}
        require(profile["profile"] == "stock" and profile["native_executed"] is False
                and profile["inputs"] == expected_trees
                and profile["module_trees"] == {k:v for k,v in expected_trees.items() if k != "gate"},
                "stage profile source identity")

    transports = Counter(lines_with(lines, "CPU CHECK-3 transport "))
    require(transports == Counter({f"CPU CHECK-3 transport {x} PASS": 2 for x in TRANSPORT}), "transport cases")
    expect_exec = 2 if number == 8 else 4
    require(len(lines_with(lines, "CPU shim EXECBUFFER2 ")) == expect_exec, "CPU dispatch observations")
    require(lines.count(GOOD) == lines.count(MATCH) == (0 if number == 8 else 1), "completion records")
    require(lines.count("TL13_ROLES_BEGIN") == lines.count("TL13_ROLES_END") ==
            (0 if number == 8 else 1), "instrumentation markers")
    records = lines_with(lines, "TL13_RECORD ")
    require(len(records) == (0 if number == 8 else 1), "record count")

    batches = lines_with(lines, "TL13_BATCH ")
    require(len(batches) == (12 if number == 8 else 24), "batch sections")
    require(len(lines_with(lines, "TL13_RO ")) == (0 if number == 8 else 5), "RO count")
    require(len(lines_with(lines, "TL13_STATE ")) == (0 if number == 8 else 5), "state windows")
    require(len(lines_with(lines, "TL13_TARGET_SLOTS ")) == (0 if number == 8 else 1), "target slots")

    report = dict(run=run, job=job, artifact=ident, attempt=1, api_conclusion=result,
                  request_commit=head, source_parent=parent, sha256=digest, archive_bytes=size,
                  artifact_metadata_expires_at=artifact["expires_at"], sdk_image_sha256=sdk,
                  stage_log_sha256=stage_hash, source_trees=expected_trees, crc_members=len(MEMBERS),
                  transport_cases=len(transports), transport_observations=sum(transports.values()),
                  cpu_dispatch_observations=expect_exec, batch_segments=len(batches),
                  cpu_record_sha256=sha(base64.b64decode(records[0].split()[1], validate=True)) if records else None)
    if number == 8:
        require(sum("followup/record.h:95: replay_iris: Assertion" in l for l in lines) == 1 and
                sum("timeout: the monitored command dumped core" in l for l in lines) == 1,
                "expected failed CPU replay")
        report["failed_step"] = "Build private Iris and exercise CPU-only Mesa shim"
        report["first_failure"] = "replay_iris assertion, followup/record.h:95"
        report["complete_replay"] = False
    if number == 9:
        expected = [f"CPU shim {mode}: checked identity, one attempt and released witness" for mode in WITNESSES]
        require(all(lines.count(line) == 1 for line in expected), "opening witness cases")
        require(lines.count("46D4 cache: dup accepted, distinct, unknown, reuse mismatch and reopen refused. Other device unchanged.") == 1,
                "manager cache regression")
        require(lines.count(MISSING) == lines.count(COMPLETE) == 4 and lines.count(ADMISSION) == 8,
                "replay observation counts")
        begin, end = lines.index("TL13_ROLES_BEGIN"), lines.index("TL13_ROLES_END")
        require(all(part.count(MISSING) == part.count(COMPLETE) == 2 for part in
                    (lines[:begin], lines[begin+1:end])), "both CPU replay passes")
        report.update(opening_witness_cases=list(WITNESSES), manager_cache_regression=True,
                      missing_mapping_negative_observations=4, complete_mapping_model_observations=4,
                      all_modes_no_emission=True, complete_replay=True)
    evidence = [line for line in lines if line.startswith(REVIEW_PREFIXES)]
    return report, batches, evidence


def verify(art):
    seven, b7, e7 = verify_one(art, 7)
    eight, b8, _ = verify_one(art, 8)
    nine, b9, e9 = verify_one(art, 9)
    require(b8 == b7[:12] and b9 == b7, "observed batch differs")
    require(e9 == e7, "full CPU evidence differs")
    require(seven["cpu_record_sha256"] == nine["cpu_record_sha256"], "record hash differs")
    require(eight["stage_log_sha256"] == nine["stage_log_sha256"], "stage logs 8 and 9 differ")
    require(seven["source_trees"] != nine["source_trees"], "reference source trees should differ")
    return dict(repository=REPO, branch=BRANCH, mesa_commit=MESA[0], mesa_tree=MESA[1],
                runs={7:seven, 8:eight, 9:nine}, failed_run_batch_prefix_matches=True,
                reference_record_and_indirect_evidence_match=True,
                same_stage_log_8_9=True, reference_source_trees_differ=True, hardware="NOT_TESTED", physical_dma_pages_confirmed=0,
                disposition="HOLD", scope="Offline artifact verification of a Linux CPU-only model; no device execution, hardware acceleration or permission to operate hardware established.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(json.dumps(verify(Path(sys.argv[1])), indent=2, sort_keys=True))
