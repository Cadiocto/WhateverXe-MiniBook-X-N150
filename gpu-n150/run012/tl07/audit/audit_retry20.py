"""Read-only RETRY-20 failure audit. Never certifies an A0/A1 pair or emits CI acceptance."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import tempfile
import zipfile

if not __debug__:
    raise SystemExit("Do not disable assertions")
os.environ.update(LC_ALL="C", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="file")
RUN = 51984179693
CODE = "14566e58bdc62d8632711f46fe8ac5f9f674f5e7"
REQUEST = "5a3c09ccf487c377e24ef48e7b5847ee1285cbf3"
GATE = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
ARCHIVES = {
    "evidence": (17928502267, 4527847, "a4809431fe2d6108d7373d36f2960749fc4b1f5fe61a054e3e5ca5b47bd59c0d"),
    "outputs": (17929110629, 110370423, "44c8b14b10c8b7e806a5e41be770d890bd76961facb55878236083b0ebcb5d23"),
}
EXPECTED_FAIL = "linuxkpi: missing or non-strong import mod_hold_dev_by_devi"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    return path.read_text().splitlines()


def manifest(path):
    items = [line.split("  ", 1) for line in rows(path)]
    result = {k: v for v, k in items}
    assert len(result) == len(items) and all(re.fullmatch("[a-f0-9]{64}", v) for v in result.values())
    return result


def files(d):
    result = set()
    for p in d.rglob("*"):
        assert not p.is_symlink(), p
        if p.is_file():
            result.add(p.relative_to(d).as_posix())
    return result


def check_archives(ar, root):
    artifacts = read(ar / "artifacts.json")["artifacts"]
    assert len(artifacts) == 2
    for part, (ident, size, expected) in ARCHIVES.items():
        item, = [a for a in artifacts if a["id"] == ident]
        assert item["size_in_bytes"] == size and item["digest"] == "sha256:" + expected
        assert item["workflow_run"]["id"] == RUN and item["workflow_run"]["head_sha"] == REQUEST
        assert item["name"] == f"gpu-RUN012-A0-A1-{part}-{REQUEST}-{RUN}-1"
        path = ar / f"{ident}.zip"
        assert path.stat().st_size == size and digest(path) == expected
        folder = root / part
        sums = manifest(folder / "SHA256SUMS.txt")
        with zipfile.ZipFile(path) as z:
            names = [entry.filename for entry in z.infolist() if not entry.is_dir()]
            assert len(set(names)) == len(names)
            assert files(folder) == set(names) == (sums.keys() | {"SHA256SUMS.txt"})
            for name in names:
                with z.open(name) as f:
                    actual = hashlib.file_digest(f, "sha256").hexdigest()
                assert actual == digest(folder / name), name
                if name != "SHA256SUMS.txt":
                    assert actual == sums[name], name
        print(part, ident, size, expected, len(sums), "verified entries")


def check_failure(e, o):
    status = read(e / "status.json")
    assert status == read(o / "status.json") and status["result"] == "FAIL_OR_INCOMPLETE"
    assert (status["run_id"], status["run_attempt"], status["commit"]) == (str(RUN), "1", REQUEST)
    assert status["ref"] == "refs/heads/agent/oi-intel-n150-gpu"
    assert status["outcomes"]["guest_exit"][:2] == ["A0-independent-gate", "1"]
    assert status["outcomes"]["host_static_inspection"] == status["outcomes"]["actual_vm_kvm_verification"] == "skipped"
    steps = rows(e / "steps-a01.tsv")
    assert len(steps) == 23 and steps[-1] == "A0-independent-gate\t1"
    assert all(line.endswith("\t0") for line in steps[:-1] + rows(e / "steps.tsv"))
    assert not any(line.startswith("A1-") for line in steps)
    assert not (o / "A1/modules").exists()
    errors = read(o / "collection.json")["collection_errors"]
    assert errors and all(line.startswith("A1: ") for line in errors)
    independent = read(e / "A0-independent-acceptance.json")
    assert independent["result"] == "FAIL" and independent["failures"] == ["tl01_pci_linkage"]
    checks = independent["checks"]
    assert len(checks) == 6 and all(item["result"] == "PASS" for k, item in checks.items() if k != "tl01_pci_linkage")
    assert checks["tl01_pci_linkage"] == dict(error="ValueError: " + EXPECTED_FAIL, result="FAIL")
    print("Original status", status["result"], "A0-independent-gate rc=1;", EXPECTED_FAIL)
    print("A1 did not start;", len(errors), "collection errors are all A1")
    return checks


def load_inspectors(repo, tmp):
    def git(*args):
        return sp.check_output(["git", "--no-optional-locks", "-C", repo, *args])
    assert git("rev-parse", REQUEST + "^").decode().strip() == CODE
    assert git("rev-parse", CODE + "^{tree}").decode().strip() == "a60dbe97b81f2a0cf0d0ffa7ea99aeba16aad023"
    assert git("rev-parse", REQUEST + "^{tree}").decode().strip() == "26a244630c0dd5f93b88a4e0eefb43d27ab3f017"
    req = "gpu-n150/ci/requests/run012-a01-retry-20.json"
    assert git("diff", "--name-only", CODE, REQUEST).decode().splitlines() == [req]
    root = tmp / "gpu-n150"
    members = ["ci/" + n + ".py" for n in
               "inspect_a01 inspect_elf kfpu lkpi_abi tl01_linkage object_dep_pairs tl04_ddi compare_ctf kvm_preflight".split()]
    members.append("tools/adln_a1_elf.py")
    members.extend(git("ls-tree", "-r", "--name-only", CODE + ":gpu-n150", "memory").decode().splitlines())
    for name in members:
        if name.startswith("memory/") and not re.fullmatch("memory/adln_[A-Za-z0-9_]+[.]h", name):
            continue
        target = root / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(git("cat-file", "blob", CODE + ":gpu-n150/" + name))
    sys.path[0:0] = [str(root / "ci"), str(root / "tools")]
    return git, json.loads(git("cat-file", "blob", REQUEST + ":" + req))


def check_sources(e, o, git, request, checks, pair):
    import tl04_ddi as ddi
    proof = o / "source-proof"
    meta = read(e / "a01-input-manifest.json")
    assert meta["repository_head"] == REQUEST and meta["request"] == request
    assert request["approved_head"] == CODE and request["attempt"] == 21
    assert meta["gate_sha"] == request["pins"]["gate"] == GATE
    assert meta["gate_tree"] == request["pins"]["gate_tree"]
    assert meta["tl04_ddi"] == dict(base=ddi.BASE, tree=ddi.NEW_TREE, patch=ddi.PATCH_SHA,
                                  private_patch=ddi.PRIVATE_SHA, manifest=ddi.EXPORT, lock=ddi.LOCK)
    receipt = read(proof / "INPUTS.json")
    assert receipt == meta["stage_pair"] and receipt["stage"] == "INPUTS_ONLY"
    assert receipt["a0_tree"] == "2d58822c3dd5d1eeb0098988ea56d4e0cf2455c7"
    assert receipt["pin"] == request["pins"]["drm"]
    assert len(receipt["patches"]) == 20 and digest(proof / "A1-inventory.diff") == receipt["patches"]["A1-inventory.diff"]
    for p in sorted(proof.iterdir()):
        if p.name in ("INPUTS.json", "original.sha256", "A0.sha256", "A1.sha256"):
            continue
        if p.suffix == ".patch":
            assert receipt["patches"][p.name] == digest(p)
            base = "patches"
        elif p.name.startswith("ddi-") or p.suffix == ".py":
            base = "ci"
        else:
            base = "evidence/run012/adln-plan"
        assert git("cat-file", "blob", CODE + ":gpu-n150/" + base + "/" + p.name) == p.read_bytes(), p
    inputs = manifest(proof / "A0.sha256")
    assert checks["source_export"]["details"] == {"files": 1579, "manifest_sha256": digest(proof / "A0.sha256")}
    assert len(inputs) == 1579 and (proof / "A0.sha256").read_bytes() == (o / "A0/A0.sha256").read_bytes()
    assert digest(proof / "A0.sha256") == "f01e8ce14b45c81340f71afcdc264881834fbba9b3bf1d0c1da7159171ef315d"
    print("Git request -> approved TL05 code verified; 19 patches, A0 source manifest, DDI pins verified")
    if pair:
        ddi.verify(pair)
        assert files(pair / "A0") == set(inputs)
        for k, h in inputs.items():
            assert digest(pair / "A0" / k) == h, k
        print("Independent TL05 A0 source copy verified", len(inputs))
    return inputs


def check_environment(e, o):
    import kvm_preflight as kvm
    import compare_ctf
    qmp = read(e / "qmp-kvm.json")
    assert qmp["present"] is True and qmp["enabled"] is True and qmp["status"] == "PASS"
    assert read(e / "kvm-preflight.json")["status"] == "PASS"
    vm = [json.loads(l) for l in rows(e / "qemu-guard.jsonl") if json.loads(l)["phase"] == "vm"]
    assert all(r["decision"] in ("ALLOW_READ_ONLY_QUERY", "ACCEPT_KVM") for r in vm)
    launch, = [r["argv"] for r in vm if r["decision"] == "ACCEPT_KVM"]
    assert kvm.qemu_uses_kvm(launch) and "openindiana-202610-build" in launch
    assert launch[launch.index("-smp")+1] == "4" and launch[launch.index("-m")+1] == "8192"
    assert all(s not in str(launch) for s in ("vfio", "pci-assign", "accel=tcg"))
    assert not (e / "qemu-vm-acceleration.json").exists()
    print("Preflight QMP enabled/present; 1 guarded KVM argv, 4 CPU, 8192 MiB, no passthrough")
    print("Post-VM QEMU binary rehash skipped by workflow; no final KVM acceptance")
    assert rows(e / "sdk-gate-commit.txt")[0] == GATE and "proto/root_i386" in (e / "gate-uts.command").read_text()
    assert (e / "sdk-files.sha256").read_bytes() == (e / "a0-sdk-files.sha256").read_bytes()
    assert len(manifest(e / "sdk-files.sha256")) == 1844
    assert rows(e / "sdk-ddi-map-sha256.txt") == [read(e / "a01-input-manifest.json")["request"]["pins"]["ddi_map_sha256"]]
    print("Guest", rows(e / "guest-a01.txt")[0], "SDK", GATE, "1844 unchanged rows", digest(e / "sdk-files.sha256"))
    providers = o / "shared/sdk/providers"
    source = manifest(e / "sdk-provider-sha256.txt")
    assert files(providers) == {Path(k).name for k in source} == {"genunix", "unix", "gfx_private", "specfs"}
    for path, h in source.items():
        assert digest(providers / Path(path).name) == h
    with (e / "abi-layout/ddi-abi-0.tsv").open() as f:
        ddi = list(csv.reader(f, delimiter="\t"))[1:]
    assert len(ddi) == len({row[0] for row in ddi}) == 81 and all(v == w and ok == "True" for _, v, w, ok in ddi)
    layouts = compare_ctf.layout(e / "A0/drm_core/ctf.txt")
    assert len(layouts) == len(compare_ctf.TYPES) == 12 and all(len(d) >= 2 for d in layouts.values())
    assert layouts == compare_ctf.layout(e / "A0-drm_core-ctf.txt")
    print("DDI 81/81 C vs Rust; 12 A0 CTF layouts present; no A1 comparison possible; 4 providers verified")
    for step, expected in [("uapi-rust",(111,497,121,729)),("facade-rust",(41,277,0,318)),("facade-sdk-rust",(41,277,0,318))]:
        line = rows(e / (step + ".stdout"))[-1]
        assert "%d sizes, %d offsets, %d ioctl numbers identical; %d lines compared, 0 differences" % expected in line
        print(step, line)
    for word in ("14.3.0-oi-4", "5.11-1.1793", "nightly-2026-04-16", "rustc 1.97.0-nightly"):
        assert word in (e / "toolchain-a01.txt").read_text(), word


def check_objects(e, o, inputs, checks):
    import inspect_a01 as ci
    t = o / "A0"
    ci.E, ci.O = e, o
    for name, ext, guest in [("all-module-object", "o", "object"), ("dependency", "d", "dependency")]:
        filename = name + "-files.sha256"
        assert ci.verify_file_inventory("A0", filename, "." + ext) == 536
        recorded = manifest(e / ("A0-all-module-" + guest + "-files.sha256"))
        assert {"usr/src/uts/intel/" + k: v for k, v in recorded.items()} == manifest(t / filename)
    pairs = ci.verify_object_dep_pairs("A0")
    assert pairs["pair_count"] == 536
    links = ci.inspect_link_maps("A0")
    recorded = checks["linker_argv_and_maps"]["details"]
    assert links.keys() == recorded.keys() and len(links) == 6
    for name, row in links.items():
        assert row["argv"][0] == "/usr/bin/ld" and "-ztype=kmod" in row["argv"]
        assert row["sha256"] == recorded[name]["map_sha256"]
        assert row["linked_objects"] == recorded[name]["linked_objects"]
    assert sum(r["linked_objects"]["linked_count"] for r in links.values()) == 536
    print("536 pairs of compiled objects and depfiles agree by name/hash and match 6 Solaris ld maps")
    trace = ci.inspect_rust_trace("A0")
    assert trace == read(e / "A0-rust-trace.json") and len(trace["patched_sources"]) == 8
    assert trace["link_map"]["sha256"] == links["drm_core"]["sha256"]
    assert sum(trace["archive"]["path"] in r["argv"] for r in links.values()) == 1
    assert trace["archive"]["path"] in links["drm_core"]["argv"]
    for name, row in trace["patched_sources"].items():
        rel = "usr/src/uts/common/io/drm/" + name
        assert rel in inputs and row["dep_info"]
        for dep in row["dep_info"]:
            assert rel in rows(t / "rust/cargo-target" / dep)[0].split(), rel
    members = sp.check_output(["ar", "t", t / "rust/drm_module.a"], text=True).splitlines()
    # Illumos Rust LTO nests drm_core cgu names under the drm_module prefix.
    for crate in ("drm_core", "drm_module", "drm_facade_sys"):
        dep, = (t / "rust/cargo-target/deps").glob(crate + "-*.d")
        assert any(dep.stem in name and name.endswith(".o") for name in members), crate
    print("Rust archive", trace["archive"]["sha256"], len(members), "members; 8 source traces; no A1 private module")
    ci.check_linuxkpi_family(t / "modules")
    print("LinuxKPI ABI 0x4e150005 and 10 lifecycle, 3 BAR, 3 Rust private methods verified")


def dynamic(path):
    data = path.read_bytes()
    assert data[:8] == b"\x7fELF\x02\x01\x01\x06" and struct.unpack_from("<HH", data, 16) == (1, 62)
    off, = struct.unpack_from("<Q", data, 40)
    size, count, names = struct.unpack_from("<3H", data, 58)
    assert size == 64 and names < count and off + 64 * count <= len(data)
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, off + size * i) for i in range(count)]
    def string(index, key):
        start, length = sections[index][4:6]
        assert key < length
        return data[start+key:data.index(b"\x00", start+key, start+length)].decode()
    dyn, = [s for s in sections if s[1] == 6]
    assert dyn[9] == 16 and sections[dyn[6]][1] == 3
    tags = list(struct.iter_unpack("<QQ", data[dyn[4]:dyn[4]+dyn[5]]))
    end = tags.index((0, 0))
    assert all(it == (0, 0) for it in tags[end:])
    assert [v for k, v in tags if k == 0x60000027] == [1]
    deps = [string(dyn[6], v) for k, v in tags if k == 1]
    ctf = [s for s in sections if string(names, s[0]) == ".SUNW_ctf"]
    assert not ctf or (len(ctf) == 1 and ctf[0][5] > 0)
    return deps, bool(ctf)


def check_modules(e, o, checks, tmp, git):
    import inspect_a01 as ci
    import adln_a1_elf as elf
    import tl01_linkage as link
    t = o / "A0"
    ctx = tmp / "elf"
    (ctx / "static-inputs").mkdir(parents=True)
    (ctx / "static-inputs/modules").symlink_to(t / "modules")
    (ctx / "static-inputs/providers").symlink_to(o / "shared/sdk/providers")
    ev = ctx / "evidence"
    ev.mkdir()
    (ev / "original.sha256").symlink_to(o / "source-proof/original.sha256")
    module_names = {"drm_core", "linuxkpi", "drm_kms", "drm_helpers", "headless", "display"}
    assert files(t / "modules") == module_names
    for name in module_names:
        (ev / name).mkdir()
        for filename in ("ctf.txt", "elfdump-d.txt", "elfdump-r.txt", "nm.txt"):
            src = e / "A0" / name / filename
            if src.is_file():
                (ev / name / filename).symlink_to(src)
    inventory = ci.inspect_elf_set("A0", ctx)
    collection = read(o / "collection.json")["sets"]["A0"]
    exports = set(rows(ev / "linuxkpi-exports.txt"))
    surface = set(re.findall(r"(?m)^\s*(\w+)\s+\{\s*FLAGS\s*=\s*EXTERN\s*\}",
                            (t / "objects/linuxkpi/obj64/linuxkpi.mapfile").read_text()))
    assert surface and surface <= exports and "lkpi_pci_attach" in exports
    print("LinuxKPI declared map exports resolved", len(surface))
    for name in sorted(module_names):
        p = t / "modules" / name
        result = inventory[name]
        variant = name in ("headless", "display")
        origin = checks["module_elf_ctf"]["details"][name + "64/i915n" if variant else name]
        assert digest(p) == result["sha256"] == collection[name]["sha256"] == origin["sha256"]
        assert not result["unresolved"] and result["relocations"] == origin["relocation_types"]
        deps, ctf = dynamic(p)
        assert deps == result["deps"] == ci.inspect_elf.NEED[name] and sorted(deps) == origin["needed"]
        assert ctf == result["ctf_section"] == origin["ctf_section"] == (name == "drm_core")
        syms = elf.symbols(p, True)
        assert {"_init", "_info", "_fini"} <= {r[7] for r in syms if r[6].isdigit() and r[3:5] == ["FUNC","GLOBAL"]}
        print(name, digest(p), result["imports"], "strong imports resolved, dependencies", ",".join(deps))
        if not variant:
            continue
        variant_dir = t / "i915n" / (name + "64")
        assert digest(variant_dir / "i915n") == digest(p)
        plan = git("cat-file", "blob", CODE + ":gpu-n150/evidence/run012/adln-plan/" + name + ".objects")
        assert hashlib.sha256(plan).hexdigest() == elf.PLAN[name]
        expected = set(plan.decode().splitlines()) - elf.expected().keys()
        tus = rows(e / ("A0-" + name + ".tus"))
        assert {"obj/" + str(Path(tu).with_suffix(".o")) for tu in tus} == expected
        assert len(tus) == len(expected) == {"headless":158, "display":292}[name]
        assert {obj.relative_to(variant_dir).as_posix() for obj in variant_dir.rglob("*.o")} == expected
        for rel in sorted(expected):
            obj = variant_dir / rel
            data = elf.symbols(obj)
            assert all(r[7] != "lkpi_pci_attach" and not r[7].startswith("adln_") for r in data)
            assert "adln_" not in obj.with_suffix(".d").read_text()
            elf.check_defs(data, set())
        elf.check_module(syms, (ev / name / "elfdump-d.txt").read_text(), name, set(), deny_attach=True)
        owners = dict(line.split("\t") for line in rows(ev / name / "resolution.tsv"))
        used = {sym for sym, owner in owners.items() if owner == "linuxkpi"}
        assert used == (owners.keys() & exports) == (owners.keys() & surface) and len(used) > 200
        print(name, len(tus), "i915n TUs, no ADL-N or attach imports,", len(used), "LinuxKPI imports")
    providers = {k: o / "shared/sdk/providers" / k for k in ("unix", "genunix")}
    for p in (t / "modules/linuxkpi", t / "objects/linuxkpi/obj64/obj/lkpi_pci.o"):
        try:
            link.check(p, providers, ctx / "pci.tsv")
        except ValueError as exc:
            assert str(exc) == EXPECTED_FAIL
            print("Original PCI check reproduced on", p.name, str(exc))
        else:
            raise RuntimeError("Unexpected successful original PCI check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path, help="directory with artifacts.json and both ID.zip files")
    parser.add_argument("extracted", type=Path, help="directory containing evidence/ and outputs/")
    parser.add_argument("repo", type=Path, help="Git checkout containing original 5a3c09cc commit")
    parser.add_argument("--pair", type=Path, help="optional clean TL05 staged A0/A1/ddi directory")
    args = parser.parse_args()
    root = args.extracted.resolve()
    e, o = root / "evidence", root / "outputs"
    check_archives(args.artifacts, root)
    checks = check_failure(e, o)
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        git, request = load_inspectors(args.repo.resolve(), tmp)
        inputs = check_sources(e, o, git, request, checks, args.pair.resolve() if args.pair else None)
        check_environment(e, o)
        check_objects(e, o, inputs, checks)
        check_modules(e, o, checks, tmp, git)
    print("Audit complete. RETRY-20 remains FAIL_OR_INCOMPLETE. A1 not built. Runtime ABI and hardware untested.")


if __name__ == "__main__":
    main()
