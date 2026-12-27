#!/usr/bin/env python3
"""Host-only tests for the fail-closed KVM QEMU guard; starts no VM."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import socket
import threading
import subprocess as sp
import tempfile
import unittest
from unittest.mock import patch

MODULE = Path(__file__).with_name("kvm_preflight.py")
spec = importlib.util.spec_from_file_location("kvm_preflight", MODULE)
assert spec and spec.loader
kvm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kvm)


class QemuAccelerationTests(unittest.TestCase):
    def test_device_access_healthy_then_lost_on_retry(self):
        with patch.object(Path, "is_char_device", return_value=True), \
                patch.object(os, "access", side_effect=[True, True, False, True]), \
                patch.object(os, "open", return_value=42), patch.object(os, "close") as close, \
                patch.object(kvm.fcntl, "ioctl", return_value=12) as api, \
                patch.object(sp, "run") as command:
            self.assertEqual(kvm.check_device(), {"kvm_api": 12, "acl_refreshed": False})
            command.assert_not_called()
            self.assertEqual(kvm.check_device(), {"kvm_api": 12, "acl_refreshed": True})
            command.assert_called_once_with(["sudo", "-n", "/usr/bin/setfacl", "-m",
                                             f"u:{os.getuid()}:rw", "/dev/kvm"],
                                            check=True, timeout=10)
            self.assertEqual(close.call_count, 2)
            self.assertEqual(api.call_count, 2)

    def test_device_denial_or_wrong_api_stops_launch(self):
        with patch.object(Path, "is_char_device", return_value=True), \
                patch.object(os, "access", return_value=False), \
                patch.object(os, "open") as opened, patch.object(sp, "run"):
            with self.assertRaises(RuntimeError):
                kvm.check_device()
            opened.assert_not_called()
        with patch.object(Path, "is_char_device", return_value=True), \
                patch.object(os, "access", return_value=True), \
                patch.object(os, "open", return_value=42), patch.object(os, "close") as close, \
                patch.object(kvm.fcntl, "ioctl", return_value=11):
            with self.assertRaises(RuntimeError):
                kvm.check_device()
            close.assert_called_once_with(42)

    def test_anyvm_retries_recheck_and_keep_queries_read_only(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            checker, calls = root / "probe.py", root / "calls"
            checker.write_text(
                "from pathlib import Path\nimport sys,json\n"
                "assert sys.argv[1:] == ['check-device']\n"
                "c=Path(__file__).with_name('calls')\n"
                "with c.open('a') as f: f.write('x')\n"
                "n=c.stat().st_size\n"
                "print(json.dumps(dict(kvm_api=12 if n<=2 else 11,acl_refreshed=n==2)))\n")
            log = root / "log.jsonl"
            env = dict(os.environ, RUN012_QEMU_REAL="/bin/echo",
                       RUN012_QEMU_GUARD_LOG=str(log), RUN012_A01_VM_PHASE="vm")
            wrapper = root / "qemu-system-x86_64"
            wrapper.write_text(kvm.wrapper_source(checker))
            wrapper.chmod(0o755)
            def run(*args):
                return sp.run([str(wrapper), *args], env=env, text=True, capture_output=True)
            self.assertEqual(run("--version").returncode, 0)
            self.assertEqual(run("-accel", "tcg").returncode, 97)
            self.assertFalse(calls.exists())
            for cpu in ("host", "qemu64"):
                r = run("-accel", "kvm", "-cpu", cpu)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(cpu, r.stdout)
            self.assertEqual(calls.read_text(), "xx")
            refused = run("-accel", "kvm")
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(refused.stdout, "")
            rows = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual([x["device"]["acl_refreshed"] for x in rows if "device" in x],
                             [False, True])
            self.assertEqual(rows[-1]["decision"], "KVM_DEVICE_UNAVAILABLE")

    def test_verify_requires_evidence_for_both_vm_launches(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            evidence = root / "evidence"
            evidence.mkdir()
            qemu = root / "qemu"
            qemu.write_bytes(b"fixture")
            (evidence / "qemu-binary.sha256").write_text(kvm.file_sha256(qemu) + "  qemu\n")
            log = evidence / "qemu-guard.jsonl"
            launch = {"phase": "vm", "decision": "ACCEPT_KVM"}
            checked = dict(launch, device={"kvm_api": 12, "acl_refreshed": False})
            with patch.dict(os.environ, RUN012_QEMU_GUARD_LOG=str(log), RUN012_QEMU_REAL=str(qemu)):
                prev = Path.cwd()
                try:
                    os.chdir(root)
                    log.write_text(json.dumps(checked) + "\n" + json.dumps(launch) + "\n")
                    with self.assertRaisesRegex(RuntimeError, "per-launch KVM proof"):
                        kvm.verify_vm(True)
                    log.write_text((json.dumps(checked) + "\n") * 2)
                    kvm.verify_vm(True)
                    proof = json.loads((evidence / "qemu-vm-acceleration.json").read_text())
                    self.assertEqual(proof["actual_vm_qemu_launches"], 2)
                finally:
                    os.chdir(prev)

    def test_explicit_kvm_forms(self):
        cases = [
            ["-machine", "q35,accel=kvm"],
            ["-accel", "kvm"],
            ["-accel=kvm"],
            ["-enable-kvm"],
            ["--enable-kvm"],
            ["--machine", "q35,accel=kvm"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assertTrue(kvm.qemu_uses_kvm(args))

    def test_default_and_tcg_are_rejected(self):
        cases = [
            [],
            ["-machine", "q35"],
            ["-accel", "tcg"],
            ["-accel=tcg"],
            ["-machine", "q35,accel=kvm:tcg"],
            ["-machine", "q35,accel=kvm", "-accel", "tcg"],
            ["-machine", "q35,accel=kvm,accel=tcg"],
            ["-accel"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assertFalse(kvm.qemu_uses_kvm(args))

    def test_read_only_anyvm_probes_are_allowed_without_starting_a_vm(self):
        queries = [
            ["-version"], ["--version"], ["-accel", "help"], ["--accel", "help"],
            ["-cpu", "help"], ["--cpu", "help"], ["-machine", "help"],
            ["--machine", "help"], ["-device", "help"], ["-display", "help"],
            ["-audiodev", "help"],
        ]
        for args in queries:
            with self.subTest(args=args):
                self.assertTrue(kvm.qemu_is_read_only_query(args))
        self.assertFalse(kvm.qemu_is_read_only_query(["-accel", "tcg"]))
        self.assertFalse(kvm.qemu_is_read_only_query(["-machine", "q35,accel=tcg"]))

    def test_qmp_accepts_only_present_and_enabled_kvm(self):
        result = kvm.validate_qmp_kvm(True, True, "paused")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["accelerator"], "KVM ONLY")
        for values in ((False, True, "paused"), (True, False, "paused"),
                       (None, True, "paused"), (True, True, None)):
            with self.subTest(values=values):
                with self.assertRaises(RuntimeError):
                    kvm.validate_qmp_kvm(*values)

    def test_qmp_query_reads_real_protocol_exchange_and_requires_kvm(self):
        def serve(path, enabled=True, present=True):
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
                server.bind(str(path))
                server.listen(1)
                conn, _ = server.accept()
                with conn:
                    conn.sendall((json.dumps({"QMP": {"version": {"qemu": {"major": 8}}}}) + "\r\n").encode())
                    stream = conn.makefile("r", encoding="utf-8")
                    replies = {
                        "qmp_capabilities": {},
                        "query-kvm": {"enabled": enabled, "present": present},
                        "query-status": {"status": "paused", "running": False},
                    }
                    while True:
                        line = stream.readline()
                        if not line:
                            break
                        command = json.loads(line)
                        conn.sendall((json.dumps({"return": replies[command["execute"]],
                                                  "id": command["id"]}) + "\r\n").encode())

        with tempfile.TemporaryDirectory(prefix="gpu-a01-qmp-test-") as temp:
            path = Path(temp) / "qmp.sock"
            thread = threading.Thread(target=serve, args=(path,), daemon=True)
            thread.start()
            result = kvm.qmp_query_kvm(path)
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["vm_status"], "paused")

        with tempfile.TemporaryDirectory(prefix="gpu-a01-qmp-negative-") as temp:
            path = Path(temp) / "qmp.sock"
            thread = threading.Thread(target=serve, args=(path, False, True), daemon=True)
            thread.start()
            with self.assertRaises(RuntimeError):
                kvm.qmp_query_kvm(path)
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())

    def test_wrapper_executes_only_kvm_and_records_rejections(self):
        with tempfile.TemporaryDirectory(prefix="gpu-a01-qemu-guard-test-") as temp:
            root = Path(temp)
            real = root / "qemu-real"
            log = root / "guard.jsonl"
            real.write_text("#!/bin/sh\nprintf 'REAL:%s\\n' \"$*\"\n", encoding="utf-8")
            real.chmod(0o755)
            wrapper = root / "qemu-system-x86_64"
            wrapper.write_text(kvm.wrapper_source(), encoding="utf-8")
            wrapper.chmod(0o755)
            env = dict(os.environ, RUN012_QEMU_REAL=str(real),
                       RUN012_QEMU_GUARD_LOG=str(log), RUN012_A01_VM_PHASE="test")
            query = sp.run([str(wrapper), "-accel", "help"],
                           env=env, text=True, stdout=sp.PIPE, stderr=sp.PIPE)
            self.assertEqual(query.returncode, 0, query.stderr)
            self.assertIn("REAL:-accel help", query.stdout)
            accepted = sp.run([str(wrapper), "-machine", "q35,accel=kvm"],
                              env=env, text=True, stdout=sp.PIPE, stderr=sp.PIPE)
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            self.assertIn("REAL:-machine q35,accel=kvm", accepted.stdout)
            rejected = sp.run([str(wrapper), "-accel", "tcg"],
                              env=env, text=True, stdout=sp.PIPE, stderr=sp.PIPE)
            self.assertEqual(rejected.returncode, 97)
            rows = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual([x["decision"] for x in rows],
                             ["ALLOW_READ_ONLY_QUERY", "ACCEPT_KVM", "REJECT_NON_KVM"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
