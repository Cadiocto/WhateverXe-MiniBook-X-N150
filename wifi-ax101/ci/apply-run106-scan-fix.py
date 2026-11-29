#!/usr/bin/env python3
"""Fail-closed RUN106 scan source repair for the exact R5 + RUN87 tree."""
from __future__ import annotations
import argparse
from pathlib import Path

GLUE_INCLUDE_OLD = '#include <sys/atomic.h>\n'
GLUE_INCLUDE_NEW = GLUE_INCLUDE_OLD + '#include "iwx_scan_wait.h"\n'
GLUE_OLD = '''\tstart = ic->ic_scan_count;
\tfor (i = 0; i < 100 && ic->ic_scan_count == start &&
\t    ic->ic_state <= IEEE80211_S_SCAN &&
\t    (ifp->if_flags & IFF_RUNNING); i++)
\t\t(void) tsleep_nsec(&ic->ic_scan_count, 0, "iwxscan",
\t\t    MSEC_TO_NSEC(100));
\t*cnt = iwm_il_nodes(sc, n, max);
'''
GLUE_NEW = '''\tif (!(ifp->if_flags & IFF_RUNNING))
\t\treturn (ENETDOWN);

\t/*
\t * The scan-request command ACK is not scan completion.  Wait for the
\t * net80211 completion counter, or for selection of a BSS (AUTH/ASSOC/RUN).
\t * A stop/recovery or a return to INIT is an interrupted scan, not an
\t * empty successful scan.  Keep the existing bounded 10-second wait.
\t */
\tstart = ic->ic_scan_count;
\tfor (i = 0; i < 100; i++) {
\t\tenum iwx_scan_wait_decision decision;

\t\tdecision = iwx_scan_wait_classify(start, ic->ic_scan_count,
\t\t    ic->ic_state, IEEE80211_S_INIT, IEEE80211_S_SCAN,
\t\t    (ifp->if_flags & IFF_RUNNING) != 0);
\t\tif (decision != IWX_SCAN_WAIT_PENDING)
\t\t\tbreak;
\t\terr = tsleep_nsec(&ic->ic_scan_count, 0, "iwxscan",
\t\t    MSEC_TO_NSEC(100));
\t\tif (err != 0 && err != EWOULDBLOCK)
\t\t\treturn (err);
\t}

\t{
\t\tenum iwx_scan_wait_decision decision;

\t\tdecision = iwx_scan_wait_classify(start, ic->ic_scan_count,
\t\t    ic->ic_state, IEEE80211_S_INIT, IEEE80211_S_SCAN,
\t\t    (ifp->if_flags & IFF_RUNNING) != 0);
\t\tswitch (decision) {
\t\tcase IWX_SCAN_WAIT_COMPLETED:
\t\tcase IWX_SCAN_WAIT_STATE_ADVANCED:
\t\t\tbreak;
\t\tcase IWX_SCAN_WAIT_ABORTED:
\t\t\treturn ((ifp->if_flags & IFF_RUNNING) ? ECANCELED :
\t\t\t    ENETDOWN);
\t\tcase IWX_SCAN_WAIT_PENDING:
\t\t\treturn (ETIMEDOUT);
\t\t}
\t}

\t*cnt = iwm_il_nodes(sc, n, max);
'''

GENERATED_OLD = '''\terr = iwx_initiate_scan(sc, 0);
\tif (err) {
\t\tprintf("%s: could not initiate scan\\n", DEVNAME(sc));
\t\treturn err;
\t}

\t/*
\t * The current mode might have been fixed during association.
\t * Ensure all channels get scanned.
\t */
\tif (IFM_MODE(ic->ic_media.ifm_cur->ifm_media) == IFM_AUTO)
\t\tieee80211_setmode(ic, IEEE80211_MODE_AUTO);

\tsc->sc_flags |= IWX_FLAG_SCANNING;
'''
GENERATED_NEW = '''\t/*
\t * iwx_send_cmd() waits for command ACK with giant released.  A fast
\t * firmware scan-complete notification can therefore arrive before the
\t * command call returns.  Arm SCANNING first so iwx_endscan() does not
\t * discard that completion.
\t */
\tsc->sc_flags |= IWX_FLAG_SCANNING;
\terr = iwx_initiate_scan(sc, 0);
\tif (err) {
\t\tsc->sc_flags &= ~IWX_FLAG_SCANNING;
\t\tprintf("%s: could not initiate scan\\n", DEVNAME(sc));
\t\treturn err;
\t}

\t/*
\t * The current mode might have been fixed during association.
\t * Ensure all channels get scanned.
\t */
\tif (IFM_MODE(ic->ic_media.ifm_cur->ifm_media) == IFM_AUTO)
\t\tieee80211_setmode(ic, IEEE80211_MODE_AUTO);
'''

