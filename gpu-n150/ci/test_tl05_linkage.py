"""Refusal-only c893 is a separate ABI contract. Tests use synthetic symbols."""
from pathlib import Path
import tempfile
import unittest

import a01_contracts
import tl01_linkage as link

FUNC = {("00000000", "1", "FUNC", "GLOBAL", "DEFAULT", "1")}
REF = {("00000000", "0", "NOTYPE", "GLOBAL", "DEFAULT", "UND")}


class PciLinkage(unittest.TestCase):
    def setUp(self):
        self.lk = {k: FUNC for k in link.PCI_METHODS}
        self.sdk = {"unix": {}, "genunix": {}}
        for name, owner in link.PROVIDERS.items():
            self.sdk[owner][name] = FUNC
            if name != link.HOLD:
                self.lk[name] = REF

    def test_strict_separate_contracts(self):
        self.assertEqual(len(link._resolve(self.lk, self.sdk, True)), 6)
        with self.assertRaisesRegex(ValueError, link.HOLD):
            link.resolve(self.lk, self.sdk)
        self.lk[link.HOLD] = REF
        self.assertEqual(len(link.resolve(self.lk, self.sdk)), 7)
        with self.assertRaises(ValueError):
            link._resolve(self.lk, self.sdk, True)

    def test_every_other_import_and_method_is_mandatory(self):
        for k in self.lk:
            for bad in (set(), {("0", "0", "FUNC", "WEAK", "DEFAULT", "UND")}):
                with self.subTest(name=k, rows=bad), self.assertRaises(ValueError):
                    link._resolve({**self.lk, k: bad}, self.sdk, True)

    def test_all_seven_providers_remain_mandatory(self):
        for k, owner in link.PROVIDERS.items():
            other = "unix" if owner == "genunix" else "genunix"
            for bad in ({**self.sdk, owner: {**self.sdk[owner], k: set()}},
                        {**self.sdk, other: {**self.sdk[other], k: FUNC}}):
                with self.subTest(name=k), self.assertRaises(ValueError):
                    link._resolve(self.lk, bad, True)

    def test_private_provider_is_forbidden(self):
        for k in ("i_ddi_npe_retire_v2", "i_ddi_npe_dma_free_checked"):
            rows = link.selected(" 2: 000000 0 NOTYPE GLOBAL DEFAULT UND " + k)
            with self.assertRaises(ValueError):
                link._resolve({**self.lk, **rows}, self.sdk, True)

    def test_unknown_manifest_is_rejected_before_readelf(self):
        self.assertEqual(link.TL05, {k: v[1] for k, v in
                                     a01_contracts.STAGE_PAIR_MANIFESTS.items()})
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "manifest"
            p.write_text("changed source")
            for label in ("A0", "A1", "unknown"):
                with self.assertRaisesRegex(ValueError, "manifest"):
                    link.check_tl05(None, None, {}, None, label, p)
