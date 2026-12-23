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

MODULE = Path(__file__).with_name("kvm_preflight.py")
spec = importlib.util.spec_from_file_location("kvm_preflight", MODULE)
assert spec and spec.loader
kvm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kvm)


class QemuAccelerationTests(unittest.TestCase):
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
