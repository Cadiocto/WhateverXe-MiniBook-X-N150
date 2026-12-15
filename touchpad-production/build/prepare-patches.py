#!/usr/bin/env python3
"""Expand the immutable bootstrap transport and validate the single patch manifest."""
from pathlib import Path, PurePosixPath
import base64
import gzip
import hashlib
import io
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = ROOT / "patches" / "bootstrap"
PARTS = sorted(BOOTSTRAP.glob("phase-h-patch-series.b64.part-*"))
EXPECTED_LENGTHS = [1000, 1000, 1000, 1000, 1000] + [5000] * 9 + [4500]
EXPECTED_ARCHIVE_SHA256 = "da2daa88ceb683c3e37c6a9db75b4ad339b9f37d3db1ede515d98e15af9734f7"
EXPECTED_P29_GZIP_SHA256 = "bdb36b8880a7f383b024c808666cb03957eacfcf7b5a63f54c716aa8c05b9a94"
EXPECTED_P29_SHA256 = "3e6639c608d9157f9f20474e8aefe465c0cf0cab711b02e716405615510a24da"
EXPECTED_P30_GZIP_SHA256 = "2fb95f220a85dc4e1d61b97b0e22aa3270ee216e84173bb70f958f02c282310f"
EXPECTED_P30_SHA256 = "fa01dd4c18424c318aac91b655b099fa7817e392608455609c0eef4ad8b23348"
EXPECTED_P32_SHA256 = "f19046ead4bb1e5a9383aa3a38f307ff65f0996a4578b08124612524a2e11c38"
P32_PATCH = ROOT / "patches" / "0032-lpss-conditional-snapshot-publication.patch"
P29_GZIP = BOOTSTRAP / "build67-p29.patch.gz"
P29_PATCH = ROOT / "patches" / "0029-designware-interrupt-lifecycle-and-runtime-diagnostics.patch"
P30_GZIP = BOOTSTRAP / "build67-p30.patch.gz"
P30_PATCH = ROOT / "patches" / "0030-start-det-forensic-snapshots.patch"


