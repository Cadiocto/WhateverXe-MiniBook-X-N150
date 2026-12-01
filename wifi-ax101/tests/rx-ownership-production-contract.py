#!/usr/bin/env python3
"""Compile and execute the exact RX ownership predicate extracted from IWX C.

The guard under test is read from iwx_rx_pkt() after the real R5/scan patch
replay. It is not copied into a standalone model. Source contracts also check
the replacement, failure rollback, DMA quiesce, and teardown ordering.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
import sys


def require(ok: bool, message: str) -> None:
    if not ok:
        raise AssertionError(message)


def extract_function(text: str, name: str) -> str:
    pat = re.compile(
        r"(?m)^(?:static\s+)?(?:[A-Za-z_][A-Za-z0-9_ \*]*?)\s+"
        + re.escape(name)
        + r"\s*\([^;]*?\)\s*\{"
    )
    matches = list(pat.finditer(text))
    require(len(matches) == 1, f"expected one {name} definition, got {len(matches)}")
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
    raise AssertionError(f"unterminated function {name}")


def extract_guard_expression(rx_pkt: str) -> str:
    refill = rx_pkt.find("err = iwx_rx_addbuf(sc, IWX_RBUF_SIZE, sc->rxq.cur);")
    require(refill >= 0, "iwx_rx_pkt does not call iwx_rx_addbuf")
    err_if = rx_pkt.find("if (err != 0) {", refill)
    require(err_if > refill, "iwx_rx_addbuf error branch is missing")
    open_brace = rx_pkt.find("{", err_if)
    depth = 0
    end = -1
    for pos in range(open_brace, len(rx_pkt)):
        if rx_pkt[pos] == "{":
            depth += 1
        elif rx_pkt[pos] == "}":
            depth -= 1
            if depth == 0:
                end = pos + 1
                break
    require(end > open_brace, "cannot locate end of refill error branch")
    if_if = rx_pkt.find("if (", end)
    require(if_if > end and if_if - end < 160,
            "ownership guard is not immediately after successful replacement")
    paren = rx_pkt.find("(", if_if)
    depth = 0
    close = -1
    for pos in range(paren, len(rx_pkt)):
        if rx_pkt[pos] == "(":
            depth += 1
        elif rx_pkt[pos] == ")":
            depth -= 1
            if depth == 0:
                close = pos
                break
    require(close > paren, "cannot parse ownership guard condition")
    return rx_pkt[paren + 1:close].strip()


def normalized(expr: str) -> str:
    return " ".join(expr.split())


def compile_and_run(expr: str, cc: str, temp: Path, label: str) -> subprocess.CompletedProcess:
    source = temp / (label + ".c")
    binary = temp / label
    c = r'''#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
struct fake_dma_map { int dm_bound; };
struct fake_rx_data { void *m; void *m_hold; struct fake_dma_map *map; };
static int reject_owner(const struct fake_rx_data *data, const void *m0)
{
    if (EXPR) return 1;
    return 0;
}
#define MUST(expr, label) do { if (!(expr)) { \
    fprintf(stderr, "FAIL: %s\n", label); return 1; } } while (0)
int main(void)
{
    int a = 1, b = 2, c = 3;
    struct fake_dma_map bound = { 1 }, unbound = { 0 };
    struct fake_rx_data s;
    /* A=old parser buffer; B=new map/descriptor buffer. */
    s.m = &b; s.m_hold = &a; s.map = &bound;
    MUST(!reject_owner(&s, &a), "valid B/A/A replacement must be accepted");
    /* Successful ownership transfer: B remains DMA-owned, A becomes parser-owned. */
    { void *parser_owner = s.m_hold; s.m_hold = NULL;
      MUST(parser_owner == &a, "old A must transfer to parser");
      MUST(s.m == &b && s.map->dm_bound, "new B/map must remain device-owned");
      MUST(s.m_hold == NULL, "slot must no longer own parser buffer A"); }
    /* All invalid states must be rejected. */
    s.m = &a; s.m_hold = &a; s.map = &bound;
    MUST(reject_owner(&s, &a), "aliased new/old buffer must be rejected");
    s.m = &b; s.m_hold = &c; s.map = &bound;
    MUST(reject_owner(&s, &a), "wrong old-buffer identity must be rejected");
    s.m = NULL; s.m_hold = &a; s.map = &bound;
    MUST(reject_owner(&s, &a), "missing new buffer must be rejected");
    s.m = &b; s.m_hold = NULL; s.map = &bound;
    MUST(reject_owner(&s, &a), "missing held old buffer must be rejected");
    MUST(reject_owner(&s, NULL), "null held old buffer must fail even with null m0");
    s.m = &b; s.m_hold = &a; s.map = NULL;
    MUST(reject_owner(&s, &a), "missing DMA map must be rejected");
    s.m = &b; s.m_hold = &a; s.map = &unbound;
    MUST(reject_owner(&s, &a), "unbound DMA map must be rejected");
    puts("RX_OWNERSHIP_PREDICATE_MATRIX=PASS");
    return 0;
}
'''.replace("EXPR", expr)
    source.write_text(c)
    built = subprocess.run(
        [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(source), "-o", str(binary)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if built.returncode != 0:
        return subprocess.CompletedProcess([str(binary)], built.returncode,
                                           built.stdout, None)
    return subprocess.run([str(binary)], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)


def source_contract(rx_pkt: str, addbuf: str, stop: str, apm_stop: str,
                    free_rx: str) -> None:
    expected = normalized(
        "data->m == NULL || data->m_hold == NULL || "
        "data->m == data->m_hold || data->m_hold != m0 || "
        "data->map == NULL || !data->map->dm_bound"
    )
    actual = normalized(extract_guard_expression(rx_pkt))
    require(actual == expected,
            "production RX ownership predicate differs from reviewed invariant: " + actual)
    require(rx_pkt.count("data->m_hold = NULL;") == 1,
            "iwx_rx_pkt must transfer the held buffer exactly once")

    old = addbuf.find("old = data->m;")
    ret = addbuf.rfind("return 0;")
    assign_new = addbuf.rfind("data->m = m;", 0, ret)
    assign_hold = addbuf.find("data->m_hold = old;", assign_new)
    preread = addbuf.find("BUS_DMASYNC_PREREAD", assign_hold)
    publish = addbuf.find("iwx_update_rx_desc(sc, ring, idx);", preread)
    require(min(old, assign_new, assign_hold, preread, publish, ret) >= 0 and
            old < assign_new < assign_hold < preread < publish < ret,
            "successful refill ownership/DMA handoff order changed")
    success = addbuf[assign_new:ret]
    require("m_freem(data->m_hold)" not in success,
            "successful refill frees old buffer before parser ownership transfer")
    require("data->map == NULL" in addbuf and "data->map->dm_bound" in addbuf,
            "refill does not validate map/binding state")
    require("data->m_hold = old;" in addbuf,
            "refill no longer retains the old owner")

    require("if (data->map->dm_bound)" in addbuf and
            "data->m = m;" in addbuf and "data->m_hold = old;" in addbuf,
            "partial DMA bind failure no longer retains both owners")
    addbuf_flat = normalized(addbuf)
    require("bus_dmamap_load_mbuf(sc->sc_dmat, data->map, old" in addbuf_flat and
            "data->m_hold = m;" in addbuf,
            "failed replacement rollback no longer preserves new/old candidates")

    rx_disable = stop.find("iwx_disable_rx_dma(sc)")
    apm = stop.find("iwx_apm_stop(sc)")
    held_free = stop.find("m_freem(data->m_hold)")
    require(rx_disable >= 0 and apm > rx_disable and held_free > apm,
            "stop path releases held buffer before RX DMA/bus-master stop")
    stop_flat = normalized(stop)
    require("if (err != 0) return (err);" in stop_flat[stop_flat.find("iwx_apm_stop(sc)"):] and
            "if (rxerr != 0)" in stop_flat[stop_flat.find("iwx_apm_stop(sc)"):],
            "stop path ignores hardware-stop failure before owner release")
    require("IWX_CSR_GP_CNTRL_REG_FLAG_BUS_MASTER_DISABLE_STATUS" in apm_stop or
            "IWX_CSR_RESET_REG_FLAG_MASTER_DISABLED" in apm_stop,
            "APM stop does not verify bus-master disable acknowledgement")
    require("return (ETIMEDOUT);" in apm_stop and "sc->sc_hw_may_dma = 0;" in apm_stop,
            "APM stop does not fail closed on missing master-disable acknowledgement")

    unload = free_rx.find("bus_dmamap_unload(sc->sc_dmat, data->map)")
    free_current = free_rx.find("m_freem(data->m)")
    free_hold = free_rx.find("m_freem(data->m_hold)")
    require(unload >= 0 and free_current > unload and free_hold > unload,
            "RX ring cleanup frees mbufs before successful DMA unbind")
    require("if (err != 0)" in free_rx[unload:free_current],
            "RX ring cleanup does not preserve owners on unbind failure")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-root", type=Path, required=True)
    ap.add_argument("--cc", default=os.environ.get("CC", "cc"))
    ap.add_argument("--canonical-patch", type=Path)
    args = ap.parse_args()
    root = args.source_root.resolve()
    path = root / "src/ports/wifi/iwx/build/if_iwx_illumos.c"
    text = path.read_text()
    rx_pkt = extract_function(text, "iwx_rx_pkt")
    addbuf = extract_function(text, "iwx_rx_addbuf")
    stop = extract_function(text, "iwx_stop_device")
    apm_stop = extract_function(text, "iwx_apm_stop")
    free_rx = extract_function(text, "iwx_free_rx_ring")
    source_contract(rx_pkt, addbuf, stop, apm_stop, free_rx)
    if args.canonical_patch is not None:
        patch_text = args.canonical_patch.read_text()
        require("+\t\t\tif (data->m == NULL || data->m_hold == NULL ||" in patch_text,
                "canonical generator patch does not contain the fixed RX predicate")
        require("+\t\t\t    data->map == NULL || !data->map->dm_bound) {" in patch_text,
                "canonical generator patch omitted the DMA-bound ownership term")
    expr = normalized(extract_guard_expression(rx_pkt))

    with tempfile.TemporaryDirectory(prefix="ax101-rx-ownership-") as temp_dir:
        temp = Path(temp_dir)
        result = compile_and_run(expr, args.cc, temp, "production")
        require(result.returncode == 0,
                "production predicate matrix failed:\\n" + result.stdout)
        print(result.stdout.strip())

        mutations = [
            ("old-inverted-guard", expr.replace("data->m == data->m_hold", "data->m != data->m_hold", 1)),
            ("flip-alias-equality", expr.replace("data->m == data->m_hold", "data->m != data->m_hold", 1)),
        ]
        mutations = [
            ("old-inverted-guard", "data->m != data->m_hold || data->m_hold != m0"),
            ("flip-alias-equality", expr.replace("data->m == data->m_hold", "data->m != data->m_hold", 1)),
            ("or-to-and", expr.replace(" || ", " && ", 1)),
            ("remove-alias-term", expr.replace("data->m == data->m_hold || ", "", 1)),
            ("remove-old-identity-term", expr.replace("data->m_hold != m0 || ", "", 1)),
            ("remove-new-null-term", expr.replace("data->m == NULL || ", "", 1)),
            ("remove-hold-null-term", expr.replace("data->m_hold == NULL || ", "", 1)),
            ("remove-map-null-term", expr.replace("data->map == NULL || ", "", 1)),
            ("remove-map-bound-term", expr.replace(" || !data->map->dm_bound", "", 1)),
            ("compare-hold-to-new", expr.replace("data->m_hold != m0", "data->m_hold != data->m", 1)),
        ]
        caught = 0
        for index, (name, mutant) in enumerate(mutations):
            mutated = compile_and_run(mutant, args.cc, temp, "mutant_" + str(index))
            if mutated.returncode != 0:
                caught += 1
                print("RX_OWNERSHIP_MUTATION_CAUGHT=" + name)
            else:
                raise AssertionError("RX ownership negative control escaped: " + name)
        require(caught == len(mutations), "one or more predicate mutations escaped")

    guard_text = "data->m_hold = NULL;"
    require(rx_pkt.count(guard_text) == 1, "parser m_hold clear missing or duplicated")
    require(rx_pkt.find(guard_text) > rx_pkt.find("data->m == data->m_hold"),
            "m_hold is cleared before ownership validation")
    mutated_rx = rx_pkt.replace(guard_text, "", 1)
    try:
        source_contract(mutated_rx, addbuf, stop, apm_stop, free_rx)
    except AssertionError:
        print("RX_OWNERSHIP_MUTATION_CAUGHT=remove-m_hold-transfer")
    else:
        raise AssertionError("RX ownership negative control escaped: remove-m_hold-transfer")
    print("RX_OWNERSHIP_SOURCE_LIFECYCLE=PASS")
    print("RX_OWNERSHIP_MUTATION_CONTROLS=PASS ({}/{})".format(caught, len(mutations)))
    print("RX_DMA_QUIESCE_BEFORE_HELD_FREE=PASS")
    print("RX_OWNERSHIP_PRODUCTION_CONTRACT=PASS")
    print("CLASSIFICATION=HOST_COMPILED_PRODUCTION_PREDICATE + SOURCE_CONTRACT; NOT KERNEL_RUNTIME")


if __name__ == "__main__":
    raise SystemExit(main())
