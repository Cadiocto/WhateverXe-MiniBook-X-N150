"""Materialize TL07 in a new directory. No native build or device access."""
import argparse
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tl06"))
from restore import restore, git, require, measure_export, check_ddi

TARGET = {"A0": "fe503fcbc32cae74f66f43381468b1aa307cc8b8",
          "A1": "ba4449bac9e1e9336f419d223cfbab82ad46766b",
          "gate": "ae77e8addc32a43ebea268e9b5373f16a32974f0"}
HEADER = Path("usr/src/common/pci/pci_strings.h")
HEADER_SHA = "71887bf369eb7e25cc7630eaf7392da54e1a328cab7390753dbccdea6ba91a8b"


def build(pair, gate, out):
    require(not out.exists(), "choose a new output directory")
    hdr = gate / HEADER
    require(hdr.is_file() and not hdr.is_symlink() and hdr.resolve().is_relative_to(gate)
            and hashlib.sha256(hdr.read_bytes()).hexdigest() == HEADER_SHA,
            "missing or changed pci_strings.h from c893")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        base = Path(tmp) / "dev"
        restore(pair, gate, base)
        for label, expected in TARGET.items():
            src = base / label
            patch = HERE / ("gate/gate.diff" if label == "gate" else "pci/cfg-fma-stop.diff")
            before = measure_export(src)[0]
            git(src, "init", "-q")
            git(src, "add", "-f", ".")
            require(git(src, "write-tree") == before, "mode drift " + label)
            git(src, "apply", "--index", "--whitespace=error-all", patch)
            require(git(src, "write-tree") == expected, "index " + label)
            git(src, "apply", "--cached", "-R", patch)
            require(git(src, "write-tree") == before, "reverse " + label)
            shutil.rmtree(src / ".git")
            require(measure_export(src)[0] == expected, "worktree " + label)
            print("TL07", label, expected, "reverse OK", flush=True)
        check_ddi(base)
        # Build-only include, separate from the 19-file source slice.
        dest = base / "gate" / HEADER
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(hdr, dest)
        require(hashlib.sha256(dest.read_bytes()).hexdigest() == HEADER_SHA, str(HEADER))
        print("extra build header", HEADER, HEADER_SHA)
        base.rename(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("pair", "gate", "out"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    build(a.pair.resolve(), a.gate.resolve(), a.out.absolute())