def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)

def transform_glue(text: str) -> str:
    text = replace_once(text, GLUE_INCLUDE_OLD, GLUE_INCLUDE_NEW, "iwx_glue.c scan-wait include")
    start = text.find("int\niwm_il_scan(void *arg")
    end = text.find("\n/* MAC_PROP_WL_ESSID", start + 1)
    if start < 0 or end < 0:
        raise SystemExit("iwx_glue.c: iwm_il_scan() boundaries missing")
    body = text[start:end]
    return text[:start] + replace_once(body, GLUE_OLD, GLUE_NEW, "iwm_il_scan() waiter") + text[end:]

def transform_generated(text: str) -> str:
    start = text.find("int\niwx_scan(struct iwx_softc *sc)\n{")
    end = text.find("\nint\niwx_bgscan(struct ieee80211com *ic)\n{", start + 1)
    if start < 0 or end < 0:
        raise SystemExit("generated source: iwx_scan() function boundaries missing")
    body = replace_once(text[start:end], GENERATED_OLD, GENERATED_NEW, "generated iwx_scan()")
    arm = "sc->sc_flags |= IWX_FLAG_SCANNING;"
    request = "err = iwx_initiate_scan(sc, 0);"
    clear = "sc->sc_flags &= ~IWX_FLAG_SCANNING;"
    if body.count(arm) != 1 or body.count(request) != 1 or body.count(clear) != 1:
        raise SystemExit("generated iwx_scan(): expected one arm, request, and error clear")
    if not (body.index(arm) < body.index(request) < body.index(clear)):
        raise SystemExit("generated iwx_scan(): scan flag ordering contract failed")
    return text[:start] + body + text[end:]

def self_test() -> None:
    gf = "#include <sys/atomic.h>\nint\niwm_il_scan(void *arg)\n{\n" + GLUE_OLD + "}\n/* MAC_PROP_WL_ESSID */\n"
    assert GLUE_NEW in transform_glue(gf)
    cf = "int\niwx_scan(struct iwx_softc *sc)\n{\n" + GENERATED_OLD + "}\n\nint\niwx_bgscan(struct ieee80211com *ic)\n{\n}\n"
    assert GENERATED_NEW in transform_generated(cf)
    for mutant in (gf.replace(GLUE_OLD, "", 1), gf.replace(GLUE_OLD, GLUE_OLD + GLUE_OLD, 1)):
        try: transform_glue(mutant)
        except SystemExit: pass
        else: raise AssertionError("glue exact-count negative control escaped")
    for mutant in (cf.replace(GENERATED_OLD, "", 1), cf.replace(GENERATED_OLD, GENERATED_OLD + GENERATED_OLD, 1)):
        try: transform_generated(mutant)
        except SystemExit: pass
        else: raise AssertionError("generated exact-count negative control escaped")
    print("RUN106_TRANSFORM_SELFTEST=PASS")
    print("RUN106_TRANSFORM_NEGATIVE_CONTROLS=4/4 CAUGHT")

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-root", type=Path)
    ap.add_argument("--wait-header", type=Path)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: self_test()
    if args.source_root is None:
        if args.self_test: return 0
        ap.error("--source-root is required unless --self-test is used alone")
    if args.wait_header is None: ap.error("--wait-header is required with --source-root")
    root = args.source_root.resolve() / "src/ports/wifi/iwx"
    glue_path = root.parent / "iwx/iwx_glue.c"
    generated_path = root / "build/if_iwx_illumos.c"
    header_path = root / "iwx_scan_wait.h"
    for path in (glue_path, generated_path, args.wait_header):
        if not path.is_file(): raise SystemExit("required RUN106 source input missing: " + str(path))
    header = args.wait_header.read_bytes()
    if b"iwx_scan_wait_classify" not in header or b"IWX_SCAN_WAIT_ABORTED" not in header:
        raise SystemExit("scan-wait header is missing required production classifier")
    glue_original = glue_path.read_text(encoding="utf-8")
    generated_original = generated_path.read_text(encoding="utf-8")
    glue_updated = transform_glue(glue_original)
    generated_updated = transform_generated(generated_original)
    if glue_updated == glue_original or generated_updated == generated_original:
        raise SystemExit("RUN106 transformation unexpectedly made no source change")
    glue_path.write_text(glue_updated, encoding="utf-8")
    generated_path.write_text(generated_updated, encoding="utf-8")
    header_path.write_bytes(header)
    if header_path.read_bytes() != header: raise SystemExit("scan-wait header copy verification failed")
    print("RUN106_GLUE_WAITER_FIX=PASS")
    print("RUN106_GENERATED_SCAN_FLAG_FIX=PASS")
    print("RUN106_SCAN_WAIT_HEADER_COPY=PASS")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
