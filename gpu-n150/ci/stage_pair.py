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

from a01_contracts import (
    EXPECTED, STAGE_PAIR_SHA256, STAGE_PAIR_A0_TREE as A0_TREE,
    STAGE_PAIR_FINAL_TREE as FINAL_ROOT, STAGE_PAIR_MANIFESTS as MANIFESTS,
    LEGACY_ROOTS as ROOTS, COMMON_PATCHES, A1_PATCHES, PATCHES, INVENTORY,
    COMMON_CHANGES, PATCH_0012_PATHS, PATCH_0013_PATHS, PATCH_0014_PATHS,
    PATCH_0015_PATHS, PATCH_0016_PATHS, PATCH_0017_PATHS,
    A0_FINAL_PATCHES, A0_FINAL_PATHS, SHARED_TREE, A1_ONLY, A1_CHANGES, MIRRORS, CTF_FLAGS,
    LKPI_FLAGS, HELPERS_FLAGS, DRIVER, PORT, TUS, strict_pins_ready, stage_pair_manifests_match,
)
from ctf_flags_validation import TARGETS

PIN = EXPECTED["drm"]
BASE = EXPECTED["drm_tree"]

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
    folder=gpu/"patches"
    numbered=sorted(p.name for p in folder.glob("[0-9][0-9][0-9][0-9]-*.patch"))
    require(numbered==sorted(name for name in PATCHES if name.endswith(".patch")),
            "expected exact production patches 0001-0019")
    common_patches=[folder/name for name in COMMON_PATCHES]
    a1_changes=[gpu/INVENTORY if name==Path(INVENTORY).name else folder/name for name in A1_PATCHES]
    ordered=common_patches+[folder/name for name in A0_FINAL_PATCHES]+a1_changes
    require(len(ordered)==len(PATCHES)==20 and len(ROOTS)==len(a1_changes)+1,"patch inventory")
    for p in ordered:
        require(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==PATCHES[p.name],
                "pin mismatch "+str(p))
    return a1_changes,common_patches,ordered

def changed_paths(repo,base):
    return git(repo,"diff","--cached","--no-renames","--name-only",base).decode().splitlines()

def check_a1_delta(repo,a0_tree,complete=False):
    # Comparing modes and blobs at each transition also rejects a temporary overwrite.
    names=changed_paths(repo,a0_tree)
    require(set(names)<=set(A1_ONLY),"A1 touched protected A0 paths: "+str(sorted(set(names)-set(A1_ONLY))))
    if complete:
        require(names==A1_ONLY,"incomplete A1-specific delta")

def check_generation_guard(repo):
    original=git(repo,"show",BASE+":"+DRIVER)
    marker=b"if (GRAPHICS_VER(i915) < 6 || GRAPHICS_VER(i915) > 9 ||"
    start=original.rindex(b"#ifdef __illumos__",0,original.index(marker))
    stop=original.index(b"#endif",original.index(marker))+len(b"#endif")
    require(git(repo,"show",":"+DRIVER).count(original[start:stop])==1,"generation guard")
    require(b"46d4" not in git(repo,"show",":"+PORT+"i915n.aliases").lower(),"active alias")

