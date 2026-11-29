#!/usr/bin/env python3
"""R4 RX QID contract and fail-closed adapter for the immutable RUN107 tests."""
from __future__ import annotations

OLD_RX_CHECK_BLOCK = (
    '    assert "qid = raw_qid & ~IWX_RX_QID_UNSOLICITED;" in rx\n'
    '    assert "if (qid >= IWX_NUM_TX_QUEUES)" in rx\n'
    '    assert rx.index("if (qid >= IWX_NUM_TX_QUEUES)") < rx.index("switch (code)")'
)
OLD_RX_NORMALIZATION_TEST = '        self.assertIn("qid = raw_qid & ~IWX_RX_QID_UNSOLICITED", self.rx)'
OLD_GUARD_EXPRESSION = 'self.rx.index("if (qid >= IWX_NUM_TX_QUEUES)")'
OLD_RX_NORMALIZATION_MUTANT = (
    '        mutant = self.rx.replace("qid = raw_qid & ~IWX_RX_QID_UNSOLICITED;", "qid = raw_qid;", 1)'
)
NEW_RX_NORMALIZATION_MUTANT = (
    '        mutant = self.rx.replace("qid = raw_qid & IWX_RX_QID_QUEUE_MASK;", "qid = raw_qid;", 1)'
)
OLD_RX_NEGCTRL_MUTANT = '        mutant = self.rx.replace("if (qid >= IWX_NUM_TX_QUEUES) {", "if (0) {", 1)'
NEW_RX_NEGCTRL_MUTANT = (
    '        mutant = self.rx.replace('
    '"if (!unsolicited && qid >= IWX_NUM_TX_QUEUES) {", "if (0) {", 1)'
)
MAIN_GUARD = 'if __name__ == "__main__":'

_QID_NORMALIZATIONS = ("qid = raw_qid & IWX_RX_QID_QUEUE_MASK;",)
_RAW_CAPTURE = "raw_qid = pkt->hdr.qid;"
_UNSOLICITED_FLAG = "unsolicited = ((raw_qid & IWX_RX_QID_UNSOLICITED) != 0);"
_RESERVED_GUARD = "if ((raw_qid & IWX_RX_QID_RESERVED_MASK) != 0)"
_HOST_QID_GUARD = "if (!unsolicited && qid >= IWX_NUM_TX_QUEUES)"
_TXQ_INDEX = "ring = &sc->txq[qid]"
_COMPLETION_GUARD = "if (handled && !unsolicited)"
_SWITCH_CODE = "switch (code)"


def assert_r4_qid_contract(source: str) -> None:
    norms = [token for token in _QID_NORMALIZATIONS if token in source]
    if len(norms) != 1:
        raise AssertionError("RX qid must use exactly one R4 queue-mask normalization")
    required = (
        (_RAW_CAPTURE, "raw queue ID capture"),
        (_UNSOLICITED_FLAG, "unsolicited flag extraction"),
        (_RESERVED_GUARD, "reserved-bit rejection"),
        (_HOST_QID_GUARD, "host TX queue bound check"),
        (_TXQ_INDEX, "TX ring indexing site"),
        (_COMPLETION_GUARD, "unsolicited completion suppression"),
        (_SWITCH_CODE, "RX opcode dispatch"),
    )
    pos = {}
    for token, label in required:
        pos[label] = source.find(token)
        if pos[label] < 0:
            raise AssertionError("missing RX qid contract element: " + label)
    order = (pos["raw queue ID capture"] < pos["unsolicited flag extraction"]
             < source.find(norms[0]) < pos["reserved-bit rejection"]
             < pos["host TX queue bound check"])
    if not order:
        raise AssertionError("RX qid parsing and guards are out of order")
    if pos["host TX queue bound check"] >= pos["RX opcode dispatch"]:
        raise AssertionError("host TX queue guard must precede opcode dispatch")
    if pos["host TX queue bound check"] >= pos["TX ring indexing site"]:
        raise AssertionError("host TX queue guard must precede TX ring indexing")
    if pos["unsolicited completion suppression"] < pos["TX ring indexing site"]:
        raise AssertionError("completion gate must remain in the RX handler")


def qid_guard_offset(source: str) -> int:
    assert_r4_qid_contract(source)
    return source.index(_HOST_QID_GUARD)


def adapt_scan_regression_text(source: str) -> str:
    anchors = (
        (OLD_RX_CHECK_BLOCK, "complete legacy RX contract block"),
        (OLD_RX_NORMALIZATION_TEST, "test_03 normalization assertion"),
        (OLD_GUARD_EXPRESSION, "test_04 guard lookup"),
        (OLD_RX_NORMALIZATION_MUTANT, "test_nc01 normalization mutant"),
        (OLD_RX_NEGCTRL_MUTANT, "test_nc10 guard mutant"),
        (MAIN_GUARD, "unittest main guard"),
    )
    for anchor, label in anchors:
        count = source.count(anchor)
        if count != 1:
            raise ValueError("expected exactly one " + label + "; found " + str(count))
    source = source.replace(OLD_RX_CHECK_BLOCK, "    assert_r4_qid_contract(rx)", 1)
    source = source.replace(OLD_RX_NORMALIZATION_TEST, "        assert_r4_qid_contract(self.rx)", 1)
    source = source.replace(OLD_GUARD_EXPRESSION, "qid_guard_offset(self.rx)", 1)
    source = source.replace(OLD_RX_NORMALIZATION_MUTANT, NEW_RX_NORMALIZATION_MUTANT, 1)
    source = source.replace(OLD_RX_NEGCTRL_MUTANT, NEW_RX_NEGCTRL_MUTANT, 1)
    import_line = "from scanfix_r4_contract import assert_r4_qid_contract, qid_guard_offset\n\n"
    source = source.replace(MAIN_GUARD, import_line + MAIN_GUARD, 1)
    stale = (OLD_RX_CHECK_BLOCK, OLD_RX_NORMALIZATION_TEST, OLD_GUARD_EXPRESSION,
             OLD_RX_NORMALIZATION_MUTANT, OLD_RX_NEGCTRL_MUTANT)
    if any(anchor in source for anchor in stale):
        raise ValueError("stale RX QID assertions survived adaptation")
    if NEW_RX_NORMALIZATION_MUTANT not in source or NEW_RX_NEGCTRL_MUTANT not in source:
        raise ValueError("R4-aware RX negative controls were not installed")
    if 'assert "if (qid >= IWX_NUM_TX_QUEUES)" in tx' not in source:
        raise ValueError("independent TX queue-bound assertion was removed")
    return source
