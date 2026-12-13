#!/usr/bin/env python3
"""Single-manifest validation and exact-order target replay for the touchpad series."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import hashlib
import re
import subprocess
import sys

MANIFEST_NAME = "SHA256SUMS-PATCH-SERIES-0001-0026.txt"
REQUIRED_SERIES_COUNT = 26
PATCH_RE = re.compile(r"^(\d{4})-[A-Za-z0-9._-]+\.patch$")
EXPECTED_COMMIT = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
EXPECTED_TREE = "9d4100ed5e07833d4ccabb21341749c11dbfb6ee"


@dataclass(frozen=True)
class Patch:
    number: int
    origin: str
    filename: str
    path: Path
    sha256: str


def load_series(production_root: Path) -> list[Patch]:
    patches_root = production_root / "patches"
    manifest = patches_root / MANIFEST_NAME
    bootstrap = (
        patches_root / "bootstrap" / "extracted" /
        "phaseh-production-patch-bundle" / "patches"
    )
    if not manifest.is_file():
        raise SystemExit(f"canonical patch manifest missing: {manifest}")

    records: list[Patch] = []
    seen_names: set[str] = set()
    for line_no, raw in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split()
        if len(fields) != 2:
            raise SystemExit(f"malformed manifest line {line_no}: {raw!r}")
        expected, relpath = fields
        if not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise SystemExit(f"invalid SHA-256 on manifest line {line_no}")

        rel = PurePosixPath(relpath)
        if rel.is_absolute() or len(rel.parts) != 2 or ".." in rel.parts:
            raise SystemExit(f"unsafe patch path on manifest line {line_no}: {relpath}")
        origin, filename = rel.parts
        match = PATCH_RE.fullmatch(filename)
        if match is None:
            raise SystemExit(f"invalid patch filename on line {line_no}: {filename}")
        number = int(match.group(1))
        expected_number = len(records) + 1
        if number != expected_number:
            raise SystemExit(
                f"patch order mismatch on line {line_no}: "
                f"expected {expected_number:04d}, got {filename}"
            )
        if filename in seen_names:
            raise SystemExit(f"duplicate patch filename: {filename}")
        seen_names.add(filename)

        if origin == "BOOTSTRAP":
            patch_path = bootstrap / filename
        elif origin in ("OVERRIDE", "LATE"):
            patch_path = patches_root / filename
        else:
            raise SystemExit(f"unknown patch origin on line {line_no}: {origin}")
        if not patch_path.is_file():
            raise SystemExit(f"manifest patch missing: {origin}/{filename}")
        actual = hashlib.sha256(patch_path.read_bytes()).hexdigest()
        if actual != expected:
            raise SystemExit(
                f"SHA-256 mismatch for {origin}/{filename}: "
                f"expected {expected}, got {actual}"
            )
        records.append(Patch(number, origin, filename, patch_path, actual))

    if len(records) != REQUIRED_SERIES_COUNT:
        raise SystemExit(
            f"canonical patch series must contain exactly {REQUIRED_SERIES_COUNT} "
            f"entries; found {len(records)}"
        )
    if [p.number for p in records] != list(range(1, len(records) + 1)):
        raise SystemExit("manifest sequence is not contiguous from 0001")
    return records


def run(command: list[str], cwd: Path, log, label: str, patch: Patch | None = None) -> None:
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)
    output = result.stdout + result.stderr
    if output:
        log.write(output)
        if not output.endswith("\n"):
            log.write("\n")
        log.flush()
        print(output, end="" if output.endswith("\n") else "\n")
    if result.returncode != 0:
        tag = f"{patch.number:04d}/{patch.origin}/{patch.filename}" if patch else label
        log.write(f"PATCH_FAILURE={tag} STAGE={label} RC={result.returncode}\n")
        log.flush()
        # Expose the exact LPSS source after PATCH25 when PATCH26 context fails.
        if patch is not None and patch.number == 26:
            source = cwd / "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c"
            if source.is_file():
                source_lines = source.read_text(encoding="utf-8").splitlines()
                anchors = [
                    i for i, line in enumerate(source_lines)
                    if "sc_exec_cfg.max_read" in line
                    or "sc_exec_cfg.max_write" in line
                    or "sc_exec_cfg.bar_size" in line
                    or "lpss_i2c_transfer(lpss_i2c_t" in line
                    or "LPSS_I2C_MAX_XFER" in line
                    or "LPSS_I2C_CONTROLLER_NAME" in line
                ]
                log.write("PATCH_0026_TARGET_CONTEXT_BEGIN\\n")
                for i in anchors:
                    lo, hi = max(0, i - 6), min(len(source_lines), i + 9)
                    log.write(f"--- source lines {lo + 1}-{hi} ---\\n")
                    for n in range(lo, hi):
                        log.write(f"{n + 1}: {source_lines[n]}\\n")
                log.write("PATCH_0026_TARGET_CONTEXT_END\\n")
                log.flush()
                print("PATCH_0026_TARGET_CONTEXT_BEGIN")
                for i in anchors:
                    lo, hi = max(0, i - 6), min(len(source_lines), i + 9)
                    print(f"--- source lines {lo + 1}-{hi} ---")
                    for n in range(lo, hi):
                        print(f"{n + 1}: {source_lines[n]}")
                print("PATCH_0026_TARGET_CONTEXT_END")
        if patch is not None and patch.number == 26 and label == "CHECK":
            # Diagnose PATCH26's failing LPSS hunk without masking the hard failure.
            for option in ("--ignore-space-change", "--ignore-whitespace",
                           "--recount", "--unidiff-zero"):
                probe = subprocess.run(
                    ["git", "apply", option, "--check", str(patch.path)],
                    cwd=cwd, text=True, capture_output=True, check=False,
                )
                detail = (probe.stdout + probe.stderr).strip().replace("\n", " | ")
                line = f"PATCH26_DIAG_{option.lstrip('-').replace('-', '_').upper()}_RC={probe.returncode} {detail}\n"
                log.write(line)
                log.flush()
                print(line, end="")
            source = cwd / "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c"
            if source.is_file():
                source_lines = source.read_text(encoding="utf-8").splitlines()
                for n in range(814, min(830, len(source_lines))):
                    line = f"PATCH26_SOURCE_REPR_{n + 1}={source_lines[n]!r}\n"
                    log.write(line)
                    print(line, end="")
                log.flush()
            reject = subprocess.run(
                ["git", "apply", "--reject", "--verbose", str(patch.path)],
                cwd=cwd, text=True, capture_output=True, check=False,
            )
            reject_output = (reject.stdout + reject.stderr)
            log.write(f"PATCH26_REJECT_DIAGNOSTIC_RC={reject.returncode}\n")
            log.write(reject_output)
            if reject_output and not reject_output.endswith("\n"):
                log.write("\n")
            for rejected in cwd.rglob("*.rej"):
                log.write(f"PATCH26_REJECT_FILE={rejected.relative_to(cwd)}\n")
                log.write(rejected.read_text(encoding="utf-8", errors="replace"))
                log.write("\n")
            log.flush()
            print(f"PATCH26_REJECT_DIAGNOSTIC_RC={reject.returncode}")
            if reject_output:
                print(reject_output, end="" if reject_output.endswith("\n") else "\n")
        raise SystemExit(f"patch series {label} failed: {tag} (rc={result.returncode})")


def validate(production_root: Path) -> list[Patch]:
    records = load_series(production_root)
    for patch in records:
        run(
            ["git", "apply", "--stat", str(patch.path)],
            production_root,
            _NullLog(),
            "SYNTAX",
            patch,
        )
        print(f"PATCH_SYNTAX_PASS={patch.number:04d}/{patch.filename}")
    print(f"PATCH_SERIES_COUNT={len(records)}")
    print("PATCH_SERIES_MANIFEST_SHA_AND_SYNTAX=PASS")
    return records


class _NullLog:
    def write(self, _value: str) -> None:
        pass

    def flush(self) -> None:
        pass


def replay(target: Path, production_root: Path, log_path: Path) -> None:
    if not target.is_dir() or not (target / ".git").exists():
        raise SystemExit(f"target tree is not a git checkout: {target}")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=target, text=True
    ).strip()
    tree = subprocess.check_output(
        ["git", "rev-parse", "HEAD^{tree}"], cwd=target, text=True
    ).strip()
    shallow = subprocess.check_output(
        ["git", "rev-parse", "--is-shallow-repository"], cwd=target, text=True
    ).strip()
    if head != EXPECTED_COMMIT or tree != EXPECTED_TREE or shallow != "false":
        raise SystemExit(
            "target identity mismatch: "
            f"HEAD={head} TREE={tree} SHALLOW={shallow}"
        )
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=target,
        text=True, capture_output=True, check=True,
    ).stdout
    if status.strip():
        raise SystemExit("target tree must be clean before patch replay")

    records = load_series(production_root)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"PATCH_SERIES_COUNT={len(records)}\n")
        log.flush()
        for patch in records:
            identity = f"{patch.number:04d}/{patch.origin}/{patch.filename}"
            log.write(f"APPLY {identity} SHA256={patch.sha256}\n")
            log.flush()
            print(f"APPLY {identity} SHA256={patch.sha256}")
            run(["git", "apply", "--stat", str(patch.path)], target, log, "STAT", patch)
            run(["git", "apply", "--check", str(patch.path)], target, log, "CHECK", patch)
            run(["git", "apply", str(patch.path)], target, log, "APPLY", patch)
            run(["git", "diff", "--check"], target, log, "DIFF_CHECK", patch)
            log.write(f"PASS {identity}\n")
            log.flush()
            print(f"PASS {identity}")
        final_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=target, text=True
        ).strip()
        final_tree = subprocess.check_output(
            ["git", "rev-parse", "HEAD^{tree}"], cwd=target, text=True
        ).strip()
        if final_head != EXPECTED_COMMIT or final_tree != EXPECTED_TREE:
            raise SystemExit("PATCH_REPLAY_CHANGED_BASE_IDENTITY")
        log.write(f"PATCH_SERIES_COUNT={len(records)}\n")
        log.write(f"BASE_HEAD_UNCHANGED={final_head}\n")
        log.write(f"BASE_TREE_UNCHANGED={final_tree}\n")
        log.write("PATCH_SERIES_REPLAY=PASS\n")
        log.flush()
    print(f"PATCH_SERIES_COUNT={len(records)}")
    print("PATCH_SERIES_REPLAY=PASS")


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[1] == "validate":
        validate(Path(argv[2]).resolve())
        return 0
    if len(argv) == 5 and argv[1] == "replay":
        replay(Path(argv[2]).resolve(), Path(argv[3]).resolve(), Path(argv[4]))
        return 0
    raise SystemExit(
        "usage: apply-patch-series.py validate PRODUCTION_ROOT\n"
        "   or: apply-patch-series.py replay TARGET_TREE PRODUCTION_ROOT LOG_PATH"
    )


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
