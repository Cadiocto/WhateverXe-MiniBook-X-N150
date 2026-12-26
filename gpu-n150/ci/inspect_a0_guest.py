#!/usr/bin/env python3
"""Independent fail-closed A0 acceptance gate, run inside OI before A1 starts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys

CI = Path(__file__).resolve().parent
sys.path.insert(0, str(CI))
from object_dep_pairs import scan_tree, check_link_object_inputs
import tl01_linkage

NEEDED = {
    "drm_core": ["fs/specfs"],
    "linuxkpi": ["misc/drm_core"],
    "drm_helpers": ["misc/linuxkpi"],
    "drm_kms": ["misc/drm_core", "misc/linuxkpi", "misc/drm_helpers"],
    "headless64/i915n": ["misc/drm_core", "misc/linuxkpi", "misc/drm_helpers"],
    "display64/i915n": ["misc/drm_core", "misc/linuxkpi", "misc/drm_helpers",
                        "misc/drm_kms", "misc/gfx_private"],
}
ELFS = {
    "drm_core": "drm_core/obj64/drm_core",
    "linuxkpi": "linuxkpi/obj64/linuxkpi",
    "drm_helpers": "drm_helpers/obj64/drm_helpers",
    "drm_kms": "drm_kms/obj64/drm_kms",
    "headless64/i915n": "i915n/headless64/i915n",
    "display64/i915n": "i915n/display64/i915n",
}
ADLN_OBJECTS = {
    "adln_stolen_memory.o", "adln_illumos_pci_config_adapter.o",
    "adln_amd64_pa.o", "adln_bar_inventory.o",
    "adln_pci_resources.o", "adln_pci_ranges.o",
    "adln_framebuffer_preserve.o",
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


def command(*args: str) -> str:
    proc = sp.run(list(args), stdout=sp.PIPE, stderr=sp.STDOUT,
                  text=True, errors="replace", check=False)
    require(proc.returncode == 0, f"command rc={proc.returncode}: {' '.join(args)}\n{proc.stdout[-4000:]}")
    return proc.stdout


def verify_source_export(src: Path, manifest: Path) -> dict:
    require(manifest.is_file() and not manifest.is_symlink(), "A0 source manifest missing")
    rows = manifest.read_text(encoding="utf-8").splitlines()
    require(bool(rows), "A0 source manifest is empty")
    seen = set()
    for row in rows:
        digest, rel = row.split("  ", 1)
        require(rel not in seen, "duplicate source manifest path: " + rel)
        seen.add(rel)
        target = src / rel
        require(target.is_file() and not target.is_symlink(), "missing/non-regular A0 source: " + rel)
        require(sha(target) == digest, "A0 source changed during build: " + rel)
    return {"files": len(seen), "manifest_sha256": sha(manifest)}


def verify_objects(intel: Path, evidence: Path) -> dict:
    inventory = scan_tree(intel)
    require(inventory.get("result") == "PASS",
            "A0 .o/.d inventory failed: " + repr(inventory.get("errors")))
    object_paths = sorted(p for p in intel.rglob("*.o") if p.is_file() and not p.is_symlink())
    depfile_paths = sorted(p for p in intel.rglob("*.d") if p.is_file() and not p.is_symlink())
    allowed_prefixes = (
        "drm_core/obj64/", "linuxkpi/obj64/", "drm_helpers/obj64/",
        "drm_kms/obj64/", "i915n/headless64/", "i915n/display64/",
    )
    unexpected_objects = [p.relative_to(intel).as_posix() for p in object_paths
                          if not p.relative_to(intel).as_posix().startswith(allowed_prefixes)]
    unexpected_depfiles = [p.relative_to(intel).as_posix() for p in depfile_paths
                           if not p.relative_to(intel).as_posix().startswith(allowed_prefixes)]
    require(not unexpected_objects, "A0 has objects outside the six expected module trees: " +
            repr(unexpected_objects))
    require(not unexpected_depfiles, "A0 has depfiles outside the six expected module trees: " +
            repr(unexpected_depfiles))
    object_manifest = "".join(f"{sha(p)}  {p.relative_to(intel).as_posix()}\n"
                              for p in object_paths)
    depfile_manifest = "".join(f"{sha(p)}  {p.relative_to(intel).as_posix()}\n"
                               for p in depfile_paths)
    object_manifest_path = evidence / "A0-all-module-object-files.sha256"
    depfile_manifest_path = evidence / "A0-all-module-dependency-files.sha256"
    object_manifest_path.write_text(object_manifest, encoding="utf-8")
    depfile_manifest_path.write_text(depfile_manifest, encoding="utf-8")
    expected_counts = {"headless": 158, "display": 292}
    object_counts = {}
    tus_counts = {}
    for variant, expected in expected_counts.items():
        base = intel / "i915n" / (variant + "64")
        objects = sorted((base / "obj").rglob("*.o"))
        require(len(objects) == expected,
                f"A0 i915n {variant} object count {len(objects)} != {expected}")
        require(all(p.is_file() and not p.is_symlink() and p.stat().st_size > 0 for p in objects),
                f"A0 i915n {variant} contains an empty/non-regular object")
        tus = evidence / f"A0-{variant}.tus"
        require(tus.is_file() and not tus.is_symlink(), f"missing A0 {variant} TU inventory")
        tus_count = len([line for line in tus.read_text().splitlines() if line.strip()])
        require(tus_count == expected, f"A0 {variant} TU count {tus_count} != {expected}")
        object_counts[variant] = len(objects)
        tus_counts[variant] = tus_count
    extra = sorted(p.name for p in intel.rglob("*.o") if p.name in ADLN_OBJECTS)
    require(not extra, "A0 negative control unexpectedly includes ADL-N objects: " + repr(extra))
    return {"pair_inventory": inventory,
            "objects": {"count": len(object_paths), "manifest_sha256": sha(object_manifest_path)},
            "depfiles": {"count": len(depfile_paths), "manifest_sha256": sha(depfile_manifest_path)},
            "i915_objects": object_counts, "i915_tus": tus_counts,
            "adln_object_negative_control": "PASS"}


def verify_linkers(intel: Path, evidence: Path) -> dict:
    invocations = evidence / "A0-ld-invocations.jsonl"
    require(invocations.is_file() and not invocations.is_symlink(), "A0 linker invocation log missing")
    rows = [json.loads(line) for line in invocations.read_text().splitlines() if line.strip()]
    require(len(rows) == 6, f"A0 expected exactly six linker invocations, got {len(rows)}")
    object_paths = [p.relative_to(intel) for p in intel.rglob("*.o") if p.is_file() and not p.is_symlink()]
    result = {}
    for suffix in NEEDED:
        hits = [row for row in rows if row.get("output", "").endswith("/" + suffix)]
        require(len(hits) == 1, "A0 expected exactly one link for " + suffix)
        row = hits[0]
        require(row.get("returncode") == 0, "A0 linker failed for " + suffix)
        argv = row.get("argv")
        require(isinstance(argv, list) and len(argv) > 2 and argv[1] == "-m",
                "A0 linker was not invoked through Solaris ld -m for " + suffix)
        module_prefix = {
            "drm_core": "drm_core/obj64/",
            "linuxkpi": "linuxkpi/obj64/",
            "drm_helpers": "drm_helpers/obj64/",
            "drm_kms": "drm_kms/obj64/",
            "headless64/i915n": "i915n/headless64/",
            "display64/i915n": "i915n/display64/",
        }[suffix]
        linked = check_link_object_inputs(argv, row.get("cwd", ""), object_paths, module_prefix)
        require(linked.get("result") == "PASS",
                "A0 linker object inventory mismatch for " + suffix + ": " + repr(linked))
        map_path = Path(row.get("map", ""))
        require(map_path.is_file() and not map_path.is_symlink() and map_path.stat().st_size > 0,
                "A0 missing/empty linker map for " + suffix)
        require(sha(map_path) == row.get("map_sha256"), "A0 linker map SHA mismatch for " + suffix)
        require(map_path.stat().st_size == row.get("map_size"),
                "A0 linker map size receipt mismatch for " + suffix)
        result[suffix] = {"output": row["output"], "map_sha256": sha(map_path),
                          "map_size": map_path.stat().st_size, "linked_objects": linked}
    drm_map = next(Path(row["map"]) for row in rows if row.get("output", "").endswith("/drm_core"))
    require("drm_module.a" in drm_map.read_text(encoding="utf-8", errors="replace"),
            "A0 drm_core map does not show drm_module.a")
    return result


def verify_elfs(intel: Path, evidence: Path) -> dict:
    result = {}
    for suffix, rel in ELFS.items():
        elf = intel / rel
        require(elf.is_file() and not elf.is_symlink() and elf.stat().st_size > 0,
                "A0 final ELF missing/empty: " + rel)
        header = command("readelf", "-hW", str(elf))
        require("ELF64" in header and "X86-64" in header and "REL (Relocatable file)" in header,
                "A0 ELF class/machine/type mismatch: " + rel)
        dynamic = command("elfdump", "-d", str(elf))
        require("SUNW_KMOD" in dynamic, "A0 ELF lacks SUNW_KMOD: " + rel)
        needed = sorted(words[3] for line in dynamic.splitlines()
                        if len(words := line.split()) >= 4 and words[1] == "NEEDED")
        require(needed == sorted(NEEDED[suffix]),
                f"A0 {rel} NEEDED mismatch: {needed!r}")
        symbols = command("readelf", "-Ws", str(elf))
        if suffix.endswith("/i915n"):
            require("lkpi_pci_attach" not in tl01_linkage.selected(symbols),
                    "A0 unexpected TL01 attach symbol: " + rel)
        definitions = set()
        for line in symbols.splitlines():
            parts = line.split()
            if (len(parts) >= 8 and parts[0].endswith(":") and
                    parts[4] in ("GLOBAL", "WEAK") and parts[6] != "UND" and
                    parts[5] in ("DEFAULT", "PROTECTED")):
                definitions.add(parts[7])
        require({"_init", "_info", "_fini"} <= definitions,
                "A0 module entry points missing: " + rel)
        relocs = command("readelf", "-Wr", str(elf))
        types = set(re.findall(r"\bR_X86_64_\w+", relocs))
        allowed = {"R_X86_64_64", "R_X86_64_32S", "R_X86_64_32",
                   "R_X86_64_PC32", "R_X86_64_PLT32", "R_X86_64_PC64", "R_X86_64_NONE"}
        require(bool(types) and types <= allowed, "A0 unexpected/missing relocation types: " + rel)
        sections = command("elfdump", "-c", str(elf))
        ctf = ".SUNW_ctf" in sections
        if suffix == "drm_core":
            require(ctf, "A0 drm_core has no .SUNW_ctf")
            ctf_text = command("/opt/onbld/bin/i386/ctfdump", "-t", str(elf))
            require("drm_device" in ctf_text, "A0 drm_core CTF lacks drm_device")
            (evidence / "A0-drm_core-ctf.txt").write_text(ctf_text, encoding="utf-8")
        (evidence / ("A0-" + suffix.replace("/", "-") + "-elf-header.txt")).write_text(header)
        result[suffix] = {"path": rel, "sha256": sha(elf), "size": elf.stat().st_size,
                          "needed": needed, "relocation_types": sorted(types),
                          "ctf_section": ctf, "entry_symbols": sorted({"_init", "_info", "_fini"} & definitions)}
    return result


def verify_rust(intel: Path, work: Path, evidence: Path) -> dict:
    trace_path = evidence / "A0-rust-trace.json"
    require(trace_path.is_file() and not trace_path.is_symlink(), "A0 Rust trace missing")
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    require(trace.get("schema") == "OI-N150-GPU-RUN012-A01-RUST-TRACE-1" and
            trace.get("source_set") == "A0" and trace.get("result") == "PASS",
            "A0 Rust trace schema/source/status mismatch")
    archive = work / "out/A0/cargo-target/x86_64-illumos-kmod/release/drm_module.a"
    require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size > 0,
            "A0 drm_module.a missing/empty")
    require(trace.get("archive", {}).get("sha256") == sha(archive), "A0 Rust archive SHA mismatch")
    final_elf = intel / "drm_core/obj64/drm_core"
    require(trace.get("final_drm_core", {}).get("sha256") == sha(final_elf),
            "A0 final drm_core SHA mismatch in Rust trace")
    patched = trace.get("patched_sources", {})
    require("drm-core/src/gem_reservation_owner.rs" not in patched,
            "A0 negative control unexpectedly compiled A1-only Rust source")
    require({"drm-facade-sys/src/bindings.rs", "drm-core/src/device.rs", "drm_core/src/fobj.rs", "drm_core/src/lib.rs", "drm-core/src/gem.rs", "drm-core/src/lib.rs", "drm_core/src/ffi/gem.rs", "drm_core/src/ffi/illumos.rs"} <= set(patched),
            "A0 Rust trace omits required baseline Rust sources")
    return {"archive_sha256": sha(archive), "trace_sha256": sha(trace_path),
            "negative_control": "gem_reservation_owner.rs absent"}


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("usage: inspect_a0_guest.py WORK EVIDENCE")
    work, evidence = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    src = work / "input/pair/A0"
    intel = src / "usr/src/uts/intel"
    results = {}
    failures = []

    def attempt(name, function):
        try:
            results[name] = {"result": "PASS", "details": function()}
            print("A0 independent", name, "PASS", flush=True)
        except Exception as exc:
            results[name] = {"result": "FAIL", "error": f"{type(exc).__name__}: {exc}"}
            failures.append(name)
            print("A0 independent", name, "FAIL", results[name]["error"], flush=True)

    attempt("source_export", lambda: verify_source_export(src, work / "input/pair/A0.sha256"))
    attempt("objects_and_depfiles", lambda: verify_objects(intel, evidence))
    attempt("linker_argv_and_maps", lambda: verify_linkers(intel, evidence))
    attempt("module_elf_ctf", lambda: verify_elfs(intel, evidence))
    proto = work / "input/gate/proto/root_i386"
    attempt("tl01_pci_linkage", lambda: tl01_linkage.check_tl05(
        intel / ELFS["linuxkpi"], intel / "linuxkpi/obj64/obj/lkpi_pci.o",
        {"unix": proto / "platform/i86pc/kernel/amd64/unix",
         "genunix": proto / "kernel/amd64/genunix"},
        evidence / "A0-guest-pci-linkage.tsv", "A0", work / "input/pair/A0.sha256"))
    attempt("rust_source_archive_link", lambda: verify_rust(intel, work, evidence))

    report = {
        "schema": "OI-N150-GPU-RUN012-A0-INDEPENDENT-GUEST-ACCEPT-1",
        "source_set": "A0",
        "result": "FAIL" if failures else "PASS",
        "failures": failures,
        "checks": results,
        "target_gate": "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67",
        "target_gate_tree": "9d4100ed5e07833d4ccabb21341749c11dbfb6ee",
    }
    out = evidence / "A0-independent-acceptance.json"
    out.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True, indent=2), flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, sp.CalledProcessError) as exc:
        print("A0 independent acceptance fatal:", exc, file=sys.stderr)
        raise SystemExit(1)