def apply_common_overlay(repo,common_patches,discover=False):
    require(oid(repo,"write-tree")==BASE,"common overlays must start from pristine base")
    for patch in common_patches:
        before=oid(repo,"write-tree")
        git(repo,"apply","--cached","--check",patch)
        git(repo,"apply","--cached",patch)
        if patch.name.startswith("0012-"):
            require(changed_paths(repo,before)==sorted(PATCH_0012_PATHS),"0012 changed input set")
        if patch.name.startswith("0013-"):
            require(changed_paths(repo,before)==sorted(PATCH_0013_PATHS),"0013 changed input set")
        if patch.name.startswith("0015-"):
            require(changed_paths(repo,before)==sorted(PATCH_0015_PATHS),"0015 changed input set")
        if patch.name.startswith("0017-"):
            require(changed_paths(repo,before)==sorted(PATCH_0017_PATHS),"0017 changed input set")
    tree=oid(repo,"write-tree")
    if not discover:
        require(tree==SHARED_TREE,"unexpected shared overlay tree")
    require(changed_paths(repo,BASE)==COMMON_CHANGES,"common changed input set")
    require(not set(COMMON_CHANGES).intersection(A1_ONLY),"common and A1-specific patches overlap")
    check_generation_guard(repo)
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
    require(oid(repo,"write-tree")==a0_tree,"A1 patches must start from shared overlay")
    for i,p in enumerate(a1_changes,1):
        before=oid(repo,"write-tree")
        git(repo,"apply","--cached","--check",p)
        git(repo,"apply","--cached",p)
        if p.name.startswith("0014-"):
            require(changed_paths(repo,before)==sorted(PATCH_0014_PATHS),"0014 changed input set")
        if p.name.startswith("0016-"):
            require(changed_paths(repo,before)==sorted(PATCH_0016_PATHS),"0016 changed input set")
        if p.name.startswith("0019-"):
            require(changed_paths(repo,before)==sorted(A0_FINAL_PATHS),"0019 changed input set")
        check_a1_delta(repo,a0_tree,complete=i==len(a1_changes))
        tree=verify_legacy_root_with_common_overlay(repo,common_patches,ROOTS[i],p.name)
        print(p.name,"legacy",ROOTS[i],"overlay",tree,flush=True)
    final_tree=oid(repo,"write-tree")
    if discover_final_tree:
        print("DISCOVERED_FINAL_TREE",final_tree,flush=True)
    else:
        require(final_tree==FINAL_ROOT,"unexpected final A1 tree with common CTF overlays")
    names=changed_paths(repo,BASE)
    require(names==A1_CHANGES,"A1 changed input set")
    check_generation_guard(repo)
    mirrors=sorted((gpu/"memory").glob("adln_*.[ch]"))
    require([m.name for m in mirrors]==MIRRORS,"C/H mirrors")
    for m in mirrors:
        require(m.is_file() and not m.is_symlink() and
                m.read_bytes()==git(repo,"show",":"+PORT+"illumos/"+m.name),"mirror "+m.name)
    candidate=gpu/"evidence/run012/adln-plan/candidate.tus"
    require(candidate.is_file() and not candidate.is_symlink() and
            git(repo,"show",":"+TUS)==candidate.read_bytes(),"candidate inventory")
    return names,final_tree

def reverse_index(repo,a1_changes,common_patches,a0_tree):
    for i in range(len(a1_changes)-1,-1,-1):
        git(repo,"apply","--cached","--reverse","--check",a1_changes[i])
        git(repo,"apply","--cached","--reverse",a1_changes[i])
        check_a1_delta(repo,a0_tree)
        verify_legacy_root_with_common_overlay(repo,common_patches,ROOTS[i],
                                               "reverse "+a1_changes[i].name)
    require(oid(repo,"write-tree")==a0_tree,
            "A1 reverse did not return to the common CTF-enabled A0 tree")
    for patch in reversed(common_patches):
        git(repo,"apply","--cached","--reverse","--check",patch)
        git(repo,"apply","--cached","--reverse",patch)
    require(oid(repo,"write-tree")==BASE,"common CTF overlays reverse did not return to pristine base")
    print("Reverse OK",BASE,"via shared tree",a0_tree)

def manifest(entries,label,discover=False):
    text="".join(entries[k]+"  "+k+"\n" for k in sorted(entries,key=Path)).encode("utf-8")
    digest=sha(text)
    require(len(entries)==MANIFESTS[label][0],"export count differs for "+label)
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

def measure_export(root):
    """Rebuild Git tree including modes. Do not rely on ls-files after export."""
    entries={}
    def object_id(kind,data):
        return hashlib.sha1(kind+b" %d\0"%len(data)+data).digest()

    def directory(path):
        require(path.is_dir() and not path.is_symlink(),"not a directory "+str(path))
        names={}
        for p in path.iterdir():
            require(not p.is_symlink(),"symlink "+str(p))
            key=p.name.encode()
            if p.is_dir():
                mode=b"40000"
                name=key+b"/"
                digest=directory(p)
            else:
                require(p.is_file(),"special file "+str(p))
                mode=b"100755" if p.stat().st_mode & 0o111 else b"100644"
                name=key
                data=p.read_bytes()
                entries[p.relative_to(root).as_posix()]=sha(data)
                digest=object_id(b"blob",data)
            names[name]=mode+b" "+key+b"\0"+digest
        require(names,"empty directory "+str(path))
        return object_id(b"tree",b"".join(names[k] for k in sorted(names)))

    tree=directory(root).hex()
    text="".join(entries[k]+"  "+k+"\n" for k in sorted(entries,key=Path)).encode("utf-8")
    return tree,len(entries),text

