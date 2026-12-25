#!/usr/bin/env python3
"""RUN012 A0/A1 source staging plus a host-only CTF flags/argv smoke.
No OpenIndiana compiler, native KMOD build, VM, hardware, network, or publication.
Run after verifying the pinned checkout and before discarding its .git directory.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
import subprocess as sp

# prepare_a01 invokes this script with Python -I. Add only this script's
# immutable sibling directory so the colocated validator remains importable.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ctf_flags_validation import verify_ctf_flags_pipeline
from tempfile import TemporaryDirectory

PIN = "f65a9df3079f57a8479cd1d966bcd400e5def710"
BASE = "5b76c9ffaa7515e765dc6e778c56b5c35d144f21"
A0_TREE = "16ccd96dff936c97b258690c33a2453c8400f9ed"
CTF_FLAGS = "usr/src/uts/common/io/drm/drm_core/ctf/flags.sh"
LKPI_FLAGS = "usr/src/uts/common/io/linuxkpi/flags.sh"
HELPERS_FLAGS = "usr/src/uts/common/io/drm_helpers/flags.sh"
PORT = "usr/src/uts/intel/io/i915n/"
TUS = PORT + "tus.txt"
DRIVER = "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c"
VGA = "usr/src/contrib/linux/drivers/gpu/drm/i915/display/intel_vga.c"
LINUXKPI_PRIVATE_PCI = "usr/src/uts/common/io/linuxkpi/private.d/pci.txt"
GUARDS = [DRIVER, VGA, LINUXKPI_PRIVATE_PCI, PORT+"i915n.aliases", PORT+"display-tus.txt", "Cargo.lock"]
ROOTS = [
    BASE, "0a64577e4177858d390e2d61b11ef7bd40f58322",
    "465eb316a8847892cc1f0c3ce44438408d2b0600", "c3b4fe26e2ce95b94808282b280cd7cc0891171e",
    "4d7297a233e6c37b858c21b43e6f19cc5ca35bd4", "bb240cae31e91f04d8466b520394fd85aa716b9b",
    "05de4d77dd428793c7afe9a1b7f758fd90e852db", "616990e90b3dba97f582dc8a593c1400e183b276",
    "ee8cd81a8dc79747a0c4893eb556ff1a697ce125"
]
# Pinned after the one-time discovery-only staging run. Normal qualification fails closed
# until this exact final tree is populated; discovery never counts as native qualification.
FINAL_ROOT = "bf86a620e7bdea3e45cdf5bca846d790825b8cd4"
HASHES = [
    "3b2107e1add7a7970f8c1f4ea7f5c01b597c545dc714d1b23f6b8131dd527874",
    "33a32a789b6ab6ba5cbe91159f9d693adc1d38296e72c3fae30de148b1d6b70f",
    "da924cfca89824ef3c863d8d9c408ad6d73088b8a37179db17378c2fd18eec74",
    "18d5982d25298da33d9b1570014e55063b6469f0b2d8bdef97ca80be072779e1",
    "67a4ab6eb0a275fc570c355d5971a8b4ed7171710c6213cfeb2429019dfd7dfa",
    "152d508865af09d455a1f626a4bf0cbe5ee4318b845565bbc6691eb92340727d",
    "7b8538aaeed9a118a860b3d466a217ae7008bad88037ccb3ae571e284ec26de5",
    "09794f976af0874694b0b19578a8aa37ac44582a99dac5c6aa0c5204c6ba7383",
    "de7eeded01e0c03599ecc626b8bd714ee17ef9a52bff167804872a1340440c48",
    "e57fc83de5e94094757c26d8ab5c312e8833ae46604c6471ad671e5612a33d3a",
    "6c9afa901b24463aa999b635d28f9290343bf97143eb9216641c6eca75496df9",
    "fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133"
]
MANIFESTS = {
    "A0": (1579,"418ed1688597f4e917332959812ee4a21651f60347d1bc246c27b6b336f3550c"),
    "A1": (1594,"bdb4636dcc2f90b67953d39f833671831dbee1761274257b0d7ed914923400d1")
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def git(path,*args):
    env = dict(os.environ, GIT_ALLOW_PROTOCOL="file", GIT_NO_LAZY_FETCH="1",
               GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")
    return sp.check_output(["git","-c","core.autocrlf=false","-c","core.filemode=true",
                            "-C",str(path),*map(str,args)],env=env)

def oid(path,*args):
    return git(path,*args).decode("ascii").strip()

def inputs(gpu):
    numbered=sorted((gpu/"patches").glob("[0-9][0-9][0-9][0-9]-*.patch"))
    require([p.name[:4] for p in numbered]==[f"{i:04d}" for i in range(1,12)],
            "expected numbered patches 0001-0011")
    a1_changes=numbered[:7]+[gpu/"evidence/run012/adln-plan/A1-inventory.diff"]
    common_patches=numbered[7:11]
    ordered=a1_changes+common_patches
    require(len(ordered)==len(HASHES)==12,"patch/hash inventory length")
    for p,digest in zip(ordered,HASHES):
        require(not p.is_symlink() and sha(p.read_bytes())==digest,"pin mismatch "+str(p))
    return a1_changes,common_patches,ordered

def apply_common_overlay(repo,common_patches,discover=False):
    require(oid(repo,"write-tree")==BASE,"common CTF overlays must start from pristine base")
    for patch in common_patches:
        git(repo,"apply","--cached","--check",patch)
        git(repo,"apply","--cached",patch)
    tree=oid(repo,"write-tree")
    if not discover:
        require(tree==A0_TREE,"unexpected A0 tree after common CTF overlays")
    names=git(repo,"diff","--cached","--name-only",BASE).decode().splitlines()
    require(names==sorted([CTF_FLAGS,LKPI_FLAGS,HELPERS_FLAGS,
                            "usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c",
                            "usr/src/uts/common/io/linuxkpi/include/linux/pci.h",
                            "usr/src/uts/common/io/linuxkpi/private.d/pci.txt",
                            DRIVER, VGA]),
            "common overlays must change only CTF flags and checked LinuxKPI/i915 PCI source")
    for path in (CTF_FLAGS,LKPI_FLAGS,HELPERS_FLAGS):
        flags=git(repo,"show",":"+path).decode("utf-8")
        require("BASENAME_CPPFLAG='-DKBUILD_BASENAME='" in flags and
                "DEPFLAGS='-MD -MF'" in flags,"common CTF flags incomplete: "+path)
    print("A0_COMMON_CTF_OVERLAYS",tree,flush=True)
    return tree

def verify_legacy_root_with_common_overlay(repo,common_patches,expected,label):
    before=oid(repo,"write-tree")
    for patch in reversed(common_patches):
        git(repo,"apply","--cached","--reverse","--check",patch)
        git(repo,"apply","--cached","--reverse",patch)
    legacy=oid(repo,"write-tree")
    require(legacy==expected,label+": legacy tree mismatch")
    for patch in common_patches:
        git(repo,"apply","--cached","--check",patch)
        git(repo,"apply","--cached",patch)
    require(oid(repo,"write-tree")==before,label+": common overlays did not restore exact tree")
    return before

def apply_index(repo,gpu,a1_changes,common_patches,a0_tree,discover_final_tree=False):
    # Capture post-common-overlay blobs; A1-specific patches may not alter them.
    guarded_blobs = {name: oid(repo, "rev-parse", ":"+name) for name in GUARDS}
    for i,p in enumerate(a1_changes,1):
        git(repo,"apply","--cached","--check",p)
        git(repo,"apply","--cached",p)
        tree=verify_legacy_root_with_common_overlay(repo,common_patches,ROOTS[i],p.name)
        print(p.name,"legacy",ROOTS[i],"overlay",tree,flush=True)
    final_tree=oid(repo,"write-tree")
    if discover_final_tree:
        print("DISCOVERED_FINAL_TREE",final_tree,flush=True)
    else:
        require(final_tree==FINAL_ROOT,"unexpected final A1 tree with common CTF overlays")
    names=git(repo,"diff","--cached","--name-only",BASE).decode().splitlines()
    require(len(names)==27 and TUS in names and
            {CTF_FLAGS,LKPI_FLAGS,HELPERS_FLAGS}.issubset(names) and
            not set(GUARDS[3:]).intersection(names),"changed input set")
    for name in GUARDS:
        require(oid(repo,"rev-parse",":"+name)==guarded_blobs[name],name)
    require(b"GRAPHICS_VER(i915) > 9" in git(repo,"show",":"+DRIVER),"generation guard")
    require(b"46d4" not in git(repo,"show",":"+PORT+"i915n.aliases").lower(),"active alias")
    mirrors=sorted((gpu/"memory").glob("adln_*.[ch]"))
    require(len(mirrors)==14,"C/H mirrors")
    for m in mirrors:
        require(m.read_bytes()==git(repo,"show",":"+PORT+"illumos/"+m.name),"mirror "+m.name)
    require(git(repo,"show",":"+TUS)==(gpu/"evidence/run012/adln-plan/candidate.tus").read_bytes(),
            "candidate inventory")
    return names,final_tree

def reverse_index(repo,a1_changes,common_patches,a0_tree):
    for i in range(len(a1_changes)-1,-1,-1):
        git(repo,"apply","--cached","--reverse","--check",a1_changes[i])
        git(repo,"apply","--cached","--reverse",a1_changes[i])
        verify_legacy_root_with_common_overlay(repo,common_patches,ROOTS[i],
                                               "reverse "+a1_changes[i].name)
    require(oid(repo,"write-tree")==a0_tree,
            "A1 reverse did not return to the common CTF-enabled A0 tree")
    for patch in reversed(common_patches):
        git(repo,"apply","--cached","--reverse","--check",patch)
        git(repo,"apply","--cached","--reverse",patch)
    require(oid(repo,"write-tree")==BASE,"common CTF overlays reverse did not return to pristine base")
    print("Reverse OK",BASE,"via A0 common tree",a0_tree)

def manifest(entries,label,discover=False):
    text="".join(entries[k]+"  "+k+"\n" for k in sorted(entries,key=Path)).encode("utf-8")
    digest=sha(text)
    if discover:
        print("DISCOVERED_MANIFEST",label,len(entries),digest,flush=True)
    else:
        n,expected=MANIFESTS[label]
        require(len(entries)==n and digest==expected,"file count or SHA-256 manifest differs for "+label)
    return text

def export(repo,out,label,tree,discover=False):
    # Missing blobs are fatal during export. Never label an index-only check a full checkout.
    require(tree is not None and oid(repo,"write-tree")==tree,"full index "+label)
    root=out/label
    root.mkdir()
    git(repo,"checkout-index","--all","--prefix="+str(root)+"/")
    entries={}
    for record in git(repo,"ls-files","--stage","-z").decode().split("\0"):
        if not record:
            continue
        meta,k=record.split("\t",1)
        mode,h,stage=meta.split()
        f=root/k
        require(f.is_file() and not f.is_symlink() and stage=="0",k)
        require(mode==("100755" if f.stat().st_mode & 0o111 else "100644"),"mode "+k)
        data=f.read_bytes()
        require(hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest()==h,"checkout "+k)
        entries[k]=sha(data)
    require(set(entries)=={f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()},
            "extra paths")
    text=manifest(entries,label,discover)
    (out/(label+".sha256")).write_bytes(text)
    print(label,len(entries),tree,sha(text))
    return root

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gpu_n150",type=Path)
    parser.add_argument("upstream_drm_checkout",type=Path)
    parser.add_argument("new_output",type=Path)
    parser.add_argument("--discover-final-tree",action="store_true",
                        help="report the exact final tree for the source-pair replay; not a qualification run")
    args=parser.parse_args()
    require(all(k not in os.environ for k in ["GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE",
            "GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES"]),"unexpected Git context")
    gpu=args.gpu_n150.resolve(strict=True)
    source=args.upstream_drm_checkout.resolve(strict=True)
    out=args.new_output.resolve()
    require(source not in out.parents and gpu not in out.parents,"output inside source")
    require(oid(source,"rev-parse","HEAD")==PIN and oid(source,"rev-parse","HEAD^{tree}")==BASE,
            "wrong upstream revision")
    a1_changes,common_patches,ordered=inputs(gpu)
    require(args.discover_final_tree or
            (FINAL_ROOT != "PENDING-RETRY13-COMMON-CTF-FINAL-TREE" and
             A0_TREE != "PENDING-RETRY13-COMMON-CTF-A0-TREE"),
            "RETRY-13 common CTF source tree pins are pending; run --discover-final-tree first")
    require(not git(source,"status","--porcelain","-uall"),"dirty pinned checkout")
    out.mkdir()
    with TemporaryDirectory() as td:
        tmp=Path(td)
        git(tmp,"init","-q","--object-format=sha1")
        git(tmp,"fetch","-q","--no-tags","--no-recurse-submodules","--depth=1",source,PIN)
        git(tmp,"read-tree",BASE)
        a0_tree=apply_common_overlay(tmp,common_patches,args.discover_final_tree)
        a0_root=export(tmp,out,"A0",a0_tree,args.discover_final_tree)
        ctf_validation=verify_ctf_flags_pipeline(
            a0_root,source,out.parent/"ctf-flags-validation")
        print("drm_core/linuxkpi/drm_helpers generated-flags and COMPILE.tu host argv preflight PASS_NON_NATIVE",flush=True)
        changes,final_tree=apply_index(tmp,gpu,a1_changes,common_patches,a0_tree,
                                       args.discover_final_tree)
        export(tmp,out,"A1",final_tree,args.discover_final_tree)
        reverse_index(tmp,a1_changes,common_patches,a0_tree)
    # This completion file is written only after both full exports, CTF recipe proof,
    # every legacy transition check and the complete reverse proof.
    trees=ROOTS+[final_tree]
    (out/"INPUTS.json").write_text(json.dumps(dict(
        stage="DISCOVERY_ONLY" if args.discover_final_tree else "INPUTS_ONLY",
        pin=PIN,trees=trees,a0_tree=a0_tree,changes=changes,
        patches={p.name:d for p,d in zip(ordered,HASHES)},
        manifests=({k:[sum(1 for _ in (out/k).rglob("*") if _.is_file()),
                       sha((out/(k+".sha256")).read_bytes())] for k in ("A0","A1")}
                   if args.discover_final_tree else MANIFESTS),
        ctf_flags_validation=ctf_validation,native="NOT RUN"),indent=2)+"\n")

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,sp.CalledProcessError) as e:
        raise SystemExit("STOP "+str(e))
