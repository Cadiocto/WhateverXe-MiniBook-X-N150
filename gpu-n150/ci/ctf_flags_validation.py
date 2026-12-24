#!/usr/bin/env python3
"""Host-only proof of the pinned illumos-drm CTF flag generator and COMPILE.tu argv.

This is not an OpenIndiana build, CTF conversion, native KMOD acceptance, or hardware test.
The generator, source fragments, module Makefiles and Makefile.uts are read from the exact
pinned source exports. GCC is used only for a tiny argument/depfile smoke and is reported
as PASS_NON_NATIVE.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess as sp

GENERATOR_REL = "usr/src/tools/build/gen-flags.sh"
UTS_REL = "usr/src/uts/Makefile.uts"
DDI_MAPFILE_SHA256 = "3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b"
RULES_REL = "usr/src/uts/intel/Makefile.rules"
FILES_REL = "usr/src/uts/intel/Makefile.files"

TARGETS = {
    "drm_core": {
        "flags_fragment": "usr/src/uts/common/io/drm/drm_core/ctf/flags.sh",
        "makefile": "usr/src/uts/intel/drm_core/Makefile",
        "source_rel": "usr/src/uts/common/io/drm/drm_core/ctf/drm_facade_ctf.c",
        "object_rel": "drm_facade_ctf.o",
        "basename": "drm_facade_ctf",
        "source_mode": "direct",
    },
    "linuxkpi": {
        "flags_fragment": "usr/src/uts/common/io/linuxkpi/flags.sh",
        "makefile": "usr/src/uts/intel/linuxkpi/Makefile",
        "source_rel": "usr/src/uts/common/io/linuxkpi/src/lkpi_cpu.c",
        "object_rel": "obj/lkpi_cpu.o",
        "basename": "lkpi_cpu",
        "source_mode": "direct",
    },
    "drm_helpers": {
        "flags_fragment": "usr/src/uts/common/io/drm_helpers/flags.sh",
        "makefile": "usr/src/uts/intel/drm_helpers/Makefile",
        "source_rel": "usr/src/contrib/linux/drivers/gpu/drm/drm_mm.c",
        "staged_source_rel": "src/linux/drivers/gpu/drm/drm_mm.c",
        "object_rel": "obj/drm_mm.o",
        "basename": "drm_mm",
        "source_mode": "staged",
    },
}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(path: Path) -> str:
    return sha(path.read_bytes())


def _target_contract(root: Path, module: str, target: dict) -> dict:
    makefile = root / target["makefile"]
    fragment = root / target["flags_fragment"]
    require(makefile.is_file() and fragment.is_file(),
            module + ": missing pinned module Makefile or flags fragment")
    make_text = makefile.read_text(encoding="utf-8")
    if module == "drm_core":
        require("FLAGS_DIR = $(UTSBASE)/common/io/drm/drm_core/ctf" in make_text and
                "CTF = $(OUT)/drm_facade_ctf.o" in make_text and
                "$(COMPILE) -c $(UTSBASE)/common/io/drm/drm_core/ctf/drm_facade_ctf.c -o $@" in make_text and
                "$(CTFCONVERT) -l drm $@" in make_text,
                "drm_core: pinned CTF object/ctfconvert Makefile recipe changed")
    elif module == "linuxkpi":
        files = root / FILES_REL
        require(files.is_file(), "linuxkpi: pinned Makefile.files missing")
        files_text = files.read_text(encoding="utf-8")
        require("FLAGS_DIR = $(UTSBASE)/common/io/linuxkpi" in make_text and
                "SOURCE_DIR = $(UTSBASE)/common/io/linuxkpi/src" in make_text and
                "include ../Makefile.files" in make_text and
                "OBJECTS = $(LKPI_OBJECTS)" in make_text and
                "include ../Makefile.rules" in make_text and
                "LKPI_OBJECTS = $(LKPI_SOURCES:$(UTSBASE)/common/io/linuxkpi/src/%.c=$(OUT)/obj/%.o)" in files_text,
                "linuxkpi: pinned source/object inventory recipe changed")
    elif module == "drm_helpers":
        require("FLAGS_DIR = $(UTSBASE)/common/io/drm_helpers" in make_text and
                "SOURCE_DIR = $(OUT)/src/linux/drivers/gpu/drm" in make_text and
                "OBJECTS = $(OUT)/obj/drm_mm.o $(OUT)/obj/drm_cache.o $(OUT)/obj/drm_helpers_mod.o" in make_text and
                "prepare-sources.sh $(OUT)/src" in make_text,
                "drm_helpers: pinned staged source/object inventory recipe changed")
        prepare = root / "usr/src/uts/common/io/drm_helpers/prepare-sources.sh"
        require(prepare.is_file(), "drm_helpers: pinned prepare-sources.sh missing")
        prepare_text = prepare.read_text(encoding="utf-8")
        expected_stage = (
            "drivers/gpu/drm/drm_cache.c\n"
            "drivers/gpu/drm/drm_mm.c\n"
            "include/drm/drm_cache.h\n"
            "include/drm/drm_mm.h"
        )
        require(expected_stage in prepare_text and
                'check-licences.py' in prepare_text and
                'find . -type l -print' in prepare_text,
                "drm_helpers: four-file staging/manifest contract changed")

    if module in ("linuxkpi", "drm_helpers"):
        rules = root / RULES_REL
        require(rules.is_file(), module + ": pinned Makefile.rules missing")
        rules_text = rules.read_text(encoding="utf-8")
        require("$(OUT)/obj/%.o: $(SOURCE_DIR)/%.c $(CONFIG)" in rules_text and
                "$(COMPILE) -c $< -o $@" in rules_text,
                module + ": pinned generic source/object rule changed")

    source_origin = root / target["source_rel"]
    require(source_origin.is_file(), module + ": source translation unit missing: " + str(source_origin))
    return {
        "makefile_sha256": file_sha(makefile),
        "flags_fragment_sha256": file_sha(fragment),
        "source_origin_sha256": file_sha(source_origin),
        "prepare_script_sha256": file_sha(root / "usr/src/uts/common/io/drm_helpers/prepare-sources.sh")
            if module == "drm_helpers" else None,
        "source_origin": target["source_rel"],
        "makefile": target["makefile"],
        "flags_fragment": target["flags_fragment"],
        "object_rel": target["object_rel"],
        "basename": target["basename"],
    }


def _source_for_run(root: Path, out: Path, module: str, target: dict) -> Path:
    origin = root / target["source_rel"]
    if target["source_mode"] == "direct":
        source = origin
    else:
        prepare = root / "usr/src/uts/common/io/drm_helpers/prepare-sources.sh"
        staged_root = out / "src"
        proc = sp.run(["/bin/sh", str(prepare), str(staged_root)],
                      cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True)
        require(proc.returncode == 0,
                module + ": real pinned prepare-sources.sh failed rc=" +
                str(proc.returncode) + " stdout=" + proc.stdout + " stderr=" + proc.stderr)
        source = out / target["staged_source_rel"]
        linux_root = staged_root / "linux"
        expected = sorted([
            "drivers/gpu/drm/drm_cache.c",
            "drivers/gpu/drm/drm_mm.c",
            "include/drm/drm_cache.h",
            "include/drm/drm_mm.h",
        ])
        actual = sorted(p.relative_to(linux_root).as_posix()
                        for p in linux_root.rglob("*") if p.is_file())
        links = [p for p in linux_root.rglob("*") if p.is_symlink()]
        require(actual == expected and not links,
                module + ": pinned four-file staging output differs or contains symlinks")
        require(source.is_file() and file_sha(source) == file_sha(origin),
                module + ": staged drm_mm.c differs from the pinned contributed source")
    require(source.is_file() and not source.is_symlink(),
            module + ": argv source must be a regular file")
    return source


def _generate(root: Path, out: Path, module: str, gcc: str) -> tuple[Path, str]:
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ)
    env.pop("BASENAME_CPPFLAG", None)
    env.pop("DEPFLAGS", None)
    env.update(CODEMGR_WS=str(root), CC=gcc, SYSINC="/usr/include")
    generator = root / GENERATOR_REL
    require(generator.is_file(), module + ": pinned gen-flags.sh missing")
    proc = sp.run(["/bin/sh", str(generator), module, str(out)], env=env,
                  stdout=sp.PIPE, stderr=sp.PIPE, text=True)
    require(proc.returncode == 0,
            module + ": pinned gen-flags.sh failed rc=" + str(proc.returncode) +
            " stdout=" + proc.stdout + " stderr=" + proc.stderr)
    config = out / (module + ".flags.mk")
    require(config.is_file() and config.stat().st_size > 0,
            module + ": generator did not write the expected .flags.mk")
    return config, config.read_text(encoding="utf-8")


def _capture_argv(make: str, capture: Path, work: Path, config: Path,
                  compile_c: str, compile_tu: str, out: Path, source: Path,
                  object_path: Path, log_path: Path) -> list[str]:
    makefile = work / (object_path.parent.parent.name + "-" + config.parent.name + ".Makefile")
    makefile.write_text(
        "CC := " + str(capture) + "\n" +
        "OUT := " + str(out) + "\n" +
        "SRC := " + str(source) + "\n" +
        "include " + str(config) + "\n" +
        compile_c + "\n" + compile_tu + "\n" +
        "all: " + str(object_path) + "\n" +
        str(object_path) + ":\n" +
        "\t@mkdir -p $(@D)\n" +
        "\t$(COMPILE.tu) -c $(SRC) -o $@\n",
        encoding="utf-8")
    env = dict(os.environ, CTF_ARGV_LOG=str(log_path))
    result = sp.run([make, "-s", "-C", str(work), "-f", str(makefile),
                     "all", "DEPFLAGS=-MD -MF"],
                    env=env, stdout=sp.PIPE, stderr=sp.PIPE, text=True)
    require(result.returncode == 0,
            "GNU make COMPILE.tu expansion failed: " + result.stdout + result.stderr)
    require(log_path.is_file(), "compiler argv recorder did not write a receipt")
    argv = json.loads(log_path.read_text(encoding="utf-8"))
    require(isinstance(argv, list) and all(isinstance(v, str) for v in argv),
            "compiler argv recorder returned a malformed argument vector")
    return argv


def verify_ctf_flags_pipeline(a0_root: Path, baseline_root: Path, work: Path) -> dict:
    make = shutil.which("make")
    gcc = shutil.which("gcc")
    require(make is not None and gcc is not None,
            "GNU make and GCC are required for host CTF argv qualification")
    ddi_mapfile_value = os.environ.get("DDI_MAPFILE")
    require(bool(ddi_mapfile_value), "pinned Gate DDI_MAPFILE environment variable missing")
    ddi_mapfile = Path(ddi_mapfile_value)
    require(ddi_mapfile.is_file() and not ddi_mapfile.is_symlink(),
            "pinned Gate DDI_MAPFILE must be a regular file")
    require(file_sha(ddi_mapfile) == DDI_MAPFILE_SHA256,
            "pinned Gate DDI_MAPFILE SHA-256 mismatch")
    gnu_ln = Path("/usr/gnu/bin/ln")
    require(gnu_ln.is_file() and os.access(gnu_ln, os.X_OK),
            "host-only runner prerequisite missing: /usr/gnu/bin/ln must point to a usable ln")

    generator_a0 = a0_root / GENERATOR_REL
    generator_base = baseline_root / GENERATOR_REL
    uts_a0 = a0_root / UTS_REL
    uts_base = baseline_root / UTS_REL
    require(generator_a0.is_file() and generator_base.is_file() and
            uts_a0.is_file() and uts_base.is_file(),
            "A0/baseline export lacks the pinned generator or Makefile.uts")
    require(file_sha(generator_a0) == file_sha(generator_base),
            "A0 common overlays must not change gen-flags.sh")
    require(file_sha(uts_a0) == file_sha(uts_base),
            "A0 common overlays must not change Makefile.uts")
    uts_text = uts_a0.read_text(encoding="utf-8")
    compile_c_rows = [line for line in uts_text.splitlines() if line.startswith("COMPILE.c = ")]
    compile_tu_rows = [line for line in uts_text.splitlines() if line.startswith("COMPILE.tu = ")]
    require(len(compile_c_rows) == 1 and len(compile_tu_rows) == 1,
            "pinned Makefile.uts compile contract is ambiguous")
    compile_c, compile_tu = compile_c_rows[0], compile_tu_rows[0]
    require("$(CC) $(CFLAGS) $(CPPFLAGS)" in compile_c and
            "$(BASENAME_CPPFLAG)" in compile_tu and
            "$(DEPFLAGS)" in compile_tu and
            "$(@F:%.o=%)" in compile_tu and
            "$(@:%.o=%.d)" in compile_tu,
            "pinned Makefile.uts COMPILE.tu no longer carries basename and depfile arguments")

    work.mkdir(parents=True, exist_ok=False)
    probe = work / "ctf-argv-host-probe.c"
    probe.write_text("int ctf_argv_host_probe(void) { return 0; }\n", encoding="utf-8")
    capture = work / "capture-cc.py"
    capture.write_text(
        "#!/usr/bin/env python3\n"
        "import json, os, pathlib, sys\n"
        "pathlib.Path(os.environ['CTF_ARGV_LOG']).write_text(json.dumps(sys.argv[1:]))\n",
        encoding="utf-8")
    capture.chmod(0o755)
    host_prologue_stub = work / "host-illumos-prologue-stub.h"
    host_prologue_stub.write_text(
        "/* host-only compatibility stub; no illumos kernel ABI is compiled here */\n",
        encoding="utf-8")

    targets_receipt = {}
    for module, target in TARGETS.items():
        a0_contract = _target_contract(a0_root, module, target)
        base_contract = _target_contract(baseline_root, module, target)
        require(a0_contract["makefile_sha256"] == base_contract["makefile_sha256"] and
                a0_contract["source_origin_sha256"] == base_contract["source_origin_sha256"] and
                a0_contract["prepare_script_sha256"] == base_contract["prepare_script_sha256"],
                module + ": common CTF overlay unexpectedly changed module recipe/source")

        runs = {}
        flag_texts = {}
        for label, root in (("positive", a0_root), ("negative", baseline_root)):
            out = work / module / label
            out.parent.mkdir(parents=True, exist_ok=True)
            config, flag_text = _generate(root, out, module, gcc)
            flag_texts[label] = flag_text
            source = _source_for_run(root, out, module, target)
            object_path = out / target["object_rel"]
            object_path.parent.mkdir(parents=True, exist_ok=True)
            dep_path = object_path.with_suffix(".d")
            log_path = work / (module + "-" + label + "-argv.json")
            argv = _capture_argv(make, capture, work, config, compile_c, compile_tu,
                                 out, source, object_path, log_path)
            runs[label] = {
                "argv": argv,
                "source": str(source),
                "object": str(object_path),
                "depfile": str(dep_path),
                "prologue": str(root / "usr/src/uts/common/io/linuxkpi/include/lkpi/prologue.h"),
                "flags_sha256": sha(flag_text.encode("utf-8")),
            }

        positive_flags = flag_texts["positive"].splitlines()
        negative_flags = flag_texts["negative"].splitlines()
        require(positive_flags.count("BASENAME_CPPFLAG = -DKBUILD_BASENAME=") == 1 and
                positive_flags.count("DEPFLAGS = -MD -MF") == 1,
                module + ": generated A0 flags do not contain the exact basename/depfile values")
        require(negative_flags.count("BASENAME_CPPFLAG = ") == 1 and
                negative_flags.count("DEPFLAGS = ") == 1,
                module + ": pristine negative generator unexpectedly gained common flags")

        positive = runs["positive"]["argv"]
        negative = runs["negative"]["argv"]
        basename = target["basename"]
        macro = '-DKBUILD_BASENAME="' + basename + '"'
        require(positive.count(macro) == 1 and
                not any(arg == '"' + basename + '"' or arg == basename for arg in positive),
                module + ": positive COMPILE.tu argv has a naked basename or wrong macro")
        require(positive.count("-MD") == 1 and positive.count("-MF") == 1 and
                positive[positive.index("-MD") + 1] == "-MF" and
                positive[positive.index("-MF") + 1] == runs["positive"]["depfile"],
                module + ": positive COMPILE.tu argv has a wrong depfile sequence")
        require(positive[positive.index("-c") + 1] == runs["positive"]["source"] and
                positive[positive.index("-o") + 1] == runs["positive"]["object"],
                module + ": positive COMPILE.tu argv source/object target mismatch")
        require('"' + basename + '"' in negative and
                not any(arg.startswith("-DKBUILD_BASENAME=") for arg in negative),
                module + ": pristine negative control no longer exposes the naked basename")
        require(negative.count("-MD") == 1 and negative.count("-MF") == 1 and
                negative[negative.index("-MF") + 1] == runs["negative"]["depfile"] and
                negative[negative.index("-c") + 1] == runs["negative"]["source"] and
                negative[negative.index("-o") + 1] == runs["negative"]["object"],
                module + ": negative COMPILE.tu argv does not preserve the exact source/object/depfile")

        # The host smoke substitutes only a tiny source file. Native-equivalent argv
        # and target paths remain captured above; this is not a target source compile.
        def host_smoke_argv(original: list[str], source_probe: Path) -> tuple[list[str], bool]:
            argv_for_host = list(original)
            argv_for_host[argv_for_host.index("-c") + 1] = str(source_probe)
            replaced_prologue = False
            for index, value in enumerate(argv_for_host[:-1]):
                if value == "-include" and argv_for_host[index + 1].endswith(
                        "/usr/src/uts/common/io/linuxkpi/include/lkpi/prologue.h"):
                    argv_for_host[index + 1] = str(host_prologue_stub)
                    replaced_prologue = True
            if module in ("linuxkpi", "drm_helpers"):
                require(replaced_prologue,
                        module + ": host-only shim did not find the illumos LKPI prologue")
            return argv_for_host, replaced_prologue

        smoke_positive, positive_prologue_shim = host_smoke_argv(positive, probe)
        smoke = sp.run([gcc, *smoke_positive, "-fno-pie"],
                       stdout=sp.PIPE, stderr=sp.PIPE, text=True)
        require(smoke.returncode == 0,
                module + ": host GCC compatibility smoke failed: " + smoke.stdout + smoke.stderr)
        object_file = Path(runs["positive"]["object"])
        dep_file = Path(runs["positive"]["depfile"])
        require(object_file.is_file() and object_file.stat().st_size > 0,
                module + ": host GCC smoke produced an empty/missing object")
        require(dep_file.is_file() and dep_file.stat().st_size > 0,
                module + ": host GCC smoke produced an empty/missing dependency file")

        smoke_negative, negative_prologue_shim = host_smoke_argv(negative, probe)
        require(positive_prologue_shim == negative_prologue_shim,
                module + ": positive/negative host compatibility shims differ")
        negative_host = sp.run([gcc, *smoke_negative, "-fno-pie"],
                               stdout=sp.PIPE, stderr=sp.PIPE, text=True)
        require(negative_host.returncode != 0 and basename in negative_host.stderr and
                ("linker input file not found" in negative_host.stderr or
                 "No such file or directory" in negative_host.stderr),
                module + ": negative GCC control did not reproduce the original naked-input error; "
                + "rc=" + str(negative_host.returncode) + " stderr=" + negative_host.stderr)

        targets_receipt[module] = {
            "flags_fragment": target["flags_fragment"],
            "flags_fragment_sha256": a0_contract["flags_fragment_sha256"],
            "makefile": target["makefile"],
            "makefile_sha256": a0_contract["makefile_sha256"],
            "source_origin": a0_contract["source_origin"],
            "source_origin_sha256": a0_contract["source_origin_sha256"],
            "prepare_script_sha256": a0_contract["prepare_script_sha256"],
            "object_rel": target["object_rel"],
            "basename": basename,
            "positive_flags_sha256": runs["positive"]["flags_sha256"],
            "negative_flags_sha256": runs["negative"]["flags_sha256"],
            "positive_argv": positive,
            "negative_argv": negative,
            "positive_source": runs["positive"]["source"],
            "positive_object": runs["positive"]["object"],
            "positive_depfile": runs["positive"]["depfile"],
            "negative_source": runs["negative"]["source"],
            "negative_object": runs["negative"]["object"],
            "negative_depfile": runs["negative"]["depfile"],
            "host_smoke": "PASS_NON_NATIVE",
            "host_smoke_shims": (["replace illumos-only LKPI prologue with empty host stub"]
                                 if positive_prologue_shim else []),
            "host_object_bytes": object_file.stat().st_size,
            "host_depfile_bytes": dep_file.stat().st_size,
            "negative_control": "original naked " + basename + " GCC missing-input diagnostic reproduced",
            "negative_gcc_returncode": negative_host.returncode,
            "negative_gcc_stderr": negative_host.stderr,
        }
        print("CTF_TARGET", module, "PASS_NON_NATIVE",
              "object", object_file.stat().st_size, "depfile", dep_file.stat().st_size,
              "prologue_shim", positive_prologue_shim,
              "negative_rc", negative_host.returncode, flush=True)

    receipt = {
        "result": "PASS",
        "generator": GENERATOR_REL,
        "generator_sha256": file_sha(generator_a0),
        "ddi_mapfile": str(ddi_mapfile),
        "ddi_mapfile_sha256": file_sha(ddi_mapfile),
        "makefile_uts": UTS_REL,
        "makefile_uts_sha256": file_sha(uts_a0),
        "compile_c": compile_c,
        "compile_tu": compile_tu,
        "targets": targets_receipt,
        "host_smoke": "PASS_NON_NATIVE",
        "negative_control": "original naked basename input reproduced for drm_core, linuxkpi, and drm_helpers",
        "host_smoke_shim": "empty prologue stub used only for host GCC output smoke; original prologue path remains in exact recorded argv",
        "native": "NOT RUN",
    }
    receipt_path = work / "ctf-flags-validation.json"
    receipt_path.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n",
                            encoding="utf-8")
    print("CTF_FLAGS_ALL_TARGETS PASS_NON_NATIVE", ",".join(targets_receipt), flush=True)
    return receipt
