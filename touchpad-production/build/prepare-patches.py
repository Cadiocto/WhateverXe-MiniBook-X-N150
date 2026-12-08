#!/usr/bin/env python3
from pathlib import Path, PurePosixPath
import base64
import hashlib
import io
import shutil
import subprocess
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
if destination.exists():
    shutil.rmtree(destination)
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

# Exact-target replacement patches are committed as ordinary, reviewable text
# files. Do not require a nested ZIP or a Base64 transport step.
override_names = {
    "0001-i2cnex-firmware-children.patch",
    "0005-phase-e-provider-safety-and-timing.patch",
    "0008-phase-f-acpica-boundary-and-contract-fixes.patch",
    "0009-i2c-client-v1-raw-transfer.patch",
    "0015-tp-iichid-kernel-input-dispatch-and-vuid.patch",
    "0017-tp-iichid-streams-ioctl-and-recovery-fix.patch",
}

# Exact-target replacement patches are independently checksum-verified.
override_manifest = ROOT / "patches" / "SHA256SUMS-PRODUCTION-OVERRIDES.txt"
if not override_manifest.is_file():
    raise SystemExit("production override SHA manifest missing")
override_count = 0
for line in override_manifest.read_text().splitlines():
    if not line.strip():
        continue
    digest, rel = line.split(None, 1)
    override = ROOT / "patches" / rel.strip()
    if not override.is_file():
        raise SystemExit(f"production override missing: {rel.strip()}")
    actual = hashlib.sha256(override.read_bytes()).hexdigest()
    if actual != digest:
        raise SystemExit(f"production override checksum mismatch: {rel.strip()}")
    override_count += 1
if override_count != 6:
    raise SystemExit(f"expected 6 exact-target overrides, found {override_count}")

series_manifest = ROOT / "patches" / "SHA256SUMS-PATCH-SERIES-0001-0018.txt"
if not series_manifest.is_file():
    raise SystemExit("effective patch-series SHA manifest missing")
series_count = 0
effective_patch_paths = []
for line in series_manifest.read_text().splitlines():
    if not line.strip():
        continue
    digest, rel = line.split(None, 1)
    rel = rel.strip()
    origin, name = rel.split("/", 1)
    if origin == "OVERRIDE":
        candidate = ROOT / "patches" / name
    elif origin == "BOOTSTRAP":
        candidate = patches / name
    elif origin == "LATE":
        candidate = ROOT / "patches" / name
    else:
        raise SystemExit(f"unknown patch-series source: {origin}")
    if not candidate.is_file():
        raise SystemExit(f"effective patch missing: {rel}")
    actual = hashlib.sha256(candidate.read_bytes()).hexdigest()
    if actual != digest:
        raise SystemExit(f"effective patch checksum mismatch: {rel}")
    effective_patch_paths.append(candidate)
    series_count += 1
if series_count != 18:
    raise SystemExit(f"expected 18 effective patches, found {series_count}")

# Parse every selected unified diff on the inexpensive GitHub-hosted runner.
# --stat validates patch syntax without needing the target source checkout.
for patch_path in effective_patch_paths:
    result = subprocess.run(
        ["git", "apply", "--stat", str(patch_path)],
        cwd=ROOT.parent,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise SystemExit(f"invalid unified diff {patch_path.name}: {detail}")
    print(f"PATCH_SYNTAX_PASS={patch_path.name}")

print("EFFECTIVE_PATCH_SYNTAX_18=PASS")
print(f"BOOTSTRAP_ARCHIVE_SHA256={actual_sha256}")
print("PHASE_D_G_PHASE_H_PATCH_BUNDLE=PASS")
print("BOOTSTRAP_PATCHES=13")
print("EXACT_TARGET_PATCH_OVERRIDES=6")
print("PATCH_OVERRIDE_STORAGE=DIRECT_TEXT_FILES")
print("PATCH_OVERRIDE_MANIFEST=PASS")
print("EFFECTIVE_PATCH_SERIES_18=PASS")
