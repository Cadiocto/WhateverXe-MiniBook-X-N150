#!/usr/bin/env python3
"""Fail-closed KVM/QEMU validation for the one-shot RUN012 A0/A1 workflow."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess as sp
import tempfile
import time

KVM_GET_API_VERSION = 0xAE00
EXPECTED_KVM_API = 12


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def qemu_uses_kvm(args: list[str]) -> bool:
    """Require at least one explicit KVM accelerator and reject every fallback."""
    accelerators: list[str] = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("-enable-kvm", "--enable-kvm"):
            accelerators.append("kvm")
        elif arg in ("-accel", "--accel"):
            if i + 1 >= len(args):
                return False
            accelerators.append(args[i + 1].split(",", 1)[0])
            i += 1
        elif arg.startswith(("-accel=", "--accel=")):
            accelerators.append(arg.split("=", 1)[1].split(",", 1)[0])
        elif arg in ("-machine", "--machine"):
            if i + 1 >= len(args):
                return False
            fields = args[i + 1].split(",")
            values = [field.split("=", 1)[1] for field in fields
                      if field.startswith("accel=")]
            if values:
                accelerators.extend(values)
            i += 1
        elif arg.startswith(("-machine=", "--machine=")):
            fields = arg.split("=", 1)[1].split(",")
            values = [field.split("=", 1)[1] for field in fields
                      if field.startswith("accel=")]
            if values:
                accelerators.extend(values)
        i += 1
    return bool(accelerators) and all(value == "kvm" for value in accelerators)


def qemu_is_read_only_query(args: list[str]) -> bool:
    """Allow only exact no-VM probes used by the pinned AnyVM launcher.

    AnyVM asks QEMU for its version and supported accelerator list before it
    builds the launch command. Those calls must pass through; they do not
    instantiate a machine. Arbitrary commands with no explicit accelerator
    remain rejected.
    """
    allowed = {
        ("-version",), ("--version",),
        ("-accel", "help"), ("--accel", "help"),
        ("-cpu", "help"), ("--cpu", "help"),
        ("-machine", "help"), ("--machine", "help"),
        ("-device", "help"), ("-display", "help"),
        ("-audiodev", "help"),
    }
    return tuple(args) in allowed


def check_device() -> dict:
    """Check the device as the runner user. A retry may see a new device node."""
    device = "/dev/kvm"
    require(Path(device).is_char_device(), "KVM device missing or invalid")
    refreshed = False
    if not os.access(device, os.R_OK | os.W_OK):
        # Same per-user ACL as the initial preflight. Never elevate the VM.
        sp.run(["sudo", "-n", "/usr/bin/setfacl", "-m", f"u:{os.getuid()}:rw", device],
               check=True, timeout=10)
        refreshed = True
    require(os.access(device, os.R_OK | os.W_OK), "runner cannot access KVM")
    fd = os.open(device, os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        version = fcntl.ioctl(fd, KVM_GET_API_VERSION, 0)
    finally:
        os.close(fd)
    require(version == EXPECTED_KVM_API, f"unexpected KVM API version: {version}")
    return {"kvm_api": version, "acl_refreshed": refreshed}


def wrapper_source(recheck: Path | None = None) -> str:
    # AnyVM probes QEMU before launch. Only exact read-only queries may omit
    # an accelerator. Every actual machine invocation must explicitly be KVM.
    return r"""#!/usr/bin/env python3
import json, os, sys
recheck = """ + repr(str(recheck) if recheck is not None else None) + r"""
args = sys.argv[1:]
queries = {
    ("-version",), ("--version",),
    ("-accel", "help"), ("--accel", "help"),
    ("-cpu", "help"), ("--cpu", "help"),
    ("-machine", "help"), ("--machine", "help"),
    ("-device", "help"), ("-display", "help"),
    ("-audiodev", "help"),
}
query = tuple(args) in queries
accelerators = []
i = 0
while i < len(args):
    arg = args[i]
    if arg in ("-enable-kvm", "--enable-kvm"):
        accelerators.append("kvm")
    elif arg in ("-accel", "--accel"):
        if i + 1 >= len(args): break
        accelerators.append(args[i + 1].split(",", 1)[0]); i += 1
    elif arg.startswith(("-accel=", "--accel=")):
        accelerators.append(arg.split("=", 1)[1].split(",", 1)[0])
    elif arg in ("-machine", "--machine"):
        if i + 1 >= len(args): break
        vals = [x.split("=", 1)[1] for x in args[i + 1].split(",") if x.startswith("accel=")]
        accelerators.extend(vals); i += 1
    elif arg.startswith(("-machine=", "--machine=")):
        vals = [x.split("=", 1)[1] for x in arg.split("=", 1)[1].split(",") if x.startswith("accel=")]
        accelerators.extend(vals)
    i += 1
