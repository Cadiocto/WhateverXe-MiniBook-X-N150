#!/usr/bin/env python3
"""Prepare paired RUN012 A0/A1 inputs on the Actions host; never starts the VM."""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tarfile
import tomllib

CI = Path(__file__).resolve().parent
WORKSPACE = CI.parents[1]
E = Path("evidence").absolute()
B = Path("inputs").absolute()
sys.path.insert(0, str(CI))
from a01_contracts import (EXPECTED, REQUEST_PATH, REQUEST_ID, REQUEST_ATTEMPT, STAGE_PAIR_SHA256,
                           STAGE_PAIR_TREES, STAGE_PAIR_A0_TREE, STAGE_PAIR_MANIFESTS, regular_request_blob,
                           OWNER_AUTHORIZATION, PRIVATE_GATE_PROTO_AUTHORIZATION,
                           ARTIFACT_ACCESS_AUTHORIZATION, is_full_commit_sha, stage_pair_manifests_match,
                           strict_pins_ready)
from stage_pair import verify_exports

REPO = "Cadiocto/WhateverXe-MiniBook-X-N150"
BRANCH = "agent/oi-intel-n150-gpu"
REQUEST = WORKSPACE / REQUEST_PATH


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str) -> str:
    return sp.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "duplicate request key: " + key)
        out[key] = value
    return out


