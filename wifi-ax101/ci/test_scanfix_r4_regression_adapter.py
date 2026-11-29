#!/usr/bin/env python3
"""Host regression tests for R4 RX QID semantics and exact RUN107 test archive."""
from __future__ import annotations
import base64, hashlib, io, os, tarfile, unittest
from pathlib import Path
from scanfix_r4_contract import (
    OLD_GUARD_EXPRESSION, OLD_RX_CHECK_BLOCK, OLD_RX_NEGCTRL_MUTANT,
    OLD_RX_NORMALIZATION_MUTANT, OLD_RX_NORMALIZATION_TEST,
    NEW_RX_NEGCTRL_MUTANT, NEW_RX_NORMALIZATION_MUTANT,
    adapt_scan_regression_text, assert_r4_qid_contract, qid_guard_offset,
)

R4_RX_SOURCE = """
raw_qid = pkt->hdr.qid;
unsolicited = ((raw_qid & IWX_RX_QID_UNSOLICITED) != 0);
qid = raw_qid & IWX_RX_QID_QUEUE_MASK;
if ((raw_qid & IWX_RX_QID_RESERVED_MASK) != 0) {
    err = EPROTO;
    break;
}
if (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {
    err = EPROTO;
    break;
}
if (!unsolicited && qid == IWX_DQA_CMD_QUEUE) {
    ring = &sc->txq[qid];
    txdata = &ring->data[idx];
}
switch (code) {
case IWX_DATA_PATH:
    break;
}
if (handled && !unsolicited) {
    err = iwx_cmd_done(sc, qid, idx, code);
}
"""

LEGACY_TEST_FIXTURE = '''
import unittest
def check_rx_contract(rx, tx, ba, c):
    assert "qid = raw_qid & ~IWX_RX_QID_UNSOLICITED;" in rx
    assert "if (qid >= IWX_NUM_TX_QUEUES)" in rx
    assert rx.index("if (qid >= IWX_NUM_TX_QUEUES)") < rx.index("switch (code)")
    assert "if (qid >= IWX_NUM_TX_QUEUES)" in tx
class ScanRegression(unittest.TestCase):
    def test_03_unsolicited_qid_bit_is_normalized(self):
        check_rx_contract(self.rx, self.tx, self.ba, self.c)
        self.assertIn("qid = raw_qid & ~IWX_RX_QID_UNSOLICITED", self.rx)
    def test_04_invalid_qid_never_indexes_txq(self):
        self.assertLess(self.rx.index("if (qid >= IWX_NUM_TX_QUEUES)"),
                        self.rx.index("switch (code)"))
class NegativeControls(unittest.TestCase):
    def test_nc01_raw_qid_mutant_is_caught(self):
        mutant = self.rx.replace("qid = raw_qid & ~IWX_RX_QID_UNSOLICITED;", "qid = raw_qid;", 1)
        with self.assertRaises(AssertionError):
            check_rx_contract(mutant, self.tx, self.ba, self.c)
    def test_nc10_unbounded_rx_qid_is_caught(self):
        mutant = self.rx.replace("if (qid >= IWX_NUM_TX_QUEUES) {", "if (0) {", 1)
        with self.assertRaises(AssertionError):
            check_rx_contract(mutant, self.tx, self.ba, self.c)
if __name__ == "__main__":
    unittest.main()
'''
ARCHIVE_SHA256 = "f108bbabc11e37457a4fc4b2a49308ef69f1aba384d933c916582b6267f342c2"


def authoritative_archive_source() -> str:
    override = os.environ.get("SCANFIX_ARCHIVE_SOURCE")
    if override:
        return Path(override).read_text(encoding="utf-8")
    wifi_root = Path(__file__).resolve().parents[1]
    parts = sorted((wifi_root / "scanfix-archive-parts").glob("*.b64"))
    expected = [f"{i:02d}.b64" for i in range(8)]
    if [part.name for part in parts] != expected:
        raise AssertionError("authoritative scanfix archive parts are incomplete or out of order")
    encoded = "".join(part.read_text(encoding="ascii").strip() for part in parts)
    payload = base64.b64decode(encoded, validate=True)
    digest = hashlib.sha256(payload).hexdigest()
    if digest != ARCHIVE_SHA256:
        raise AssertionError("authoritative scanfix archive SHA-256 mismatch: " + digest)
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as archive:
        matches = [m for m in archive.getmembers()
                   if m.isfile() and m.name.endswith("/tests/scan-regression.py")]
        if len(matches) != 1:
            raise AssertionError("expected one authoritative tests/scan-regression.py in archive")
        stream = archive.extractfile(matches[0])
        if stream is None:
            raise AssertionError("authoritative scan-regression.py could not be read")
        return stream.read().decode("utf-8")


class ContractPositive(unittest.TestCase):
    def test_r4_contract_accepts_current_source_shape(self):
        assert_r4_qid_contract(R4_RX_SOURCE)
        self.assertGreaterEqual(qid_guard_offset(R4_RX_SOURCE), 0)


