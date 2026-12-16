#!/usr/bin/env python3
"""Qualify STOP/recovery against separately replayed, pristine P1-P27/P1-P28 trees."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile

EXPECTED_ARCHIVE_SHA256 = "d7c27e4bbaecc329908220b443069d656a2dbbdd2063ab54d656f1cb446d22a6"
EXPECTED_COMMIT = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
EXPECTED_TREE = "9d4100ed5e07833d4ccabb21341749c11dbfb6ee"
KERNEL_REL = Path("usr/src/uts/intel/intel_lpss_i2c")
PATCH28_REL = Path("patches/0028-designware-stop-recovery-and-post-error-transaction.patch")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    return digest(path.read_bytes())


def save(log_dir: Path, label: str, suffix: str, value: str) -> None:
    path = log_dir / f"{label}.{suffix}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def run_logged(label: str, command: list[str], cwd: Path, log_dir: Path,
               *, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)
    save(log_dir, label, "command.txt", "cwd=" + str(cwd) + "\n" + " ".join(command) + "\n")
    save(log_dir, label, "stdout", result.stdout)
    save(log_dir, label, "stderr", result.stderr)
    save(log_dir, label, "exit-code", f"{result.returncode}\n")
    print(f"{label.upper().replace('-', '_')}_EXIT={result.returncode}")
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="" if result.stderr.endswith("\n") else "\n")
    if check and result.returncode != 0:
        raise RuntimeError(f"{label} failed rc={result.returncode}")
    return result


def safe_extract(archive: Path, target: Path) -> None:
    with tarfile.open(archive, "r:gz") as tf:
        members = tf.getmembers()
        for member in members:
            rel = PurePosixPath(member.name)
            if rel.is_absolute() or ".." in rel.parts or not (member.isfile() or member.isdir()):
                raise SystemExit(f"unsafe STOP test archive member: {member.name}")
        tf.extractall(target, members=members)


def git_value(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def status_paths(root: Path) -> list[str]:
    output = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=all"], cwd=root, text=True
    )
    paths = []
    for line in output.splitlines():
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        paths.append(path)
    return sorted(paths)


def file_sha(root: Path, rel: str) -> str:
    path = root / rel
    if not path.exists():
        return "MISSING"
    if not path.is_file():
        return "NOT_REGULAR_FILE"
    return sha_file(path)


def patch_paths(path: Path) -> set[str]:
    pairs = re.findall(r"(?m)^diff --git a/(.+?) b/(.+?)$", path.read_text(encoding="utf-8"))
    out = set()
    for old, new in pairs:
        if old != new:
            raise SystemExit(f"unexpected PATCH28 rename: {old} -> {new}")
        out.add(new)
    return out


def check_clean_identity(root: Path, label: str, log_dir: Path) -> dict[str, str]:
    head = git_value(root, "rev-parse", "HEAD")
    tree = git_value(root, "rev-parse", "HEAD^{tree}")
    shallow = git_value(root, "rev-parse", "--is-shallow-repository")
    status = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=all"], cwd=root, text=True
    )
    if head != EXPECTED_COMMIT or tree != EXPECTED_TREE or shallow != "false":
        raise SystemExit(f"{label} identity mismatch HEAD={head} TREE={tree} SHALLOW={shallow}")
    if status.strip():
        raise SystemExit(f"{label} must be pristine before prefix replay: {status!r}")
    result = {"root": str(root), "head": head, "base_tree": tree, "shallow": shallow}
    save(log_dir, label + "-clean-base-identity", "txt",
         "\n".join(f"{k}={v}" for k, v in result.items()) + "\nCLEAN=PASS\n")
    return result


def content_manifest(root: Path, paths: list[str]) -> tuple[str, str]:
    rows = [(rel, file_sha(root, rel)) for rel in paths]
    raw = "".join(f"{path}\0{sha}\n" for path, sha in rows).encode("utf-8")
    return digest(raw), "".join(f"{sha}  {path}\n" for path, sha in rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel-root", type=Path, required=True,
                    help="P1-P28 replay target, used only as a local Git object source")
    ap.add_argument("--production-root", type=Path, required=True)
    ap.add_argument("--log-dir", type=Path, required=True,
                    help="compact evidence directory, uploaded by the workflow")
    ap.add_argument("--work-dir", type=Path, required=True,
                    help="temporary extraction/worktree/build directory outside uploaded logs")
    ap.add_argument("--cc", default="cc")
    args = ap.parse_args()

    kernel_root = args.kernel_root.resolve()
    production = args.production_root.resolve()
    log_dir = args.log_dir.resolve()
    work_dir_arg = args.work_dir.absolute()
    if work_dir_arg.is_symlink():
        raise SystemExit("STOP recovery work directory must not be a symlink")
    work_dir = work_dir_arg.resolve()
    if (work_dir == log_dir or work_dir in log_dir.parents or
            log_dir in work_dir.parents):
        raise SystemExit(
            "STOP recovery work directory and uploaded log directory must be separate trees"
        )
    if work_dir == production or production in work_dir.parents:
        raise SystemExit("STOP recovery work directory must be outside production source")
    log_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    save(log_dir, "stop-recovery-work-identity", "txt",
         "STOP_RECOVERY_WORK_ROOT=" + str(work_dir) + "\n"
         "STOP_RECOVERY_WORK_OUTSIDE_UPLOAD=PASS\n")
    print("STOP_RECOVERY_WORK_OUTSIDE_UPLOAD=PASS")

    archive = production / "tests/stop-recovery-tests.tar.gz"
    actual_archive_sha = sha_file(archive)
    if actual_archive_sha != EXPECTED_ARCHIVE_SHA256:
        raise SystemExit(f"STOP_TEST_ARCHIVE_SHA256_MISMATCH expected={EXPECTED_ARCHIVE_SHA256} actual={actual_archive_sha}")
    save(log_dir, "test-archive", "sha256", actual_archive_sha + "\n")

    source_dir = work_dir / "sources"
    if source_dir.is_symlink():
        raise SystemExit("STOP recovery source directory must not be a symlink")
    if source_dir.exists():
        shutil.rmtree(source_dir)
    source_dir.mkdir(parents=True, exist_ok=True)
    safe_extract(archive, source_dir)
    required = ("dw-stop-recovery-harness.c", "test-stop-recovery-source-contract.py")
    negative_source = production / "tests/stop-prepatch-negative-control.c"
    if not negative_source.is_file():
        raise SystemExit(f"independent stale-STOP source missing: {negative_source}")
    for name in required:
        if not (source_dir / name).is_file():
            raise SystemExit(f"STOP regression source missing: {name}")
    source_hashes = {name: sha_file(source_dir / name) for name in required}
    source_hashes["stop-prepatch-negative-control.c"] = sha_file(negative_source)
    save(log_dir, "stop-test-source-sha256", "txt",
         "".join(f"{sha}  {name}\n" for name, sha in source_hashes.items()))

    # Only Git objects are borrowed from the P1-P28 checkout. Its modified
    # working files are never copied, reversed, or used to compile tests.
    source_head = git_value(kernel_root, "rev-parse", "HEAD")
    source_tree = git_value(kernel_root, "rev-parse", "HEAD^{tree}")
    if source_head != EXPECTED_COMMIT or source_tree != EXPECTED_TREE:
        raise SystemExit(f"object-source identity mismatch HEAD={source_head} TREE={source_tree}")

    worktrees = work_dir / "independent-worktrees"
    base_repo = worktrees / "pristine-git-base"
    p27_root = worktrees / "p1-p27"
    p28_root = worktrees / "p1-p28"
    if worktrees.is_symlink():
        raise SystemExit("STOP recovery worktree directory must not be a symlink")
    if worktrees.exists():
        shutil.rmtree(worktrees)
    worktrees.mkdir(parents=True, exist_ok=True)

    bin_dir = work_dir / "bin"
    if bin_dir.is_symlink():
        raise SystemExit("STOP recovery binary directory must not be a symlink")
    if bin_dir.exists():
        shutil.rmtree(bin_dir)
    bin_dir.mkdir(parents=True, exist_ok=True)

    run_logged("clone-pristine-git-base",
               ["git", "clone", "--shared", "--no-checkout", str(kernel_root), str(base_repo)],
               worktrees, log_dir)
    run_logged("checkout-pristine-base", ["git", "checkout", "--detach", EXPECTED_COMMIT],
               base_repo, log_dir)
    check_clean_identity(base_repo, "pristine-base", log_dir)
    run_logged("create-p1-p27-worktree",
               ["git", "worktree", "add", "--detach", str(p27_root), EXPECTED_COMMIT],
               base_repo, log_dir)
    run_logged("create-p1-p28-worktree",
               ["git", "worktree", "add", "--detach", str(p28_root), EXPECTED_COMMIT],
               base_repo, log_dir)
    p27_base = check_clean_identity(p27_root, "p1-p27", log_dir)
    p28_base = check_clean_identity(p28_root, "p1-p28", log_dir)
    if p27_base["head"] != p28_base["head"] or p27_base["base_tree"] != p28_base["base_tree"]:
        raise SystemExit("independent P1-P27/P1-P28 trees do not share the exact pinned base")

    replay_helper = production / "build/apply-patch-series.py"
    p27_log = log_dir / "p1-p27-prefix-replay.log"
    p28_log = log_dir / "p1-p28-prefix-replay.log"
    run_logged("replay-prefix-p1-p27",
               [sys.executable, str(replay_helper), "replay-prefix", str(p27_root),
                str(production), str(p27_log), "27"], production, log_dir)
    run_logged("replay-prefix-p1-p28",
               [sys.executable, str(replay_helper), "replay-prefix", str(p28_root),
                str(production), str(p28_log), "28"], production, log_dir)

    p27_paths = status_paths(p27_root)
    p28_paths = status_paths(p28_root)
    p28_paths_from_patch = patch_paths(production / PATCH28_REL)
    if not set(p27_paths).issubset(set(p28_paths)):
        raise SystemExit("P1-P27 modified-file inventory is not a subset of P1-P28")
    p28_new = set(p28_paths) - set(p27_paths)
    if not p28_new.issubset(p28_paths_from_patch):
        raise SystemExit(f"unexpected paths in P1-P28 beyond P1-P27: {sorted(p28_new - p28_paths_from_patch)}")

    comparison = []
    actual_difference = set()
    for rel in sorted(set(p27_paths) | set(p28_paths)):
        sha27 = file_sha(p27_root, rel)
        sha28 = file_sha(p28_root, rel)
        differs = sha27 != sha28
        if differs:
            actual_difference.add(rel)
        if rel not in p28_paths_from_patch and differs:
            raise SystemExit(f"worktrees differ outside PATCH28 paths: {rel}")
        comparison.append((rel, sha27, sha28, rel in p28_paths_from_patch))
    if actual_difference != p28_paths_from_patch:
        raise SystemExit(f"content delta does not match PATCH28: actual={sorted(actual_difference)} expected={sorted(p28_paths_from_patch)}")

    p27_hash, p27_manifest = content_manifest(p27_root, p27_paths)
    p28_hash, p28_manifest = content_manifest(p28_root, p28_paths)
    save(log_dir, "p1-p27-modified-files", "sha256", p27_manifest)
    save(log_dir, "p1-p28-modified-files", "sha256", p28_manifest)
    save(log_dir, "p27-vs-p28-file-comparison", "tsv",
         "path\tP1_P27_SHA256\tP1_P28_SHA256\tPATCH28_PATH\n" +
         "".join(f"{p}\t{a}\t{b}\t{int(is_p28)}\n" for p, a, b, is_p28 in comparison))
    save(log_dir, "independent-prefix-identity", "txt",
         f"P1_P27_BASE_COMMIT={p27_base['head']}\nP1_P27_BASE_TREE={p27_base['base_tree']}\n"
         f"P1_P27_PATCHED_CONTENT_MANIFEST_SHA256={p27_hash}\nP1_P27_MODIFIED_PATHS={len(p27_paths)}\n"
         f"P1_P28_BASE_COMMIT={p28_base['head']}\nP1_P28_BASE_TREE={p28_base['base_tree']}\n"
         f"P1_P28_PATCHED_CONTENT_MANIFEST_SHA256={p28_hash}\nP1_P28_MODIFIED_PATHS={len(p28_paths)}\n"
         f"PATCH28_PATHS={','.join(sorted(p28_paths_from_patch))}\n"
         "CONTENT_DIFFERENCE_EQUALS_PATCH28_PATHS=PASS\n")
    print("INDEPENDENT_P1_P27_P1_P28_WORKTREES=PASS")
    print("P1_P27_TREE_CONTAINS_NO_P28_CHANGES=PASS")
    print("P27_P28_CONTENT_DIFFERENCE_EQUALS_PATCH28=PASS")

    p28_dw = p28_root / KERNEL_REL
    p28_binary = bin_dir / "dw-stop-recovery-harness-p1-p28"
    compile_p28 = [args.cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
                   "-I", str(p28_dw), str(source_dir / "dw-stop-recovery-harness.c"),
                   str(p28_dw / "dw_i2c_plan.c"), str(p28_dw / "dw_i2c_exec.c"),
                   str(p28_dw / "dw_i2c_retarget.c"), "-o", str(p28_binary)]
    run_logged("p1-p28-stop-harness-compile", compile_p28, production, log_dir)
    stop_result = run_logged("p1-p28-stop-harness", [str(p28_binary)], production, log_dir)
    if stop_result.returncode != 0 or "ASSERTIONS=21" not in stop_result.stdout or "EXIT=0" not in stop_result.stdout:
        raise SystemExit("P1-P28 STOP/recovery harness did not pass 21 assertions")

    source_contract = run_logged(
        "p1-p28-source-contract",
        [sys.executable, str(source_dir / "test-stop-recovery-source-contract.py"),
         "--kernel-root", str(p28_root), "--production-root", str(production)],
        production, log_dir)
    if source_contract.returncode != 0 or "ASSERTIONS=11" not in source_contract.stdout or "EXIT=0" not in source_contract.stdout:
        raise SystemExit("P1-P28 source-contract did not pass 11 assertions")

    # The same stale-STOP/MMIO model is compiled separately from each exact
    # prefix tree. The result is recorded, not forced to match an assumption.
    observations = {}
    for label, root in (("P1-P27", p27_root), ("P1-P28", p28_root)):
        dw = root / KERNEL_REL
        binary = bin_dir / f"stale-stop-control-{label.lower()}"
        command = [args.cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
                   "-I", str(dw), str(negative_source), str(dw / "dw_i2c_exec.c"),
                   str(dw / "dw_i2c_plan.c"), "-o", str(binary)]
        run_logged(f"stale-stop-{label.lower()}-compile", command, production, log_dir)
        result = run_logged(f"stale-stop-{label.lower()}-run",
                            [str(binary), label], production, log_dir)
        if result.returncode != 0:
            raise SystemExit(f"stale-STOP fixture invalid on {label}: exit={result.returncode}")
        match = re.search(r"P27_P28_STALE_STOP_OUTCOME=([A-Z_]+)", result.stdout)
        if match is None:
            raise SystemExit(f"stale-STOP observation missing for {label}")
        observations[label] = match.group(1)
        if "WRITES=4 TXFLR=4" not in result.stdout or "STOP_CLEARS=1" not in result.stdout:
            raise SystemExit(f"stale-STOP fixture did not establish stale clear and four queued commands for {label}")

    if observations["P1-P28"] != "BOUNDED_TIMEOUT_NO_FALSE_SUCCESS":
        raise SystemExit(f"P1-P28 stale-STOP scenario did not fail closed: {observations}")
    if observations["P1-P27"] in ("INVALID_FIXTURE", "OTHER_ERROR"):
        raise SystemExit(f"P1-P27 stale-STOP scenario was not classified: {observations}")
    save(log_dir, "stale-stop-before-after", "txt",
         f"P1_P27_STALE_STOP_OUTCOME={observations['P1-P27']}\n"
         f"P1_P28_STALE_STOP_OUTCOME={observations['P1-P28']}\n"
         "BOTH_RESULTS_COMPILED_FROM_SEPARATE_CLEAN_PREFIX_REPLAY_WORKTREES=PASS\n")
    print(f"P1_P27_STALE_STOP_OUTCOME={observations['P1-P27']}")
    print(f"P1_P28_STALE_STOP_OUTCOME={observations['P1-P28']}")
    print("STOP_RECOVERY_REGRESSION=PASS")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"STOP_RECOVERY_REGRESSION_ERROR={exc}", file=sys.stderr)
        raise SystemExit(1)
