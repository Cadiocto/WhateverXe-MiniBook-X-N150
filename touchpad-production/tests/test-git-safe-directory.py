#!/usr/bin/env python3
"""Exercise Git's dubious-ownership protection and one-path safe.directory fix."""
from __future__ import annotations

import os
from pathlib import Path
import pwd
import shutil
import subprocess
import tempfile


def run(command: list[str], env: dict[str, str], expected: int | None = None):
    p = subprocess.run(command, env=env, text=True, capture_output=True, check=False)
    if expected is not None and p.returncode != expected:
        raise AssertionError(
            f"command={command!r} rc={p.returncode} expected={expected}\n"
            f"stdout={p.stdout}\nstderr={p.stderr}"
        )
    return p


def main() -> int:
    if shutil.which("git") is None or os.name != "posix":
        raise SystemExit("POSIX git ownership semantics required")
    with tempfile.TemporaryDirectory(prefix="chuwi-safe-directory-") as temp_s:
        temp = Path(temp_s)
        home = temp / "home"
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
        repos = [temp / "foreign-approved", temp / "foreign-unapproved"]
        for repo in repos:
            repo.mkdir()
            run(["git", "init", "-q", str(repo)], env, 0)
            run(["git", "-C", str(repo), "config", "user.name", "Ownership Test"], env, 0)
            run(["git", "-C", str(repo), "config", "user.email",
                 "ownership-test@example.invalid"], env, 0)
            (repo / "tracked.txt").write_text(
                "ownership boundary fixture\n", encoding="utf-8"
            )
            run(["git", "-C", str(repo), "add", "tracked.txt"], env, 0)
            run(["git", "-C", str(repo), "commit", "-qm", "fixture"], env, 0)

        # Only disposable test repositories are re-owned, never the project checkout.
        for repo in repos:
            if os.geteuid() == 0:
                for path in [repo, *repo.rglob("*")]:
                    os.chown(path, foreign.pw_uid, foreign.pw_gid)
            else:
                chown = subprocess.run(
                    ["sudo", "-n", "chown", "-R",
                     f"{foreign.pw_uid}:{foreign.pw_gid}", str(repo)],
                    env=env, text=True, capture_output=True, check=False,
                )
                if chown.returncode != 0:
                    raise RuntimeError(
                        "sudo chown is required to build the disposable foreign-UID fixture; "
                        f"exit={chown.returncode} stderr={chown.stderr}"
                    )

        denied = run(["git", "-C", str(repos[0]), "rev-parse", "HEAD"], env)
        if denied.returncode == 0 or "dubious ownership" not in denied.stderr.lower():
            raise AssertionError(
                f"negative control failed: rc={denied.returncode}\n{denied.stderr}"
            )
        print("PASS negative-control-without-safe-directory=REJECTED_FOREIGN_REPO")

        exact = str(repos[0])
        run(["git", "config", "--global", "--add", "safe.directory", exact], env, 0)
        configured = run(
            ["git", "config", "--global", "--get-all", "safe.directory"], env, 0
        ).stdout.splitlines()
        if configured != [exact] or "*" in configured:
            raise AssertionError(f"unsafe safe.directory config: {configured!r}")
        print("PASS exact-safe-directory-entry=ONLY_ONE_EXACT_PATH")

        for command, label in [
            (["rev-parse", "HEAD"], "rev-parse-HEAD"),
            (["rev-parse", "HEAD^{tree}"], "rev-parse-tree"),
            (["rev-parse", "--is-shallow-repository"], "shallow-state"),
            (["status", "--short"], "status"),
            (["diff", "--check"], "diff-check"),
        ]:
            p = run(["git", "-C", exact, *command], env, 0)
            print(f"PASS approved-repository-{label}={p.stdout.strip() or 'OK'}")

        still_denied = run(
            ["git", "-C", str(repos[1]), "rev-parse", "HEAD"], env
        )
        if still_denied.returncode == 0 or "dubious ownership" not in still_denied.stderr.lower():
            raise AssertionError(
                f"unlisted repository was trusted: rc={still_denied.returncode}\n"
                f"{still_denied.stderr}"
            )
        print("PASS unlisted-foreign-repository=STILL_REJECTED")
        print("GIT_SAFE_DIRECTORY_OWNERSHIP_REGRESSION=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
