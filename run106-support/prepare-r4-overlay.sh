#!/usr/bin/env bash
# CRC-check, safely extract and validate the already SHA-verified RUN153 R4 ZIP.
set -Eeuo pipefail
R4_ZIP=${1:?decoded ZIP path required}
R4_ROOT=${2:?extraction directory required}
test -s "$R4_ZIP"

# Reject unsafe member names before extraction; unzip -tq then verifies every CRC.
python3 - "$R4_ZIP" <<'PY_R4_ZIP_PATHS'
from pathlib import PurePosixPath
import stat, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as zf:
    seen = set()
    for info in zf.infolist():
        name = info.filename
        rel = PurePosixPath(name)
        if rel.is_absolute() or ".." in rel.parts or not name or name in seen:
            raise SystemExit("unsafe/duplicate RUN153 R4 ZIP member: " + name)
        seen.add(name)
        mode = (info.external_attr >> 16) & 0xffff
        if stat.S_ISLNK(mode):
            raise SystemExit("symlink not allowed in RUN153 R4 ZIP: " + name)
PY_R4_ZIP_PATHS
unzip -tq "$R4_ZIP"
rm -rf "$R4_ROOT"
mkdir -p "$R4_ROOT"
unzip -q "$R4_ZIP" -d "$R4_ROOT"
python3 - "$R4_ROOT" <<'PY_R4_MANIFEST'
from pathlib import Path, PurePosixPath
import hashlib, json, sys
root = Path(sys.argv[1])
manifest_path = root / "manifest.json"
sums_path = root / "SHA256SUMS"
if not manifest_path.is_file() or not sums_path.is_file():
    raise SystemExit("RUN153 R4 overlay manifest/checksums missing")
m = json.loads(manifest_path.read_text())
if m.get("schema") != "ax101.run153.r4.source-overlay.v1":
    raise SystemExit("RUN153 R4 overlay manifest schema mismatch")
expected = {x["path"]: x for x in m.get("files", [])}
if len(expected) != len(m.get("files", [])):
    raise SystemExit("RUN153 R4 overlay manifest contains duplicate paths")
for rel in expected:
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or not rel:
        raise SystemExit("unsafe path in RUN153 R4 manifest: " + rel)
actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} - {"manifest.json", "SHA256SUMS"}
if actual != set(expected):
    raise SystemExit("RUN153 R4 overlay file set mismatch")
for rel, item in expected.items():
    data = (root / rel).read_bytes()
    if len(data) != item["size"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
        raise SystemExit("RUN153 R4 overlay content mismatch: " + rel)
sum_rows = {}
for line in sums_path.read_text().splitlines():
    digest, rel = line.split("  ", 1)
    if rel in sum_rows:
        raise SystemExit("duplicate path in RUN153 R4 SHA256SUMS: " + rel)
    sum_rows[rel] = digest
if set(sum_rows) != set(expected) | {"manifest.json"}:
    raise SystemExit("RUN153 R4 SHA256SUMS coverage mismatch")
for rel, digest in sum_rows.items():
    if hashlib.sha256((root / rel).read_bytes()).hexdigest() != digest:
        raise SystemExit("RUN153 R4 SHA256SUMS mismatch: " + rel)
print("RUN153_R4_OVERLAY_MANIFEST=PASS")
print("RUN153_R4_OVERLAY_FILES=" + str(len(expected)))
PY_R4_MANIFEST
rm -f -- "$R4_ZIP"
echo "RUN153_R4_OVERLAY_TRANSFER_TREE=PASS"
