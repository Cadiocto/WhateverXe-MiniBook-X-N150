#!/usr/bin/env python3
"""Host-side static acceptance for one A0/A1 native build artifact set."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

CI = Path(__file__).resolve().parent
ROOT = CI.parents[1]
E = Path("evidence")
O = Path("outputs")
sys.path.insert(0, str(CI))
import inspect_elf
import tl01_linkage
import lkpi_abi
from object_dep_pairs import check_link_object_inputs, check_pair_names


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_inspection_inputs(label: str, scratch: Path) -> None:
    modules = scratch / "static-inputs/modules"
    providers = scratch / "static-inputs/providers"
    evidence = scratch / "evidence"
    modules.mkdir(parents=True)
    providers.mkdir(parents=True)
    evidence.mkdir()
    original_manifest = ROOT / "inputs/original.sha256"
    require(original_manifest.is_file(), "missing pinned Linux source hash manifest for KFPU inspection")
    shutil.copyfile(original_manifest, evidence / "original.sha256")
    for name in ("drm_core", "linuxkpi", "drm_helpers", "drm_kms", "headless", "display"):
        src = O / label / "modules" / name
        require(src.is_file(), f"{label}: missing module {name}")
        shutil.copyfile(src, modules / name)
        src_e = E / label / name
        dst_e = evidence / name
        dst_e.mkdir()
        for filename in ("elfdump-d.txt", "elfdump-r.txt", "nm.txt", "ctf.txt"):
            p = src_e / filename
            if p.is_file(): shutil.copyfile(p, dst_e / filename)
    for name in ("unix", "genunix", "specfs", "gfx_private"):
        src = O / "shared/sdk/providers" / name
        if src.is_file(): shutil.copyfile(src, providers / name)


def inspect_elf_set(label: str, scratch: Path) -> dict:
    old = Path.cwd()
    try:
        os.chdir(scratch)
        rc = inspect_elf.main()
        require(rc == 0, f"{label}: inspect_elf returned {rc}")
        result = json.loads(Path("evidence/inspection.json").read_text())
        require(set(result) == {"drm_core", "linuxkpi", "drm_helpers", "drm_kms", "headless", "display"},
                f"{label}: incomplete module inspection")
        require(all(v.get("result") == "PASS" for v in result.values()), f"{label}: an ELF gate failed")
        return result
    finally:
        os.chdir(old)


def verify_file_inventory(label: str, filename: str, suffix: str) -> int:
    """Verify every captured object/depfile hash against the collected bytes."""
    manifest = O / label / filename
    require(manifest.is_file(), f"{label}: missing {filename}")
    targets = set()
    for row in manifest.read_text(encoding="utf-8").splitlines():
        digest, rel = row.split("  ", 1)
        prefix = "usr/src/uts/intel/"
        require(rel.startswith(prefix), f"{label}: unexpected inventory path {rel}")
        tail = rel[len(prefix):]
        parts = Path(tail).parts
        require(len(parts) >= 3, f"{label}: malformed inventory path {rel}")
        if parts[0] == "i915n":
            target = O / label / "i915n" / Path(*parts[1:])
        elif parts[0] in {"drm_core", "linuxkpi", "drm_helpers", "drm_kms"}:
            target = O / label / "objects" / parts[0] / Path(*parts[1:])
        else:
            raise RuntimeError(f"{label}: unrecognized module in {rel}")
        require(target not in targets, f"{label}: duplicate inventory path {rel}")
        require(target.is_file() and not target.is_symlink(), f"{label}: missing collected file {rel}")
        require(target.stat().st_size > 0, f"{label}: empty collected file {rel}")
        require(sha(target) == digest, f"{label}: hash mismatch {rel}")
        require(target.suffix == suffix, f"{label}: wrong file suffix {rel}")
        targets.add(target)
    actual = set()
    for base in (O / label / "objects", O / label / "i915n"):
        if base.is_dir():
            actual.update(p for p in base.rglob("*" + suffix) if p.is_file() and not p.is_symlink())
    require(targets == actual, f"{label}: {filename} does not describe the exact collected {suffix} set")
    require(targets, f"{label}: empty {filename}")
    return len(targets)


def verify_object_dep_pairs(label: str) -> dict:
    """Independently require exact sibling .o/.d pairs across all four modules and both i915n variants."""
    object_manifest = O / label / "all-module-object-files.sha256"
    depfile_manifest = O / label / "dependency-files.sha256"
    require(object_manifest.is_file() and depfile_manifest.is_file(),
            f"{label}: missing object/depfile inventory manifests")
    prefix = "usr/src/uts/intel/"
    objects = []
    depfiles = []
    for row in object_manifest.read_text(encoding="utf-8").splitlines():
        _, rel = row.split("  ", 1)
        require(rel.startswith(prefix), f"{label}: invalid object inventory root {rel}")
        objects.append(Path(rel[len(prefix):]))
    for row in depfile_manifest.read_text(encoding="utf-8").splitlines():
        _, rel = row.split("  ", 1)
        require(rel.startswith(prefix), f"{label}: invalid dependency inventory root {rel}")
        depfiles.append(Path(rel[len(prefix):]))
    pair_report = check_pair_names(objects, depfiles)
    source_report_path = O / label / "object-dependency-pairs.json"
    require(source_report_path.is_file(), f"{label}: missing collector-side object/depfile pair report")
    source_report = json.loads(source_report_path.read_text(encoding="utf-8"))
    require(source_report.get("result") == "PASS", f"{label}: collector found incomplete object/depfile pairs")
    require(source_report.get("object_count") == pair_report["object_count"] and
            source_report.get("depfile_count") == pair_report["depfile_count"] and
            source_report.get("pair_count") == pair_report["pair_count"],
            f"{label}: collector and independent object/depfile counts disagree")
    require(pair_report["result"] == "PASS",
            f"{label}: incomplete .o/.d inventory: {pair_report['errors']} "
            f"missing_depfiles={pair_report['missing_depfiles']} "
            f"orphan_depfiles={pair_report['orphan_depfiles']}")
    return pair_report


def inspect_link_maps(label: str) -> dict:
    invocation_file = O / label / "link-maps/invocations.jsonl"
    maps_dir = O / label / "link-maps/maps"
    require(invocation_file.is_file(), f"{label}: missing linker invocation log")
    require(maps_dir.is_dir(), f"{label}: missing linker maps directory")
    rows = [json.loads(line) for line in invocation_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    expected = ("drm_core", "linuxkpi", "drm_helpers", "drm_kms", "headless64/i915n", "display64/i915n")
    module_prefixes = {
        "drm_core": "drm_core/obj64/",
        "linuxkpi": "linuxkpi/obj64/",
        "drm_helpers": "drm_helpers/obj64/",
        "drm_kms": "drm_kms/obj64/",
        "headless64/i915n": "i915n/headless64/",
        "display64/i915n": "i915n/display64/",
    }
    object_manifest = O / label / "all-module-object-files.sha256"
    require(object_manifest.is_file(), f"{label}: missing object inventory for linker verification")
    object_paths = []
    for line in object_manifest.read_text(encoding="utf-8").splitlines():
        _, rel = line.split("  ", 1)
        prefix = "usr/src/uts/intel/"
        require(rel.startswith(prefix), f"{label}: invalid object inventory path {rel}")
        object_paths.append(Path(rel[len(prefix):]))
    require(len(rows) == len(expected), f"{label}: unexpected number of linker invocations")
    result = {}
    for suffix in expected:
        hits = [row for row in rows if row.get("output", "").endswith("/" + suffix)]
        require(len(hits) == 1, f"{label}: expected exactly one link invocation for {suffix}")
        row = hits[0]
        require(row.get("returncode") == 0, f"{label}: linker failed for {suffix}")
        argv = row.get("argv", [])
        require(len(argv) > 1 and argv[1] == "-m", f"{label}: Solaris ld -m was not used for {suffix}")
        require(row.get("cwd"), f"{label}: linker invocation is missing its working directory for {suffix}")
        link_inputs = check_link_object_inputs(argv, row["cwd"], object_paths, module_prefixes[suffix])
        require(link_inputs["result"] == "PASS",
                f"{label}: linked object set differs from fresh inventory for {suffix}: {link_inputs}")
        collected = maps_dir / Path(row.get("map", "")).name
        require(collected.is_file() and not collected.is_symlink() and collected.stat().st_size > 0,
                f"{label}: missing/empty collected link map for {suffix}")
        require(row.get("map_size") == collected.stat().st_size,
                f"{label}: linker map size receipt mismatch for {suffix}")
        require(sha(collected) == row.get("map_sha256"),
                f"{label}: link-map SHA mismatch for {suffix}")
        if suffix == "drm_core":
            require("drm_module.a" in collected.read_text(encoding="utf-8", errors="replace"),
                    f"{label}: drm_core link map does not show drm_module.a input")
        result[suffix] = {"map": str(collected.relative_to(O / label)),
                          "sha256": sha(collected), "argv": argv,
                          "linked_objects": link_inputs}
    return result


def check_linuxkpi_family(directory: Path) -> None:
    """Require ABI 5 and the new private buffer and DMA interfaces."""
    old = {"lkpi_rb_insert", "lkpi_rb_erase"}
    versioned = {n + "_n150_5" for n in old}
    old |= {n + "_n150_4" for n in old}
    methods = {"drm_illumos_gem_private_" + kind for kind in ("init", "ready", "finish")}
    rust_init = {"drm_illumos_gem_private_init"}
    lifecycle = {"lkpi_pci_memory_fault", "lkpi_pci_io_closed", "lkpi_pci_io_enter",
                 "lkpi_pci_io_exit", "lkpi_pci_unbind_ok", "lkpi_pci_stop_begin",
                 "lkpi_dma_unmap_sg_checked", "lkpi_dma_free_coherent_checked",
                 "lkpi_drm_private_init", "lkpi_drm_private_done"}
    bar = {"lkpi_drmm_ioremap", "lkpi_ggtt_ioremap", "lkpi_ggtt_iounmap"}
    relevant = old | versioned | bar | lifecycle | methods | {"linuxkpi_check"}
    for name in ("drm_core", "linuxkpi", "drm_helpers", "drm_kms", "headless", "display"):
        raw = sp.check_output(["readelf", "-Ws", str(directory / name)], text=True, errors="replace")
        rows = {}
        for line in raw.splitlines():
            p = line.split()
            if len(p) >= 8 and p[0].endswith(":") and p[0][:-1].isdigit() and p[7] in relevant:
                rows.setdefault(p[7], set()).add(tuple(p[1:7]))
        require(not old.intersection(rows), f"{name}: legacy LinuxKPI rbtree symbols")
        if name == "drm_core":
            require(rows.keys() == methods and all(tl01_linkage.strong_func(v) for v in rows.values()),
                    "drm_core: expected the three private methods, no LinuxKPI back edge")
            continue
        actual = lkpi_abi.version(directory / name, name == "linuxkpi")
        require(actual == lkpi_abi.ABI, f"{name}: LinuxKPI ABI {actual:#x}")
        required = {"linuxkpi_check"}
        if name in ("headless", "display", "linuxkpi"):
            required |= bar | lifecycle
            required |= rust_init if name == "linuxkpi" else methods - rust_init
        if name != "drm_kms":
            required |= versioned
        require(required <= rows.keys(), f"{name}: incomplete LinuxKPI ABI markers")
        for symbol, entries in rows.items():
            if name == "linuxkpi" and symbol not in methods:
                require(tl01_linkage.strong_func(entries), f"weak or missing provider for {symbol}")
            else:
                require(len(entries) == 1 and all(r[2] in ("NOTYPE", "FUNC") and
                        r[3:] == ("GLOBAL", "DEFAULT", "UND") for r in entries),
                        f"{name}: invalid LinuxKPI import {symbol}")


def inspect_rust_trace(label: str) -> dict:
    trace = O / label / "rust/rust-trace.json"
    archive = O / label / "rust/drm_module.a"
    require(trace.is_file() and archive.is_file(), f"{label}: missing Rust archive/trace")
    report = json.loads(trace.read_text(encoding="utf-8"))
    require(report.get("schema") == "OI-N150-GPU-RUN012-A01-RUST-TRACE-1" and
            report.get("source_set") == label and report.get("result") == "PASS",
            f"{label}: invalid Rust trace schema/status")
    require(report.get("archive", {}).get("sha256") == sha(archive),
            f"{label}: copied drm_module.a differs from the traced archive")
    rust_link_argv = O / label / "rust/rust-link.argv"
    require(rust_link_argv.is_file() and
            sha(rust_link_argv) == report.get("rust_link_argv", {}).get("sha256"),
            f"{label}: collected rust-link.sh argv differs from the trace")
    dep_root = O / label / "rust/cargo-target"
    depfiles = sorted(dep_root.rglob("*.d"))
    require(depfiles, f"{label}: Cargo dependency files were not collected")
    dep_text = "\n".join(p.read_text(encoding="utf-8", errors="replace").replace("\\\n", " ")
                          for p in depfiles)
    import tl04_ddi
    tl04_ddi.verify_deps(label, dep_root / "deps")
    source_owners = {
        "drm-facade-sys/src/bindings.rs": "drm_facade_sys-",
        "drm-core/src/device.rs": "drm_core-",
        "drm_core/src/fobj.rs": "drm_module-",
        "drm_core/src/lib.rs": "drm_module-",
        "drm-core/src/gem.rs": "drm_core-",
        "drm-core/src/lib.rs": "drm_core-",
        "drm_core/src/ffi/gem.rs": "drm_module-",
        "drm_core/src/ffi/illumos.rs": "drm_module-",
    }
    for suffix, prefix in source_owners.items():
        hits = [p for p in depfiles if p.name.startswith(prefix) and
                suffix in p.read_text(encoding="utf-8", errors="replace").replace("\\\n", " ")]
        require(hits, f"{label}: Cargo dep-info does not tie {suffix} to {prefix} crate")
    reservation_hits = [p for p in depfiles if p.name.startswith("drm_core-") and
                        "drm-core/src/gem_reservation_owner.rs" in
                        p.read_text(encoding="utf-8", errors="replace").replace("\\\n", " ")]
    if label == "A1":
        require(reservation_hits, "A1: copied Cargo dep-info omits gem_reservation_owner.rs")
    else:
        require(not reservation_hits, "A0: negative control unexpectedly includes gem_reservation_owner.rs")
    sources = report.get("patched_sources", {})
    common = {"drm-facade-sys/src/bindings.rs", "drm-core/src/device.rs", "drm_core/src/fobj.rs", "drm_core/src/lib.rs", "drm-core/src/gem.rs", "drm-core/src/lib.rs", "drm_core/src/ffi/gem.rs", "drm_core/src/ffi/illumos.rs"}
    require(common <= set(sources), f"{label}: Rust trace does not cover all expected common source files")
    if label == "A1":
        require("drm-core/src/gem_reservation_owner.rs" in sources,
                "A1: newly-added reservation owner module was not compiled")
    else:
        require("drm-core/src/gem_reservation_owner.rs" not in sources,
                "A0: negative control unexpectedly includes the A1-only Rust module")
    link_argv = report.get("rust_link_argv", {}).get("path")
    link_map = report.get("link_map", {}).get("path")
    require(link_argv and Path(link_argv).name == "drm_core.argv",
            f"{label}: missing rust-link.sh invocation receipt")
    require(link_map and Path(link_map).name.endswith(".linkmap.txt"),
            f"{label}: missing drm_core link map receipt")
    copied_drm_core = O / label / "modules/drm_core"
    require(copied_drm_core.is_file() and
            sha(copied_drm_core) == report.get("final_drm_core", {}).get("sha256"),
            f"{label}: final drm_core ELF differs from Rust link trace")
    copied_map = O / label / "link-maps/maps" / Path(link_map).name
    require(copied_map.is_file() and
            sha(copied_map) == report.get("link_map", {}).get("sha256"),
            f"{label}: final drm_core link map differs from Rust link trace")
    return report


def verify_source_proof(inputs: Path, proof: Path, evidence: Path) -> None:
    for name in ("INPUTS.json", "A0.sha256", "A1.sha256", "original.sha256"):
        src = (inputs if name == "original.sha256" else inputs / "pair") / name
        dst = proof / name
        require(all(p.is_file() and not p.is_symlink() for p in (src, dst))
                and sha(src) == sha(dst), "guest/host source proof mismatch: " + name)
        shutil.copyfile(src, evidence / name)


def check_adln_rows(text, variant, counts, sets):
    rows = [line for line in text.splitlines() if line.startswith(variant + " objects ")]
    expected = [f"{variant} objects {counts[label, variant]} module SHA256 "
                + sets[label][variant]["sha256"] for label in ("A0", "A1")]
    require(rows == expected, "ADL-N ELF hashes/counts mismatch: " + variant)


def main() -> None:
    evidence = E / "a01-static-review"
    evidence.mkdir(parents=True, exist_ok=True)
    require((E / "GUEST-A01-STATUS.txt").is_file(), "guest did not record A0/A1 completion")
    require((E / "guest-a01.exit").read_text().split("\t")[1] == "0", "guest exit code was not zero")
    require((E / "collect-a01.exit").read_text().strip() == "0", "guest collection failed")
    require((E / "gate-mode.txt").read_text().strip() == "non-DEBUG", "target SDK is not non-DEBUG")
    verify_source_proof(ROOT / "inputs", O / "source-proof", evidence)
    for name in ("lkpi_abi.py", "tl04_ddi.py", "ddi-into-raw.diff", "ddi-private-c893.diff"):
        require(sha(O / "source-proof" / name) == sha(CI / name),
                "reviewed source proof mismatch: " + name)
    a0_gate_path = E / "A0-independent-acceptance.json"
    require(a0_gate_path.is_file() and not a0_gate_path.is_symlink(),
            "missing independent A0 acceptance receipt from the OpenIndiana guest")
    a0_gate = json.loads(a0_gate_path.read_text(encoding="utf-8"))
    require(a0_gate.get("schema") == "OI-N150-GPU-RUN012-A0-INDEPENDENT-GUEST-ACCEPT-1"
            and a0_gate.get("source_set") == "A0" and a0_gate.get("result") == "PASS"
            and not a0_gate.get("failures"),
            "A0 did not pass its independent guest gate before A1 was allowed to start")
    require((E / "sdk-ddi-map-sha256.txt").read_text().strip() ==
            "3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b",
            "wrong target SDK DDI map")
    require((E / "sdk-files.sha256").read_bytes() == (O / "shared/sdk/sdk-files.sha256").read_bytes(),
            "shared SDK manifest changed during collection")
    require((E / "a0-sdk-files.sha256").read_bytes() == (E / "a1-sdk-files.sha256").read_bytes(),
            "A0/A1 did not use an identical target SDK")
    generated = O / "shared/sdk/gate-generated.sha256"
    require(generated.is_file() and generated.read_bytes() == (E / "gate-generated.sha256").read_bytes(),
            "shared Gate generated-header inventory is missing or changed")

    collection = json.loads((O / "collection.json").read_text())
    require(collection.get("schema") == "OI-N150-GPU-RUN012-A01-COLLECT-1",
            "missing native collection manifest")
    require(set(collection.get("sets", {})) == {"A0", "A1"}, "A0/A1 collection is incomplete")
    required_modules = {"drm_core", "linuxkpi", "drm_helpers", "drm_kms", "headless", "display"}
    for label in ("A0", "A1"):
        modules = collection["sets"][label]
        require(required_modules <= set(modules), f"{label}: native module inventory incomplete")
        for name in sorted(required_modules):
            path = O / label / "modules" / name
            require(path.is_file() and not path.is_symlink() and
                    sha(path) == modules[name].get("sha256"),
                    f"{label}: missing or mismatched module {name}")
        check_linuxkpi_family(O / label / "modules")
        tl01_linkage.check_tl05(
            O / label / "modules/linuxkpi",
            O / label / "objects/linuxkpi/obj64/obj/lkpi_pci.o",
            {n: O / "shared/sdk/providers" / n for n in ("unix", "genunix")},
            evidence / f"{label}-pci-linkage.tsv", label, O / label / f"{label}.sha256")
        require(modules.get("drm_module.a", {}).get("status") == "PRESENT",
                f"{label}: Rust drm_module.a is missing")
        require(modules.get("rust_trace", {}).get("result") == "PASS",
                f"{label}: Rust source/archive/linkage trace did not pass")

    linker_maps = {label: inspect_link_maps(label) for label in ("A0", "A1")}
    rust_traces = {label: inspect_rust_trace(label) for label in ("A0", "A1")}
    for label in ("A0", "A1"):
        require(linker_maps[label]["drm_core"]["sha256"] == rust_traces[label]["link_map"]["sha256"],
                f"{label}: drm_core linker map is not the Rust trace map")

    expected = {("A0", "headless"): 158, ("A0", "display"): 292,
                ("A1", "headless"): 165, ("A1", "display"): 299}
    actual = {}
    for row in (E / "i915-object-counts.tsv").read_text().splitlines():
        label, variant, count = row.split("\t")
        actual[(label, variant)] = int(count)
    require(actual == expected, "native i915n object counts do not match the reviewed pair: " + repr(actual))

    summaries = {}
    with tempfile.TemporaryDirectory(prefix="gpu-run012-a01-inspect-") as temp:
        temp = Path(temp)
        for label in ("A0", "A1"):
            scratch = temp / label
            scratch.mkdir()
            copy_inspection_inputs(label, scratch)
            try:
                summaries[label] = inspect_elf_set(label, scratch)
            finally:
                for tsv in (scratch / "evidence").glob("*/resolution.tsv"):
                    shutil.copyfile(tsv, evidence / f"{label}-{tsv.parent.name}-resolution.tsv")
            # Keep the generated checks as small textual reports, not a second copy of inputs.
            shutil.copyfile(scratch / "evidence/inspection.json", evidence / f"{label}-inspection.json")
            for name in summaries[label]:
                shutil.copyfile(scratch / "outputs" / f"{name}.json", evidence / f"{label}-{name}.json")

    # Compare the selected DDI CTF layouts from the two final drm_core KMODs.
    # This complements the compile-time GCC/Rust ABI probe and uses actual ELF CTF.
    ctf_tool = CI / "compare_ctf.py"
    ctf_log = evidence / "drm-core-ctf-pair.tsv"
    ctf_proc = sp.run([sys.executable, str(ctf_tool),
                       str(E / "A0/drm_core/ctf.txt"),
                       str(E / "A1/drm_core/ctf.txt")],
                      stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
    ctf_log.write_text(ctf_proc.stdout)
    require(ctf_proc.returncode == 0,
            f"A0/A1 drm_core DDI CTF layout comparison failed ({ctf_proc.returncode})")

    # The established A1 checker runs inside the OI guest, where the pinned
    # target elfdump exists. The Ubuntu host independently verifies its receipts.
    step_rows = {}
    for row in (E / "steps-a01.tsv").read_text().splitlines():
        if "\t" in row:
            name, code = row.split("\t", 1)
            step_rows[name] = code
    commands = []
    for variant in ("headless", "display"):
        out = E / f"adln-{variant}.stdout"
        require(step_rows.get(f"adln-{variant}") == "0",
                f"guest ADL-N {variant} checker did not pass")
        require(out.is_file() and
                "Static inventory and named symbols match" in out.read_text(errors="replace"),
                f"missing ADL-N {variant} success receipt")
        check_adln_rows(out.read_text(errors="replace"), variant, expected, collection["sets"])
        err = E / f"adln-{variant}.stderr"
        if err.is_file():
            shutil.copyfile(err, evidence / f"adln-{variant}.stderr")
        shutil.copyfile(out, evidence / f"adln-{variant}.log")
        commands.append({"variant": variant, "returncode": 0,
                         "execution": "OPENINDIANA_GUEST", "receipt": out.name})
    inventory_counts = {}
    for label in ("A0", "A1"):
        inventory_counts[label] = {
            "objects": verify_file_inventory(label, "all-module-object-files.sha256", ".o"),
            "depfiles": verify_file_inventory(label, "dependency-files.sha256", ".d"),
            "pairs": verify_object_dep_pairs(label),
        }

    report = {
        "schema": "OI-N150-GPU-RUN012-A01-STATIC-ACCEPT-1",
        "result": "PASS",
        "independent_a0_guest_acceptance": a0_gate,
        "sets": summaries,
        "native_counts": {f"{a}-{b}": n for (a, b), n in actual.items()},
        "object_and_depfile_inventory_counts": inventory_counts,
        "adln_checks": commands,
        "link_maps": linker_maps,
        "rust_source_archive_link_traces": rust_traces,
        "target_sdk": {"gate": "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67",
                       "profile": "non-DEBUG", "ddi_map_sha256": "3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b"},
        "hardware": "NOT TESTED",
        "driver_load": "NOT TESTED",
        "runtime_abi": "UNVERIFIED",
    }
    (evidence / "acceptance.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print("A0/A1 native ELF, module dependency and ADL-N inventory checks PASS; no device access performed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        out = E / "a01-static-review"
        out.mkdir(parents=True, exist_ok=True)
        (out / "FAILURE.txt").write_text(type(exc).__name__ + ": " + str(exc) + "\n")
        raise
