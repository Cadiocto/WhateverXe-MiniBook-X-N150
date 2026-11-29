#!/usr/bin/env python3
"""Deterministic source-contract and negative-control tests for RUN106 scan fixes."""
from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import tempfile


def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit("FAIL: " + message)
    print("PASS: " + message)


def between(text: str, start: str, end: str) -> str:
    a = text.index(start)
    b = text.index(end, a)
    return text[a:b]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-root", required=True, type=pathlib.Path)
    ap.add_argument("--model", required=True, type=pathlib.Path)
    args = ap.parse_args()

    root = args.source_root.resolve()
    glue = (root / "src/ports/wifi/iwx/iwx_glue.c").read_text()
    generated = (root / "src/ports/wifi/iwx/build/if_iwx_illumos.c").read_text()
    header = (root / "src/ports/wifi/iwx/iwx_scan_wait.h").read_text()

    require('#include "iwx_scan_wait.h"' in glue,
            "production glue includes the shared scan-wait classifier")
    scan_wait = between(glue, "iwm_il_scan(void *arg", "/* MAC_PROP_WL_ESSID")
    require("iwx_scan_wait_classify" in scan_wait,
            "WL_SCAN waiter uses the production classifier")
    require("err = tsleep_nsec" in scan_wait and "err != EWOULDBLOCK" in scan_wait,
            "non-timeout sleep interruption is propagated")
    require("return (ETIMEDOUT);" in scan_wait,
            "missing scan completion returns ETIMEDOUT")
    require("ECANCELED" in scan_wait and "ENETDOWN" in scan_wait,
            "stop/recovery does not become empty-success")
    require("case IWX_SCAN_WAIT_COMPLETED:" in scan_wait and
            "case IWX_SCAN_WAIT_STATE_ADVANCED:" in scan_wait,
            "completed-empty and selected-BSS paths remain successful")
    require("IWX_SCAN_WAIT_COMPLETED" in header and
            "IWX_SCAN_WAIT_ABORTED" in header,
            "classifier separates completion from abort")

    scan = between(generated, "\niwx_scan(struct iwx_softc *sc)\n{",
                   "\niwx_bgscan(struct ieee80211com *ic)\n{")
    arm = scan.index("sc->sc_flags |= IWX_FLAG_SCANNING;")
    request = scan.index("err = iwx_initiate_scan(sc, 0);")
    clear = scan.index("sc->sc_flags &= ~IWX_FLAG_SCANNING;")
    require(arm < request < clear,
            "SCANNING is armed before the command and cleared on command error")
    require("case IWX_SCAN_COMPLETE_UMAC:" in generated and
            "case IWX_SCAN_ITERATION_COMPLETE_UMAC:" in generated and
            "iwx_endscan(sc);" in generated,
            "both UMAC completion notifications dispatch to endscan")

    rx_pkt = between(generated, "\niwx_rx_pkt(struct iwx_softc *sc",
                     "\nvoid\niwx_notif_intr(struct iwx_softc *sc)")
    rx_mpdu = between(generated, "\niwx_rx_mpdu_mq(struct iwx_softc *sc",
                      "\nvoid\niwx_clear_tx_desc(struct iwx_softc *sc")
    require("BUS_DMASYNC_POSTREAD" in rx_pkt and "iwx_rx_pkt_valid(pkt)" in rx_pkt,
            "RX ring keeps POSTREAD sync and descriptor validity checks")
    require("len < minsz || len > (IWX_RBUF_SIZE - offset)" in rx_pkt,
            "notification and MPDU packet lengths remain bounded")
    require("iwx_rx_addbuf(sc, IWX_RBUF_SIZE, sc->rxq.cur)" in rx_pkt and
            "data->m_hold = NULL" in rx_pkt,
            "RX replacement ownership is checked before parser ownership transfer")
    require("case IWX_REPLY_RX_MPDU_CMD:" in rx_pkt and
            "iwx_rx_mpdu_mq(sc" in rx_pkt,
            "MPDU data dispatch stays separate from scan notifications")
    require("IWX_RX_MPDU_RES_STATUS_CRC_OK" in rx_mpdu and
            "IWX_RX_MPDU_RES_STATUS_OVERRUN_OK" in rx_mpdu,
            "MPDU parser retains CRC and overrun validation")
    require("len > maxlen - desc_size" in rx_mpdu and
            "iwx_m_set_window" in rx_mpdu and "iwx_m_shift_right" in rx_mpdu,
            "MPDU length, mbuf window and PAD bounds remain enforced")
    require("iwx_rx_frame(sc, m" in rx_mpdu and
            "ieee80211_inputm" in generated,
            "validated MPDU path still reaches net80211 input")

    with tempfile.TemporaryDirectory(prefix="run106-scan-model-") as td:
        exe = pathlib.Path(td) / "scan-model"
        cc = os.environ.get("CC", "cc")
        subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-I",
                        str(root / "src/ports/wifi/iwx"),
                        str(args.model.resolve()), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)

    # Mutant 1 restores the old unconditional-success contract.
    def waiter_contract(body: str) -> bool:
        return ("iwx_scan_wait_classify" in body and
                "return (ETIMEDOUT);" in body and
                "ECANCELED" in body and "ENETDOWN" in body and
                "case IWX_SCAN_WAIT_COMPLETED:" in body)

    mutant_wait = scan_wait.replace("return (ETIMEDOUT);", "return (0);")
    mutant_wait = mutant_wait.replace("ECANCELED", "0 /* unconditional success */")
    mutant_wait = mutant_wait.replace("ENETDOWN", "0 /* unconditional success */")
    require(waiter_contract(scan_wait) and not waiter_contract(mutant_wait),
            "negative control rejects the old unconditional-success waiter")

    # Mutant 2 moves the IWX_FLAG_SCANNING arm after initiate_scan().
    def flag_order_contract(body: str) -> bool:
        return body.index("sc->sc_flags |= IWX_FLAG_SCANNING;") < body.index(
            "err = iwx_initiate_scan(sc, 0);")

    mutant_scan = scan.replace("sc->sc_flags |= IWX_FLAG_SCANNING;", "", 1)
    mutant_scan = mutant_scan.replace(
        "err = iwx_initiate_scan(sc, 0);",
        "err = iwx_initiate_scan(sc, 0);\n\tsc->sc_flags |= IWX_FLAG_SCANNING;", 1)
    require(flag_order_contract(scan) and not flag_order_contract(mutant_scan),
            "negative control rejects the old flag-after-command ordering")

    print("NEGATIVE_CONTROL_OLD_WAIT=CAUGHT")
    print("NEGATIVE_CONTROL_OLD_FLAG_ORDER=CAUGHT")
    print("RX_PIPELINE_GUARDS=PASS")
    print("RUN106_SCAN_CONTRACT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
