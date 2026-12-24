#!/usr/bin/env python3
"""RUN012 A0/A1 source staging plus a host-only CTF flags/argv smoke.
No OpenIndiana compiler, native KMOD build, VM, hardware, network, or publication.
Run after verifying the pinned checkout and before discarding its .git directory.
"""
import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

PIN = "f65a9df3079f57a8479cd1d966bcd400e5def710"
BASE = "5b76c9ffaa7515e765dc6e778c56b5c35d144f21"
A0_TREE = "PENDING-RETRY13-COMMON-CTF-A0-TREE"
CTF_FLAGS = "usr/src/uts/common/io/drm/drm_core/ctf/flags.sh"
LKPI_FLAGS = "usr/src/uts/common/io/linuxkpi/flags.sh"
HELPERS_FLAGS = "usr/src/uts/common/io/drm_helpers/flags.sh"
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
FINAL_ROOT = "PENDING-RETRY13-COMMON-CTF-FINAL-TREE"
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
    "e57fc83de5e94094757c26d8ab5c312e8833ae46604c6471ad671e5612a33d3a"
]
MANIFESTS = {
    "A0": (1579,"46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1"),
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
    require([p.name[:4] for p in numbered]==[f"{i:04d}" for i in range(1,10)],
            "expected numbered patches 0001-0009")
    a1_changes=numbered[:7]+[gpu/"evidence/run012/adln-plan/A1-inventory.diff"]
    common_patches=numbered[7:9]
    ordered=a1_changes+common_patches
    require(len(ordered)==len(HASHES)==10,"patch/hash inventory length")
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
    require(names==sorted([CTF_FLAGS,LKPI_FLAGS,HELPERS_FLAGS]),
            "common CTF overlays must change only the three flags fragments")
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

def verify_ctf_flags_pipeline(a0_root,baseline_root,work):
    # Run the pinned generator twice: the A0 export must produce the fixed values;
    # the pristine pinned baseline is the negative control and must reproduce the naked argv.
    make=shutil.which("make")
    gcc=shutil.which("gcc")
    require(make is not None and gcc is not None,"GNU make and GCC are required for host CTF argv qualification")
    generator_rel="usr/src/tools/build/gen-flags.sh"
    uts_rel="usr/src/uts/Makefile.uts"
    generator=a0_root/generator_rel
    uts=a0_root/uts_rel
    ctf_source=a0_root/"usr/src/uts/common/io/drm/drm_core/ctf/drm_facade_ctf.c"
    drm_core_make=a0_root/"usr/src/uts/intel/drm_core/Makefile"
    require(generator.is_file() and uts.is_file(),"A0 export lacks pinned flag generator or Makefile.uts")
    require(ctf_source.is_file() and drm_core_make.is_file(),"A0 export lacks the required drm_facade_ctf source/Makefile")
    make_text=drm_core_make.read_text(encoding="utf-8")
    require("$(COMPILE) -c $(UTSBASE)/common/io/drm/drm_core/ctf/drm_facade_ctf.c -o $@" in make_text and
            "$(CTFCONVERT) -l drm $@" in make_text and
            "$(CTF)" in make_text,
            "drm_core CTF compile/ctfconvert/link pipeline was removed or altered")
    uts_text=uts.read_text(encoding="utf-8")
    compile_c=[line for line in uts_text.splitlines() if line.startswith("COMPILE.c = ")]
    compile_tu=[line for line in uts_text.splitlines() if line.startswith("COMPILE.tu = ")]
    require(len(compile_c)==1 and len(compile_tu)==1,"pinned Makefile.uts compile contract is ambiguous")
    work.mkdir(parents=True,exist_ok=False)
    probe=work/"ctf-argv-probe.c"
    probe.write_text("/* host-only argv/depfile smoke; not the native CTF translation unit */\n",
                     encoding="utf-8")
    capture=work/"capture-cc.py"
    capture.write_text(
        "#!/usr/bin/env python3\n"
        "import json, os, pathlib, sys\n"
        "pathlib.Path(os.environ['CTF_ARGV_LOG']).write_text(json.dumps(sys.argv[1:]))\n",
        encoding="utf-8")
    capture.chmod(0o755)
    outputs={}
    configs={}
    for label,root in (("positive",a0_root),("negative",baseline_root)):
        out=work/label
        out.mkdir()
        env=dict(os.environ)
        env.pop("BASENAME_CPPFLAG",None)
        env.pop("DEPFLAGS",None)
        env.update(CODEMGR_WS=str(root),CC=gcc,SYSINC="/usr/include")
        generator_path=root/generator_rel
        require(generator_path.is_file(),"missing pinned generator in "+label+" source")
        run=sp.run(["/bin/sh",str(generator_path),"drm_core",str(out)],env=env,
                   stdout=sp.PIPE,stderr=sp.PIPE,text=True)
        require(run.returncode==0,label+" gen-flags.sh failed: "+run.stdout+run.stderr)
        config=out/"drm_core.flags.mk"
        require(config.is_file() and config.stat().st_size>0,label+" generated flags file is missing")
        configs[label]=config.read_text(encoding="utf-8")
        makefile=work/(label+".Makefile")
        object_path=out/"drm_facade_ctf.o"
        dep_path=out/"drm_facade_ctf.d"
        argv_log=work/(label+"-argv.json")
        makefile.write_text(
            "CC := "+str(capture)+"\n"
            "OUT := "+str(out)+"\n"
            "SRC := "+str(probe)+"\n"
            "include "+str(config)+"\n"
            +compile_c[0]+"\n"+compile_tu[0]+"\n"
            "all: $(OUT)/drm_facade_ctf.o\n"
            "$(OUT)/drm_facade_ctf.o:\n"
            "\t$(COMPILE.tu) -c $(SRC) -o $@\n",
            encoding="utf-8")
        env=dict(os.environ,CTF_ARGV_LOG=str(argv_log))
        # Match the native dmake invocation: DEPFLAGS is a command-line override.
        # The baseline negative control deliberately leaves only BASENAME_CPPFLAG empty.
        result=sp.run([make,"-s","-C",str(work),"-f",str(makefile),"all","DEPFLAGS=-MD -MF"],
                      env=env,stdout=sp.PIPE,stderr=sp.PIPE,text=True)
        require(result.returncode==0,label+" GNU make argv expansion failed: "+result.stdout+result.stderr)
        require(argv_log.is_file(),"missing "+label+" compiler argv receipt")
        argv=json.loads(argv_log.read_text(encoding="utf-8"))
        outputs[label]={"argv":argv,"object":str(object_path),"depfile":str(dep_path)}
    positive_config=configs["positive"].splitlines()
    negative_config=configs["negative"].splitlines()
    require(positive_config.count("BASENAME_CPPFLAG = -DKBUILD_BASENAME=")==1 and
            positive_config.count("DEPFLAGS = -MD -MF")==1,
            "pinned gen-flags.sh did not preserve the two fixed source fragment variables")
    require(negative_config.count("BASENAME_CPPFLAG = ")==1 and
            negative_config.count("DEPFLAGS = ")==1,
            "pristine negative-control flags unexpectedly gained the CTF compile variables")
    positive=outputs["positive"]["argv"]
    macro='-DKBUILD_BASENAME="drm_facade_ctf"'
    require(positive.count(macro)==1,"fixed CTF argv does not contain one quoted KBUILD_BASENAME define")
    require('"drm_facade_ctf"' not in positive and "drm_facade_ctf" not in positive,
            "fixed CTF argv still contains a naked basename argument")
    require(positive.count("-MD")==1 and positive.count("-MF")==1,
            "fixed CTF argv must contain exactly one -MD/-MF pair")
    require(positive[positive.index("-MD")+1]=="-MF" and
            positive[positive.index("-MF")+1]==outputs["positive"]["depfile"],
            "fixed CTF argv dependency destination is not the target .d file")
    require(positive[positive.index("-c")+1]==str(probe) and
            positive[positive.index("-o")+1]==outputs["positive"]["object"],
            "fixed CTF argv source/object targets are not exact")
    negative=outputs["negative"]["argv"]
    require('"drm_facade_ctf"' in negative and
            not any(x.startswith("-DKBUILD_BASENAME=") for x in negative),
            "baseline negative control no longer reproduces the naked basename argv")
    require(negative.count("-MD")==1 and negative.count("-MF")==1 and
            negative[negative.index("-MF")+1]==outputs["negative"]["depfile"],
            "baseline negative control does not match the native DEPFLAGS override")
    # Execute the captured fixed argv with host GCC on a tiny no-include probe. -fno-pie
    # is host-only compatibility for Debian GCC's default PIE; it is not part of native argv.
    host=sp.run([gcc,*positive,"-fno-pie"],stdout=sp.PIPE,stderr=sp.PIPE,text=True)
    require(host.returncode==0,"host GCC smoke failed: "+host.stdout+host.stderr)
    object_file=Path(outputs["positive"]["object"])
    dep_file=Path(outputs["positive"]["depfile"])
    require(object_file.is_file() and object_file.stat().st_size>0,"host GCC produced an empty/missing object")
    require(dep_file.is_file() and dep_file.stat().st_size>0,"host GCC produced an empty/missing dependency file")
    # Prove the old generated flags still fail at the same argument boundary without
    # touching any real module or hardware.
    negative_host_argv=[gcc,*negative,"-fno-pie"]
    failed=sp.run(negative_host_argv,stdout=sp.PIPE,stderr=sp.PIPE,text=True)
    print("CTF_GCC_NEGATIVE_CONTROL_HOST_SHIM -fno-pie (host only; not native)",flush=True)
    print("CTF_GCC_NEGATIVE_CONTROL_RC",failed.returncode,flush=True)
    print("CTF_GCC_NEGATIVE_CONTROL_ARGV",json.dumps(negative),flush=True)
    print("CTF_GCC_NEGATIVE_CONTROL_HOST_ARGV",json.dumps(negative_host_argv),flush=True)
    print("CTF_GCC_NEGATIVE_CONTROL_STDERR",json.dumps(failed.stderr),flush=True)
    require(failed.returncode!=0 and "drm_facade_ctf" in failed.stderr and
            ("linker input file not found" in failed.stderr or "No such file or directory" in failed.stderr),
            "baseline negative control did not reproduce the original GCC naked-input failure: "
            +"rc="+str(failed.returncode)+" stderr="+failed.stderr+" argv="+repr(negative))
    receipt={
        "result":"PASS",
        "generator":generator_rel,
        "generator_sha256":hashlib.sha256(generator.read_bytes()).hexdigest(),
        "makefile_uts":uts_rel,
        "makefile_uts_sha256":hashlib.sha256(uts.read_bytes()).hexdigest(),
        "compile_c":compile_c[0],
        "compile_tu":compile_tu[0],
        "positive_flags_sha256":hashlib.sha256(configs["positive"].encode()).hexdigest(),
        "positive_argv":positive,
        "negative_argv":negative,
        "negative_host_shim":"-fno-pie (host only; not part of native argv)",
        "negative_host_argv":negative_host_argv,
        "negative_control":"original naked drm_facade_ctf GCC diagnostic reproduced",
        "host_gcc":gcc,
        "host_smoke":"PASS_NON_NATIVE",
        "host_object_bytes":object_file.stat().st_size,
        "host_depfile_bytes":dep_file.stat().st_size,
    }
    receipt_path=work/"ctf-flags-validation.json"
    receipt_path.write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("CTF_FLAGS_GENERATED",configs["positive"].split("BASENAME_CPPFLAG = ",1)[1].splitlines()[0],
          configs["positive"].split("DEPFLAGS = ",1)[1].splitlines()[0],flush=True)
    print("CTF_GCC_ARGV_POSITIVE",json.dumps(positive),flush=True)
    print("CTF_GCC_ARGV_NEGATIVE",json.dumps(negative),flush=True)
    print("CTF_FLAGS_HOST_GCC_SMOKE PASS_NON_NATIVE",object_file.stat().st_size,dep_file.stat().st_size,flush=True)
    return receipt

def apply_index(repo,gpu,a1_changes,common_patches,a0_tree,discover_final_tree=False):
    for i,p in enumerate(a1_changes,1):
        git(repo,"apply","--cached","--check",p)
        git(repo,"apply","--cached",p)
        tree=verify_legacy_root_with_common_overlay(repo,common_patches,ROOTS[i],p.name)
        print(p.name,"legacy",ROOTS[i],"overlay",tree,flush=True)
    final_tree=oid(repo,"write-tree")
    if discover_final_tree:
        print("DISCOVERED_FINAL_TREE",final_tree,flush=True)
    else:
        if not discover_final_tree:
        require(final_tree==FINAL_ROOT,"unexpected final A1 tree with common CTF overlays")
    names=git(repo,"diff","--cached","--name-only",BASE).decode().splitlines()
    require(len(names)==20 and TUS in names and CTF_FLAGS in names and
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
        print("A0 common CTF generated-flags/GCC argv host preflight PASS_NON_NATIVE",flush=True)
        changes,final_tree=apply_index(tmp,gpu,a1_changes,common_patches,a0_tree,
                                       args.discover_final_tree)
        export(tmp,out,"A1",final_tree,args.discover_final_tree)
        reverse_index(tmp,a1_changes,common_patches,a0_tree)
    # This completion file is written only after both full exports, CTF recipe proof,
    # every legacy transition check and the complete reverse proof.
    trees=ROOTS+[final_tree]
    (out/"INPUTS.json").write_text(json.dumps(dict(
        stage="DISCOVERY_ONLY" if args.discover_final_tree else "INPUTS_ONLY",
        pin=PIN,trees=trees,a0_tree=A0_TREE,changes=changes,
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
