#!/usr/bin/env python3
"""Deterministic tests for collect-acpi-tables.ksh; no target hardware access."""
from __future__ import annotations

import hashlib
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent
SCRIPT = ROOT / "collect-acpi-tables.ksh"


class AcpiCollectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="touchpad-acpi-test-"))
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self._write_tool(
            "acpidump",
            r'''#!/bin/sh
mode=${ACPIDUMP_MODE:-ok}
if [ "$1" = "-v" ]; then echo "acpidump test 1.0"; exit 0; fi
if [ "$1" = "-s" ]; then shift; fi
if [ "$1" = "-o" ]; then
    out=$2
    case "$mode" in
        empty) : > "$out" ;;
        no-dsdt) printf '%s\n' 'ACPI table: FACP' > "$out" ;;
        *) printf '%s\n' 'ACPI table: DSDT' 'ACPI table: SSDT' > "$out" ;;
    esac
fi
[ "$mode" = error ] && exit 17
exit 0
''',
        )
        self._write_tool(
            "acpixtract",
            r'''#!/bin/sh
[ "${ACPIXTRACT_MODE:-ok}" = error ] && exit 19
if [ "${ACPIXTRACT_MODE:-ok}" = no-dsdt ]; then
    printf '%s' 'SSDT-BINARY' > ssdt1.dat
else
    printf '%s' 'DSDT-BINARY' > dsdt.dat
    printf '%s' 'SSDT-BINARY' > ssdt1.dat
fi
echo 'extracted test tables'
''',
        )
        self._write_tool(
            "iasl",
            r'''#!/bin/sh
if [ "$1" = "-v" ]; then echo 'iasl test 1.0'; exit 0; fi
if [ "$1" = "-d" ]; then
    base=${2%.dat}
    printf '%s\n' 'DefinitionBlock ("", "DSDT", 2, "TEST", "PAD", 1) {}' > "$base.dsl"
fi
[ "${IASL_MODE:-ok}" = partial ] && exit 21
exit 0
''',
        )
        self._write_tool(
            "digest",
            r'''#!/bin/sh
[ "$1" = "-a" ] && [ "$2" = "sha256" ] || exit 2
hash=$(sha256sum "$3" | awk '{print $1}') || exit 3
printf 'SHA256 (%s) = %s\n' "$3" "$hash"
''',
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_tool(self, name: str, source: str) -> None:
        path = self.bin / name
        path.write_text(source)
        path.chmod(0o755)

    def _run(self, mode: str = "ok", extra: dict[str, str] | None = None):
        out = self.tmp / f"out-{mode}-{len(list(self.tmp.glob('out-*')))}"
        env = os.environ.copy()
        env.update(
            {
                "PATH": f"{self.bin}:{env.get('PATH', '')}",
                "TMPDIR": str(self.tmp),
                "ACPIDUMP": "acpidump",
                "ACPIXTRACT": "acpixtract",
                "IASL": "iasl",
                "DIGEST": "digest",
                "ACPIDUMP_MODE": mode,
            }
        )
        if extra:
            env.update(extra)
        proc = subprocess.run(
            ["/bin/sh", str(SCRIPT), str(out)],
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        return out, proc

    def test_success_extracts_tables_and_validates_named_sha256_manifest(self) -> None:
        out, proc = self._run()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("ACPI_TEXT_DUMP=PASS", proc.stdout)
        self.assertIn("ACPI_DSDT_BINARY=PASS", proc.stdout)
        self.assertIn("SHA256_MANIFEST=PASS", proc.stdout)
        self.assertTrue((out / "tables" / "dsdt.dat").stat().st_size > 0)
        self.assertTrue((out / "tables" / "dsdt.dsl").is_file())
        manifest = (out / "SHA256SUMS.txt").read_text().splitlines()
        self.assertGreaterEqual(len(manifest), 8)
        for line in manifest:
            digest, rel = line.split(None, 1)
            path = out / rel.strip()
            self.assertTrue(path.is_file(), rel)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, rel)
        self.assertTrue(any("acpidump.txt" in line for line in manifest))
        self.assertTrue(any("tables/dsdt.dat" in line for line in manifest))

    def test_success_exit_with_empty_text_dump_is_rejected(self) -> None:
        _out, proc = self._run("empty")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("empty text dump", proc.stderr)
        self.assertNotIn("ACPI_COLLECTION=PASS", proc.stdout)

    def test_success_exit_with_no_dsdt_signature_is_rejected(self) -> None:
        _out, proc = self._run("no-dsdt")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("does not identify a DSDT", proc.stderr)

    def test_acpidump_failure_is_rejected(self) -> None:
        _out, proc = self._run("error")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("acpidump text dump failed", proc.stderr)

    def test_acpixtract_failure_is_rejected(self) -> None:
        _out, proc = self._run("ok", {"ACPIXTRACT_MODE": "error"})
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("acpixtract failed", proc.stderr)

    def test_missing_extracted_dsdt_is_rejected(self) -> None:
        _out, proc = self._run("ok", {"ACPIXTRACT_MODE": "no-dsdt"})
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("no non-empty DSDT binary", proc.stderr)

    def test_iasl_failure_is_reported_as_partial_without_discarding_binary_tables(self) -> None:
        out, proc = self._run("ok", {"IASL_MODE": "partial"})
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("IASL_DISASSEMBLY=PARTIAL", proc.stdout)
        self.assertTrue((out / "tables" / "dsdt.dat").is_file())
        self.assertIn("WARNING", proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
