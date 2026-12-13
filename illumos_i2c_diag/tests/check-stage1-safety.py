#!/usr/bin/env python3
"""Regression gate for the read-only Stage 1 PCI/MMIO contract."""
from pathlib import Path
import re
import sys

SOURCE = Path(__file__).resolve().parent.parent / "intel_lpss_i2c.c"


def function_body(source: str, name: str) -> str:
    pattern = re.compile(
        r"static\s+(?:boolean_t|void|int)\s+" + re.escape(name) +
        r"\s*\([^;]*?\)\s*\{", re.S
    )
    match = pattern.search(source)
    if not match:
        raise AssertionError(f"missing static function {name}")
    start = source.find("{", match.start())
    depth = 0
    in_string = False
    in_char = False
    escaped = False
    line_comment = False
    block_comment = False
    i = start
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif in_string or in_char:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif in_string and ch == '"':
                in_string = False
            elif in_char and ch == "'":
                in_char = False
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch == '"':
            in_string = True
        elif ch == "'":
            in_char = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return source[start + 1:i]
        i += 1
    raise AssertionError(f"unterminated function {name}")


def validate(source: str) -> None:
    expected_macros = {
        "LPSS_PCI_VENDOR_ID": "0x8086",
        "LPSS_PCI_DEVICE_ID": "0x54eb",
        "DW_IC_COMP_PARAM_1": "0xf4",
        "DW_IC_COMP_VERSION": "0xf8",
        "DW_IC_COMP_TYPE": "0xfc",
        "LPSS_KSTAT_NDATA": "10",
    }
    for macro, value in expected_macros.items():
        if not re.search(
            rf"^#define\s+{macro}\s+{re.escape(value)}\s*$",
            source, re.M
        ):
            raise AssertionError(f"{macro} must be {value}")

    if "#include <sys/ddi_intr.h>" in source or "ddi_intr_" in source:
        raise AssertionError("Stage 1 must not allocate or query DDI interrupts")
    if re.search(r"\bddi_(?:rep_)?put(?:8|16|32|64)\s*\(", source):
        raise AssertionError("Stage 1 must not perform MMIO writes")

    pci = function_body(source, "intel_lpss_i2c_read_pci_properties")
    vendor_read = pci.find('"vendor-id"')
    device_read = pci.find('"device-id"')
    guard = pci.find("sc->sc_vendor_id != LPSS_PCI_VENDOR_ID")
    if min(vendor_read, device_read, guard) < 0:
        raise AssertionError("exact vendor/device ID gate is missing")
    if not (vendor_read < guard and device_read < guard):
        raise AssertionError("PCI identity must be read before it is checked")
    if "sc->sc_device_id != LPSS_PCI_DEVICE_ID" not in pci:
        raise AssertionError("device ID is not included in the exact PCI gate")
    if "return (B_FALSE);" not in pci:
        raise AssertionError("non-target PCI devices are not rejected")

    attach = function_body(source, "intel_lpss_i2c_attach")
    gate_pos = attach.find("intel_lpss_i2c_read_pci_properties(sc)")
    bar_pos = attach.find("ddi_dev_regsize(")
    map_pos = attach.find("ddi_regs_map_setup(")
    if min(gate_pos, bar_pos, map_pos) < 0 or not gate_pos < bar_pos < map_pos:
        raise AssertionError("PCI identity gate must precede BAR size and mapping")

    snapshot = function_body(source, "intel_lpss_i2c_read_snapshot")
    first = snapshot.find("intel_lpss_i2c_get32(sc, DW_IC_COMP_TYPE)")
    if first < 0:
        raise AssertionError("COMP_TYPE must be the first MMIO register read")
    second = snapshot.find("intel_lpss_i2c_get32(", first + 1)
    if second < 0:
        raise AssertionError("approved read-only snapshot registers are missing")
    guard_region = snapshot[first:second]
    if "if (sc->sc_comp_type != DW_IC_COMP_TYPE_EXPECTED)" not in guard_region:
        raise AssertionError("COMP_TYPE check must immediately follow the first read")
    if "return (B_FALSE);" not in guard_region:
        raise AssertionError("COMP_TYPE mismatch must stop further MMIO reads")
    for register in ("DW_IC_COMP_VERSION", "DW_IC_COMP_PARAM_1",
                     "DW_IC_STATUS", "DW_IC_TXFLR", "DW_IC_RXFLR"):
        if register not in snapshot[second:]:
            raise AssertionError(f"approved snapshot register missing: {register}")

    if "kstat_create(LPSS_DRIVER_NAME, sc->sc_instance," not in source:
        raise AssertionError("kstat publication disappeared")
    if not re.search(r"kstat_create\([\s\S]*?LPSS_KSTAT_NDATA", source):
        raise AssertionError("kstat allocation must use the reduced data count")
    for idx in range(10):
        if f"kn[{idx}]" not in source:
            raise AssertionError(f"kstat entry {idx} missing")
    if "kn[10]" in source or "kn[14]" in source:
        raise AssertionError("removed interrupt kstat entries remain")


