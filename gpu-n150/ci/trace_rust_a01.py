#!/usr/bin/env python3
"""Trace RUN012 patch-0001 Rust sources into drm_module.a and final drm_core ELF."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys

REQUIRED = {
    "drm-facade-sys/src/bindings.rs": "drm-facade-sys",
    "drm-core/src/device.rs": "drm-core",
    "drm_core/src/fobj.rs": "drm-module",
    "drm_core/src/lib.rs": "drm-module",
    "drm-core/src/gem.rs": "drm-core",
    "drm-core/src/gem_reservation_owner.rs": "drm-core",
    "drm-core/src/lib.rs": "drm-core",
    "drm_core/src/ffi/gem.rs": "drm-module",
    "drm_core/src/ffi/illumos.rs": "drm-module",
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def normalise_depfile(text: str) -> str:
    return text.replace("\\\n", " ").replace("\\\r\n", " ")


def main() -> None:
    if len(sys.argv) != 9:
        raise SystemExit("usage: trace_rust_a01.py LABEL SRC CARGO_TARGET ARCHIVE LINK_ARGV LINKMAP FINAL_DRM_CORE_ELF OUTPUT_JSON")
    label, src_s, target_s, archive_s, argv_s, map_s, elf_s, report_s = sys.argv[1:]
    require(label in ("A0", "A1"), "unknown source set")
    src, target, archive = Path(src_s), Path(target_s), Path(archive_s)
    argv, linkmap, final_elf, report_path = (Path(argv_s), Path(map_s), Path(elf_s), Path(report_s))
    require(src.is_dir() and target.is_dir(), "missing Rust source or Cargo target root")
    require(archive.is_file() and not archive.is_symlink(), "missing regular drm_module.a")
    require(argv.is_file() and not argv.is_symlink(), "missing rust-link.sh argv receipt")
    require(linkmap.is_file() and linkmap.stat().st_size > 0, "missing drm_core link map")
    require(final_elf.is_file() and not final_elf.is_symlink(), "missing final drm_core ELF")
    require(not report_path.exists(), "Rust trace report already exists; refusing to overwrite evidence")

    depfiles = sorted(target.rglob("*.d"))
    require(depfiles, "Cargo emitted no dep-info files")
    found = {name: [] for name in REQUIRED}
    for depfile in depfiles:
        text = normalise_depfile(depfile.read_text(encoding="utf-8", errors="replace"))
        for suffix, crate in REQUIRED.items():
            expected_prefix = crate.replace("-", "_") + "-"
            if depfile.name.startswith(expected_prefix) and re.search(
                    r"(?:^|[\\/])" + re.escape(suffix) + r"(?:\s|$)", text):
                found[suffix].append(str(depfile.relative_to(target)))
    missing = [name for name, receipts in found.items() if not receipts]
    if label == "A0":
        # The new module exists only after patch 0001. A0 must prove the negative control.
        require(not found["drm-core/src/gem_reservation_owner.rs"],
                "A0 unexpectedly compiled gem_reservation_owner.rs")
        missing = [name for name in missing if name != "drm-core/src/gem_reservation_owner.rs"]
    require(not missing, "patched Rust source absent from Cargo dep-info: " + ", ".join(missing))

    link_args = argv.read_text(encoding="utf-8", errors="replace")
    require(str(archive) in link_args or archive.name in link_args,
            "rust-link.sh invocation does not reference the collected drm_module.a")
    map_text = linkmap.read_text(encoding="utf-8", errors="replace")
    require(archive.name in map_text,
            "drm_core link map does not identify drm_module.a as an input")
    nm = sp.run(["nm", "-A", str(archive)], stdout=sp.PIPE, stderr=sp.STDOUT,
                text=True, check=True)
    require(nm.stdout.strip(), "drm_module.a has no readable archive symbol table")

    fingerprint_files = sorted(target.rglob("*.json"))
    fingerprint_hits = []
    for path in fingerprint_files:
        if ".fingerprint" not in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if '"name":"drm-module"' in text or '"name":"drm-core"' in text:
            fingerprint_hits.append(str(path.relative_to(target)))

    report = {
        "schema": "OI-N150-GPU-RUN012-A01-RUST-TRACE-1",
        "source_set": label,
        "result": "PASS",
        "patched_sources": {
            name: {"crate": crate, "dep_info": receipts}
            for name, crate in REQUIRED.items() if (receipts := found[name])
        },
        "cargo_depfiles": [str(path.relative_to(target)) for path in depfiles],
        "cargo_fingerprint_receipts": fingerprint_hits,
        "archive": {"path": str(archive), "sha256": sha(archive), "size": archive.stat().st_size,
                    "nm_sha256": hashlib.sha256(nm.stdout.encode()).hexdigest()},
        "rust_link_argv": {"path": str(argv), "sha256": sha(argv)},
        "final_drm_core": {"path": str(final_elf), "sha256": sha(final_elf), "size": final_elf.stat().st_size},
        "link_map": {"path": str(linkmap), "sha256": sha(linkmap), "size": linkmap.stat().st_size},
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(label, "Rust source → Cargo archive → drm_core link evidence PASS")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sp.CalledProcessError) as exc:
        raise SystemExit("STOP " + str(exc))
