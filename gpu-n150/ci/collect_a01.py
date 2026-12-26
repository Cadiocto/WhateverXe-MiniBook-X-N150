#!/usr/bin/env python3
"""Collect paired native outputs and guest-side ELF/CTF evidence, including partial failures."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys

from object_dep_pairs import scan_tree
from a01_contracts import (STAGE_PAIR_SHA256, STAGE_PAIR_TREES, STAGE_PAIR_A0_TREE,
                           SHARED_TREE, A0_FINAL_PATHS, EXPECTED, PATCHES, COMMON_CHANGES, A1_CHANGES,
                           strict_pins_ready, stage_pair_manifests_match)
from stage_pair import verify_ctf_receipt, read_receipt

work, workspace = map(Path, sys.argv[1:3])
E = workspace / "evidence"
O = workspace / "outputs"
input_root = work / "input"
provider_root = work / "input/gate/proto/root_i386"
intel = Path("usr/src/uts/intel")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def copytree(src: Path, dst: Path) -> bool:
    if not src.is_dir():
        return False
    # Skip generated sysinc links. Following them can recursively duplicate
    # the shared SDK into each output tree over SSHFS.
    def skip_links(folder, names):
        return [name for name in names if (Path(folder) / name).is_symlink()]
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=skip_links, copy_function=shutil.copyfile)
    return True


def record(path: Path, *cmd: str) -> int:
    """Record tool output and convert missing executables into explicit failures."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", errors="replace") as out:
        try:
            return sp.run(list(cmd), stdout=out, stderr=sp.STDOUT).returncode
        except OSError as exc:
            out.write(f"collector could not execute {cmd[0]}: {exc}\n")
            return 127


def find_elf(label: str, module: str) -> Path:
    root = input_root / "pair" / label / "usr/src/uts/intel"
    table = {
        "drm_core": root / "drm_core/obj64/drm_core",
        "linuxkpi": root / "linuxkpi/obj64/linuxkpi",
        "drm_helpers": root / "drm_helpers/obj64/drm_helpers",
        "drm_kms": root / "drm_kms/obj64/drm_kms",
        "headless": root / "i915n/headless64/i915n",
        "display": root / "i915n/display64/i915n",
    }
    return table[module]


