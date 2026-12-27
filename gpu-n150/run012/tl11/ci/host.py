"""TL11 input fetch. Uses the RUN012 vendoring and VM pins, no replay request."""
import concurrent.futures as cf
import json, os, shutil, subprocess as sp, sys, tomllib
from pathlib import Path
HERE=Path(__file__).resolve().parent
CI=HERE.parents[2]/"ci"
WORKSPACE=CI.parents[1]
sys.path.insert(0,str(HERE))
from stage import stage
sys.path.insert(0,str(CI))
import prepare as common
from prepare_a01 import ensure_kvm_access, require, sha, stage_pair_environment, git
from a01_contracts import EXPECTED, STAGE_PAIR_SHA256
import tl04_ddi

E=common.E
B=common.B


def prepare(profile):
    require(profile in ("stock","paired"), "unknown profile")
    require(Path.cwd()==WORKSPACE and os.environ["GITHUB_REF"]=="refs/heads/agent/oi-intel-n150-gpu",
            "expected TL11 workspace and branch")
    head=sp.check_output(["git","rev-parse","HEAD"],text=True).strip()
    require(head==os.environ["GITHUB_SHA"], "checkout mismatch")
    require(sha(CI/"stage_pair.py")==STAGE_PAIR_SHA256, "pair generator changed")
    E.mkdir(exist_ok=True)
    B.mkdir()
    ensure_kvm_access()
    require(shutil.disk_usage(WORKSPACE).free > 24 * 1024**3,
            "less than 24 GiB free before source staging and VM image acquisition")

    # The source checkout retains .git until stage_pair.py has built and reversed its disposable index.
    common.checkout("https://github.com/isoriano1968/illumos-drm.git", B / "drm",
                    EXPECTED["drm"], EXPECTED["drm_tree"])
    common.checkout("https://github.com/illumos/illumos-gate.git", B / "gate",
                    EXPECTED["gate"], EXPECTED["gate_tree"])
    mapfile = B / "gate/usr/src/uts/common/mapfiles/ddi.mapfile"
    common.verify(mapfile, EXPECTED["ddi_map_sha256"])
    common.verify(B / "drm/Cargo.lock", "22f1b1cca5e9f88e32009c86f85839ec183387c7d09e26e2b5617db640915b4f")
    common.verify(B / "drm/usr/src/contrib/linux/SOURCES",
                  "e4dac5708cb4997f674630438e5e3e05c6ad18be607b3b11f79b19025b9811da")
    linux_verify = (B / "drm/usr/src/contrib/linux/verify-vendored.sh").read_text()
    require(EXPECTED["linux"] in linux_verify, "vendored Linux source pin mismatch")

    # Cargo vendoring must complete first, while the pinned source checkout still
    # has its .git metadata. stage_pair.py then verifies pristine tracked inputs,
    # builds both full source exports, and proves reverse application.
    # Vendor writes only to B/vendor outside B/drm; it must not dirty the checkout.
    std_lock = common.rust()
    build_std_lock = E / "build-std.lock"
    require(build_std_lock.is_file(), "pinned rust-src Cargo.lock was not captured")
    shutil.copyfile(build_std_lock, B / "build-std.lock")
    rust_packages = {}
    for group in ("stable", "nightly"):
        for package in sorted((B / group).glob("*.tar.xz")):
            rust_packages[package.relative_to(B).as_posix()] = sha(package)
    rustup_init = B / "rustup-init"
    require(rustup_init.is_file(), "pinned rustup-init binary missing")
    rust_packages["rustup-init"] = sha(rustup_init)
    rust_packages["build-std.lock"] = sha(B / "build-std.lock")
    lock = tomllib.loads((B / "drm/Cargo.lock").read_text())
    gitdeps = {p["source"] for p in lock["package"] if p.get("source", "").startswith("git+")}
    require(gitdeps == {"git+https://code.aopc.cloud/illumos/illumos-ddi.git?rev=" + EXPECTED["ddi"] + "#" + EXPECTED["ddi"]},
            "illumos-ddi Cargo.lock pin mismatch")
    cargo_home = Path(os.environ["RUNNER_TEMP"]) / "gpu-run012-a01-vendor-cargo"
    env = dict(os.environ, RUSTUP_TOOLCHAIN="stable", CARGO_NET_GIT_FETCH_WITH_CLI="true",
               CARGO_NET_RETRY="3", CARGO_HOME=str(cargo_home))
    sp.run(["cargo", "-V"], env=env, check=True)
    config = sp.check_output(["cargo", "vendor", "--locked", "--versioned-dirs", "../vendor"],
                             cwd=B / "drm", env=env, text=True)
    require('directory = "../vendor"' in config, "unexpected cargo vendor output")
    (B / "cargo-config").write_text(config)
    with cf.ThreadPoolExecutor(5) as pool:
        list(pool.map(common.vendor_std, [p for p in std_lock["package"] if "source" in p]))
    (B / "vendor-content.json").write_text(json.dumps({
        x.name: json.loads((x / ".cargo-checksum.json").read_text())
        for x in sorted((B / "vendor").iterdir()) if x.is_dir()
    }, sort_keys=True, indent=2) + "\n")

    # The expert requires stage_pair to run AFTER cargo vendor --locked and
    # BEFORE this full checkout's .git directory is discarded.
    require((B / "drm/.git").exists(), "pinned DRM .git metadata disappeared before stage_pair")
    require(not git("-C", str(B / "drm"), "status", "--porcelain", "-uall"),
            "Cargo vendoring unexpectedly dirtied the pinned DRM checkout")
    pair_dir = B / "pair"
    stage_env = stage_pair_environment(mapfile)
    sp.run([sys.executable, "-I", "-B", str(CI / "stage_pair.py"),
            str(CI.parents[0]), str(B / "drm"), str(pair_dir)],
           check=True, env=stage_env)
    ddi_pair=tl04_ddi.prepare(cargo_home,pair_dir)
    pair_dir.rename(B/"baseline")
    stage(B/"baseline", B/"gate",pair_dir,profile)
    for name in ("profile.json","inputs.sha256","A0.sha256","A1.sha256"):
        shutil.copyfile(pair_dir/name, E/name)
    shutil.rmtree(B/"baseline")
    headers = B / "headers"
    for name, digest in [
        ("drm.h", "f175c47093d0d35ed7503c8d9fdd18ca50d30adbed5b6b7385f4138a0872fb7b"),
        ("drm_mode.h", "ba4406e21cd3071abc61a17caa8d35705ebffdaa32743d57ee4ece658e8f2f1d"),
    ]:
        common.get("https://raw.githubusercontent.com/OpenIndiana/gfx-drm/" + EXPECTED["headers"] +
                   "/usr/src/uts/common/drm/" + name, headers / name, digest)

    # The actual VM action/image is the same pinned implementation used by the retained workflow.
    common.machine("A1-TL11")  # intentionally not R12-REPLAY: no TCG override is injected

    # Retain exact pinned-source hashes required by the existing KFPU static checker.
    original_rows = []
    for path in sorted(p for p in (B / "drm").rglob("*") if p.is_file() and ".git" not in p.parts):
        original_rows.append(sha(path) + "  " + path.relative_to(B / "drm").as_posix())
    (B / "original.sha256").write_text("\n".join(original_rows) + "\n", encoding="utf-8")

    # Remove the staging checkout only after stage_pair, Cargo vendoring and source hashing are complete.
    shutil.rmtree(B / "drm")
    manifest = {
        "schema": "OI-N150-GPU-RUN012-TL11-INPUTS-1",
        "profile": profile,
        "head": head,
        "pins": EXPECTED,
        "toolchain": rust_packages,
        "ddi": ddi_pair,
        "cargo": sha(B/"vendor-content.json"),
        "image": (E/"vm-image.sha256").read_text().strip(),
        "headers": {p.name:sha(p) for p in headers.iterdir()},
        "provenance": {f.name:sha(f) for f in pair_dir.iterdir() if f.is_file()},
    }
    (E/"tl11-manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
    shutil.copyfile(CI/"pins.json", E/"pins.json")
    # Keep the verified c893 Git metadata. Do not copy the host checkout or credentials.
    sp.run(["tar","-cf","gpu-inputs.tar","--transform=flags=r;s,^inputs,input,","inputs"],check=True)
    (E/"transfer.sha256").write_text(sha(WORKSPACE/"gpu-inputs.tar")+"  gpu-inputs.tar\n")


if __name__=="__main__":
    prepare(sys.argv[1])
