#!/usr/bin/env python3
"""RUN012 A0/A1 input staging only. No network, compiler, VM, CI, or publication.
Run after verifying the pinned checkout and before discarding its .git directory.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

PIN = "f65a9df3079f57a8479cd1d966bcd400e5def710"
BASE = "5b76c9ffaa7515e765dc6e778c56b5c35d144f21"
PORT = "usr/src/uts/intel/io/i915n/"
TUS = PORT + "tus.txt"
DRIVER = "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c"
GUARDS = [DRIVER, PORT+"i915n.aliases", PORT+"display-tus.txt", "Cargo.lock"]
ROOTS = [
    BASE, "0a64577e4177858d390e2d61b11ef7bd40f58322",
    "465eb316a8847892cc1f0c3ce44438408d2b0600", "c3b4fe26e2ce95b94808282b280cd7cc0891171e",
    "4d7297a233e6c37b858c21b43e6f19cc5ca35bd4", "bb240cae31e91f04d8466b520394fd85aa716b9b",
    "05de4d77dd428793c7afe9a1b7f758fd90e852db", "616990e90b3dba97f582dc8a593c1400e183b276",
    "ee8cd81a8dc79747a0c4893eb556ff1a697ce125"
]
# Pinned after the one-time discovery-only staging run. Normal qualification fails closed
# until this exact final tree is populated; discovery never counts as native qualification.
FINAL_ROOT = "292fe8aa08455f31e5641fce7ca18dc7aed7b0b7"
HASHES = [
    "3b2107e1add7a7970f8c1f4ea7f5c01b597c545dc714d1b23f6b8131dd527874",
    "33a32a789b6ab6ba5cbe91159f9d693adc1d38296e72c3fae30de148b1d6b70f",
    "da924cfca89824ef3c863d8d9c408ad6d73088b8a37179db17378c2fd18eec74",
    "18d5982d25298da33d9b1570014e55063b6469f0b2d8bdef97ca80be072779e1",
    "67a4ab6eb0a275fc570c355d5971a8b4ed7171710c6213cfeb2429019dfd7dfa",
    "152d508865af09d455a1f626a4bf0cbe5ee4318b845565bbc6691eb92340727d",
    "7b8538aaeed9a118a860b3d466a217ae7008bad88037ccb3ae571e284ec26de5",
    "09794f976af0874694b0b19578a8aa37ac44582a99dac5c6aa0c5204c6ba7383",
    "de7eeded01e0c03599ecc626b8bd714ee17ef9a52bff167804872a1340440c48"
]
MANIFESTS = {
    "A0": (1579,"7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893"),
    "A1": (1594,"9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b")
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
    require([p.name[:4] for p in numbered]==[f"{i:04d}" for i in range(1,9)],"unexpected patch series")
    # The reviewed A1 inventory delta remains the eighth tree transition; the CTF
    # flags patch is deliberately applied last as a narrowly scoped final overlay.
    patches=numbered[:7]+[gpu/"evidence/run012/adln-plan/A1-inventory.diff",numbered[7]]
    require(len(patches)==len(HASHES)==9,"patch/hash inventory length")
    for p,digest in zip(patches,HASHES):
        require(not p.is_symlink() and sha(p.read_bytes())==digest,"pin mismatch "+str(p))
    return patches

def apply_index(repo,gpu,patches,discover_final_tree=False):
    final_tree=None
    for i,p in enumerate(patches,1):
        git(repo,"apply","--cached","--check",p)
        git(repo,"apply","--cached",p)
        tree=oid(repo,"write-tree")
        if i < len(patches):
            require(tree==ROOTS[i],"unexpected tree after "+p.name)
        elif discover_final_tree:
            # This one-time mode skips only the new final-tree equality; all earlier
            # patch roots, full exports, file manifests and reverse roots stay pinned.
            final_tree=tree
            print("DISCOVERED_FINAL_TREE",tree,flush=True)
        else:
            require(tree==FINAL_ROOT,"unexpected final CTF-flags tree after "+p.name)
            final_tree=tree
        print(p.name,tree,flush=True)
    names=git(repo,"diff","--cached","--name-only",BASE).decode().splitlines()
    require(len(names)==20 and TUS in names and
            "usr/src/uts/common/io/drm/drm_core/ctf/flags.sh" in names and
            not set(GUARDS).intersection(names),"changed input set")
    for name in GUARDS:
        require(oid(repo,"rev-parse",BASE+":"+name)==oid(repo,"rev-parse",":"+name),name)
    require(b"GRAPHICS_VER(i915) > 9" in git(repo,"show",":"+DRIVER),"generation guard")
    require(b"46d4" not in git(repo,"show",":"+PORT+"i915n.aliases").lower(),"active alias")
    mirrors=sorted((gpu/"memory").glob("adln_*.[ch]"))
    require(len(mirrors)==14,"C/H mirrors")
    for m in mirrors:
        require(m.read_bytes()==git(repo,"show",":"+PORT+"illumos/"+m.name),"mirror "+m.name)
    require(git(repo,"show",":"+TUS)==(gpu/"evidence/run012/adln-plan/candidate.tus").read_bytes(),
            "candidate inventory")
    return names,final_tree

def reverse_index(repo,patches,final_tree):
    for i in range(len(patches)-1,-1,-1):
        git(repo,"apply","--cached","--reverse","--check",patches[i])
        git(repo,"apply","--cached","--reverse",patches[i])
        # Reversing the last overlay returns to the already pinned A1 inventory tree.
        expected=ROOTS[i]
        require(oid(repo,"write-tree")==expected,"reverse "+patches[i].name)
    print("Reverse OK",BASE)

def manifest(entries,label):
    text="".join(entries[k]+"  "+k+"\n" for k in sorted(entries,key=Path)).encode("utf-8")
    n,digest=MANIFESTS[label]
    require(len(entries)==n and sha(text)==digest,"file count or SHA-256 manifest differs for "+label)
    return text

def export(repo,out,label,final_tree=None):
    # Missing blobs are fatal during export. Never label an index-only check a full checkout.
    tree=ROOTS[0] if label=="A0" else final_tree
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
    text=manifest(entries,label)
    (out/(label+".sha256")).write_bytes(text)
    print(label,len(entries),tree,sha(text))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gpu_n150",type=Path)
    parser.add_argument("upstream_drm_checkout",type=Path)
    parser.add_argument("new_output",type=Path)
    parser.add_argument("--discover-final-tree",action="store_true",
                        help="report the exact final Git tree for the new CTF flags patch; not a qualification run")
    args=parser.parse_args()
    require(all(k not in os.environ for k in ["GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE",
            "GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES"]),"unexpected Git context")
    gpu=args.gpu_n150.resolve(strict=True)
    source=args.upstream_drm_checkout.resolve(strict=True)
    out=args.new_output.resolve()
    require(source not in out.parents and gpu not in out.parents,"output inside source")
    require(oid(source,"rev-parse","HEAD")==PIN and oid(source,"rev-parse","HEAD^{tree}")==BASE,
            "wrong upstream revision")
    patches=inputs(gpu)
    require(args.discover_final_tree or FINAL_ROOT != "PENDING-RETRY11-CTF-FLAGS-TREE",
            "final source tree pin is pending; run --discover-final-tree first")
    require(not git(source,"status","--porcelain","-uall"),"dirty pinned checkout")
    out.mkdir()
    with TemporaryDirectory() as td:
        tmp=Path(td)
        git(tmp,"init","-q","--object-format=sha1")
        git(tmp,"fetch","-q","--no-tags","--no-recurse-submodules","--depth=1",source,PIN)
        git(tmp,"read-tree",BASE)
        export(tmp,out,"A0")
        changes,final_tree=apply_index(tmp,gpu,patches,args.discover_final_tree)
        export(tmp,out,"A1",final_tree)
        reverse_index(tmp,patches,final_tree)
    # This completion file is written only after both full exports and the reverse proof.
    trees=ROOTS+[final_tree]
    (out/"INPUTS.json").write_text(json.dumps(dict(
        stage="DISCOVERY_ONLY" if args.discover_final_tree else "INPUTS_ONLY",
        pin=PIN,trees=trees,changes=changes,
        patches={p.name:d for p,d in zip(patches,HASHES)},
        manifests=MANIFESTS,native="NOT RUN"),indent=2)+"\n")

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,sp.CalledProcessError) as e:
        raise SystemExit("STOP "+str(e))
