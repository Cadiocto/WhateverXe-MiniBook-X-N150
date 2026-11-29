#!/usr/bin/env python3
"""Host-side tests for the R4-aware scan regression adapter and RX QID contract."""
from __future__ import annotations
import unittest
from scanfix_r4_contract import (
    OLD_GUARD_EXPRESSION, OLD_NORMALIZATION_ASSERT, adapt_scan_regression_text,
    assert_r4_qid_contract, qid_guard_offset,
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
if (!unsolicited && qid == IWX_DQA_CMD_QUEUE &&
    iwx_cmd_groupid(code) == IWX_LONG_GROUP) {
    ring = &sc->txq[qid];
    txdata = &ring->data[idx];
}
if (handled && !unsolicited) {
    err = iwx_cmd_done(sc, qid, idx, code);
}
"""
LEGACY_TEST_FIXTURE = """
import unittest
def check_rx_contract(rx, tx, ba, c):
    assert "qid = raw_qid & ~IWX_RX_QID_UNSOLICITED;" in rx
class ScanRegression(unittest.TestCase):
    def test_04_invalid_qid_never_indexes_txq(self):
        self.assertLess(self.rx.index("if (qid >= IWX_NUM_TX_QUEUES)"),
                        self.rx.index("ring = &sc->txq[qid]"))
if __name__ == "__main__":
    unittest.main()
"""


class ContractPositive(unittest.TestCase):
    def test_r4_contract_accepts_current_source_shape(self):
        assert_r4_qid_contract(R4_RX_SOURCE)
        self.assertGreaterEqual(qid_guard_offset(R4_RX_SOURCE), 0)


class ContractNegativeControls(unittest.TestCase):
    def test_nc01_missing_raw_qid_capture_rejected(self):
        self._reject(R4_RX_SOURCE.replace("raw_qid = pkt->hdr.qid;\n", "", 1))
    def test_nc02_missing_unsolicited_flag_rejected(self):
        self._reject(R4_RX_SOURCE.replace(
            "unsolicited = ((raw_qid & IWX_RX_QID_UNSOLICITED) != 0);\n",
            "unsolicited = 0;\n", 1))
    def test_nc03_missing_reserved_bit_guard_rejected(self):
        self._reject(R4_RX_SOURCE.replace(
            "if ((raw_qid & IWX_RX_QID_RESERVED_MASK) != 0) {\n    err = EPROTO;\n    break;\n}\n", "", 1))
    def test_nc04_missing_host_queue_guard_rejected(self):
        self._reject(R4_RX_SOURCE.replace(
            "if (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {\n    err = EPROTO;\n    break;\n}\n", "", 1))
    def test_nc05_txq_index_before_guard_rejected(self):
        self._reject(R4_RX_SOURCE.replace(
            "if (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {",
            "ring = &sc->txq[qid];\nif (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {", 1))
    def test_nc06_unsolicited_completion_not_suppressed(self):
        self._reject(R4_RX_SOURCE.replace(
            "if (handled && !unsolicited) {", "if (handled) {", 1))
    @staticmethod
    def _reject(source):
        with unittest.TestCase().assertRaises(AssertionError):
            assert_r4_qid_contract(source)


class AdapterTests(unittest.TestCase):
    def test_adapter_rewrites_both_legacy_assertions(self):
        adapted = adapt_scan_regression_text(LEGACY_TEST_FIXTURE)
        self.assertIn("assert_r4_qid_contract(rx)", adapted)
        self.assertIn("qid_guard_offset(self.rx)", adapted)
        self.assertIn("from scanfix_r4_contract import", adapted)
        self.assertNotIn(OLD_NORMALIZATION_ASSERT, adapted)
        self.assertNotIn(OLD_GUARD_EXPRESSION, adapted)
    def test_nc07_missing_normalization_anchor_rejected(self):
        mutant = LEGACY_TEST_FIXTURE.replace(OLD_NORMALIZATION_ASSERT, "", 1)
        with self.assertRaises(ValueError):
            adapt_scan_regression_text(mutant)
    def test_nc08_duplicate_guard_anchor_rejected(self):
        mutant = LEGACY_TEST_FIXTURE.replace(
            OLD_GUARD_EXPRESSION, OLD_GUARD_EXPRESSION + "\n        " + OLD_GUARD_EXPRESSION, 1)
        with self.assertRaises(ValueError):
            adapt_scan_regression_text(mutant)


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("SCANFIX_R4_ADAPTER_TESTS=10/10 PASS")
    print("SCANFIX_R4_QID_NEGATIVE_CONTROLS=6/6 PASS")
    print("SCANFIX_R4_ADAPTER_NEGATIVE_CONTROLS=2/2 PASS")
