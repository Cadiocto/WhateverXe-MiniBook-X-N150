#!/usr/bin/env python3
"""Append P32 to a disposable P31 replay, checking both logging policies."""
import hashlib
from pathlib import Path
import runpy
import shlex
import subprocess
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: run-p32-host.py DISPOSABLE_P31_TREE")
target = Path(sys.argv[1]).resolve()
prod = Path(__file__).resolve().parents[1]
patches = prod / "patches"
old = patches / "SHA256SUMS-PATCH-SERIES-0001-0031.txt"
new = patches / "SHA256SUMS-PATCH-SERIES-0001-0032.txt"
patch = patches / "0032-lpss-snapshot-logging-policy.patch"
source = target / "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c"
test = [sys.executable, str(prod / "tests/test-p32-logging.py"), str(target)]


def verify(path, expected):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise SystemExit(f"unexpected SHA256 for {path}: {digest}")
    print(path.name, digest)
    return digest


def run(cmd, expected=0):
    print(shlex.join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=target, text=True, stdout=subprocess.PIPE)
    print(result.stdout, end="")
    print("EXIT", result.returncode)
    if result.returncode != expected:
        raise SystemExit(f"expected exit {expected}")
    return result.stdout.strip()


helper = runpy.run_path(str(prod / "build/apply-patch-series.py"))
for ref, key in (("HEAD", "EXPECTED_COMMIT"), ("HEAD^{tree}", "EXPECTED_TREE")):
    if run(["git", "rev-parse", ref]) != helper[key]:
        raise SystemExit("unexpected kernel base")
verify(old, "80d97c9cc5406e0111f15a1063afc709423e64ab64b7f11a43ce66342603aaf7")
helper["load_series"](prod)
verify(new, "69e3f9264e7762f12ff64b85d8ddbd6840a63bb0e3cdc75e78aa5a01d889c387")
digest = verify(patch, "e211a169a707ea1e9fba12707deb2dd19f4ae961929b5c9f8487434427e7559d")
if new.read_bytes() != old.read_bytes() + f"{digest}  LATE/{patch.name}\n".encode():
    raise SystemExit("P32 manifest prefix or final row mismatch")
verify(source, "dfce774079abea340391877f9af9d54bff28aa74d5129e3fb09c5f4dd3045a0d")
run(["git", "apply", "--check", str(patch)])
negative = run(test, 1)
for case in ("idle510", "idle710", "masked"):
    if f"{case} S2=2 STOP+error=4 FAIL" not in negative.splitlines():
        raise SystemExit("missing P31 negative control: " + case)
print("P31_NEGATIVE_CONTROL=PASS")
run(["git", "apply", str(patch)])
verify(source, "0b4f03e2640aca49e364823ca343aa3af38683839a4e5a0d657fb84936815d59")
run(["git", "diff", "--check"])
run(test)
print("P32_HOST_LOGGING=PASS")
