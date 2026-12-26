"""Static TL01 linkage only. No statement about runtime ABI or ownership."""
from __future__ import annotations

from pathlib import Path
import subprocess as sp

PROVIDERS = {
    "ddi_check_acc_handle": "unix",
    "ddi_fm_capable": "genunix",
    "ddi_fm_acc_err_get": "genunix",
    "ddi_fm_init": "genunix",
    "ddi_fm_fini": "genunix",
    "mod_hold_dev_by_devi": "genunix",
    "mod_rele_dev_by_devi": "genunix",
}


def selected(text):
    # A provider can list the same definition in .dynsym and .symtab.
    result = {}
    for line in text.splitlines():
        p = line.split()
        if len(p) < 8 or not p[0].endswith(":") or not p[0][:-1].isdigit():
            continue
        if p[7] in PROVIDERS or p[7] == "lkpi_pci_attach":
            result.setdefault(p[7], set()).add(tuple(p[1:7]))
    return result


def strong_func(rows):
    return len(rows) == 1 and all(
        r[2:4] == ("FUNC", "GLOBAL") and r[4] in ("DEFAULT", "PROTECTED")
        and r[5].isdigit() and int(r[5]) > 0 and int(r[1]) > 0 for r in rows)


def resolve(lkpi, providers):
    if not strong_func(lkpi.get("lkpi_pci_attach", set())):
        raise ValueError("linuxkpi must still define lkpi_pci_attach")
    lines = []
    for name, target in PROVIDERS.items():
        refs = lkpi.get(name, set())
        if len(refs) != 1 or not all(r[2] in ("NOTYPE", "FUNC") and
                                     r[3:] == ("GLOBAL", "DEFAULT", "UND") for r in refs):
            raise ValueError("linuxkpi: missing or non-strong import " + name)
        owners = {key: {r for r in table.get(name, ()) if r[5] != "UND"}
                  for key, table in providers.items()}
        if {k for k, v in owners.items() if v} != {target} or not strong_func(owners[target]):
            raise ValueError("unexpected kernel provider for " + name)
        lines.append(name + "\t" + target + "\tGLOBAL FUNC")
    return lines


def check(lkpi: Path, providers: dict, report: Path):
    def read(path):
        return selected(sp.check_output(["readelf", "-Ws", str(path)], text=True, errors="replace"))
    lines = resolve(read(lkpi), {k: read(p) for k, p in providers.items()})
    report.write_text("\n".join(lines) + "\n")
    return lines
