# SPDX-License-Identifier: MIT
"""Compile actual Iris units, Intel shims and an isolated CPU observer probe."""
import json
import os
import shlex
import shutil
import subprocess as sp
from pathlib import Path

out = Path.cwd()
src = out / "raw/mesa/src"
build = out / "core"
gen = out / "trial/src"
first = Path(os.environ["f"])
control = Path(os.environ["control"]) / "tl11/first"
commands = json.loads((build / "compile_commands.json").read_text())
cmd, = (x for x in commands if x["file"].endswith("/drm-shim/device.c"))
cc = shlex.split(cmd["command"])
cc = cc[:cc.index("-MD")] + ["-fdiagnostics-color=never", "-O2"]
cc += ["-I" + str(p) for p in (src / "intel", src / "intel/dev", gen,
       gen / "intel", gen / "intel/dev", gen / "intel/compiler/gen")]


def compile_set(files, prefix, flags):
    objdir = out / prefix
    objdir.mkdir(exist_ok=True)
    objs = []
    for path in files:
        base = src if path.is_relative_to(src) else gen
        obj = objdir / ("_".join(path.relative_to(base).parts) + ".o")
        print(obj.name, flush=True)
        sp.run([*cc, *flags, "-c", path, "-o", obj], check=True, cwd=build)
        objs.append(obj)
    return objs


# The original TL11 builder consumes one compile command and static objects.
# Stage this partial build separately: never modify Meson's database or
# represent this as output of the full Gallium build.
def link_tl11_shim(dev):
    stage = out / "partial"
    shim = stage / "shim"
    shim.mkdir(parents=True)
    for name in ("build.py", "snapshot.c", "wait.c"):
        shutil.copyfile(first / "noop" / name, shim / name)
    (stage / "mesa").symlink_to(src.parent)
    b = stage / "build"
    dest = b / "src/intel/dev/libintel_dev.a.p"
    dest.mkdir(parents=True)
    for path in dev:
        (dest / path.name).symlink_to(path)
    for name in ("src/util", "src/c11"):
        (b / name).symlink_to(build / name)
    # The helper takes flags up to -MD. Preserve the actual working
    # directory's include resolution when it runs in the staging tree.
    args = ["-I" + str((build / arg[2:]).resolve()) if arg.startswith("-I")
            else arg for arg in cc]
    unit = src / "intel/dev/intel_device_info.c"
    entry = dict(directory=str(b), file=str(unit),
                 command=shlex.join([*args, "-MD", "-c", str(unit)]))
    (b / "compile_commands.json").write_text(json.dumps([entry]))
    sp.run(["python3", "-B", shim / "build.py", stage], check=True)


dev = compile_set([src / "intel/dev" / name for name in (
    "intel_debug.c", "intel_device_info.c", "intel_hwconfig.c", "intel_kmd.c",
    "i915/intel_device_info.c", "xe/intel_device_info.c",
)] + [gen / "intel/dev/intel_wa.c"], "real-dev", [])
shim = compile_set([gen / "intel/dev/intel_device_info_serialize.c",
                    src / "intel/tools/intel_noop_drm_shim.c"], "real-dev", [])
libs = [build / p for p in (out / "libnames").read_text().splitlines()]
dirs = shlex.split(sp.check_output(["pkg-config", "--libs-only-L", "libdrm"],
                                   text=True))
sp.run(["g++", "-shared", "-fPIC", "-Wl,-z,defs,--gc-sections",
        "-o", out / "libintel_noop_drm_shim.so", *dev, *shim,
        "-Wl,--start-group", *libs, "-Wl,--end-group", *dirs, "-ldrm",
        "-lexpat", "-lzstd", "-lz", "-pthread", "-lm", "-ldl"],
       check=True, cwd=build)
link_tl11_shim(dev)
flags = ["-I" + str(src / p) for p in (
    "compiler", "compiler/nir", "mesa", "gallium/include", "gallium/auxiliary",
    "gallium/drivers", "gallium/drivers/iris",
)]
flags += ["-I" + str(gen / p) for p in ("compiler", "compiler/nir", "mesa")]
for name in ("OPENGL", "OPENGL_ES_1", "OPENGL_ES_2"):
    flags += ["-UHAVE_" + name, "-DHAVE_" + name + "=1"]
compile_set([src / "gallium/drivers/iris" / name for name in (
    "iris_fence.c", "iris_draw.c", "iris_context.c", "iris_bufmgr.c",
    "iris_batch.c", "i915/iris_kmd_backend.c",
)], "real-iris", flags)
api = ["-I" + str(control), "-I" + str(first), "-DCHECK3_QUALIFICATION",
       "-DCHECK3_LINK_IRIS"]
sp.run([*cc, *flags, *api, "-c", Path(__file__).with_name("fixture.c"),
        "-o", out / "fixture.o"], check=True, cwd=build)
sp.run(["gcc", "-O2", "-fPIC", "-ffunction-sections", *api,
        "-c", first / "providers.c", "-o", out / "providers.o"], check=True)
# Exclude the shim from the observer process.
utils = [p for p in libs if p.name != "libdrm_shim.a"]
sp.run(["gcc", "-Wl,--gc-sections,-z,defs", "-o", out / "probe",
        "-Wl,--wrap=fstat,--wrap=fcntl,--wrap=ioctl",
        out / "fixture.o", out / "providers.o", "-Wl,--start-group", *utils,
        "-Wl,--end-group", "-lpthread", "-lm"], check=True)