def read_request() -> dict:
    require(strict_pins_ready(), "pending strict source-pair pins")
    require(REQUEST_ATTEMPT == 20 and REQUEST_ID == "RUN012-A01-OWNER-GO-RETRY-19"
            and REQUEST_PATH == "gpu-n150/ci/requests/run012-a01-retry-19.json",
            "only RETRY-19 is eligible. RETRY-18 already consumed.")
    import prepare as common  # base-HEAD helper; imported only when full request validation runs
    try:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
        request = json.loads(REQUEST.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
    except (OSError, ValueError, KeyError) as exc:
        raise RuntimeError("request/event cannot be read: " + str(exc)) from None
    required = {
        "schema", "stage", "request_id", "attempt", "approved_head",
        "owner_authorization", "private_gate_proto_authorization",
        "artifact_access_authorization", "profile", "pins", "stage_pair_sha256"
    }
    require(REQUEST.is_file() and not REQUEST.is_symlink(), "request must be a regular tracked file")
    require(set(request) == required, "request keys differ from the approved schema")
    require(request["schema"] == "OI-N150-GPU-RUN012-A01-1", "wrong request schema")
    require(request["stage"] == "A0-A1", "wrong request stage")
    require(request["request_id"] == REQUEST_ID, "wrong one-shot retry request id")
    require(is_full_commit_sha(request["approved_head"]),
            "approved_head must be a full Git commit SHA")
    require(type(request["attempt"]) is int and request["attempt"] == REQUEST_ATTEMPT
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1",
            "request must be the explicitly numbered retry and this Actions run must be attempt 1")
    require(request["owner_authorization"] == OWNER_AUTHORIZATION,
            "missing explicit one-shot CI authorization")
    require(request["private_gate_proto_authorization"] == PRIVATE_GATE_PROTO_AUTHORIZATION,
            "missing explicit authorization for Gate UTS install into private gate/proto/root_i386")
    require(request["artifact_access_authorization"] == ARTIFACT_ACCESS_AUTHORIZATION,
            "missing explicit authorization to upload outputs to a public-repository Actions artifact")
    require(request["profile"] == "N4-NON-DEBUG-SHARED-SDK", "wrong shared SDK profile")
    require(event.get("repository", {}).get("full_name") == REPO, "wrong repository")
    require(event.get("ref") == "refs/heads/" + BRANCH, "wrong branch")
    require(event.get("sender", {}).get("login") == "Cadiocto", "request push is not from Project Owner")
    parent = event.get("before")
    head = event.get("after")
    require(bool(parent) and parent != "0" * 40, "request commit has no usable parent")
    require(head == os.environ.get("GITHUB_SHA"), "event after SHA differs from GITHUB_SHA")
    require(request["approved_head"] == parent, "request parent is not the reviewed code HEAD")
    require(git("rev-parse", "HEAD") == head, "checkout is not the pushed request commit")
    remote_rows = git("ls-remote", "origin", "refs/heads/" + BRANCH).splitlines()
    require(len(remote_rows) == 1 and remote_rows[0].split()[0] == head,
            "remote branch moved after the one-shot request commit")
    parents = git("rev-list", "--parents", "-n", "1", head).split()
    require(parents == [head, parent], "request commit must have exactly the approved parent")
    changed = git("diff-tree", "--no-commit-id", "--name-status", "-r", parent, head).splitlines()
    require(changed == ["A\t" + REQUEST_PATH], "request commit must add only the new A0/A1 request file")
    tree_entry = git("ls-tree", head, REQUEST_PATH)
    require(regular_request_blob(tree_entry),
            "A0/A1 request must be a regular 100644 Git blob")
    absent = sp.run(["git", "cat-file", "-e", parent + ":" + REQUEST_PATH], cwd=WORKSPACE,
                    stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    require(absent.returncode != 0, "request path already existed at parent")
    require(git("rev-parse", "--is-shallow-repository") == "false",
            "complete history required for one-shot request")
    require(not git("rev-list", "--full-history", "-1", parent, "--", REQUEST_PATH),
            "request path already used in parent history")
    previous_request = git("rev-parse", parent + ":gpu-n150/ci/request.json")
    current_request = git("rev-parse", head + ":gpu-n150/ci/request.json")
    require(previous_request == "e7178cc6425da1f333ecab381a3562a550268ef4" == current_request,
            "legacy REPLAY request.json was modified")
    request_pins = {k: v for k, v in EXPECTED.items() if k != "stage_pair_sha256"}
    require(request["pins"] == request_pins,
            "request pins differ from the reviewed A0/A1 source pins")
    require(common.P["headers"] == EXPECTED["headers"],
            "legacy image/header pin table differs from the separately reviewed DRM header pin")
    require(request["stage_pair_sha256"] == sha(CI / "stage_pair.py") == STAGE_PAIR_SHA256,
            "stage_pair.py hash differs from the owner-approved request")
    return request



def stage_pair_environment(mapfile: Path, base_env: dict | None = None) -> dict:
    """Pass the already-pinned Gate DDI mapfile to isolated stage_pair.py."""
    require(mapfile.is_file() and not mapfile.is_symlink(),
            "pinned Gate DDI_MAPFILE must be a regular file before stage_pair")
    env = dict(os.environ if base_env is None else base_env)
    env["DDI_MAPFILE"] = str(mapfile.resolve(strict=True))
    return env


def ensure_kvm_access() -> None:
    require(Path("/dev/kvm").exists(), "/dev/kvm missing")
    if not os.access("/dev/kvm", os.R_OK | os.W_OK):
        setfacl = shutil.which("setfacl")
        require(setfacl is not None, "setfacl missing")
        sp.run(["sudo", setfacl, "-m", f"u:{os.getuid()}:rw", "/dev/kvm"], check=True)
    require(os.access("/dev/kvm", os.R_OK | os.W_OK), "/dev/kvm is not accessible to runner user")


def prepare() -> None:
    import prepare as common  # reuse pinned download/checkout/vendor helpers; old workflow is untouched
    E.mkdir(exist_ok=True)
    B.mkdir(exist_ok=True)
    request = read_request()
    ensure_kvm_access()
    require(shutil.disk_usage(WORKSPACE).free > 24 * 1024**3,
            "less than 24 GiB free before source staging and VM image acquisition")

    # The source checkout retains .git until stage_pair.py has built and reversed its disposable index.
    common.checkout("https://github.com/isoriano1968/illumos-drm.git", B / "drm",
                    EXPECTED["drm"], EXPECTED["drm_tree"])
    common.checkout("https://github.com/illumos/illumos-gate.git", B / "gate",
                    EXPECTED["gate"], EXPECTED["gate_tree"])
    mapfile = B / "gate/usr/src/uts/common/mapfiles/ddi.mapfile"
    common.verify(mapfile, EXPECTED["ddi_map_sha256"])
    common.verify(B / "drm/Cargo.lock", "22f1b1cca5e9f88e32009c86f85839ec183387c7d09e26e2b5617db640915b4f")
    common.verify(B / "drm/usr/src/contrib/linux/SOURCES",
                  "e4dac5708cb4997f674630438e5e3e05c6ad18be607b3b11f79b19025b9811da")
    linux_verify = (B / "drm/usr/src/contrib/linux/verify-vendored.sh").read_text()
    require(EXPECTED["linux"] in linux_verify, "vendored Linux source pin mismatch")

    # Cargo vendoring must complete first, while the pinned source checkout still
    # has its .git metadata. stage_pair.py then verifies pristine tracked inputs,
    # builds both full source exports, and proves reverse application.
    # Vendor writes only to B/vendor outside B/drm; it must not dirty the checkout.
    std_lock = common.rust()
    build_std_lock = E / "build-std.lock"
    require(build_std_lock.is_file(), "pinned rust-src Cargo.lock was not captured")
    shutil.copyfile(build_std_lock, B / "build-std.lock")
    rust_packages = {}
    for group in ("stable", "nightly"):
        for package in sorted((B / group).glob("*.tar.xz")):
            rust_packages[package.relative_to(B).as_posix()] = sha(package)
    rustup_init = B / "rustup-init"
    require(rustup_init.is_file(), "pinned rustup-init binary missing")
    rust_packages["rustup-init"] = sha(rustup_init)
    rust_packages["build-std.lock"] = sha(B / "build-std.lock")
    lock = tomllib.loads((B / "drm/Cargo.lock").read_text())
    gitdeps = {p["source"] for p in lock["package"] if p.get("source", "").startswith("git+")}
    require(gitdeps == {"git+https://code.aopc.cloud/illumos/illumos-ddi.git?rev=" + EXPECTED["ddi"] + "#" + EXPECTED["ddi"]},
            "illumos-ddi Cargo.lock pin mismatch")
    cargo_home = Path(os.environ["RUNNER_TEMP"]) / "gpu-run012-a01-vendor-cargo"
    env = dict(os.environ, RUSTUP_TOOLCHAIN="stable", CARGO_NET_GIT_FETCH_WITH_CLI="true",
               CARGO_NET_RETRY="3", CARGO_HOME=str(cargo_home))
    sp.run(["cargo", "-V"], env=env, check=True)
    config = sp.check_output(["cargo", "vendor", "--locked", "--versioned-dirs", "../vendor"],
                             cwd=B / "drm", env=env, text=True)
    require('directory = "../vendor"' in config, "unexpected cargo vendor output")
    (B / "cargo-config").write_text(config)
    with cf.ThreadPoolExecutor(5) as pool:
        list(pool.map(common.vendor_std, [p for p in std_lock["package"] if "source" in p]))
    (B / "vendor-content.json").write_text(json.dumps({
        x.name: json.loads((x / ".cargo-checksum.json").read_text())
        for x in sorted((B / "vendor").iterdir()) if x.is_dir()
    }, sort_keys=True, indent=2) + "\n")

    # The expert requires stage_pair to run AFTER cargo vendor --locked and
    # BEFORE this full checkout's .git directory is discarded.
    require((B / "drm/.git").exists(), "pinned DRM .git metadata disappeared before stage_pair")
    require(not git("-C", str(B / "drm"), "status", "--porcelain", "-uall"),
            "Cargo vendoring unexpectedly dirtied the pinned DRM checkout")
    pair_dir = B / "pair"
    stage_env = stage_pair_environment(mapfile)
    sp.run([sys.executable, "-I", "-B", str(CI / "stage_pair.py"),
            str(CI.parents[0]), str(B / "drm"), str(pair_dir)],
           check=True, env=stage_env)
    receipt_path = pair_dir / "INPUTS.json"
    require(receipt_path.is_file(), "stage_pair did not produce INPUTS.json")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
    require(receipt.get("stage") == "INPUTS_ONLY" and receipt.get("native") == "NOT RUN",
            "stage_pair receipt is not a completed input-only proof")
    require(receipt.get("trees") == STAGE_PAIR_TREES,
            "stage_pair intermediate tree sequence differs from expert proof")
    require(receipt.get("a0_tree") == STAGE_PAIR_A0_TREE,
            "A0 export does not include the common CTF flags overlay")
    ctf_receipt = receipt.get("ctf_flags_validation")
    require(isinstance(ctf_receipt, dict) and ctf_receipt.get("result") == "PASS"
            and ctf_receipt.get("host_smoke") == "PASS_NON_NATIVE"
            and ctf_receipt.get("native") == "NOT RUN",
            "A0 common CTF flags/argv host preflight did not pass")
    ctf_targets = ctf_receipt.get("targets")
    require(isinstance(ctf_targets, dict)
            and set(ctf_targets) == {"drm_core", "linuxkpi", "drm_helpers"},
            "CTF target receipt must cover drm_core, linuxkpi, and drm_helpers")
    for target_name, target_receipt in ctf_targets.items():
        require(target_receipt.get("host_smoke") == "PASS_NON_NATIVE"
                and target_receipt.get("negative_control", "").startswith("original naked")
                and target_receipt.get("host_object_bytes", 0) > 0
                and target_receipt.get("host_depfile_bytes", 0) > 0,
                "CTF positive/negative host control incomplete for " + target_name)
    require(stage_pair_manifests_match(receipt.get("manifests")),
            "stage_pair full-export file counts or manifest hashes differ from expert proof")
    verify_exports(pair_dir, receipt)
    import tl04_ddi
    ddi_pair = tl04_ddi.prepare(cargo_home, pair_dir)

    headers = B / "headers"
    for name, digest in [
        ("drm.h", "f175c47093d0d35ed7503c8d9fdd18ca50d30adbed5b6b7385f4138a0872fb7b"),
        ("drm_mode.h", "ba4406e21cd3071abc61a17caa8d35705ebffdaa32743d57ee4ece658e8f2f1d"),
    ]:
        common.get("https://raw.githubusercontent.com/OpenIndiana/gfx-drm/" + EXPECTED["headers"] +
                   "/usr/src/uts/common/drm/" + name, headers / name, digest)

    # The actual VM action/image is the same pinned implementation used by the retained workflow.
    common.machine("A1-R01")  # intentionally not R12-REPLAY: no TCG override is injected

    # Retain exact pinned-source hashes required by the existing KFPU static checker.
    original_rows = []
    for path in sorted(p for p in (B / "drm").rglob("*") if p.is_file() and ".git" not in p.parts):
        original_rows.append(sha(path) + "  " + path.relative_to(B / "drm").as_posix())
    (B / "original.sha256").write_text("\n".join(original_rows) + "\n", encoding="utf-8")

    # Remove the staging checkout only after stage_pair, Cargo vendoring and source hashing are complete.
    shutil.rmtree(B / "drm")
    manifest = {
        "schema": "OI-N150-GPU-RUN012-A01-INPUTS-1",
        "request": request,
        "repository_head": os.environ["GITHUB_SHA"],
        "pins": EXPECTED,
        "base_ci_pins_sha256": sha(CI / "pins.json"),
        "existing_vm_infrastructure": {
            "vmactions_commit": common.P["vma"],
            "openindiana_release": common.P["release"],
            "image_assets": common.P["image"],
            "rust_distribution_pins": common.P["rust"],
            "drm_headers_commit": common.P["headers"],
        },
        "tl04_ddi": ddi_pair,
        "stage_pair": json.loads((pair_dir / "INPUTS.json").read_text()),
        "gate_sha": EXPECTED["gate"],
        "gate_tree": EXPECTED["gate_tree"],
        "ddi_map_sha256": sha(mapfile),
        "cargo_vendor_sha256": sha(B / "vendor-content.json"),
        "rust_toolchain_inputs": rust_packages,
        "headers": {p.name: sha(p) for p in sorted(headers.iterdir())},
        "vm_image_sha256_record": (E / "vm-image.sha256").read_text().strip(),
        "native": "NOT RUN",
    }
    (E / "a01-input-manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    # Tar all immutable inputs. The gate .git is intentionally retained for provenance/version checks.
    with tarfile.open(WORKSPACE / "gpu-inputs.tar", "w") as archive:
        for child in sorted(B.iterdir()):
            archive.add(child, arcname="input/" + child.name, recursive=True)
    transfer_sha = sha(WORKSPACE / "gpu-inputs.tar")
    (E / "transfer.sha256").write_text(transfer_sha + "  gpu-inputs.tar\n")
    print("A0/A1 immutable input staging PASS; no native build or CI sub-run was started.", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-only", action="store_true",
                        help="validate the one-shot owner request and repository ancestry; do not download inputs or create a VM")
    args = parser.parse_args()
    try:
        if args.validate_only:
            request = read_request()
            print("A0/A1 owner request and immutable branch ancestry PASS; no QEMU or VM started.", flush=True)
            return
        prepare()
    except Exception as exc:
        E.mkdir(exist_ok=True)
        (E / "prepare-a01-error.txt").write_text(type(exc).__name__ + ": " + str(exc) + "\n")
        raise


if __name__ == "__main__":
    main()