class ContractNegativeControls(unittest.TestCase):
    def _reject(self, source):
        with self.assertRaises(AssertionError):
            assert_r4_qid_contract(source)

    def test_nc01_missing_raw_capture(self):
        self._reject(R4_RX_SOURCE.replace("raw_qid = pkt->hdr.qid;\n", "", 1))

    def test_nc02_missing_unsolicited_flag(self):
        self._reject(R4_RX_SOURCE.replace(
            "unsolicited = ((raw_qid & IWX_RX_QID_UNSOLICITED) != 0);\n",
            "unsolicited = 0;\n", 1))

    def test_nc03_missing_reserved_guard(self):
        self._reject(R4_RX_SOURCE.replace(
            "if ((raw_qid & IWX_RX_QID_RESERVED_MASK) != 0) {\n    err = EPROTO;\n    break;\n}\n", "", 1))

    def test_nc04_missing_host_guard(self):
        self._reject(R4_RX_SOURCE.replace(
            "if (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {\n    err = EPROTO;\n    break;\n}\n", "", 1))

    def test_nc05_txq_index_before_guard(self):
        self._reject(R4_RX_SOURCE.replace(
            "if (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {",
            "ring = &sc->txq[qid];\nif (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {", 1))

    def test_nc06_completion_not_suppressed(self):
        self._reject(R4_RX_SOURCE.replace(
            "if (handled && !unsolicited) {", "if (handled) {", 1))

    def test_nc07_missing_opcode_dispatch(self):
        self._reject(R4_RX_SOURCE.replace("switch (code) {\n", "", 1))

    def test_nc08_dispatch_before_host_guard(self):
        mutant = R4_RX_SOURCE.replace("switch (code) {\n", "", 1)
        mutant = mutant.replace(
            "if (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {",
            "switch (code) {\nif (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {", 1)
        self._reject(mutant)


class AdapterTests(unittest.TestCase):
    def test_adapter_rewrites_all_rx_anchors_and_preserves_tx_check(self):
        adapted = adapt_scan_regression_text(LEGACY_TEST_FIXTURE)
        for token in ("assert_r4_qid_contract(rx)", "assert_r4_qid_contract(self.rx)",
                      "qid_guard_offset(self.rx)", NEW_RX_NORMALIZATION_MUTANT,
                      NEW_RX_NEGCTRL_MUTANT,
                      'assert "if (qid >= IWX_NUM_TX_QUEUES)" in tx'):
            self.assertIn(token, adapted)
        for anchor in (OLD_RX_CHECK_BLOCK, OLD_RX_NORMALIZATION_TEST,
                       OLD_GUARD_EXPRESSION, OLD_RX_NORMALIZATION_MUTANT,
                       OLD_RX_NEGCTRL_MUTANT):
            self.assertNotIn(anchor, adapted)
        compile(adapted, "scan-regression-adapted.py", "exec")

    def test_nc09_missing_rx_block_rejected(self):
        with self.assertRaises(ValueError):
            adapt_scan_regression_text(LEGACY_TEST_FIXTURE.replace(OLD_RX_CHECK_BLOCK, "", 1))

    def test_nc10_missing_test03_anchor_rejected(self):
        with self.assertRaises(ValueError):
            adapt_scan_regression_text(LEGACY_TEST_FIXTURE.replace(OLD_RX_NORMALIZATION_TEST, "", 1))

    def test_nc11_missing_test04_anchor_rejected(self):
        with self.assertRaises(ValueError):
            adapt_scan_regression_text(LEGACY_TEST_FIXTURE.replace(OLD_GUARD_EXPRESSION, "self.rx.index('bad')", 1))

    def test_nc12_missing_nc10_anchor_rejected(self):
        with self.assertRaises(ValueError):
            adapt_scan_regression_text(LEGACY_TEST_FIXTURE.replace(OLD_RX_NEGCTRL_MUTANT, "", 1))

    def test_nc13_missing_nc01_anchor_rejected(self):
        with self.assertRaises(ValueError):
            adapt_scan_regression_text(LEGACY_TEST_FIXTURE.replace(OLD_RX_NORMALIZATION_MUTANT, "", 1))

    def test_nc14_duplicate_main_guard_rejected(self):
        mutant = LEGACY_TEST_FIXTURE.replace(
            'if __name__ == "__main__":',
            'if __name__ == "__main__":\nif __name__ == "__main__":', 1)
        with self.assertRaises(ValueError):
            adapt_scan_regression_text(mutant)


class ArchiveRegression(unittest.TestCase):
    def test_authoritative_archive_script_adapts_and_compiles(self):
        adapted = adapt_scan_regression_text(authoritative_archive_source())
        for anchor in (OLD_RX_CHECK_BLOCK, OLD_RX_NORMALIZATION_TEST,
                       OLD_GUARD_EXPRESSION, OLD_RX_NORMALIZATION_MUTANT,
                       OLD_RX_NEGCTRL_MUTANT):
            self.assertNotIn(anchor, adapted)
        compile(adapted, "authoritative-scan-regression-adapted.py", "exec")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("SCANFIX_R4_ADAPTER_TESTS=17/17 PASS")
    print("SCANFIX_R4_QID_NEGATIVE_CONTROLS=8/8 PASS")
    print("SCANFIX_R4_ADAPTER_NEGATIVE_CONTROLS=6/6 PASS")
    print("SCANFIX_R4_ARCHIVE_ADAPTATION=PASS")