ok = bool(accelerators) and all(x == "kvm" for x in accelerators)
phase = os.environ.get("RUN012_A01_VM_PHASE", "unknown")
if query:
    decision = "ALLOW_READ_ONLY_QUERY"
elif ok:
    decision = "ACCEPT_KVM"
else:
    decision = "REJECT_NON_KVM"
entry = {"decision": decision, "phase": phase, "argv": args}
def record():
    with open(os.environ["RUN012_QEMU_GUARD_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")

if recheck is not None and ok and not query:
    # AnyVM's first boot and its internal CPU-model retry run this same path.
    import subprocess
    try:
        info = json.loads(subprocess.check_output(
            [sys.executable, "-IB", recheck, "check-device"], text=True, timeout=18))
        if info.get("kvm_api") != 12 or type(info.get("acl_refreshed")) is not bool:
            raise RuntimeError("unverified KVM device")
        entry["device"] = info
    except Exception:
        entry["decision"] = "KVM_DEVICE_UNAVAILABLE"
        record()
        raise
record()
if not (query or ok):
    raise SystemExit(97)
real = os.environ["RUN012_QEMU_REAL"]
os.execv(real, [real, *args])
"""


def preflight(check_each_launch: bool = False) -> None:
    workspace = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    evidence = workspace / "evidence"
    evidence.mkdir(exist_ok=True)
    record = {"device": "/dev/kvm", "tcg": "FORBIDDEN", "status": "STARTED"}
    try:
        version = check_device()["kvm_api"]
        qemu = shutil.which("qemu-system-x86_64")
        require(qemu is not None, "qemu-system-x86_64 is unavailable")
        record.update(kvm_api=version, qemu=str(Path(qemu).resolve()))

        guard_dir = Path(os.environ["RUNNER_TEMP"]) / "gpu-run012-a01-qemu-guard"
        guard_dir.mkdir(parents=True, exist_ok=True)
        real_qemu = str(Path(qemu).resolve())
        guard_log = evidence / "qemu-guard.jsonl"
        wrapper = guard_dir / "qemu-system-x86_64"
        checker = Path(__file__).resolve(strict=True) if check_each_launch else None
        wrapper.write_text(wrapper_source(checker), encoding="utf-8")
        wrapper.chmod(0o755)
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as f:
            f.write(f"RUN012_QEMU_REAL={real_qemu}\n")
            f.write(f"RUN012_QEMU_GUARD_LOG={guard_log}\n")
        with open(os.environ["GITHUB_PATH"], "a", encoding="utf-8") as f:
            f.write(str(guard_dir) + "\n")

        env = dict(os.environ, RUN012_QEMU_REAL=real_qemu,
                   RUN012_QEMU_GUARD_LOG=str(guard_log), RUN012_A01_VM_PHASE="preflight")
        with tempfile.TemporaryDirectory(prefix="gpu-a01-kvm-") as td:
            pidfile = Path(td) / "qemu.pid"
            qmp_socket = Path(td) / "qmp.sock"
            cmd = [str(wrapper), "-machine", "q35,accel=kvm", "-nodefaults", "-no-user-config",
                   "-display", "none", "-S", "-m", "256", "-smp", "1", "-monitor", "none",
                   "-qmp", f"unix:{qmp_socket},server=on,wait=off",
                   "-serial", "none", "-daemonize", "-pidfile", str(pidfile)]
            result = sp.run(cmd, env=env, stdout=sp.PIPE, stderr=sp.PIPE, text=True, timeout=20)
            (evidence / "qemu-preflight.stdout").write_text(result.stdout, encoding="utf-8")
            (evidence / "qemu-preflight.stderr").write_text(result.stderr, encoding="utf-8")
            require(result.returncode == 0, f"QEMU KVM smoke launch failed: {result.returncode}")
            require(pidfile.is_file(), "QEMU did not create its pidfile")
            pid = int(pidfile.read_text().strip())
            try:
                qmp_result = qmp_query_kvm(qmp_socket)
                (evidence / "qmp-kvm.json").write_text(
                    json.dumps(qmp_result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
                os.kill(pid, 0)
                os.kill(pid, signal.SIGTERM)
                for _ in range(50):
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    time.sleep(0.1)
            finally:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            record.update(qemu_smoke="PASS", qmp_kvm="PASS", qemu_pid=pid, status="PASS")
        (evidence / "kvm-preflight.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
        print("KVM API and QEMU KVM-only smoke launch PASS; TCG fallback is forbidden.", flush=True)
    except Exception as exc:
        record.update(status="FAIL", error=str(exc))
        (evidence / "kvm-preflight.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
        raise


def validate_qmp_kvm(enabled: object, present: object, status: object) -> dict:
    """Require QMP to report a present, enabled KVM accelerator."""
    require(enabled is True, "QMP query-kvm did not report enabled=true")
    require(present is True, "QMP query-kvm did not report present=true")
    require(isinstance(status, str) and bool(status), "QMP query-status returned no VM status")
    return {"status": "PASS", "enabled": enabled, "present": present,
            "vm_status": status, "accelerator": "KVM ONLY", "tcg": "FORBIDDEN"}


def qmp_exchange(sock: socket.socket, stream, command_id: int, execute: str) -> dict:
    """Send one QMP command and return its matching response, ignoring events."""
    sock.sendall((json.dumps({"execute": execute, "id": command_id}) + "\r\n").encode())
    while True:
        line = stream.readline()
        require(bool(line), f"QMP disconnected during {execute}")
        message = json.loads(line)
        if message.get("id") == command_id:
            require("error" not in message, f"QMP {execute} failed: {message.get('error')}")
            require("return" in message, f"QMP {execute} has no return value")
            return message["return"]


def qmp_query_kvm(path: Path) -> dict:
    """Query actual QEMU KVM state over a private Unix QMP socket."""
    deadline = time.monotonic() + 5
    sock = None
    last_error = None
    while time.monotonic() < deadline:
        candidate = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        candidate.settimeout(2)
        try:
            candidate.connect(str(path))
            sock = candidate
            break
        except OSError as exc:
            last_error = exc
            candidate.close()
            time.sleep(0.05)
    require(sock is not None, f"QMP socket did not become ready: {last_error}")
    stream = None
    try:
        stream = sock.makefile("r", encoding="utf-8", newline="\n")
        greeting_line = stream.readline()
        require(bool(greeting_line), "QMP server did not send its greeting")
        greeting = json.loads(greeting_line)
        require(isinstance(greeting.get("QMP"), dict), "invalid QMP greeting")
        capabilities = qmp_exchange(sock, stream, 0, "qmp_capabilities")
        require(capabilities == {}, "QMP capabilities returned an unexpected value")
        kvm = qmp_exchange(sock, stream, 1, "query-kvm")
        status = qmp_exchange(sock, stream, 2, "query-status")
        require(isinstance(kvm, dict) and isinstance(status, dict), "QMP returned malformed query data")
        result = validate_qmp_kvm(kvm.get("enabled"), kvm.get("present"), status.get("status"))
        result["qmp_version"] = greeting["QMP"].get("version", {})
        return result
    finally:
        # socket.makefile() owns an additional reference to the underlying fd.
        # Closing only the socket object leaves the peer waiting for EOF.
        if stream is not None:
            stream.close()
        sock.close()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_vm(check_each_launch: bool = False) -> None:
    path = Path(os.environ["RUN012_QEMU_GUARD_LOG"])
    require(path.is_file(), "QEMU guard log is missing; the VM did not use the guarded PATH binary")
    real_qemu = Path(os.environ["RUN012_QEMU_REAL"]).resolve(strict=True)
    digest_record = Path("evidence/qemu-binary.sha256")
    require(digest_record.is_file(), "preflight QEMU binary hash is missing")
    expected_hash = digest_record.read_text(encoding="utf-8").split()[0]
    actual_hash = file_sha256(real_qemu)
    require(actual_hash == expected_hash,
            "QEMU binary changed between KVM preflight and the vmactions VM step")
    rows = [json.loads(line) for line in path.read_text(errors="replace").splitlines() if line.strip()]
    vm_rows = [row for row in rows if row.get("phase") == "vm"]
    rejected = [row for row in vm_rows if row.get("decision") == "REJECT_NON_KVM"]
    launches = [row for row in vm_rows if row.get("decision") == "ACCEPT_KVM"]
    unexpected = [row for row in vm_rows if row.get("decision") not in
                  ("ACCEPT_KVM", "ALLOW_READ_ONLY_QUERY")]
    require(not rejected and not unexpected, "QEMU attempted a non-KVM or unrecognized invocation")
    require(launches, "No actual OpenIndiana VM QEMU launch was proven to use KVM")
    if check_each_launch:
        require(all(row.get("device", {}).get("kvm_api") == EXPECTED_KVM_API
                    for row in launches), "missing per-launch KVM proof")
    evidence = Path("evidence")
    (evidence / "qemu-vm-acceleration.json").write_text(json.dumps(
        {"status": "PASS", "actual_vm_qemu_launches": len(launches),
         "read_only_queries": sum(row.get("decision") == "ALLOW_READ_ONLY_QUERY" for row in vm_rows),
         "accelerator": "KVM ONLY", "tcg": "NOT USED",
         "qemu_binary": str(real_qemu), "qemu_binary_sha256": actual_hash},
        sort_keys=True, indent=2) + "\n")
    print("Actual guest QEMU launch explicitly requested KVM; no TCG fallback.", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("preflight", "verify-vm", "check-device"))
    ap.add_argument("--check-each-launch", action="store_true")
    ns = ap.parse_args()
    if ns.mode == "preflight":
        preflight(ns.check_each_launch)
    elif ns.mode == "check-device":
        print(json.dumps(check_device()))
    else:
        verify_vm(ns.check_each_launch)
