#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile


def load_verifier():
    here = Path(__file__).resolve().parent
    candidates = (
        here / "verify-run153-r4-bundle.py",
        here.parent / "verify-run153-r4-bundle.py",
    )
    verifier_path = next((path for path in candidates if path.is_file()), None)
    if verifier_path is None:
        raise SystemExit("cannot locate verify-run153-r4-bundle.py")
    spec = importlib.util.spec_from_file_location("r4_bundle_verifier", verifier_path)
    if spec is None or spec.loader is None:
        raise SystemExit("cannot load bundle verifier module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module




def load_packager():
    here = Path(__file__).resolve().parent
    candidates = (
        here / "package-run153-r4.py",
        here.parent / "package-run153-r4.py",
    )
    packager_path = next((path for path in candidates if path.is_file()), None)
    if packager_path is None:
        raise SystemExit("cannot locate package-run153-r4.py")
    spec = importlib.util.spec_from_file_location("r4_bundle_packager", packager_path)
    if spec is None or spec.loader is None:
        raise SystemExit("cannot load package-run153-r4.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PackageInventoryRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packager = load_packager()
        cls.verifier = load_verifier()

    def fixture(self, root):
        files = {
            "payload/iwx": b"ELF fixture payload\x00",
            "source/RUN153-R4-SOURCE-OVERLAY/SHA256SUMS": b"abc123  nested-payload.bin\n",
            "source/RUN153-R4-SOURCE-OVERLAY/manifest.json": b'{"schema":"nested-fixture"}\n',
            "source/RUN153-R4-SOURCE-OVERLAY/nested-payload.bin": b"nested bytes\n",
            "source/README.txt": b"offline fixture\n",
        }
        for rel, data in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        manifest = {
            "schema": "ax101.inventory-fixture.v1",
            "bundle": "inventory-fixture.zip",
        }
        self.packager.write_package_manifest(root, manifest)
        self.packager.write_root_sha256sums(root)
        return files

    def archive(self, root, target):
        self.packager.write_bundle_zip(root, target)

    def verify(self, archive_path):
        with zipfile.ZipFile(archive_path, "r") as zf:
            self.assertIsNone(zf.testzip())
            manifest = json.loads(zf.read("manifest.json"))
            return self.verifier.verify_bundle_inventory(
                manifest, zf.read("SHA256SUMS"), zf.namelist(), zf.read
            )

    def test_root_sha256sums_does_not_include_itself(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-root-sums-") as td:
            root = Path(td) / "package"
            root.mkdir()
            self.fixture(root)
            entries = {line.split("  ", 1)[1]
                       for line in (root / "SHA256SUMS").read_text().splitlines()}
            self.assertNotIn("SHA256SUMS", entries)
            manifest_paths = {row["path"] for row in
                              json.loads((root / "manifest.json").read_text())["files"]}
            self.assertNotIn("manifest.json", manifest_paths)
            self.assertNotIn("SHA256SUMS", manifest_paths)

    def test_nested_sha256sums_is_in_manifest_and_root_inventory(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-nested-sums-") as td:
            root = Path(td) / "package"
            root.mkdir()
            self.fixture(root)
            nested = "source/RUN153-R4-SOURCE-OVERLAY/SHA256SUMS"
            manifest_paths = {row["path"] for row in
                              json.loads((root / "manifest.json").read_text())["files"]}
            checksum_paths = {line.split("  ", 1)[1]
                              for line in (root / "SHA256SUMS").read_text().splitlines()}
            self.assertIn(nested, manifest_paths)
            self.assertIn(nested, checksum_paths)

    def test_manifest_and_zip_have_exact_file_coverage(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-exact-manifest-") as td:
            base = Path(td)
            root = base / "package"
            root.mkdir()
            self.fixture(root)
            archive_path = base / "fixture.zip"
            self.archive(root, archive_path)
            rows = self.verify(archive_path)
            with zipfile.ZipFile(archive_path) as zf:
                self.assertEqual(set(zf.namelist()),
                                 set(rows) | {"manifest.json", "SHA256SUMS"})

    def test_root_sha256sums_contains_manifest_checksum(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-manifest-sum-") as td:
            root = Path(td) / "package"
            root.mkdir()
            self.fixture(root)
            entries = {line.split("  ", 1)[1]
                       for line in (root / "SHA256SUMS").read_text().splitlines()}
            self.assertIn("manifest.json", entries)
            self.assertNotIn("SHA256SUMS", entries)

    def test_missing_nested_sha256sums_entry_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-drop-nested-sum-") as td:
            base = Path(td)
            root = base / "package"
            root.mkdir()
            self.fixture(root)
            nested = "source/RUN153-R4-SOURCE-OVERLAY/SHA256SUMS"
            lines = [line for line in (root / "SHA256SUMS").read_text().splitlines()
                     if line.split("  ", 1)[1] != nested]
            (root / "SHA256SUMS").write_text("\n".join(lines) + "\n")
            archive_path = base / "missing-nested.zip"
            self.archive(root, archive_path)
            with self.assertRaisesRegex(ValueError, "coverage does not match manifest"):
                self.verify(archive_path)

    def test_modified_checksum_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-mutant-checksum-") as td:
            base = Path(td)
            root = base / "package"
            root.mkdir()
            self.fixture(root)
            target = "source/RUN153-R4-SOURCE-OVERLAY/SHA256SUMS"
            altered = []
            for line in (root / "SHA256SUMS").read_text().splitlines():
                digest, rel = line.split("  ", 1)
                if rel == target:
                    digest = ("0" if digest[0] != "0" else "1") + digest[1:]
                altered.append(digest + "  " + rel)
            (root / "SHA256SUMS").write_text("\n".join(altered) + "\n")
            archive_path = base / "changed-checksum.zip"
            self.archive(root, archive_path)
            with self.assertRaisesRegex(ValueError, "SHA256SUMS mismatch"):
                self.verify(archive_path)

    def test_nested_file_mutated_after_inventory_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-mutant-payload-") as td:
            base = Path(td)
            root = base / "package"
            root.mkdir()
            self.fixture(root)
            nested = root / "source/RUN153-R4-SOURCE-OVERLAY/SHA256SUMS"
            nested.write_bytes(nested.read_bytes() + b"post-inventory mutation\n")
            archive_path = base / "mutated-nested-file.zip"
            self.archive(root, archive_path)
            with self.assertRaisesRegex(ValueError, "SHA256SUMS mismatch"):
                self.verify(archive_path)

    def test_extra_checksum_record_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-extra-sum-") as td:
            base = Path(td)
            root = base / "package"
            root.mkdir()
            self.fixture(root)
            sums = root / "SHA256SUMS"
            sums.write_text(sums.read_text() + ("e" * 64) + "  unexpected/unlisted.bin\n")
            archive_path = base / "extra-checksum.zip"
            self.archive(root, archive_path)
            with self.assertRaisesRegex(ValueError, "coverage does not match manifest"):
                self.verify(archive_path)

    def test_extra_zip_entry_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-extra-zip-entry-") as td:
            base = Path(td)
            root = base / "package"
            root.mkdir()
            self.fixture(root)
            (root / "unlisted.bin").write_bytes(b"unlisted")
            archive_path = base / "extra-zip-entry.zip"
            self.archive(root, archive_path)
            with self.assertRaisesRegex(ValueError, "ZIP coverage mismatch"):
                self.verify(archive_path)

    def test_regeneration_is_deterministic(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-determinism-") as td:
            base = Path(td)
            roots = [base / "first", base / "second"]
            archives = [base / "first.zip", base / "second.zip"]
            for root in roots:
                root.mkdir()
                self.fixture(root)
            self.assertEqual((roots[0] / "manifest.json").read_bytes(),
                             (roots[1] / "manifest.json").read_bytes())
            self.assertEqual((roots[0] / "SHA256SUMS").read_bytes(),
                             (roots[1] / "SHA256SUMS").read_bytes())
            for root, archive_path in zip(roots, archives):
                self.archive(root, archive_path)
            self.assertEqual(hashlib.sha256(archives[0].read_bytes()).hexdigest(),
                             hashlib.sha256(archives[1].read_bytes()).hexdigest())

    def test_symlink_entries_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix="ax101-r4-symlink-") as td:
            root = Path(td) / "package"
            root.mkdir()
            self.fixture(root)
            link = root / "source/link-to-payload"
            try:
                link.symlink_to(root / "payload/iwx")
            except (NotImplementedError, OSError):
                self.skipTest("symlink creation unavailable on this runner")
            with self.assertRaises(SystemExit):
                self.packager.package_regular_files(root)



def valid_fixture(module):
    return "\n\n".join(
        f"sdt:iwx:{function}:{name}\n{{\n}}"
        for name, function in module.DTRACE_PROBE_FUNCTIONS.items()
    ) + "\n"



def test_parser_accepts_literal_s(module):
    source = "\n".join((
        "sdt:iwx:iwx_rx_pkt:iwx_rx_packet_missing",
        "{",
        "}",
    )) + "\n"
    if source.splitlines() != [
        "sdt:iwx:iwx_rx_pkt:iwx_rx_packet_missing", "{", "}"
    ]:
        raise SystemExit("literal-s regression fixture must contain three physical lines")
    expected = {("sdt", "iwx", "iwx_rx_pkt", "iwx_rx_packet_missing")}
    parsed = module.parse_dtrace_probe_declarations(source)
    if parsed != expected:
        raise SystemExit("parser rejected or altered literal s in SDT probe name")

def rejected(module, source):
    try:
        module.validate_dtrace_probe_consumers(source, module.DTRACE_PROBE_FUNCTIONS)
    except ValueError:
        return True
    return False


def main():
    module = load_verifier()
    probe_map = getattr(module, "DTRACE_PROBE_FUNCTIONS", None)
    if not isinstance(probe_map, dict) or len(probe_map) != 15:
        raise SystemExit("verifier must export exactly 15 DTRACE_PROBE_FUNCTIONS")
    test_parser_accepts_literal_s(module)
    source = valid_fixture(module)
    parsed = module.validate_dtrace_probe_consumers(source, module.DTRACE_PROBE_FUNCTIONS)
    if len(parsed) != 15:
        raise SystemExit("expected exactly 15 unique SDT declarations")

    prefix = "sdt:iwx:iwx_rx_pkt:iwx_firmware_alive_sc_uc_wake"
    if source.count(prefix) != 2:
        raise SystemExit("prefix-collision fixture no longer reproduces the old substring bug")
    names = [item[3] for item in parsed]
    if names.count("iwx_firmware_alive_sc_uc_wake") != 1:
        raise SystemExit("short ALIVE wake probe was not parsed exactly once")
    if names.count("iwx_firmware_alive_sc_uc_wake_return") != 1:
        raise SystemExit("ALIVE wake-return probe was not parsed exactly once")

    if len(sys.argv) > 2:
        raise SystemExit("usage: test_verify_run153_r4_bundle.py [actual-dtrace-script]")
    if len(sys.argv) == 2:
        actual = Path(sys.argv[1]).read_text(encoding="utf-8")
        actual_parsed = module.validate_dtrace_probe_consumers(
            actual, module.DTRACE_PROBE_FUNCTIONS
        )
        if len(actual_parsed) != 15:
            raise SystemExit("actual DTrace script does not contain 15 exact consumers")

    first_name, first_function = next(iter(module.DTRACE_PROBE_FUNCTIONS.items()))
    first_line = f"sdt:iwx:{first_function}:{first_name}"
    mutations = (
        source.replace(first_line + "\n{\n}", "", 1),
        source + "\n" + first_line + "\n{\n}\n",
        source.replace(first_line, f"sdt:iwx:wrong_function:{first_name}", 1),
        source.replace(first_line, "sdt:::iwx_rx_packet_header", 1),
        source + "\nargs[0]\n",
        source.replace(first_line, "sdt:iwx:iwx_rx_pkt:", 1),
    )
    caught = sum(1 for mutant in mutations if rejected(module, mutant))
    if caught != len(mutations):
        raise SystemExit(f"DTrace verifier negative controls caught {caught}/{len(mutations)}")
    print("R4_BUNDLE_DTRACE_LITERAL_S=PASS")
    print("R4_BUNDLE_DTRACE_EXACT_MATCH=PASS")
    print(f"R4_BUNDLE_DTRACE_NEGATIVE_CONTROLS=PASS {caught}/{len(mutations)}")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(PackageInventoryRegressionTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("R4_BUNDLE_INVENTORY_REGRESSION=PASS 11/11")
    print("R4_BUNDLE_VERIFIER_TESTS=PASS")


if __name__ == "__main__":
    main()
