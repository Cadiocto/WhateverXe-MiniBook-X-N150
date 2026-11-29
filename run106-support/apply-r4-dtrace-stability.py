#!/usr/bin/env python3
"""Apply the CI-only stable SDT probe-description correction to RUN153 R4."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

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
NEW_CONSUMER_BLOCK = r'''    # Fully qualify module and function: args[] is unsafe on wildcard SDT sets.
    try:
        consumers = validate_dtrace_consumers(d, probes, c)
    except ValueError as exc:
        fail(str(exc))'''
HELPERS = r'''
PROBE_FUNCTIONS = {
    'iwx_rx_packet_header': 'iwx_rx_pkt',
    'iwx_rx_packet_missing': 'iwx_rx_pkt',
    'iwx_rx_packet_generation': 'iwx_rx_pkt',
    'iwx_rx_packet_rejected': 'iwx_rx_pkt',
    'iwx_rx_packet_bad_host_qid': 'iwx_rx_pkt',
    'iwx_rx_packet_reserved_qid_bits': 'iwx_rx_pkt',
    'iwx_notif_intr_rx_error': 'iwx_notif_intr',
    'iwx_rx_packet_unknown': 'iwx_rx_pkt',
    'iwx_firmware_context_info_result': 'iwx_load_firmware',
    'iwx_firmware_alive_wait_begin': 'iwx_load_firmware',
    'iwx_firmware_alive_wait_return': 'iwx_load_firmware',
    'iwx_firmware_alive_dispatch': 'iwx_rx_pkt',
    'iwx_firmware_alive_received': 'iwx_rx_pkt',
    'iwx_firmware_alive_sc_uc_wake': 'iwx_rx_pkt',
    'iwx_firmware_alive_sc_uc_wake_return': 'iwx_rx_pkt',
}


def validate_dtrace_consumers(d: str, probes: dict[str, int], source: str):
    """Reject wildcard/unstable descriptions before checking argument arity."""
    pattern = re.compile(
        r'(?m)^[ \t]*(sdt:[^\r\n]+)[ \t]*\r?\n[ \t]*\{(.*?)^[ \t]*\}',
        re.S,
    )
    consumers = list(pattern.finditer(d))
    if not consumers:
        raise ValueError('no SDT consumers found in DTrace script')
    names = []
    for m in consumers:
        description, body = m.group(1).strip(), m.group(2)
        fields = description.split(':')
        if (len(fields) != 4 or fields[0] != 'sdt' or fields[1] != 'iwx'
                or not fields[2] or not fields[3] or '*' in description):
            raise ValueError(
                'unstable/wildcard SDT probe description must specify provider, module, function and name: '
                + description
            )
        name = fields[3]
        expected_function = PROBE_FUNCTIONS.get(name)
        if expected_function is None:
            raise ValueError('DTrace consumer has no reviewed function mapping: ' + name)
        if fields[2] != expected_function:
            raise ValueError(f'{name}: expected function {expected_function}, got {fields[2]}')
        if name not in probes:
            raise ValueError('DTrace consumer references unknown SDT probe ' + name)
        if fields[2] == 'iwx_rx_pkt':
            start = source.index('iwx_rx_pkt(struct iwx_softc *sc, struct iwx_rx_data *data')
            end = source.index('\niwx_notif_intr(struct iwx_softc *sc)', start)
        elif fields[2] == 'iwx_notif_intr':
            start = source.index('\niwx_notif_intr(struct iwx_softc *sc)')
            end = source.index('\nint\niwx_intr(', start)
        else:
            start = source.index('iwx_load_firmware(struct iwx_softc *sc)')
            end = source.index('\nstatic ', start)
        source_region = source[start:end]
        probe_call = re.search(r'DTRACE_PROBE[1-6]\s*\(\s*' + re.escape(name) + r'\b', source_region)
        if probe_call is None:
            raise ValueError(f'{name}: qualified function {fields[2]} does not contain its DTRACE_PROBE call')
        used = [int(x) for x in re.findall(r'args\[(\d+)\]', body)]
        if not used:
            raise ValueError('DTrace consumer ' + name + ' does not read probe arguments')
        if max(used) >= probes[name]:
            raise ValueError(f'{name} reads args[{max(used)}] but probe arity is {probes[name]}')
        names.append(name)
    if len(names) != len(set(names)):
        raise ValueError('duplicate DTrace consumer description')
    return consumers


def test_negative_unstable_probe_description(d: str, probes: dict[str, int], source: str) -> int:
    stable = 'sdt:iwx:iwx_rx_pkt:iwx_rx_packet_header'
    mutant = 'sdt:::iwx_rx_packet_header'
    if d.count(stable) != 1:
        fail('stable RX header probe anchor is not unique for negative control')
    broken = d.replace(stable, mutant, 1)
    try:
        validate_dtrace_consumers(broken, probes, source)
    except ValueError as exc:
        if 'unstable' not in str(exc).lower() and 'wildcard' not in str(exc).lower():
            fail('wildcard negative control failed for an unrelated reason: ' + str(exc))
        return 1
    fail('negative control accepted unstable wildcard SDT args[] consumer')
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


def write_updated_integrity(root: Path, manifest: dict, overlay_record: str) -> None:
    (root / "ci-dtrace-stability-overlay.txt").write_text(overlay_record, encoding="utf-8")
    entries = {item["path"]: item for item in manifest["files"]}
    for rel in ("diagnostics/run153-firmware-alive.d", "tests/test-run153-dtrace-contract.py", "ci-dtrace-stability-overlay.txt"):
        p = root / rel
        require(p.is_file(), "post-overlay file missing: " + rel)
        entry = entries.get(rel, {"path": rel, "mode": "0644"})
        entry["size"] = p.stat().st_size
        entry["sha256"] = sha(p.read_bytes())
        entries[rel] = entry
    manifest["files"] = [entries[k] for k in sorted(entries)]
    overlays = manifest.get("ci_overlays", [])
    overlays.append({"name": "run153-r4-stable-sdt-probe-descriptions", "record": "ci-dtrace-stability-overlay.txt", "status": "PASS"})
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
    trace_path.write_text(d, encoding="utf-8")
    test = test_before.decode("utf-8")
    test = replace_once(test, OLD_CONSUMER_BLOCK, NEW_CONSUMER_BLOCK, "consumer validator")
    test = replace_once(test,
        "    missing_consumers = sorted(required - {m.group(1) for m in consumers})",
        "    missing_consumers = sorted(required - {m.group(1).strip().split(':')[-1] for m in consumers})",
        "required consumer set")
    negative_old = "    negative_controls = test_negative_missing_inputs(source, trace)"
    test = replace_once(test, negative_old, negative_old + "\n    negative_controls += test_negative_unstable_probe_description(d, probes, c)", "negative-control call")
    print_old = "    print(f'NEGATIVE_CONTROLS={negative_controls}/2 PASS (missing source; missing DTrace script)')"
    print_new = (
        "    print(f'NEGATIVE_CONTROLS={negative_controls}/3 PASS "
        "(missing source; missing DTrace script; unstable wildcard probe)')\n"
        "    print('DTRACE_STABILITY_NEGATIVE_CONTROL=PASS')"
    )
    test = replace_once(test, print_old, print_new, "negative-control result")
    test = replace_once(test, "def main() -> None:\n", HELPERS + "\n\ndef main() -> None:\n", "DTrace stability validator helpers")
    test_path.write_text(test, encoding="utf-8")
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
    ]
    for name, function in sorted(PROBE_FUNCTIONS.items()):
        record.append(f"probe={name};function={function}")
    write_updated_integrity(root, manifest, "\n".join(record) + "\n")
    print("RUN153_R4_DTRACE_STABILITY_OVERLAY=PASS")
    print("RUN153_R4_DTRACE_QUALIFIED_CONSUMERS=" + str(len(PROBE_FUNCTIONS)))
    print("RUN153_R4_POST_OVERLAY_MANIFEST=PASS")
    print("RUN153_R4_POST_OVERLAY_SHA256SUMS=PASS")
    print("RUN153_R4_ORIGINAL_ARCHIVE_UNCHANGED=PASS")


if __name__ == "__main__":
    main()