#!/usr/bin/env python3
"""Semantic RX queue-ID contract checks for the RUN153 R4 source shape."""
from __future__ import annotations
OLD_NORMALIZATION_ASSERT = 'assert "qid = raw_qid & ~IWX_RX_QID_UNSOLICITED;" in rx'
OLD_GUARD_EXPRESSION = 'self.rx.index("if (qid >= IWX_NUM_TX_QUEUES)")'
MAIN_GUARD = 'if __name__ == "__main__":'
_QID_NORMALIZATIONS = ("qid = raw_qid & ~IWX_RX_QID_UNSOLICITED;", "qid = raw_qid & IWX_RX_QID_QUEUE_MASK;")
_RAW_CAPTURE = "raw_qid = pkt->hdr.qid;"
_UNSOLICITED_FLAG = "unsolicited = ((raw_qid & IWX_RX_QID_UNSOLICITED) != 0);"
_RESERVED_GUARD = "if ((raw_qid & IWX_RX_QID_RESERVED_MASK) != 0)"
_HOST_QID_GUARD = "if (!unsolicited && qid >= IWX_NUM_TX_QUEUES)"
_TXQ_INDEX = "ring = &sc->txq[qid]"
_COMPLETION_GUARD = "if (handled && !unsolicited)"


def assert_r4_qid_contract(source: str) -> None:
    """Require the R4 raw/unsolicited/reserved/host-queue contract in order."""
    normalization = [token for token in _QID_NORMALIZATIONS if token in source]
    if len(normalization) != 1:
        raise AssertionError("RX qid must use exactly one approved normalization")
    required = (
        (_RAW_CAPTURE, "raw queue ID capture"),
        (_UNSOLICITED_FLAG, "unsolicited flag extraction"),
        (_RESERVED_GUARD, "reserved-bit rejection"),
        (_HOST_QID_GUARD, "host TX queue bound check"),
        (_TXQ_INDEX, "TX ring indexing site"),
        (_COMPLETION_GUARD, "unsolicited command-completion suppression"),
    )
    positions = {}
    for token, label in required:
        pos = source.find(token)
        if pos < 0:
            raise AssertionError("missing RX qid contract element: " + label)
        positions[label] = pos
    qid_pos = source.find(normalization[0])
    ordered = (
        positions["raw queue ID capture"]
        < positions["unsolicited flag extraction"]
        < qid_pos
        < positions["reserved-bit rejection"]
        < positions["host TX queue bound check"]
        < positions["TX ring indexing site"]
    )
    if not ordered:
        raise AssertionError("RX qid guards must precede TX ring indexing")
    if positions["unsolicited command-completion suppression"] < positions["TX ring indexing site"]:
        raise AssertionError("command completion gate must remain in the RX handler")


def qid_guard_offset(source: str) -> int:
    """Return the R4 host-queue guard offset after validating the full contract."""
    assert_r4_qid_contract(source)
    return source.index(_HOST_QID_GUARD)


def adapt_scan_regression_text(source: str) -> str:
    """Replace two obsolete literal assertions with the R4 semantic contract."""
    if source.count(OLD_NORMALIZATION_ASSERT) != 1:
        raise ValueError("expected exactly one legacy qid-normalization assertion")
    if source.count(OLD_GUARD_EXPRESSION) != 1:
        raise ValueError("expected exactly one legacy host-qid guard expression")
    if source.count(MAIN_GUARD) != 1:
        raise ValueError("expected exactly one unittest main guard")
    source = source.replace(OLD_NORMALIZATION_ASSERT, "assert_r4_qid_contract(rx)", 1)
    source = source.replace(OLD_GUARD_EXPRESSION, "qid_guard_offset(self.rx)", 1)
    import_line = "from scanfix_r4_contract import assert_r4_qid_contract, qid_guard_offset\n\n"
    source = source.replace(MAIN_GUARD, import_line + MAIN_GUARD, 1)
    if OLD_NORMALIZATION_ASSERT in source or OLD_GUARD_EXPRESSION in source:
        raise ValueError("legacy qid assertion survived R4 adaptation")
    return source
