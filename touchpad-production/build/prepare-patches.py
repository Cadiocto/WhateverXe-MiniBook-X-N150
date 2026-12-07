#!/usr/bin/env python3
from pathlib import Path, PurePosixPath
import base64
import hashlib
import io
import tarfile

ROOT = Path(__file__).resolve().parents[1]
bootstrap = ROOT / "patches" / "bootstrap"
parts = sorted(bootstrap.glob("phase-h-patch-series.b64.part-*"))
expected_lengths = [1000, 1000, 1000, 1000, 1000] + [5000] * 9 + [4500]
if len(parts) != len(expected_lengths):
    raise SystemExit(
        f"expected {len(expected_lengths)} base64 chunks; found {len(parts)}"
    )
for index, (part, expected_length) in enumerate(zip(parts, expected_lengths)):
    length = len(part.read_bytes().strip())
    if length != expected_length:
        raise SystemExit(
            f"base64 chunk {index:02d} has {length} chars; expected {expected_length}"
        )

encoded = b"".join(part.read_bytes().strip() for part in parts)
archive = base64.b64decode(encoded, validate=True)
expected_sha256 = "da2daa88ceb683c3e37c6a9db75b4ad339b9f37d3db1ede515d98e15af9734f7"
actual_sha256 = hashlib.sha256(archive).hexdigest()
if actual_sha256 != expected_sha256:
    raise SystemExit(f"bootstrap archive SHA-256 mismatch: {actual_sha256}")

destination = bootstrap / "extracted"
destination.mkdir(parents=True, exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(archive), mode="r:bz2") as tf:
    for member in tf.getmembers():
        rel = PurePosixPath(member.name)
        if rel.is_absolute() or ".." in rel.parts:
            raise SystemExit(f"unsafe archive member path: {member.name}")
    tf.extractall(destination)

bundle = destination / "phaseh-production-patch-bundle"
manifest = bundle / "SHA256SUMS.txt"
if not manifest.is_file():
    raise SystemExit("bootstrap patch SHA manifest missing")
for line in manifest.read_text().splitlines():
    if not line.strip():
        continue
    digest, rel = line.split(None, 1)
    path = bundle / rel.strip()
    if not path.is_file():
        raise SystemExit(f"manifest file missing: {rel.strip()}")
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != digest:
        raise SystemExit(f"bootstrap patch checksum mismatch: {rel.strip()}")

patches = bundle / "patches"
if len(list(patches.glob("*.patch"))) != 13:
    raise SystemExit("expected exactly 13 bootstrap patches")

# The original bootstrap patch series was produced against a nearby i2cnex
# layout. Rebase only the two stale hunk line coordinates against the immutable
# c893fd03ad source. Hunk content and implementation are not rewritten.
patch1 = patches / "0001-i2cnex-firmware-children.patch"
text = patch1.read_text()
rebases = (
    ("@@ -105,12 +106,28 @@", "@@ -104,12 +105,28 @@"),
    ("@@ -1839,5 +1850,11 @@", "@@ -1842,5 +1853,11 @@"),
)
for old, new in rebases:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"expected exactly one target hunk header {old!r}; found {count}")
    text = text.replace(old, new, 1)
patch1.write_text(text)
print(f"BOOTSTRAP_ARCHIVE_SHA256={actual_sha256}")
print("PHASE_D_G_PHASE_H_PATCH_BUNDLE=PASS")
print("BOOTSTRAP_PATCHES=13")
print("PATCH_0001_TARGET_HUNK_REBASE=PASS")
