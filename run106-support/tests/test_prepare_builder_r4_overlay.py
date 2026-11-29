#!/usr/bin/env python3
"""RUN189/R4 builder preparation regression and negative-control suite.

Exercises the production prepare-builder.sh end-to-end with a deterministic
pinned-builder fixture, and the exact production ZIP/manifest validator.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[2]
SUPPORT = REPO_ROOT / "run106-support"
PREPARE = SUPPORT / "prepare-builder.sh"
VALIDATE = SUPPORT / "prepare-r4-overlay.sh"
APPLY = SUPPORT / "apply-r4-dtrace-stability.py"
B64 = REPO_ROOT / "run153-r4/RUN153-R4-OVERLAY.zip.b64"
EXPECTED = "4b84c2d02476c5d7e4aedfc6a8d3ec2357d0a8f8a9111d4a612bfe319aba7076"
PIN = "25a7144f849eec4c6c31303b41dfd2593ef59cfd"
POSTBUILD_BLOB = "557c8e0217e5dc69612022d5b1e6c57cb13ca6ec"


def run(args: list[str], *, env: dict[str, str] | None = None, ok: bool = True) -> subprocess.CompletedProcess[str]:
    p = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    if ok and p.returncode != 0:
        raise AssertionError(f"expected exit 0: {args}\nexit={p.returncode}\n{p.stdout}")
    if not ok and p.returncode == 0:
        raise AssertionError(f"expected failure: {args}\n{p.stdout}")
    return p


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decode_b64() -> bytes:
    encoded = b"".join(B64.read_bytes().split())
    return base64.b64decode(encoded, validate=True)


def write_zip(path: Path, original: bytes, *, manifest: bytes | None = None,
              sums_mutator=None) -> None:
    """Rebuild a CRC-valid ZIP while changing one selected metadata file."""
    import io
    src = io.BytesIO(original)
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "manifest.json" and manifest is not None:
                data = manifest
            elif info.filename == "SHA256SUMS" and sums_mutator is not None:
                data = sums_mutator(data)
            zout.writestr(info, data)


def fake_git(bin_dir: Path, postbuild_blob: str) -> None:
    """Mock only the pinned builder transport; preparation/staging runs for real."""
    script = bin_dir / "git"
    script.write_text(f'''#!/usr/bin/env bash
set -euo pipefail
if [[ "${{1:-}}" == clone ]]; then
  [[ "${{@: -2:1}}" == "https://github.com/anyvm-org/openindiana-builder.git" ]]
  dest="${{@: -1}}"
  mkdir -p "$dest/hooks" "$dest/conf"
  cat > "$dest/hooks/vm_postBuild.sh" <<'POSTBUILD'
#!/usr/bin/env bash
echo before
pkg update
echo after
POSTBUILD
  chmod 0755 "$dest/hooks/vm_postBuild.sh"
  exit 0
fi
if [[ "${{1:-}}" == -C ]]; then
  shift 2
  case "${{1:-}}" in
    checkout) [[ "${{@: -1}}" == "{PIN}" ]]; exit 0 ;;
    rev-parse) echo "{PIN}"; exit 0 ;;
    hash-object) exec /usr/bin/git hash-object "${{2}}" ;;
  esac
fi
exec /usr/bin/git "$@"
''')
    script.chmod(0o755)


def fixture(tmp: Path, b64_data: bytes | None = None):
    # Every relevant path has spaces, including repository root and builder root.
    repo = tmp / "repo root with spaces"
    runner = tmp / "verified runner inputs"
    artifacts = tmp / "artifact output"
    fakebin = tmp / "fake command bin"
    (repo / "run106-support").mkdir(parents=True)
    (repo / "run153-r4").mkdir(parents=True)
    (repo / "wifi-ax101").mkdir(parents=True)
    runner.mkdir()
    fakebin.mkdir()
    # Use a deterministic fake postBuild payload and make the candidate pin
    # check refer to its actual Git blob ID, so hash-object is not a blind stub.
    postbuild = b"#!/usr/bin/env bash\necho before\npkg update\necho after\n"
    postbuild_blob = subprocess.check_output(
        ["git", "hash-object", "--stdin"], input=postbuild
    ).decode().strip()
    prepare_text = PREPARE.read_text().replace(
        f'ORIGINAL_POSTBUILD_BLOB={POSTBUILD_BLOB}',
        f'ORIGINAL_POSTBUILD_BLOB={postbuild_blob}',
        1,
    )
    (repo / "run106-support/prepare-builder.sh").write_text(prepare_text)
    shutil.copy2(VALIDATE, repo / "run106-support/prepare-r4-overlay.sh")
    shutil.copy2(APPLY, repo / "run106-support/apply-r4-dtrace-stability.py")
    shutil.copytree(SUPPORT / "fix011", repo / "run106-support/fix011")
    shutil.copy2(SUPPORT / "r4_dtrace_raw_args.py", repo / "run106-support/r4_dtrace_raw_args.py")
    shutil.copy2(SUPPORT / "install-tools.sh", repo / "run106-support/install-tools.sh")
    shutil.copy2(SUPPORT / "native-build.sh", repo / "run106-support/native-build.sh")
    data = B64.read_bytes() if b64_data is None else b64_data
    (repo / "run153-r4/RUN153-R4-OVERLAY.zip.b64").write_bytes(data)
    (repo / "wifi-ax101/README.md").write_text("AX101 source staging fixture\n")
    (runner / "transfer-input.txt").write_text("verified R5 runner inputs\n")
    fake_git(fakebin, postbuild_blob)
    env = os.environ.copy()
    env["PATH"] = str(fakebin) + os.pathsep + env["PATH"]
    args = [
        "bash", str(repo / "run106-support/prepare-builder.sh"),
        str(repo), str(runner), str(artifacts),
        "a" * 40, "46193032663", "Linux x86_64 regression harness"
    ]
    return repo, runner, artifacts, env, args


def test_full_prepare_builder(tmp: Path, raw_zip: bytes) -> None:
    p, repo, artifacts = run_full_case(tmp / "correct archive with spaces", raw_zip)
    assert "RUN153_R4_OVERLAY_SHA256=PASS" in p.stdout
    assert "RUN153_R4_OVERLAY_MANIFEST=PASS" in p.stdout
    assert "RUN153_R4_OVERLAY_FILES=" in p.stdout
    assert "RUN153_R4_OVERLAY_TRANSFER_TREE=PASS" in p.stdout
    assert "RUN153_R4_OVERLAY_GUEST_TRANSFER=PASS" in p.stdout
    assert "RUN106_BUILDER_PREPARATION=PASS" in p.stdout
    assert "RUN153_R4_DTRACE_STABILITY_OVERLAY=PASS" in p.stdout
    assert "DTRACE_STABILITY_NEGATIVE_CONTROL=PASS" in p.stdout
    assert "RUN153_R4_DTRACE_RAW_ARGUMENTS=PASS" in p.stdout
    assert "DTRACE_RAW_ARGUMENTS_NEGATIVE_CONTROL=PASS" in p.stdout
    assert "sha256sum:" not in p.stdout
    assert "No such file" not in p.stdout

    builder = repo / "anyvm-openindiana-builder"
    tar_path = builder / "run106-inputs.tar.gz"
    checksum = (builder / "run106-inputs.tar.gz.sha256").read_text().strip()
    assert checksum == sha(tar_path.read_bytes()), "guest input tar SHA mismatch"
    assert (builder / "conf/run106.conf").is_file()
    assert (builder / "hooks/host_beforeBuild.sh").is_file()
    postbuild = (builder / "hooks/vm_postBuild.sh").read_text()
    assert "\npkg update\n" not in "\n" + postbuild + "\n"
    assert "preserve the verified October 30 kernel" in postbuild
    assert (builder / "run106-native-build.sh").is_file()
    assert (artifacts / "builder-preparation.txt").is_file()
    info = (artifacts / "builder-preparation.txt").read_text()
    assert "RUN153_R4_OVERLAY_VALIDATION=PASS" in info
    assert "RUN153_R4_DTRACE_STABILITY_OVERLAY=PASS" in info
    assert "RUN153_R4_DTRACE_CONTRACT=PASS" in info
    assert "RUN153_R4_DTRACE_RAW_ARGUMENTS=PASS" in info
    assert "RUN153_R4_DTRACE_RAW_ARGUMENTS_NEGATIVE_CONTROL=PASS" in info
    assert f"RUN153_R4_OVERLAY_SHA256={EXPECTED}" in info

    # Verify exact staged paths from the tar handed to OpenIndiana guest.
    with tarfile.open(tar_path, "r:gz") as tf:
        names = set(tf.getnames())
        required = {
            "./run153-r4/manifest.json",
            "./run153-r4/SHA256SUMS",
            "./run153-r4/ci-dtrace-stability-overlay.txt",
            "./run153-r4/tests/r4_dtrace_raw_args.py",
            "./run153-r4/patches/0030-run153-rx-qid-namespace.patch",
            "./run153-r4/patches/0031-run153-fw-alive-rx-diagnostics.patch",
            "./BUILD-IDENTITY.txt",
            "./r5-runner-inputs/transfer-input.txt",
            "./wifi-ax101/README.md",
        }
        missing = required - names
        assert not missing, f"guest transfer tar missing paths: {sorted(missing)}"
        assert not any(n.endswith(".zip") for n in names), "staging ZIP should not be forwarded; extracted tree is forwarded"
        member = tf.extractfile("./run153-r4/SHA256SUMS")
        assert member is not None
        sums_text = member.read().decode()
        members = {n for n in names}
        for line in sums_text.splitlines():
            digest, rel = line.split("  ", 1)
            tar_member = "./run153-r4/" + rel
            assert tar_member in members, f"guest tar omitted checksum member: {rel}"
            actual = tf.extractfile(tar_member)
            assert actual is not None and sha(actual.read()) == digest, rel
        dtrace_member = tf.extractfile("./run153-r4/diagnostics/run153-firmware-alive.d")
        assert dtrace_member is not None
        dtrace_text = dtrace_member.read().decode()
        assert "sdt:::" not in dtrace_text
        assert "sdt:iwx:iwx_rx_pkt:iwx_rx_packet_header" in dtrace_text
        assert "sdt:iwx:iwx_load_firmware:iwx_firmware_alive_wait_return" in dtrace_text
        assert "args[" not in dtrace_text
        assert "((uint8_t)arg0)" in dtrace_text
        overlay_record = tf.extractfile("./run153-r4/ci-dtrace-stability-overlay.txt")
        assert overlay_record is not None
        record_text = overlay_record.read().decode()
        assert "status=PASS" in record_text
        assert "argument_access=typed-raw-argN" in record_text
        assert "args_array_references=0" in record_text
        assert f"source_archive_sha256={EXPECTED}" in record_text
        id_member = tf.extractfile("./BUILD-IDENTITY.txt")
        assert id_member is not None
        guest_id = id_member.read().decode()
        assert "r4_dtrace_stability_overlay=PASS" in guest_id
        assert "r4_dtrace_raw_arguments=PASS" in guest_id
        assert f"r4_overlay_sha256={EXPECTED}" in guest_id
        assert "firmware_api=77" in guest_id
        assert "pci_vendor_device=8086:54F0" in guest_id
        assert "solnix_commit=1cee7021091f3df92b7816ece2902ff59b37f1be" in guest_id
        assert "illumos_gate_commit=098e95820891f8a83fae679daece7fcf58b7b3a4" in guest_id


def run_full_case(tmp: Path, raw_zip: bytes | None = None, *, ok: bool = True):
    payload = None if raw_zip is None else base64.b64encode(raw_zip) + b"\n"
    repo, runner, artifacts, env, args = fixture(tmp, payload)
    result = run(args, env=env, ok=ok)
    return result, repo, artifacts


def test_failure_cases(tmp: Path, raw: bytes) -> int:
    # 1: wrong SHA, exercised through the complete prepare-builder path.
    p, _, _ = run_full_case(tmp / "wrong sha with spaces", raw + b"tampered", ok=False)
    assert "ERROR: RUN153 R4 overlay SHA256 mismatch" in p.stdout

    # 2: missing base64 source, full prepare-builder path.
    repo, _, _, env, args = fixture(tmp / "missing archive")
    (repo / "run153-r4/RUN153-R4-OVERLAY.zip.b64").unlink()
    p = run(args, env=env, ok=False)
    assert "No such file" not in p.stdout

    # 3: empty base64 source, full prepare-builder path.
    p, _, _ = run_full_case(tmp / "empty archive", b"", ok=False)
    assert p.returncode != 0

    # 4: corrupt a ZIP payload byte; CRC check must reject it.
    broken = bytearray(raw)
    import io
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        info = next(i for i in zf.infolist() if not i.is_dir())
        raw_name = info.filename.encode()
        data_offset = info.header_offset + 30 + len(raw_name) + len(info.extra)
        assert info.compress_size > 16
        broken[data_offset + info.compress_size // 2] ^= 0x40
    corrupt_zip = tmp / "damaged archive with spaces.zip"
    corrupt_zip.write_bytes(bytes(broken))
    p = run(["bash", str(VALIDATE), str(corrupt_zip), str(tmp / "corrupt extraction with spaces")], ok=False)
    assert "error" in p.stdout.lower() or "bad crc" in p.stdout.lower() or "invalid compressed" in p.stdout.lower(), p.stdout

    # 5: syntactically damaged manifest in a newly CRC-valid ZIP.
    bad_manifest = tmp / "bad manifest archive.zip"
    write_zip(bad_manifest, raw, manifest=b"{ this is not valid JSON\n")
    p = run(["bash", str(VALIDATE), str(bad_manifest), str(tmp / "bad manifest extracted")], ok=False)
    assert "manifest" in p.stdout.lower() or "json" in p.stdout.lower(), p.stdout

    # 6: SHA256SUMS digest mismatch in a valid ZIP.
    def bad_sums(data: bytes) -> bytes:
        rows = data.decode().splitlines()
        first_digest, rel = rows[0].split("  ", 1)
        rows[0] = ("0" if first_digest[0] != "0" else "1") + first_digest[1:] + "  " + rel
        return ("\n".join(rows) + "\n").encode()
    bad_sums_zip = tmp / "bad SHA256SUMS archive.zip"
    write_zip(bad_sums_zip, raw, sums_mutator=bad_sums)
    p = run(["bash", str(VALIDATE), str(bad_sums_zip), str(tmp / "bad sums extracted")], ok=False)
    assert "SHA256SUMS mismatch" in p.stdout, p.stdout

    # 7: reject an unstable wildcard consumer even when the mutated input tree
    # has a self-consistent manifest and SHA256SUMS.
    bad_dtrace_root = tmp / "bad dtrace overlay tree"
    bad_dtrace_root.mkdir()
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        zf.extractall(bad_dtrace_root)
    dtrace_path = bad_dtrace_root / "diagnostics/run153-firmware-alive.d"
    dtrace_text = dtrace_path.read_text()
    assert dtrace_text.count("sdt:::iwx_rx_packet_header\n") == 1
    dtrace_path.write_text(dtrace_text.replace(
        "sdt:::iwx_rx_packet_header\n",
        "sdt:::iwx_rx_packet_header_mutant\n", 1))
    manifest_path = bad_dtrace_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    for item in manifest["files"]:
        path = bad_dtrace_root / item["path"]
        data = path.read_bytes()
        item["size"] = len(data)
        item["sha256"] = sha(data)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    sums = {}
    for item in manifest["files"]:
        sums[item["path"]] = sha((bad_dtrace_root / item["path"]).read_bytes())
    sums["manifest.json"] = sha(manifest_path.read_bytes())
    (bad_dtrace_root / "SHA256SUMS").write_text(
        "".join(digest + "  " + rel + "\n" for rel, digest in sorted(sums.items())))
    p = run(["python3", str(APPLY), str(bad_dtrace_root),
             "--source-archive-sha", EXPECTED], ok=False)
    assert "expected exactly one unstable DTrace consumer: iwx_rx_packet_header" in p.stdout, p.stdout

    return 7


def main() -> None:
    if not PREPARE.is_file() or not VALIDATE.is_file() or not APPLY.is_file() or not B64.is_file():
        raise SystemExit("RUN189/R4 regression fixtures are incomplete")
    raw = decode_b64()
    if sha(raw) != EXPECTED:
        raise SystemExit("authoritative R4 ZIP SHA mismatch")
    with tempfile.TemporaryDirectory(prefix="run189-r4-builder-prep-") as td:
        tmp = Path(td)
        # Positive direct extraction deliberately uses a path with spaces.
        path_with_spaces = tmp / "valid archive path with spaces.zip"
        path_with_spaces.write_bytes(raw)
        root_with_spaces = tmp / "valid extracted tree with spaces"
        p = run(["bash", str(VALIDATE), str(path_with_spaces), str(root_with_spaces)], ok=True)
        assert "RUN153_R4_OVERLAY_MANIFEST=PASS" in p.stdout
        assert (root_with_spaces / "manifest.json").is_file()
        fix011_apply = run([
            sys.executable, str(APPLY), str(root_with_spaces),
            "--source-archive-sha", EXPECTED,
        ])
        assert "RUN153_R4_DTRACE_STABILITY_OVERLAY=PASS" in fix011_apply.stdout
        offline_gate = run([
            sys.executable, str(root_with_spaces / "tests/test-run153-offline-gates.py")
        ])
        for marker in (
            "OFFLINE_GATES_NEGATIVE_CONTROLS=5/5 PASS",
            "AX101_PRTCONF_NODE_SCOPE=PASS",
            "AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS",
            "AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS",
            "RUN153_OFFLINE_GATE_TESTS=PASS",
        ):
            assert marker in offline_gate.stdout, marker + "\\n" + offline_gate.stdout
        print("FIX011_TARGET_NODE_PREFLIGHT_REGRESSION=PASS")
        print("FIX011_INSTALL_FAIL_CLOSED=PASS")
        test_full_prepare_builder(tmp / "full prepare with spaces", raw)
        negatives = test_failure_cases(tmp / "failure cases", raw)
    print("RUN189_R4_OVERLAY_SHA256=PASS")
    print("RUN189_R4_ARCHIVE_PATH_WITH_SPACES=PASS")
    print("RUN189_FULL_PREPARE_BUILDER=PASS")
    print("RUN189_GUEST_INPUT_TRANSFER=PASS")
    print("RUN189_PREPARE_NEGATIVE_CONTROLS=7/7 PASS")
    print("RUN189_PREPARE_BUILDER_REGRESSION=9/9 PASS")


if __name__ == "__main__":
    main()