def main() -> int:
    if len(PARTS) != len(EXPECTED_LENGTHS):
        raise SystemExit(
            f"expected {len(EXPECTED_LENGTHS)} bootstrap chunks; found {len(PARTS)}"
        )
    chunks = []
    for index, (part, expected_length) in enumerate(zip(PARTS, EXPECTED_LENGTHS)):
        data = part.read_bytes().strip()
        if len(data) != expected_length:
            raise SystemExit(
                f"bootstrap chunk {index:02d} has {len(data)} chars; "
                f"expected {expected_length}"
            )
        chunks.append(data)

    archive = base64.b64decode(b"".join(chunks), validate=True)
    archive_sha = hashlib.sha256(archive).hexdigest()
    if archive_sha != EXPECTED_ARCHIVE_SHA256:
        raise SystemExit(
            f"bootstrap archive SHA-256 mismatch: expected "
            f"{EXPECTED_ARCHIVE_SHA256}, got {archive_sha}"
        )

    destination = BOOTSTRAP / "extracted"
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:bz2") as tf:
        members = tf.getmembers()
        for member in members:
            rel = PurePosixPath(member.name)
            if rel.is_absolute() or ".." in rel.parts:
                raise SystemExit(f"unsafe bootstrap member path: {member.name}")
            if not (member.isfile() or member.isdir()):
                raise SystemExit(f"unsupported bootstrap member type: {member.name}")
        tf.extractall(destination, members=members, filter="data")

    bundle = destination / "phaseh-production-patch-bundle"
    patch_dir = bundle / "patches"
    bootstrap_manifest = bundle / "SHA256SUMS.txt"
    if not bootstrap_manifest.is_file():
        raise SystemExit("bootstrap provenance manifest missing")
    bootstrap_records = 0
    for line_no, raw in enumerate(
        bootstrap_manifest.read_text(encoding="utf-8").splitlines(), 1
    ):
        if not raw.strip():
            continue
        fields = raw.split(None, 1)
        if len(fields) != 2 or len(fields[0]) != 64:
            raise SystemExit(f"malformed bootstrap manifest line {line_no}")
        expected, relpath = fields
        rel = PurePosixPath(relpath.strip())
        if rel.is_absolute() or ".." in rel.parts:
            raise SystemExit(f"unsafe bootstrap manifest path: {relpath}")
        candidate = bundle.joinpath(*rel.parts)
        if not candidate.is_file():
            raise SystemExit(f"bootstrap manifest file missing: {relpath}")
        actual = hashlib.sha256(candidate.read_bytes()).hexdigest()
        if actual != expected:
            raise SystemExit(
                f"bootstrap patch SHA-256 mismatch for {relpath}: "
                f"expected {expected}, got {actual}"
            )
        bootstrap_records += 1
    bootstrap_patches = list(patch_dir.glob("*.patch"))
    if len(bootstrap_patches) != 13 or bootstrap_records != 13:
        raise SystemExit(
            f"expected 13 bootstrap patches/manifest records; "
            f"found {len(bootstrap_patches)}/{bootstrap_records}"
        )

    # PATCH 0029 is stored compressed so the source patch remains append-only
    # and its transport bytes have an independent SHA-256 identity.
    if not P29_GZIP.is_file():
        raise SystemExit(f"PATCH 0029 compressed source missing: {P29_GZIP}")
    compressed = P29_GZIP.read_bytes()
    compressed_sha = hashlib.sha256(compressed).hexdigest()
    if compressed_sha != EXPECTED_P29_GZIP_SHA256:
        raise SystemExit(
            f"PATCH 0029 gzip SHA-256 mismatch: expected "
            f"{EXPECTED_P29_GZIP_SHA256}, got {compressed_sha}"
        )
    p29 = gzip.decompress(compressed)
    p29_sha = hashlib.sha256(p29).hexdigest()
    if p29_sha != EXPECTED_P29_SHA256:
        raise SystemExit(
            f"PATCH 0029 SHA-256 mismatch: expected {EXPECTED_P29_SHA256}, got {p29_sha}"
        )
    if P29_PATCH.exists() and P29_PATCH.read_bytes() != p29:
        raise SystemExit("refusing to overwrite a different existing PATCH 0029")
    if not P29_PATCH.exists():
        P29_PATCH.write_bytes(p29)


    # P30 is independently compressed and SHA-pinned, then expanded only after
    # verifying both transport and canonical raw patch digests.
    if not P30_GZIP.is_file():
        raise SystemExit(f"P30 compressed source missing: {P30_GZIP}")
    p30_compressed = P30_GZIP.read_bytes()
    p30_compressed_sha = hashlib.sha256(p30_compressed).hexdigest()
    if p30_compressed_sha != EXPECTED_P30_GZIP_SHA256:
        raise SystemExit(
            f"P30 gzip SHA-256 mismatch: expected {EXPECTED_P30_GZIP_SHA256}, got {p30_compressed_sha}"
        )
    p30 = gzip.decompress(p30_compressed)
    p30_sha = hashlib.sha256(p30).hexdigest()
    if p30_sha != EXPECTED_P30_SHA256:
        raise SystemExit(
            f"P30 SHA-256 mismatch: expected {EXPECTED_P30_SHA256}, got {p30_sha}"
        )
    if P30_PATCH.exists() and P30_PATCH.read_bytes() != p30:
        raise SystemExit("refusing to overwrite a different existing P30 patch")
    if not P30_PATCH.exists():
        P30_PATCH.write_bytes(p30)

    if not P32_PATCH.is_file() or hashlib.sha256(P32_PATCH.read_bytes()).hexdigest() != EXPECTED_P32_SHA256:
        raise SystemExit("PATCH 0032 missing or SHA-256 mismatch")

    helper = ROOT / "build" / "apply-patch-series.py"
    subprocess.run(
        [sys.executable, str(helper), "validate", str(ROOT)],
        cwd=ROOT.parent,
        check=True,
    )
    print(f"BOOTSTRAP_ARCHIVE_SHA256={archive_sha}")
    print("BOOTSTRAP_PATCH_COUNT=13")
    print(f"PATCH_0029_SHA256={p29_sha}")
    print(f"PATCH_0030_SHA256={p30_sha}")
    print(f"PATCH_0032_SHA256={EXPECTED_P32_SHA256}")
    print("PATCH_SERIES_COUNT=32")
    print("PATCH_MANIFEST_AND_SYNTAX_PREFLIGHT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
