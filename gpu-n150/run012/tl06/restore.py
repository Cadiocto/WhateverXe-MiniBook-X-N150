"""Reconstruct the offline series from verified exports. No downloads or build."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SRC = HERE / "source"
sys.path.insert(0, str(HERE.parents[1] / "ci"))
from stage_pair import measure_export
from tl04_ddi import verify as check_ddi


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_ALLOW_PROTOCOL="file", GIT_NO_LAZY_FETCH="1")
    return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()


def copy_gate(gate, dst):
    for line in (SRC / "gate-blobs.sha1").read_text().splitlines():
        blob, path = line.split()
        require(path.startswith("usr/src/") and ".." not in Path(path).parts, path)
        src = gate / path
        require(src.is_file() and not src.is_symlink() and src.resolve().is_relative_to(gate), path)
        require(git(dst, "hash-object", "--no-filters", src) == blob, "Gate blob " + path)
        (dst / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst / path)


def restore(pair, gate, out):
    require(not out.exists(), "output must be new")
    check_ddi(pair)
    rows = [line.split() for line in (SRC / "trees.txt").read_text().splitlines()]
    require([r[0] for r in rows] == ["A0", "A1", "gate"], "series order")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        base = Path(tmp) / "sources"
        base.mkdir()
        shutil.copytree(pair / "ddi", base / "ddi")
        for label, before, after in rows:
            dst = base / label
            if label == "gate":
                dst.mkdir()
                copy_gate(gate, dst)
            else:
                require(measure_export(pair / label)[0] == before, label + " input")
                shutil.copytree(pair / label, dst)
            require(measure_export(dst)[0] == before, label + " base")
            git(dst, "init", "-q")
            git(dst, "add", "-f", ".")
            require(git(dst, "write-tree") == before, label + " modes")
            patch = SRC / (label + ".diff")
            git(dst, "apply", "--index", "--whitespace=error-all", patch)
            require(git(dst, "write-tree") == after, label + " patched")
            git(dst, "apply", "--cached", "-R", patch)
            require(git(dst, "write-tree") == before, label + " reversal")
            shutil.rmtree(dst / ".git")
            require(measure_export(dst)[0] == after, label + " export")
            print(label, before, "->", after, "reverse OK", flush=True)
        check_ddi(base)
        base.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path, help="TL05 pair with A0, A1 and paired ddi")
    parser.add_argument("gate", type=Path, help="clean c893fd03ad8b Gate source root")
    parser.add_argument("out", type=Path, help="new directory in an existing parent")
    a = parser.parse_args()
    restore(a.pair.resolve(), a.gate.resolve(), a.out.absolute())