def read_receipt(path):
    def unique(rows):
        result=dict(rows)
        require(len(result)==len(rows),"duplicate source receipt key")
        return result
    return json.loads(path.read_bytes(),object_pairs_hook=unique)

def verify_ctf_receipt(ctf):
    require(isinstance(ctf,dict) and ctf.get("ddi_mapfile_sha256")==EXPECTED["ddi_map_sha256"]
            and ctf.get("result")=="PASS" and ctf.get("native")=="NOT RUN"
            and ctf.get("host_smoke")=="PASS_NON_NATIVE","CTF mode or mapfile")
    targets=ctf.get("targets")
    require(isinstance(targets,dict) and targets.keys()==TARGETS.keys(),"CTF targets")
    for name,spec in TARGETS.items():
        found=targets[name]
        basename=spec["basename"]
        require(isinstance(found,dict) and found.get("host_smoke")=="PASS_NON_NATIVE"
                and all(found.get(k)==spec[k] for k in ("basename","flags_fragment","makefile","object_rel"))
                and found.get("source_origin")==spec["source_rel"]
                and all(type(found.get(k)) is int and found[k]>0 for k in
                        ("host_object_bytes","host_depfile_bytes","negative_gcc_returncode"))
                and found.get("negative_control")=="original naked "+basename+" GCC missing-input diagnostic reproduced"
                and isinstance(found.get("negative_gcc_stderr"),str)
                and basename in found["negative_gcc_stderr"],"CTF controls "+name)
        # Match the actual pinned COMPILE.tu tail. The input directory changes
        # on each host. Each target, mode and object suffix must still agree.
        for mode in ("positive","negative"):
            args=found.get(mode+"_argv")
            source,obj,dep=[found.get(mode+"_"+k) for k in ("source","object","depfile")]
            require(all(isinstance(f,str) and Path(f).is_absolute() for f in (source,obj,dep))
                    and obj.endswith("/"+name+"/"+mode+"/"+spec["object_rel"])
                    and dep==obj[:-2]+".d"
                    and source.endswith("/"+spec.get("staged_source_rel",spec["source_rel"])),
                    "CTF paths "+name)
            naked='"'+basename+'"'
            token=("-DKBUILD_BASENAME=" if mode=="positive" else "")+naked
            require(isinstance(args,list) and all(isinstance(t,str) for t in args) and
                    args[-8:]==[token,"-MD","-MF",dep,"-c",source,"-o",obj] and
                    not any(t in (naked,basename,"-MD","-MF","-c","-o") or
                            t.startswith("-DKBUILD_BASENAME") for t in args[:-8]),
                    "CTF argv "+mode+" "+name)
        require(found["positive_source"]!=found["negative_source"],"CTF identical sources "+name)

