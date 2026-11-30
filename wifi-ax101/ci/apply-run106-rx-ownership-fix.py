#!/usr/bin/env python3
"""Apply the exact RUN106 IWX RX ownership predicate correction.

This transform runs only after the pinned Solnix + R5 patch stack has been
replayed into src/ports/wifi/iwx/build/if_iwx_illumos.c. The subsequent
gen-illumos-src.sh --update records the change in the canonical
patches/if_iwx.illumos.patch; the generated C file is never the sole source
of the fix.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

RELATIVE_SOURCE = Path("src/ports/wifi/iwx/build/if_iwx_illumos.c")
BAD_GUARD = "if (data->m != data->m_hold || data->m_hold != m0) {"
GOOD_GUARD = (
    "if (data->m == NULL || data->m_hold == NULL ||\n"
    "\t\t\t    data->m == data->m_hold || data->m_hold != m0 ||\n"
    "\t\t\t    data->map == NULL || !data->map->dm_bound) {"
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("RUN106 RX OWNERSHIP FIX BLOCKED: " + message)


def extract_function(text: str, name: str) -> str:
    pattern = re.compile(
        r"(?m)^(?:static\s+)?(?:[A-Za-z_][A-Za-z0-9_ \*]*?)\s+"
        + re.escape(name)
        + r"\s*\([^;]*?\)\s*\{"
    )
    matches = list(pattern.finditer(text))
    require(len(matches) == 1, f"expected one {name} definition, found {len(matches)}")
    match = matches[0]
    brace = text.find("{", match.start())
    depth = 0
    for pos in range(brace, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return text[match.start():pos + 1]
    raise SystemExit("RUN106 RX OWNERSHIP FIX BLOCKED: unterminated " + name)


def transform(text: str) -> str:
    body = extract_function(text, "iwx_rx_pkt")
    require(body.count(BAD_GUARD) == 1,
            "the exact known-bad ownership guard must occur once")
    require(GOOD_GUARD not in body,
            "corrected guard is already present; refusing a second transform")

    refill = body.find("err = iwx_rx_addbuf(sc, IWX_RBUF_SIZE, sc->rxq.cur);")
    require(refill >= 0, "iwx_rx_pkt no longer contains the expected refill call")
    error_branch = body.find("if (err != 0) {", refill)
    require(error_branch > refill, "refill error branch is missing")
    branch_open = body.find("{", error_branch)
    depth = 0
    branch_end = -1
    for pos in range(branch_open, len(body)):
        if body[pos] == "{":
            depth += 1
        elif body[pos] == "}":
            depth -= 1
            if depth == 0:
                branch_end = pos + 1
                break
    require(branch_end > branch_open, "refill error branch terminator is missing")
    guard_pos = body.find(BAD_GUARD, branch_end)
    require(guard_pos > branch_end and guard_pos - branch_end < 160,
            "ownership guard is not immediately after the refill error branch")

    fixed_body = body.replace(BAD_GUARD, GOOD_GUARD, 1)
    require(fixed_body.count(GOOD_GUARD) == 1 and BAD_GUARD not in fixed_body,
            "replacement did not produce exactly one corrected guard")
    clear = fixed_body.find("data->m_hold = NULL;", guard_pos)
    require(clear > guard_pos, "parser ownership transfer is missing or precedes the guard")
    require(fixed_body.count("data->m_hold = NULL;") >= 1,
            "parser ownership transfer was removed")
    return text.replace(body, fixed_body, 1)


def self_test() -> None:
    synthetic = """int
iwx_rx_pkt(struct iwx_softc *sc, struct iwx_rx_data *data, struct mbuf_list *ml)
{
\tint err = 0;
\terr = iwx_rx_addbuf(sc, IWX_RBUF_SIZE, sc->rxq.cur);
\tif (err != 0) {
\t\tbreak;
\t}
\tif (data->m != data->m_hold || data->m_hold != m0) {
\t\terr = EPROTO;
\t\tbreak;
\t}
\tdata->m_hold = NULL;
}
void
iwx_notif_intr(struct iwx_softc *sc)
{
}
"""
    transformed = transform(synthetic)
    require(BAD_GUARD not in transformed and GOOD_GUARD in transformed,
            "self-test transform did not replace the exact bad predicate")
    try:
        transform(transformed)
    except SystemExit as exc:
        require("known-bad ownership guard" in str(exc) or "already present" in str(exc),
                "idempotency negative control failed unexpectedly")
    else:
        raise SystemExit("RUN106 RX OWNERSHIP FIX BLOCKED: repeated-transform control escaped")
    print("RX_OWNERSHIP_TRANSFORM_SELF_TEST=PASS")
    print("RX_OWNERSHIP_TRANSFORM_REPEAT_NEGATIVE_CONTROL=CAUGHT")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    if args.source_root is None:
        return 0
    source = args.source_root.resolve() / RELATIVE_SOURCE
    require(source.is_file(), "generated IWX source is missing: " + str(source))
    updated = transform(source.read_text())
    source.write_text(updated)
    print("RX_OWNERSHIP_FIX=APPLIED")
    print("RX_OWNERSHIP_SOURCE=" + str(source))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print("RUN106 RX OWNERSHIP FIX BLOCKED: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
