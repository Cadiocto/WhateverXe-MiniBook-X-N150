#!/usr/bin/env python3
"""Exercise the manifest parser and ordered replay without pretending to be illumos."""
from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile


def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def main() -> int:
    helper = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(prefix="touchpad-series-test-") as temp:
        base = Path(temp)
        production = base / "touchpad-production"
        patch_root = production / "patches"
        bootstrap = (
            patch_root / "bootstrap" / "extracted" /
            "phaseh-production-patch-bundle" / "patches"
        )
        target = base / "target"
        bootstrap.mkdir(parents=True)
        patch_root.mkdir(parents=True, exist_ok=True)
        target.mkdir()
        (target / "README").write_text("fixture base\n", encoding="utf-8")
        for command in (
            ["git", "init", "-q"],
            ["git", "config", "user.email", "touchpad-test@example.invalid"],
            ["git", "config", "user.name", "Touchpad Fixture"],
            ["git", "add", "README"],
            ["git", "commit", "-qm", "fixture base"],
        ):
            result = run(command, target)
            if result.returncode:
                raise RuntimeError(result.stderr or result.stdout)

        rows: list[str] = []
        for number in range(1, 25):
            seq = f"{number:04d}"
            filename = f"{seq}-fixture.patch"
            if number in {2, 3, 4, 6, 7, 10, 11, 12, 13}:
                origin = "BOOTSTRAP"
                destination = bootstrap / filename
            elif number in {1, 5, 8, 9, 15, 17}:
                origin = "OVERRIDE"
                destination = patch_root / filename
            else:
                origin = "LATE"
                destination = patch_root / filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            path = f"fixture/{seq}.txt"
            patch = (
                f"diff --git a/{path} b/{path}\n"
                "new file mode 100644\n"
                "--- /dev/null\n"
                f"+++ b/{path}\n"
                "@@ -0,0 +1 @@\n"
                f"+patch-{seq}\n"
            )
            destination.write_text(patch, encoding="utf-8")
            digest = hashlib.sha256(destination.read_bytes()).hexdigest()
            rows.append(f"{digest}  {origin}/{filename}")

        manifest = patch_root / "SHA256SUMS-PATCH-SERIES-0001-0024.txt"
        manifest.write_text("\n".join(rows) + "\n", encoding="utf-8")
        validate = run([sys.executable, str(helper), "validate", str(production)], base)
        if validate.returncode:
            raise RuntimeError(validate.stdout + validate.stderr)
        replay_log = base / "patch-application.log"
        replay = run(
            [sys.executable, str(helper), "replay", str(target),
             str(production), str(replay_log)],
            base,
        )
        if replay.returncode:
            raise RuntimeError(replay.stdout + replay.stderr)
        log = replay_log.read_text(encoding="utf-8")
        apply_count = sum(line.startswith("APPLY ") for line in log.splitlines())
        pass_count = sum(line.startswith("PASS ") for line in log.splitlines())
        target_count = len(list((target / "fixture").glob("*.txt")))
        assert apply_count == pass_count == target_count == 24
        assert "PATCH_SERIES_REPLAY=PASS" in log

        first = patch_root / "0001-fixture.patch"
        first.write_text(first.read_text(encoding="utf-8") + "# tamper\n", encoding="utf-8")
        negative = run([sys.executable, str(helper), "validate", str(production)], base)
        assert negative.returncode != 0, "tampered patch unexpectedly passed SHA validation"

        print("MANIFEST_SYNTHETIC_24_PATCH_VALIDATE=PASS")
        print("MANIFEST_SYNTHETIC_24_PATCH_REPLAY=PASS")
        print("MANIFEST_SYNTHETIC_24_PATCH_APPLY_PASS_RECORDS=24/24")
        print("MANIFEST_SYNTHETIC_SHA_NEGATIVE_CONTROL=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