def verify_exports(out,receipt,discover=False):
    """Fail closed in both consumers, even if an export changed after staging."""
    stage="DISCOVERY_ONLY" if discover else "INPUTS_ONLY"
    require(isinstance(receipt,dict) and receipt.get("stage")==stage and
            receipt.get("native")=="NOT RUN" and receipt.get("pin")==PIN,"source-pair stage")
    require(receipt.get("a0_final_paths")==sorted(A0_FINAL_PATHS) and
            receipt.get("patches")==PATCHES and receipt.get("common_changes")==COMMON_CHANGES
            and receipt.get("changes")==A1_CHANGES,"source-pair patch or path inventory")
    if not discover:
        require(strict_pins_ready() and receipt.get("shared_tree")==SHARED_TREE and receipt.get("a0_tree")==A0_TREE and
                receipt.get("trees")==ROOTS+[FINAL_ROOT] and
                stage_pair_manifests_match(receipt.get("manifests")),"strict pair pins")
    verify_ctf_receipt(receipt.get("ctf_flags_validation"))
    observed={}
    for label in ("A0","A1"):
        tree,count,text=measure_export(out/label)
        expected=out/(label+".sha256")
        require(expected.is_file() and not expected.is_symlink() and text==expected.read_bytes(),
                label+" export manifest bytes")
        require(count==MANIFESTS[label][0],label+" export count")
        observed[label]=[count,sha(text)]
        if label=="A0":
            require(receipt.get("a0_tree")==tree,"A0 exported tree")
        else:
            require(receipt.get("trees")==ROOTS+[tree],"A1 exported tree or legacy roots")
    require(observed==receipt.get("manifests"),"measured full manifest mismatch")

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
    require(args.discover_final_tree or strict_pins_ready(),
            "strict pins pending full discovery and independent verification")
    require(sha(Path(__file__).read_bytes())==STAGE_PAIR_SHA256,"stage_pair.py digest")
    require(not git(source,"status","--porcelain","-uall"),"dirty pinned checkout")
    out.mkdir()
    with TemporaryDirectory() as td:
        tmp=Path(td)
        git(tmp,"init","-q","--object-format=sha1")
        git(tmp,"fetch","-q","--no-tags","--no-recurse-submodules","--depth=1",source,PIN)
        git(tmp,"read-tree",BASE)
        shared_tree=apply_common_overlay(tmp,common_patches,args.discover_final_tree)
        # These Rust sources already diverge in 0001, 0014 and 0016.
        # Export A0 separately, then undo only its leaf before starting A1.
        (leaf,)=A0_FINAL_PATCHES
        patch=gpu/"patches"/leaf
        git(tmp,"apply","--cached","--check","--whitespace=error",patch)
        git(tmp,"apply","--cached","--whitespace=error",patch)
        require(changed_paths(tmp,shared_tree)==sorted(A0_FINAL_PATHS)
                and set(A0_FINAL_PATHS)<=set(A1_ONLY),"0018 changed input set")
        a0_tree=oid(tmp,"write-tree")
        require(args.discover_final_tree or a0_tree==A0_TREE,"A0 final tree")
        a0_root=export(tmp,out,"A0",a0_tree,args.discover_final_tree)
        ctf_validation=verify_ctf_flags_pipeline(
            a0_root,source,out.parent/"ctf-flags-validation")
        print("drm_core/linuxkpi/drm_helpers generated-flags and COMPILE.tu host argv preflight PASS_NON_NATIVE",flush=True)
        git(tmp,"apply","--cached","--reverse","--check",patch)
        git(tmp,"apply","--cached","--reverse",patch)
        require(oid(tmp,"write-tree")==shared_tree,"0018 reverse changed shared tree")
        changes,final_tree=apply_index(tmp,gpu,a1_changes,common_patches,shared_tree,
                                       args.discover_final_tree)
        check_a1_delta(tmp,a0_tree,complete=True)
        export(tmp,out,"A1",final_tree,args.discover_final_tree)
        reverse_index(tmp,a1_changes,common_patches,shared_tree)
    # This completion file is written only after both full exports, CTF recipe proof,
    # every legacy transition check and the complete reverse proof.
    trees=ROOTS+[final_tree]
    receipt=dict(stage="DISCOVERY_ONLY" if args.discover_final_tree else "INPUTS_ONLY",
        pin=PIN,trees=trees,a0_tree=a0_tree,changes=changes,
        shared_tree=shared_tree,a0_final_paths=sorted(A0_FINAL_PATHS),
        common_changes=COMMON_CHANGES,patches={p.name:PATCHES[p.name] for p in ordered},
        manifests={k:[len((out/(k+".sha256")).read_bytes().splitlines()),
                      sha((out/(k+".sha256")).read_bytes())] for k in ("A0","A1")},
        ctf_flags_validation=ctf_validation,native="NOT RUN")
    verify_exports(out,receipt,args.discover_final_tree)
    (out/"INPUTS.json").write_text(json.dumps(receipt,indent=2)+"\n")

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,sp.CalledProcessError) as e:
        raise SystemExit("STOP "+str(e))