def main() -> int:
    original = SOURCE.read_text(encoding="utf-8")
    validate(original)
    mutations = [
        original.replace("#define LPSS_PCI_VENDOR_ID           0x8086",
                         "#define LPSS_PCI_VENDOR_ID           0x8087", 1),
        original.replace("#define LPSS_PCI_DEVICE_ID           0x54eb",
                         "#define LPSS_PCI_DEVICE_ID           0x54f0", 1),
        original.replace("#define DW_IC_COMP_TYPE              0xfc",
                         "#define DW_IC_COMP_TYPE              0xf4", 1),
        original.replace("#define DW_IC_COMP_PARAM_1           0xf4",
                         "#define DW_IC_COMP_PARAM_1           0xfc", 1),
    ]
    snapshot_start = original.index("static boolean_t\nintel_lpss_i2c_read_snapshot")
    snapshot_mutant = original[:snapshot_start] + original[snapshot_start:].replace(
        "return (B_FALSE);", "return (B_TRUE);", 1
    )
    mutations.append(snapshot_mutant)
    mutations.extend([
        original.replace("static uint32_t\nintel_lpss_i2c_get32",
                         "ddi_intr_alloc(sc->sc_dip, NULL, 0, 0, 0, NULL, 0);\n"
                         "static uint32_t\nintel_lpss_i2c_get32", 1),
        original.replace("static uint32_t\nintel_lpss_i2c_get32",
                         "ddi_put32(sc->sc_reg_handle, (uint32_t *)sc->sc_regs, 0);\n"
                         "static uint32_t\nintel_lpss_i2c_get32", 1),
        original.replace("#include <sys/sunddi.h>",
                         "#include <sys/sunddi.h>\n#include <sys/ddi_intr.h>", 1),
    ])
    attach = function_body(original, "intel_lpss_i2c_attach")
    call = "\tif (!intel_lpss_i2c_read_pci_properties(sc))\n\t\tgoto fail;\n"
    if call not in attach:
        raise AssertionError("cannot construct BAR-order negative control")
    delayed = original.replace(call, "", 1)
    needle = "\tret = ddi_dev_regsize(dip, LPSS_BAR0_RNUMBER, &sc->sc_bar0_size);"
    delayed = delayed.replace(needle, needle + "\n" + call, 1)
    mutations.append(delayed)

    if len(mutations) != 9:
        raise AssertionError("expected nine negative controls")
    for index, mutated in enumerate(mutations, 1):
        try:
            validate(mutated)
        except AssertionError:
            continue
        raise AssertionError(f"negative control {index} was not detected")
    print("Stage 1 safety contract passed (positive control and 9 negative controls)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"Stage 1 safety contract failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
