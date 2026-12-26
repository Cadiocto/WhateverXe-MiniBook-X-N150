"""RETRY-20. Build A1's owned-handle DDI from the exact Cargo checkout.
Keep the shared vendor unchanged. Check target dep-info in guest and copied outputs.
"""
from pathlib import Path
import hashlib
import subprocess as sp
import sys
import tempfile

BASE = "e82e75d406275cb4a0bf5c23e294d87c37a9a96c"
BASE_TREE = "315d4d91c99ccc1a9b2dab1561ac2e719dc1fdb3"
OWNED_TREE = "12dd3971c0c38d2902564da5b4cc2c0312486038"
NEW_TREE = "a11e5592f13e2ec7975a7a5e804fefe023836494"
PRIVATE = Path(__file__).with_name("ddi-private-c893.diff")
PRIVATE_SHA = "50772b64c3e10a838334d615a7b57e1d1b7424199ea8f33bfaa183a8a00f2ae3"
PATCH = Path(__file__).with_name("ddi-into-raw.diff")
PATCH_SHA = "782dc52fb8788f81e5c4186f366218c5eaff013e2de437ddec98ec97eae27e6e"
EXPORT = "7f45a3755b73de535e0cd446d6ad98d9a01194dd3304e08f433a2ee212b27b10"
LOCK = {"A0": "22f1b1cca5e9f88e32009c86f85839ec183387c7d09e26e2b5617db640915b4f",
        "A1": "8426714699f72e16b853f041cdca8f25785b5f2c8427114b10b63099216f2fb7"}
CONFIG = "841dac86af262a659bfc696069bf2200165331748d428e597caa2e3b775c528b"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    require(path.is_file() and not path.is_symlink(), f"expected regular file {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(pair):
    for label in LOCK:
        require(digest(pair / label / "Cargo.lock") == LOCK[label], f"{label} Cargo.lock")
    require(digest(pair / "A1/.cargo/config.toml") == CONFIG, "A1 local override")
    root = pair / "ddi"
    require(root.is_dir() and not root.is_symlink(), "missing paired DDI")
    rows = []
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), f"unexpected symlink {path}")
        if path.is_dir():
            continue
        mode = "100755" if path.stat().st_mode & 0o111 else "100644"
        rows.append(f"{mode} {digest(path)}  {path.relative_to(root).as_posix()}\n")
    actual = hashlib.sha256("".join(rows).encode()).hexdigest()
    require(len(rows) == 164 and actual == EXPORT, "wrong paired DDI export")
    print("A0/A1 locks, paired DDI sources and modes verified", actual)


def git(d, *args):
    return sp.check_output(["git", "-C", str(d), *args], text=True).strip()


def prepare(cargo_home, pair):
    sources = [d for d in (cargo_home / "git/checkouts").glob("illumos-ddi-*/*")
               if (d / ".git").is_dir() and git(d, "rev-parse", "HEAD") == BASE]
    require(len(sources) == 1, "expected exactly one pinned DDI checkout")
    require(git(sources[0], "rev-parse", "HEAD^{tree}") == BASE_TREE, "DDI base tree")
    require(digest(PATCH) == PATCH_SHA, "DDI change hash")
    require(digest(PRIVATE) == PRIVATE_SHA, "DDI private change hash")
    dest = (pair / "ddi").absolute()
    dest.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "ddi"
        sp.run(["git", "clone", "-q", "--local", "--no-hardlinks", "--no-checkout",
                str(sources[0].absolute()), str(d)], check=True)
        git(d, "read-tree", BASE)
        git(d, "apply", "--cached", "--check", "--whitespace=error", str(PATCH))
        git(d, "apply", "--cached", "--whitespace=error", str(PATCH))
        require(git(d, "write-tree") == OWNED_TREE, "DDI owned handle tree")
        git(d, "apply", "--cached", "--check", "--whitespace=error", str(PRIVATE))
        git(d, "apply", "--cached", "--whitespace=error", str(PRIVATE))
        require(git(d, "write-tree") == NEW_TREE, "DDI private tree")
        git(d, "checkout-index", "--all", "--prefix=" + str(dest) + "/")
        git(d, "apply", "--cached", "-R", "--whitespace=error", str(PRIVATE))
        require(git(d, "write-tree") == OWNED_TREE, "DDI private reverse tree")
        git(d, "apply", "--cached", "-R", "--whitespace=error", str(PATCH))
        require(git(d, "write-tree") == BASE_TREE, "DDI reverse tree")
    verify(pair)
    return dict(base=BASE, tree=NEW_TREE, patch=PATCH_SHA, private_patch=PRIVATE_SHA, manifest=EXPORT, lock=LOCK)


def verify_deps(label, deps, input_dir=Path("/var/tmp/oi-gpu-a01/input"), target_dir=None):
    """Check Cargo dep-info in place or after artifact transfer, using original paths."""
    require(label in LOCK, "unknown build")
    input_dir = input_dir.absolute()
    if target_dir is None:
        target_dir = input_dir.parent / "out" / label / "cargo-target/x86_64-illumos-kmod/release/deps"
    for crate in ("ddi", "ddi-sys", "illumos-kernel-private-sys"):
        root = (input_dir / "pair/ddi/crates" / crate if label == "A1"
                else input_dir / "vendor" / (crate + "-0.0.1"))
        files = list(deps.glob(crate.replace("-", "_") + "-*.d"))
        require(len(files) == 1, f"{label} expected one dep-info for {crate}")
        f = files[0]
        record = f.read_text().replace("\\\n", " ").splitlines()[0]
        target, sep, sources = record.partition(": ")
        require(sep and Path(target) == target_dir / f.name, f"{label} wrong target {target}")
        paths = {input_dir / "pair" / label / x for x in sources.split() if x.endswith(".rs")}
        require(all(".." not in p.parts and p.is_relative_to(root) for p in paths),
                f"{label} mixed sources for {crate}")
        require(root / "src/lib.rs" in paths, f"{label} missing {crate} input")
        if crate == "ddi":
            require(root / "src/dma.rs" in paths, f"{label} missing dma.rs")
        if crate == "illumos-kernel-private-sys":
            require(root / "src/vnode.rs" in paths, f"{label} missing private vnode.rs")
        print(label, crate, digest(f), root)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 4):
        raise SystemExit("usage: tl04_ddi.py PAIR [A0|A1 DEPS]")
    verify(Path(sys.argv[1]))
    if len(sys.argv) == 4:
        verify_deps(sys.argv[2], Path(sys.argv[3]))
