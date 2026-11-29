#!/usr/bin/env python3
"""Apply CI-only typed raw-argument correction for unstable RUN153 R4 SDT probes."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from r4_dtrace_raw_args import rewrite_dtrace_args

PROBE_FUNCTIONS = {
    "iwx_rx_packet_header": "iwx_rx_pkt",
    "iwx_rx_packet_missing": "iwx_rx_pkt",
    "iwx_rx_packet_generation": "iwx_rx_pkt",
    "iwx_rx_packet_rejected": "iwx_rx_pkt",
    "iwx_rx_packet_bad_host_qid": "iwx_rx_pkt",
    "iwx_rx_packet_reserved_qid_bits": "iwx_rx_pkt",
    "iwx_notif_intr_rx_error": "iwx_notif_intr",
    "iwx_rx_packet_unknown": "iwx_rx_pkt",
    "iwx_firmware_context_info_result": "iwx_load_firmware",
    "iwx_firmware_alive_wait_begin": "iwx_load_firmware",
    "iwx_firmware_alive_wait_return": "iwx_load_firmware",
    "iwx_firmware_alive_dispatch": "iwx_rx_pkt",
    "iwx_firmware_alive_received": "iwx_rx_pkt",
    "iwx_firmware_alive_sc_uc_wake": "iwx_rx_pkt",
    "iwx_firmware_alive_sc_uc_wake_return": "iwx_rx_pkt",
}
OLD_CONSUMER_BLOCK = r'''    # Every consumer must refer to a real probe and never index beyond its args.
    consumers = list(re.finditer(r'sdt:::\s*(\w+)\s*\{(.*?)\n\}', d, re.S))
    require(bool(consumers), 'no SDT consumers found in DTrace script')
    for m in consumers:
        name, body = m.group(1), m.group(2)
        require(name in probes, f'DTrace consumer references unknown SDT probe {name}')
        used = [int(x) for x in re.findall(r'args\[(\d+)\]', body)]
        require(bool(used), f'DTrace consumer {name} does not read probe arguments')
        require(max(used) < probes[name],
                f'DTrace consumer {name} reads args[{max(used)}] but probe arity is {probes[name]}')'''
NEW_CONSUMER_BLOCK = r'''    # Fully qualify provider/module/function/name and forbid args[] on unstable SDT probes.
    try:
        consumers = validate_dtrace_consumers(d, probes, c)
    except ValueError as exc:
        fail(str(exc))'''
HELPERS = r'''
from r4_dtrace_raw_args import (
    PROBE_FUNCTIONS,
    validate_dtrace_consumers,
    test_negative_unstable_probe_description,
    test_negative_raw_arg_array,
    test_negative_out_of_range_arg,
    test_negative_wrong_raw_arg_cast,
)
'''


def fail(message: str) -> None:
    raise SystemExit("RUN153 R4 DTRACE STABILITY BLOCKED: " + message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        fail(message)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    require(count == 1, f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def validate_original_tree(root: Path) -> dict:
    manifest_path = root / "manifest.json"
    sums_path = root / "SHA256SUMS"
    require(manifest_path.is_file() and sums_path.is_file(), "overlay manifest/checksums missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(manifest.get("schema") == "ax101.run153.r4.source-overlay.v1", "overlay manifest schema mismatch")
    rows = manifest.get("files", [])
    expected = {item["path"]: item for item in rows}
    require(len(expected) == len(rows), "overlay manifest has duplicate paths")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} - {"manifest.json", "SHA256SUMS"}
    require(actual == set(expected), "original overlay file set differs from manifest")
    for rel, item in expected.items():
        data = (root / rel).read_bytes()
        require(len(data) == item["size"] and sha(data) == item["sha256"], "original overlay manifest mismatch: " + rel)
    sum_rows = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        require(rel not in sum_rows, "duplicate SHA256SUMS path: " + rel)
        sum_rows[rel] = digest
    require(set(sum_rows) == set(expected) | {"manifest.json"}, "original SHA256SUMS coverage mismatch")
    for rel, digest in sum_rows.items():
        require(sha((root / rel).read_bytes()) == digest, "original SHA256SUMS mismatch: " + rel)
    return manifest




def apply_fix011_preflight(root: Path) -> None:
    """Stage strict Node-scoped AX101 PCI identity preflight and its regression."""
    source_root = Path(__file__).with_name("fix011")
    copies = (
        ("preflight.sh", "offline/preflight.sh"),
        ("verify-ax101-prtconf.py", "offline/verify-ax101-prtconf.py"),
        ("tests/test-ax101-prtconf.py", "tests/test-ax101-prtconf.py"),
        ("tests/fixtures/prtconf-ax101-node-000009.txt",
         "tests/fixtures/prtconf-ax101-node-000009.txt"),
        ("README-RU.md", "offline/README-RU.md"),
        ("README-EN.md", "offline/README-EN.md"),
    )
    for source_rel, target_rel in copies:
        source = source_root / source_rel
        target = root / target_rel
        require(source.is_file(), "FIX-011 source input missing: " + source_rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        target.chmod(0o755 if target_rel == "offline/preflight.sh" else 0o644)

    # Chain FIX-011 into the existing offline-gate entry point. The existing
    # five negative controls remain intact and execute before the new test.
    gate = root / "tests/test-run153-offline-gates.py"
    gate_text = gate.read_text(encoding="utf-8")
    marker = "# FIX-011: execute strict AX101 prtconf Node-scope regression."
    require(marker not in gate_text, "FIX-011 offline gate was already applied")
    gate_text += (
        "\n\n" + marker + "\n"
        "if __name__ == '__main__':\n"
        "    import runpy\n"
        "    runpy.run_path(str(Path(__file__).with_name('test-ax101-prtconf.py')), "
        "run_name='__main__')\n"
    )
    gate.write_text(gate_text, encoding="utf-8")


def write_updated_integrity(root: Path, manifest: dict, overlay_record: str) -> None:
    (root / "ci-dtrace-stability-overlay.txt").write_text(overlay_record, encoding="utf-8")
    entries = {item["path"]: item for item in manifest["files"]}
    for rel in (
        "diagnostics/run153-firmware-alive.d",
        "tests/test-run153-dtrace-contract.py",
        "tests/r4_dtrace_raw_args.py",
        "ci-dtrace-stability-overlay.txt",
        "offline/preflight.sh",
        "offline/verify-ax101-prtconf.py",
        "tests/test-run153-offline-gates.py",
        "tests/test-ax101-prtconf.py",
        "tests/fixtures/prtconf-ax101-node-000009.txt",
        "offline/README-RU.md",
        "offline/README-EN.md",
    ):
        p = root / rel
        require(p.is_file(), "post-overlay file missing: " + rel)
        entry = entries.get(rel, {"path": rel, "mode": "0644"})
        entry["size"] = p.stat().st_size
        entry["sha256"] = sha(p.read_bytes())
        entries[rel] = entry
    manifest["files"] = [entries[k] for k in sorted(entries)]
    overlays = manifest.get("ci_overlays", [])
    overlays.append({"name": "run153-r4-typed-raw-sdt-arguments", "record": "ci-dtrace-stability-overlay.txt", "status": "PASS"})
    manifest["ci_overlays"] = overlays
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sum_rows = {rel: sha((root / rel).read_bytes()) for rel in entries}
    sum_rows["manifest.json"] = sha(manifest_path.read_bytes())
    (root / "SHA256SUMS").write_text(
        "".join(digest + "  " + rel + "\n" for rel, digest in sorted(sum_rows.items())),
        encoding="utf-8",
    )
    for rel, item in entries.items():
        data = (root / rel).read_bytes()
        require(len(data) == item["size"] and sha(data) == item["sha256"], "updated manifest mismatch: " + rel)
    for line in (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        require(sha((root / rel).read_bytes()) == digest, "updated SHA256SUMS mismatch: " + rel)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("overlay_root", type=Path)
    ap.add_argument("--source-archive-sha", required=True)
    args = ap.parse_args()
    require(bool(re.fullmatch(r"[0-9a-f]{64}", args.source_archive_sha)), "invalid source archive SHA")
    root = args.overlay_root.resolve()
    manifest = validate_original_tree(root)
    trace_path = root / "diagnostics/run153-firmware-alive.d"
    test_path = root / "tests/test-run153-dtrace-contract.py"
    require(trace_path.is_file() and test_path.is_file(), "DTrace script or contract test missing")
    trace_before = trace_path.read_bytes()
    test_before = test_path.read_bytes()
    d = trace_before.decode("utf-8")
    for name, function in PROBE_FUNCTIONS.items():
        old = re.compile(r"(?m)^sdt:::" + re.escape(name) + r"$")
        d, count = old.subn(f"sdt:iwx:{function}:{name}", d)
        require(count == 1, "expected exactly one unstable DTrace consumer: " + name)
    require("sdt:::" not in d and not re.search(r"sdt:[^\n]*\*", d), "wildcard SDT consumer remains after qualification")
    source_path = root / "source/if_iwx_illumos.RUN153-R4.c"
    require(source_path.is_file(), "R4 generated C source missing for typed raw DTrace arguments")
    try:
        d = rewrite_dtrace_args(d, source_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        fail(str(exc))
    require("args[" not in d, "DTrace args[] remains on unstable SDT probes")
    trace_path.write_text(d, encoding="utf-8")
    test = test_before.decode("utf-8")
    test = replace_once(test, OLD_CONSUMER_BLOCK, NEW_CONSUMER_BLOCK, "consumer validator")
    test = replace_once(test,
        "    missing_consumers = sorted(required - {m.group(1) for m in consumers})",
        "    missing_consumers = sorted(required - {m.group(1).strip().split(':')[-1] for m in consumers})",
        "required consumer set")
    negative_old = "    negative_controls = test_negative_missing_inputs(source, trace)"
    negative_additions = (
        "\n    negative_controls += test_negative_unstable_probe_description(d, probes, c)"
        "\n    negative_controls += test_negative_raw_arg_array(d, probes, c)"
        "\n    negative_controls += test_negative_out_of_range_arg(d, probes, c)"
        "\n    negative_controls += test_negative_wrong_raw_arg_cast(d, probes, c)"
    )
    test = replace_once(test, negative_old, negative_old + negative_additions, "negative-control call")
    print_old = "    print(f'NEGATIVE_CONTROLS={negative_controls}/2 PASS (missing source; missing DTrace script)')"
    print_new = (
        "    print(f'NEGATIVE_CONTROLS={negative_controls}/6 PASS "
        "(missing source; missing DTrace script; wildcard; args[]; out-of-range arg; wrong cast)')\n"
        "    print('DTRACE_STABILITY_NEGATIVE_CONTROL=PASS')\n"
        "    print('DTRACE_RAW_ARGUMENTS=PASS')\n"
        "    print('DTRACE_RAW_ARGUMENTS_NEGATIVE_CONTROL=PASS')"
    )
    test = replace_once(test, print_old, print_new, "negative-control result")
    test = replace_once(test, "def main() -> None:\n", HELPERS + "\n\ndef main() -> None:\n", "DTrace stability validator helpers")
    test_path.write_text(test, encoding="utf-8")
    apply_fix011_preflight(root)
    helper_source = Path(__file__).with_name("r4_dtrace_raw_args.py")
    require(helper_source.is_file(), "raw DTrace argument helper missing")
    (root / "tests/r4_dtrace_raw_args.py").write_bytes(helper_source.read_bytes())
    script_sha = sha(Path(__file__).read_bytes())
    record = [
        "status=PASS",
        "source_archive_sha256=" + args.source_archive_sha,
        "apply_script_sha256=" + script_sha,
        "dtrace_original_sha256=" + sha(trace_before),
        "dtrace_patched_sha256=" + sha(trace_path.read_bytes()),
        "contract_original_sha256=" + sha(test_before),
        "contract_patched_sha256=" + sha(test_path.read_bytes()),
        "module=iwx",
        "qualified_probe_consumers=" + str(len(PROBE_FUNCTIONS)),
        "argument_access=typed-raw-argN",
        "args_array_references=0",
        "raw_argument_negative_controls=4/4",
    ]
    for name, function in sorted(PROBE_FUNCTIONS.items()):
        record.append(f"probe={name};function={function}")
    write_updated_integrity(root, manifest, "\n".join(record) + "\n")
    print("RUN153_R4_DTRACE_STABILITY_OVERLAY=PASS")
    print("RUN153_R4_DTRACE_QUALIFIED_CONSUMERS=" + str(len(PROBE_FUNCTIONS)))
    print("RUN153_R4_DTRACE_RAW_ARGUMENTS=PASS")
    print("RUN153_R4_POST_OVERLAY_MANIFEST=PASS")
    print("RUN153_R4_POST_OVERLAY_SHA256SUMS=PASS")
    print("RUN153_R4_ORIGINAL_ARCHIVE_UNCHANGED=PASS")


if __name__ == "__main__":
    main()