def main() -> None:
    if O.exists():
        shutil.rmtree(O)
    O.mkdir(parents=True, exist_ok=True)
    proof = O / "source-proof"
    proof.mkdir(exist_ok=True)
    failed_tools: list[str] = []
    for name in ("INPUTS.json", "A0.sha256", "A1.sha256", "original.sha256"):
        src = (input_root if name == "original.sha256" else input_root / "pair") / name
        if not src.is_file() or src.is_symlink():
            failed_tools.append("missing or linked source receipt: " + name)
            continue
        shutil.copyfile(src, proof / name)
    for rel in (
        "gpu-n150/ci/stage_pair.py",
        "gpu-n150/ci/tl04_ddi.py",
        "gpu-n150/ci/lkpi_abi.py",
        "gpu-n150/ci/ddi-into-raw.diff",
        "gpu-n150/ci/ddi-private-c893.diff",
        "gpu-n150/ci/a01_contracts.py",
        "gpu-n150/ci/ctf_flags_validation.py",
        "gpu-n150/evidence/run012/adln-plan/A1-inventory.diff",
        "gpu-n150/evidence/run012/adln-plan/candidate.tus",
        *("gpu-n150/patches/" + name for name in PATCHES if name.endswith(".patch")),
    ):
        src = workspace / rel
        if not src.is_file() or src.is_symlink():
            failed_tools.append("missing or linked reviewed source proof: " + rel)
            continue
        target = proof / Path(rel).name
        shutil.copyfile(src, target)
    # Native builds add generated files. The full trees are checked before
    # transfer in prepare_a01. Here retain and authenticate their input evidence.
    try:
        receipt = read_receipt(proof / "INPUTS.json")
        manifests = {}
        for label in ("A0", "A1"):
            manifest = proof / (label + ".sha256")
            manifests[label] = [len(manifest.read_bytes().splitlines()), digest(manifest)]
        if not (strict_pins_ready() and isinstance(receipt, dict)
                and receipt.get("stage") == "INPUTS_ONLY" and receipt.get("native") == "NOT RUN"
                and receipt.get("pin") == EXPECTED["drm"] and receipt.get("trees") == STAGE_PAIR_TREES
                and receipt.get("shared_tree") == SHARED_TREE
                and receipt.get("a0_final_paths") == sorted(A0_FINAL_PATHS)
                and receipt.get("a0_tree") == STAGE_PAIR_A0_TREE
                and receipt.get("common_changes") == COMMON_CHANGES and receipt.get("changes") == A1_CHANGES
                and receipt.get("patches") == PATCHES and receipt.get("manifests") == manifests
                and stage_pair_manifests_match(manifests)
                and digest(proof / "stage_pair.py") == STAGE_PAIR_SHA256
                and all(digest(proof / name) == expected for name, expected in PATCHES.items())):
            raise ValueError("strict source-pair receipt mismatch")
        verify_ctf_receipt(receipt.get("ctf_flags_validation"))
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        failed_tools.append("invalid source proof: " + str(exc))
    report = {"schema": "OI-N150-GPU-RUN012-A01-COLLECT-1", "sets": {}, "native_hardware": "NOT TESTED"}
    for label in ("A0", "A1"):
        src = input_root / "pair" / label
        dst = O / label
        dst.mkdir(parents=True, exist_ok=True)
        tree = src / "usr/src/uts/intel"
        for module in ("drm_core", "linuxkpi", "drm_helpers", "drm_kms"):
            if not copytree(tree / module / "obj64", dst / "objects" / module / "obj64"):
                failed_tools.append(f"{label}: missing object output directory {module}/obj64")
        for variant in ("headless", "display"):
            if not copytree(tree / "i915n" / (variant + "64"), dst / "i915n" / (variant + "64")):
                failed_tools.append(f"{label}: missing i915n output directory {variant}64")
        pair_inventory = scan_tree(tree)
        (dst / "object-dependency-pairs.json").write_text(
            json.dumps(pair_inventory, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        if pair_inventory["result"] != "PASS":
            failed_tools.append(f"{label}: object/dependency pair inventory failed: " +
                                repr(pair_inventory["errors"]))
        # Each A0/A1 build deliberately has its own Cargo target directory under work/out.
        cargo_root = work / "out" / label / "cargo-target/x86_64-illumos-kmod/release"
        cargo = cargo_root / "drm_module.a"
        if not cargo.is_file() or cargo.is_symlink() or cargo.stat().st_size == 0:
            failed_tools.append(f"{label}: missing, symlink or empty Rust archive drm_module.a")
        if cargo.is_file() and not cargo.is_symlink() and cargo.stat().st_size > 0:
            target = dst / "rust/drm_module.a"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(cargo, target)
            # Preserve the dep-info and crate fingerprint receipts needed to trace
            # the reviewed Rust and DDI sources into this archive.
            dep_target = dst / "rust/cargo-target"
            for source in sorted(cargo_root.rglob("*.d")):
                relative = source.relative_to(cargo_root)
                dest = dep_target / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
            for source in sorted(cargo_root.rglob("*.json")):
                if ".fingerprint" not in source.parts:
                    continue
                relative = source.relative_to(cargo_root)
                dest = dep_target / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
        trace = E / f"{label}-rust-trace.json"
        if trace.is_file():
            (dst / "rust").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(trace, dst / "rust/rust-trace.json")
        else:
            failed_tools.append(f"{label}: missing Rust source-to-archive trace")
        rust_link_argv = tree / "drm_core/obj64/drm_core.argv"
        if rust_link_argv.is_file():
            target = dst / "rust/rust-link.argv"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(rust_link_argv, target)
        else:
            failed_tools.append(f"{label}: missing drm_core link argv receipt")
        link_log = E / f"{label}-ld-invocations.jsonl"
        if link_log.is_file():
            (dst / "link-maps").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(link_log, dst / "link-maps/invocations.jsonl")
        else:
            failed_tools.append(f"{label}: missing linker invocation log")
        map_src = E / "link-maps" / label
        if map_src.is_dir():
            if not copytree(map_src, dst / "link-maps/maps"):
                failed_tools.append(f"{label}: linker map directory copy failed")
        else:
            failed_tools.append(f"{label}: missing linker map directory")
        # Preserve generated module mapfiles and flag configurations separately
        # from the common Gate DDI map used by both source sets.
        for generated in sorted(tree.rglob("*.mapfile")) + sorted(tree.rglob("*.flags.mk")):
            if generated.is_file():
                dest = dst / "generated" / generated.relative_to(tree)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(generated, dest)
        if (proof / (label + ".sha256")).is_file():
            shutil.copyfile(proof / (label + ".sha256"), dst / (label + ".sha256"))
        for name in ("headless", "display"):
            tus = E / f"{label}-{name}.tus"
            if tus.is_file(): shutil.copyfile(tus, dst / f"{name}.tus")
        modules = {}
        for name in ("drm_core", "linuxkpi", "drm_helpers", "drm_kms", "headless", "display"):
            elf = find_elf(label, name)
            if not elf.is_file() or elf.is_symlink() or elf.stat().st_size == 0:
                failed_tools.append(f"{label}: missing, symlink or empty required ELF {name}: {elf}")
                modules[name] = {"status": "MISSING", "path": str(elf)}
                continue
            mod_out = dst / "modules" / name
            mod_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(elf, mod_out)
            evidence = E / label / name
            evidence.mkdir(parents=True, exist_ok=True)
            commands = {
                "elfdump-e.txt": ("elfdump", "-e", str(elf)),
                "elfdump-d.txt": ("elfdump", "-d", str(elf)),
                "elfdump-s.txt": ("elfdump", "-s", str(elf)),
                "elfdump-r.txt": ("elfdump", "-r", str(elf)),
                "nm.txt": ("nm", str(elf)),
            }
            for filename, command in commands.items():
                rc = record(evidence / filename, *command)
                if rc != 0:
                    failed_tools.append(f"{label}/{name}/{filename} rc={rc}")
                    (evidence / (filename + ".exit")).write_text(str(rc) + "\n")
            sections_rc = record(evidence / "elfdump-c.txt", "elfdump", "-c", str(elf))
            if sections_rc != 0:
                failed_tools.append(f"{label}/{name}/elfdump-c.txt rc={sections_rc}")
                (evidence / "elfdump-c.txt.exit").write_text(str(sections_rc) + "\n")
            sections = (evidence / "elfdump-c.txt").read_text(encoding="utf-8", errors="replace")
            has_ctf = sections_rc == 0 and ".SUNW_ctf" in sections
            if has_ctf:
                ctf_rc = record(evidence / "ctf.txt", "/opt/onbld/bin/i386/ctfdump", "-t", str(elf))
                if ctf_rc != 0:
                    failed_tools.append(f"{label}/{name}/ctfdump rc={ctf_rc}")
                    (evidence / "ctf.exit").write_text(str(ctf_rc) + "\n")
            modules[name] = {
                "path": str(elf.relative_to(src)), "sha256": digest(elf),
                "size": elf.stat().st_size, "ctf_section": has_ctf,
                "depfiles": len(list(elf.parent.rglob("*.d"))) if elf.parent.is_dir() else 0,
            }
        # Preserve the C/Rust archive separately: it must be traceable to the final drm_core.
        if cargo.is_file() and not cargo.is_symlink() and cargo.stat().st_size > 0:
            modules["drm_module.a"] = {"status": "PRESENT", "sha256": digest(cargo), "size": cargo.stat().st_size}
        else:
            failed_tools.append(f"{label}: missing, symlink or empty Rust archive drm_module.a")
            modules["drm_module.a"] = {"status": "MISSING"}
        modules["object_depfile_pairs"] = pair_inventory
        trace = E / f"{label}-rust-trace.json"
        modules["rust_trace"] = (json.loads(trace.read_text()) if trace.is_file()
                                 else {"result": "MISSING"})
        link_log = E / f"{label}-ld-invocations.jsonl"
        modules["link_maps"] = ({"invocations": len(link_log.read_text().splitlines()),
                                 "maps": len(list((E / "link-maps" / label).glob("*.linkmap.txt")))}
                                if link_log.is_file() else {"status": "MISSING"})
        report["sets"][label] = modules
        # All object and depfile inventories are kept as text, not inferred from expected counts.
        rows = []
        for p in sorted((tree / "i915n").rglob("*.o")):
            rows.append(f"{digest(p)}  {p.relative_to(src).as_posix()}")
        (dst / "i915-object-files.sha256").write_text("\n".join(rows) + "\n")
        all_object_rows = []
        for p in sorted(tree.rglob("*.o")):
            all_object_rows.append(f"{digest(p)}  {p.relative_to(src).as_posix()}")
        (dst / "all-module-object-files.sha256").write_text(
            "\n".join(all_object_rows) + ("\n" if all_object_rows else ""))
        dep_rows = []
        for p in sorted(tree.rglob("*.d")):
            dep_rows.append(f"{digest(p)}  {p.relative_to(src).as_posix()}")
        (dst / "dependency-files.sha256").write_text("\n".join(dep_rows) + ("\n" if dep_rows else ""))
        headers = set()
        for p in tree.rglob("*.d"):
            headers.update(x for x in p.read_text(errors="replace").replace("\\\n", " ").split() if x.endswith(".h"))
        (dst / "headers-used.txt").write_text("\n".join(sorted(headers)) + "\n")
    # Capture providers from the one shared target SDK. The same bytes back both inspections.
    providers = O / "shared/sdk/providers"
    providers.mkdir(parents=True, exist_ok=True)
    candidates = {
        "unix": ["platform/i86pc/kernel/amd64/unix"],
        "genunix": ["kernel/amd64/genunix"],
        "specfs": ["kernel/fs/amd64/specfs"],
        "gfx_private": ["platform/i86pc/kernel/misc/amd64/gfx_private"],
    }
    provider_rows = []
    for name, paths in candidates.items():
        found = [provider_root / p for p in paths if (provider_root / p).is_file()]
        if found:
            hashes = {digest(p) for p in found}
            if len(hashes) != 1:
                raise RuntimeError("ambiguous target provider: " + name)
            dest = providers / name
            shutil.copyfile(found[0], dest)
            provider_rows.append(f"{name}\t{found[0].relative_to(provider_root)}\t{digest(dest)}")
        else:
            failed_tools.append("missing provider " + name)
            provider_rows.append(f"{name}\tMISSING\t-")
    (O / "shared/sdk/providers.tsv").write_text("\n".join(provider_rows) + "\n")
    # Preserve a partial archive when Gate SDK preparation fails before proto/manifests exist.
    for name in ("sdk-files.sha256", "sdk-provider-sha256.txt"):
        source = E / name
        target = O / "shared/sdk" / name
        if source.is_file():
            shutil.copyfile(source, target)
        else:
            failed_tools.append("missing " + name)
            target.write_text("MISSING\tSDK preparation did not produce this manifest\n", encoding="utf-8")
    generated = E / "gate-generated.sha256"
    if generated.is_file():
        shutil.copyfile(generated, O / "shared/sdk/gate-generated.sha256")
    report["collection_errors"] = failed_tools
    (O / "collection.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    if failed_tools:
        raise RuntimeError("collection incomplete: " + repr(failed_tools))
    print("A0/A1 native output collection complete", flush=True)


if __name__ == "__main__":
    main()
