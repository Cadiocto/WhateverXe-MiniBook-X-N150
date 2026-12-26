#!/usr/bin/env python3
"""Host-only trace tests using a tiny synthetic archive and fake ELF receipt."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "trace_rust_a01.py"


class RustTraceTests(unittest.TestCase):
    def test_a1_requires_nine_sources_and_final_link_chain(self):
        with tempfile.TemporaryDirectory(prefix="gpu-a01-rust-trace-") as temp:
            root = Path(temp)
            src = root / "src"
            paths = [
                "usr/src/uts/common/io/drm/drm-core/src/gem.rs",
                "usr/src/uts/common/io/drm/drm-core/src/gem_reservation_owner.rs",
                "usr/src/uts/common/io/drm/drm-core/src/lib.rs",
                "usr/src/uts/common/io/drm/drm-core/src/device.rs",
                "usr/src/uts/common/io/drm/drm_core/src/fobj.rs",
                "usr/src/uts/common/io/drm/drm_core/src/lib.rs",
                "usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs",
                "usr/src/uts/common/io/drm/drm_core/src/ffi/illumos.rs",
                "usr/src/uts/common/io/drm/drm-facade-sys/src/bindings.rs",
            ]
            for rel in paths:
                file = src / rel
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("// source fixture\n")
            target = root / "cargo-target/x86_64-illumos-kmod/release"
            deps = target / "deps"
            deps.mkdir(parents=True)
            (deps / "drm_core-abc.d").write_text("target: " + " ".join(str(src / x) for x in paths[:4]) + "\n")
            (deps / "drm_facade_sys-aaa.d").write_text("target: " + str(src / paths[-1]) + "\n")
            (deps / "drm_module-def.d").write_text("target: " + " ".join(str(src / x) for x in paths[4:-1]) + "\n")
            build = root / "build"
            build.mkdir()
            c_source = build / "member.c"
            c_source.write_text("int synthetic_member(void) { return 7; }\n")
            obj = build / "member.o"
            sp.run(["cc", "-c", str(c_source), "-o", str(obj)], check=True)
            archive = target / "drm_module.a"
            tool = sp.run(["ar", "rcs", str(archive), str(obj)], stdout=sp.PIPE, stderr=sp.PIPE)
            if tool.returncode != 0:
                self.skipTest("host ar cannot create the synthetic archive")
            link_argv = root / "drm_core.argv"
            link_argv.write_text("/usr/bin/ld -z allextract " + str(archive) + " -o drm_core\n")
            linkmap = root / "drm_core.linkmap.txt"
            linkmap.write_text("Input archive " + str(archive) + " (member.o)\n")
            elf = root / "drm_core"
            elf.write_bytes(b"synthetic ELF receipt")
            out = root / "rust-trace.json"
            proc = sp.run(["python3", str(SCRIPT), "A1", str(src), str(target),
                           str(archive), str(link_argv), str(linkmap), str(elf), str(out)],
                          text=True, stdout=sp.PIPE, stderr=sp.PIPE)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads(out.read_text())
            self.assertEqual(report["result"], "PASS")
            self.assertEqual(len(report["patched_sources"]), 9)

    def test_a0_negative_control_omits_reservation_owner(self):
        with tempfile.TemporaryDirectory(prefix="gpu-a01-rust-a0-") as temp:
            root = Path(temp)
            src = root / "src"
            paths = [
                "usr/src/uts/common/io/drm/drm-core/src/gem.rs",
                "usr/src/uts/common/io/drm/drm-core/src/lib.rs",
                "usr/src/uts/common/io/drm/drm-core/src/device.rs",
                "usr/src/uts/common/io/drm/drm_core/src/fobj.rs",
                "usr/src/uts/common/io/drm/drm_core/src/lib.rs",
                "usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs",
                "usr/src/uts/common/io/drm/drm_core/src/ffi/illumos.rs",
                "usr/src/uts/common/io/drm/drm-facade-sys/src/bindings.rs",
            ]
            for rel in paths:
                file = src / rel
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("// source fixture\n")
            target = root / "cargo-target/x86_64-illumos-kmod/release"
            deps = target / "deps"
            deps.mkdir(parents=True)
            (deps / "drm_core-abc.d").write_text("target: " + " ".join(str(src / x) for x in paths[:3]) + "\n")
            (deps / "drm_facade_sys-aaa.d").write_text("target: " + str(src / paths[-1]) + "\n")
            (deps / "drm_module-def.d").write_text("target: " + " ".join(str(src / x) for x in paths[3:-1]) + "\n")
            c_source = root / "member.c"
            c_source.write_text("int synthetic_member(void) { return 7; }\n")
            obj = root / "member.o"
            sp.run(["cc", "-c", str(c_source), "-o", str(obj)], check=True)
            archive = target / "drm_module.a"
            sp.run(["ar", "rcs", str(archive), str(obj)], check=True)
            argv = root / "drm_core.argv"
            argv.write_text("/usr/bin/ld -z allextract " + str(archive) + " -o drm_core\n")
            linkmap = root / "drm_core.linkmap.txt"
            linkmap.write_text("Input archive drm_module.a (member.o)\n")
            elf = root / "drm_core"
            elf.write_bytes(b"synthetic ELF receipt")
            out = root / "rust-trace.json"
            proc = sp.run(["python3", str(SCRIPT), "A0", str(src), str(target),
                           str(archive), str(argv), str(linkmap), str(elf), str(out)],
                          text=True, stdout=sp.PIPE, stderr=sp.PIPE)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads(out.read_text())
            self.assertEqual(report["result"], "PASS")
            self.assertNotIn("drm-core/src/gem_reservation_owner.rs", report["patched_sources"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
