#!/usr/bin/env python3
"""Exercise Git dubious-ownership protection and prove disposable-fixture cleanup."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import pwd
import re
import shutil
import subprocess
import sys
import tempfile


PREFIX = "chuwi-safe-directory-"


def run(command: list[str], env: dict[str, str], expected: int | None = None,
        cwd: Path | None = None):
    p = subprocess.run(command, env=env, text=True, capture_output=True,
                        check=False, cwd=cwd)
    if expected is not None and p.returncode != expected:
        raise AssertionError(
            f"command={command!r} rc={p.returncode} expected={expected}\n"
            f"stdout={p.stdout}\nstderr={p.stderr}"
        )
    return p


def owner(path: Path) -> tuple[int, int]:
    st = path.lstat()
    return st.st_uid, st.st_gid


def tree_has_owner(path: Path, uid: int, gid: int) -> bool:
    if not path.exists():
        return True
    for root_s, dirs, files in os.walk(path, topdown=True, followlinks=False):
        root = Path(root_s)
        for item in [root, *(root / name for name in dirs + files)]:
            if owner(item) != (uid, gid):
                return False
    return True


def chown_tree(path: Path, uid: int, gid: int, env: dict[str, str]) -> None:
    """Change only a disposable repository tree; never its temp parent or checkout."""
    if not path.exists() or tree_has_owner(path, uid, gid):
        return
    if os.geteuid() == 0:
        for root_s, dirs, files in os.walk(path, topdown=False, followlinks=False):
            root = Path(root_s)
            for name in files + dirs:
                item = root / name
                os.chown(item, uid, gid, follow_symlinks=False)
            os.chown(root, uid, gid, follow_symlinks=False)
        return
    if shutil.which("sudo") is None:
        raise RuntimeError("sudo is required to restore/chown disposable foreign-owned test repositories")
    p = subprocess.run(
        ["sudo", "-n", "chown", "-R", f"{uid}:{gid}", "--", str(path)],
        env=env, text=True, capture_output=True, check=False,
    )
    if p.returncode != 0:
        raise RuntimeError(
            f"sudo -n chown -R {uid}:{gid} failed for disposable repository {path}: "
            f"exit={p.returncode} stdout={p.stdout!r} stderr={p.stderr!r}"
        )


def prepare_repo(repo: Path, env: dict[str, str]) -> None:
    repo.mkdir()
    run(["git", "init", "-q", str(repo)], env, 0)
    run(["git", "-C", str(repo), "config", "user.name", "Ownership Test"], env, 0)
    run(["git", "-C", str(repo), "config", "user.email",
         "ownership-test@example.invalid"], env, 0)
    (repo / "tracked.txt").write_text("ownership boundary fixture\n", encoding="utf-8")
    run(["git", "-C", str(repo), "add", "tracked.txt"], env, 0)
    run(["git", "-C", str(repo), "commit", "-qm", "fixture"], env, 0)


def assert_tree_owners(repos: list[Path], uid: int, gid: int, phase: str) -> None:
    for repo in repos:
        for root_s, dirs, files in os.walk(repo, topdown=True, followlinks=False):
            root = Path(root_s)
            for path in [root, *(root / name for name in dirs + files)]:
                actual = owner(path)
                relative = path.relative_to(repo)
                print(f"OWNERSHIP_{phase} path={relative or Path('.')} uid={actual[0]} gid={actual[1]}")
                if actual != (uid, gid):
                    raise AssertionError(
                        f"ownership mismatch during {phase}: {path} is {actual}, expected {(uid, gid)}"
                    )


def verify_production_runner_git_cwd() -> None:
    runner = Path(__file__).resolve().parents[1] / "build" / "run-production-build.ksh"
    if not runner.is_file():
        raise AssertionError(f"production runner missing: {runner}")
    source = runner.read_text(encoding="utf-8")
    required = [
        'git -C "$TARGET" status --short > "$LOGDIR/target-changed-paths.txt"',
        'git -C "$TARGET" diff --stat > "$LOGDIR/target-diff-stat.txt"',
        'git -C "$TARGET" diff --check',
    ]
    for command in required:
        if command not in source:
            raise AssertionError(f"production runner is missing target-qualified Git command: {command}")
    forbidden = [
        'git status --short > "$LOGDIR/target-changed-paths.txt"',
        'git diff --stat > "$LOGDIR/target-diff-stat.txt"',
        'git diff --check',
    ]
    for command in forbidden:
        if command in source:
            raise AssertionError(f"production runner contains wrong-CWD Git command: {command}")

    for number, line in enumerate(source.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("#") or "git " not in stripped:
            continue
        if "BUILDVERSION_EXEC=" in stripped:
            continue
        if "git config --global" in stripped:
            continue
        if 'git -C "$TARGET"' in stripped:
            continue
        raise AssertionError(
            f"unqualified/unaudited Git invocation in production runner line {number}: {stripped}"
        )

    buildversion = next((line for line in source.splitlines()
                         if "BUILDVERSION_EXEC=" in line), "")
    if "git describe --always --all --long --dirty" not in buildversion:
        raise AssertionError("BUILDVERSION_EXEC no longer uses the expected git describe command")
    source_cd = source.find('cd "$TARGET/usr/src"')
    buildversion_at = source.find("BUILDVERSION_EXEC=")
    nightly_at = source.find("production_capture_nightly")
    if min(source_cd, buildversion_at, nightly_at) < 0 or not (
        source_cd < buildversion_at < nightly_at
    ):
        raise AssertionError(
            "BUILDVERSION_EXEC/nightly must remain after cd into the pinned illumos source tree"
        )
    print("PASS production-runner-git-cwd=ALL_REPOSITORY_COMMANDS_TARGET_QUALIFIED")
    print("PASS BUILDVERSION_EXEC=RUNS_FROM_PINNED_ILLUMOS_SOURCE_CONTEXT")


def run_regression(inject_assertion_failure: bool = False,
                   inject_second_transition_failure: bool = False) -> int:
    if shutil.which("git") is None or os.name != "posix":
        raise SystemExit("POSIX git ownership semantics required")
    verify_production_runner_git_cwd()

    original_uid = os.geteuid()
    original_gid = os.getegid()
    print(f"ORIGINAL_UID={original_uid}")
    print(f"ORIGINAL_GID={original_gid}")
    temp_path: Path | None = None

    try:
        with tempfile.TemporaryDirectory(prefix=PREFIX) as temp_s:
            temp_path = Path(temp_s)
            print(f"TEMPORARY_DIRECTORY_PATH={temp_path}")
            home = temp_path / "home"
            home.mkdir()
            env = os.environ.copy()
            env.update({
                "HOME": str(home),
                "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"),
                "GIT_CONFIG_NOSYSTEM": "1",
            })
            for name in ("SUDO_UID", "SUDO_GID", "GIT_CONFIG_COUNT",
                         "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0"):
                env.pop(name, None)

            foreign = pwd.getpwnam("nobody")
            if (foreign.pw_uid, foreign.pw_gid) == (original_uid, original_gid):
                raise RuntimeError("test process already runs as nobody; foreign-owner control is invalid")

            # Recreate the exact trust boundary: an outer GitHub workspace,
            # the approved pinned-target checkout, and another unapproved checkout.
            # All three are foreign-owned relative to this process (the OpenIndiana
            # guest is root while the sshfs-mounted workspace belongs to the runner).
            repos = [
                temp_path / "foreign-outer-workspace",
                temp_path / "foreign-approved-target",
                temp_path / "foreign-unapproved-target",
            ]
            try:
                # The finally encloses fixture creation and every ownership transition,
                # so partial setup/partial second transition is also restored.
                for repo in repos:
                    prepare_repo(repo, env)
                assert_tree_owners(repos, original_uid, original_gid, "BEFORE_TRANSITION")

                for index, repo in enumerate(repos):
                    if index == 1 and inject_second_transition_failure:
                        raise RuntimeError("INTENTIONAL_SECOND_OWNERSHIP_TRANSITION_FAILURE")
                    chown_tree(repo, foreign.pw_uid, foreign.pw_gid, env)
                assert_tree_owners(repos, foreign.pw_uid, foreign.pw_gid, "AFTER_TRANSITION")

                outer, target_repo, unlisted = repos

                # Demonstrate the Build #42 defect: the three old commands run
                # from an inherited outer workspace and are rejected by Git.
                wrong_cwd_commands = [
                    (["git", "status", "--short"], "status"),
                    (["git", "diff", "--stat"], "diff-stat"),
                    (["git", "diff", "--check"], "diff-check"),
                ]
                for command, label in wrong_cwd_commands:
                    p = run(command, env, cwd=outer)
                    if p.returncode == 0 or "dubious ownership" not in p.stderr.lower():
                        raise AssertionError(
                            f"wrong-CWD negative control failed for {label}: "
                            f"rc={p.returncode} stdout={p.stdout!r} stderr={p.stderr!r}"
                        )
                    print(f"PASS previous-wrong-cwd-{label}=REJECTED_OUTER_REPOSITORY")

                denied = run(
                    ["git", "-C", str(target_repo), "rev-parse", "HEAD"], env, cwd=outer
                )
                if denied.returncode == 0 or "dubious ownership" not in denied.stderr.lower():
                    raise AssertionError(
                        f"negative control failed: rc={denied.returncode}\n{denied.stderr}"
                    )
                print("PASS negative-control-without-safe-directory=REJECTED_FOREIGN_TARGET")

                exact = str(target_repo)
                run(["git", "config", "--global", "--add", "safe.directory", exact], env, 0)
                configured = run(
                    ["git", "config", "--global", "--get-all", "safe.directory"], env, 0
                ).stdout.splitlines()
                if configured != [exact] or "*" in configured:
                    raise AssertionError(f"unsafe safe.directory config: {configured!r}")
                print("PASS exact-safe-directory-entry=ONLY_ONE_TARGET_PATH")
                print("PASS wildcard-safe-directory=ABSENT")

                for command, label in [
                    (["rev-parse", "HEAD"], "rev-parse-HEAD"),
                    (["rev-parse", "HEAD^{tree}"], "rev-parse-tree"),
                    (["rev-parse", "--is-shallow-repository"], "shallow-state"),
                    (["status", "--short"], "status"),
                    (["diff", "--check"], "diff-check"),
                ]:
                    p = run(["git", "-C", exact, *command], env, 0, cwd=outer)
                    print(f"PASS approved-repository-{label}={p.stdout.strip() or 'OK'}")

                # These match the fixed runner statements exactly, but execute
                # while the process remains in the untrusted outer repository.
                fixed_runner_commands = [
                    (["git", "-C", exact, "status", "--short"], "status"),
                    (["git", "-C", exact, "diff", "--stat"], "diff-stat"),
                    (["git", "-C", exact, "diff", "--check"], "diff-check"),
                ]
                for command, label in fixed_runner_commands:
                    p = run(command, env, 0, cwd=outer)
                    print(f"PASS fixed-git-minus-C-target-{label}=SUCCESS_FROM_OUTER_CWD")

                still_outer_denied = run(["git", "status", "--short"], env, cwd=outer)
                if still_outer_denied.returncode == 0 or "dubious ownership" not in still_outer_denied.stderr.lower():
                    raise AssertionError(
                        f"outer repository became trusted: rc={still_outer_denied.returncode}\n"
                        f"{still_outer_denied.stderr}"
                    )
                print("PASS outer-repository=STILL_REJECTED_AFTER_TARGET_TRUST")

                still_denied = run(
                    ["git", "-C", str(unlisted), "rev-parse", "HEAD"], env, cwd=outer
                )
                if still_denied.returncode == 0 or "dubious ownership" not in still_denied.stderr.lower():
                    raise AssertionError(
                        f"unlisted repository was trusted: rc={still_denied.returncode}\n"
                        f"{still_denied.stderr}"
                    )
                print("PASS unlisted-foreign-repository=STILL_REJECTED")

                if inject_assertion_failure:
                    raise AssertionError("INTENTIONAL_CLEANUP_NEGATIVE_CONTROL_ASSERTION")
            finally:
                active_error = sys.exc_info()[1]
                restore_errors: list[str] = []
                # Restore every repository, including one only partially transitioned.
                for repo in repos:
                    try:
                        chown_tree(repo, original_uid, original_gid, env)
                    except Exception as exc:  # preserve the primary assertion/command failure
                        restore_errors.append(f"{repo}: {type(exc).__name__}: {exc}")
                if not restore_errors:
                    assert_tree_owners(repos, original_uid, original_gid, "AFTER_RESTORATION")
                if restore_errors:
                    detail = "ownership restoration failed: " + "; ".join(restore_errors)
                    if active_error is not None:
                        if hasattr(active_error, "add_note"):
                            active_error.add_note(detail)
                        print(detail, file=sys.stderr)
                    else:
                        raise RuntimeError(detail)
    except BaseException:
        # TemporaryDirectory.__exit__ has already run at this point. Report cleanup
        # without replacing the original assertion or subprocess exception.
        if temp_path is not None and not temp_path.exists():
            print("TEMPORARY_DIRECTORY_CLEANUP=PASS")
        elif temp_path is not None:
            print(f"TEMPORARY_DIRECTORY_CLEANUP=FAIL path_still_exists={temp_path}", file=sys.stderr)
        raise

    if temp_path is None or temp_path.exists():
        raise RuntimeError(f"TemporaryDirectory cleanup did not remove {temp_path}")
    print("TEMPORARY_DIRECTORY_CLEANUP=PASS")
    if not inject_assertion_failure and not inject_second_transition_failure:
        print("GIT_SAFE_DIRECTORY_OWNERSHIP_REGRESSION=PASS")
        print("EXIT_CODE=0")
    return 0


def verify_failure_cleanup_control(flag: str, expected_error: str, label: str) -> int:
    command = [sys.executable, str(Path(__file__).resolve()), flag]
    p = subprocess.run(command, text=True, capture_output=True, check=False)
    paths = re.findall(r"(?m)^TEMPORARY_DIRECTORY_PATH=(.+)$", p.stdout)
    ok = (
        p.returncode != 0
        and expected_error in p.stderr
        and "TEMPORARY_DIRECTORY_CLEANUP=PASS" in p.stdout
        and "OWNERSHIP_AFTER_RESTORATION path=" in p.stdout
        and "GIT_SAFE_DIRECTORY_OWNERSHIP_REGRESSION=PASS" not in p.stdout
        and len(paths) == 1
        and not Path(paths[0]).exists()
        and "PermissionError" not in p.stderr
    )
    print(f"{label}_CHILD_STDOUT_BEGIN")
    print(p.stdout, end="")
    print(f"{label}_CHILD_STDOUT_END")
    print(f"{label}_CHILD_STDERR_BEGIN", file=sys.stderr)
    print(p.stderr, end="", file=sys.stderr)
    print(f"{label}_CHILD_STDERR_END", file=sys.stderr)
    print(f"{label}_CHILD_EXIT_CODE={p.returncode}")
    if not ok:
        raise AssertionError(
            f"{label} failed: original failure must remain visible, temporary path "
            "must be absent, and no PermissionError may mask it"
        )
    print(f"PASS {label.lower()}=ORIGINAL_FAILURE_PRESERVED")
    print(f"{label}=PASS")
    print("EXIT_CODE=0")
    return 0


def verify_cleanup_negative_control() -> int:
    return verify_failure_cleanup_control(
        "--inject-assertion-failure",
        "AssertionError: INTENTIONAL_CLEANUP_NEGATIVE_CONTROL_ASSERTION",
        "CLEANUP_NEGATIVE_CONTROL",
    )


def verify_second_transition_negative_control() -> int:
    return verify_failure_cleanup_control(
        "--inject-second-transition-failure",
        "RuntimeError: INTENTIONAL_SECOND_OWNERSHIP_TRANSITION_FAILURE",
        "SECOND_TRANSITION_CLEANUP_NEGATIVE_CONTROL",
    )


def assert_no_orphan_temp_dirs() -> int:
    leftovers = sorted(Path(tempfile.gettempdir()).glob(PREFIX + "*"))
    print(f"TEMPORARY_DIRECTORY_ORPHANS={len(leftovers)}")
    if leftovers:
        for path in leftovers:
            print(f"ORPHAN_TEMPORARY_DIRECTORY={path}", file=sys.stderr)
        return 1
    print("NO_ORPHAN_TEMPORARY_DIRECTORIES=PASS")
    print("EXIT_CODE=0")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inject-assertion-failure", action="store_true")
    parser.add_argument("--inject-second-transition-failure", action="store_true")
    parser.add_argument("--verify-cleanup-negative-control", action="store_true")
    parser.add_argument("--verify-second-transition-negative-control", action="store_true")
    parser.add_argument("--assert-no-orphan-temp-dirs", action="store_true")
    args = parser.parse_args()
    if args.verify_cleanup_negative_control:
        return verify_cleanup_negative_control()
    if args.verify_second_transition_negative_control:
        return verify_second_transition_negative_control()
    if args.assert_no_orphan_temp_dirs:
        return assert_no_orphan_temp_dirs()
    return run_regression(
        inject_assertion_failure=args.inject_assertion_failure,
        inject_second_transition_failure=args.inject_second_transition_failure,
    )


if __name__ == "__main__":
    raise SystemExit(main())
