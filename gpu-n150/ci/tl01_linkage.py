"""Static TL01 linkage only. No statement about runtime ABI or ownership."""
from __future__ import annotations

from pathlib import Path
import hashlib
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


# Only TL05's immutable c893 exports have this refusal-only contract.
# Keep the original TL01 contract as the default for every other caller.
TL05 = {
    "A0": "f01e8ce14b45c81340f71afcdc264881834fbba9b3bf1d0c1da7159171ef315d",
    "A1": "f68e9cebc5ef35d74cf33ad9ee360cebb5a793f57e1ece4811147bac2a1daff0",
}
HOLD = "mod_hold_dev_by_devi"
PCI_METHODS = {"lkpi_pci_probe_permitted", "lkpi_pci_busmaster_claim",
               "lkpi_pci_busmaster_release", "lkpi_pci_attach"}


def selected(text):
    # A provider can list the same definition in .dynsym and .symtab.
    result = {}
    for line in text.splitlines():
        p = line.split()
        if len(p) < 8 or not p[0].endswith(":") or not p[0][:-1].isdigit():
            continue
        if p[7] in PROVIDERS or p[7] in PCI_METHODS or p[7].startswith("i_ddi_npe_"):
            result.setdefault(p[7], set()).add(tuple(p[1:7]))
    return result


def strong_func(rows):
    return len(rows) == 1 and all(
        r[2:4] == ("FUNC", "GLOBAL") and r[4] in ("DEFAULT", "PROTECTED")
        and r[5].isdigit() and int(r[5]) > 0 and int(r[1]) > 0 for r in rows)


def resolve(lkpi, providers):
    return _resolve(lkpi, providers, False)


def _resolve(lkpi, providers, refusal_only):
    if not strong_func(lkpi.get("lkpi_pci_attach", set())):
        raise ValueError("linuxkpi must still define lkpi_pci_attach")
    if refusal_only:
        for method in PCI_METHODS:
            if not strong_func(lkpi.get(method, set())):
                raise ValueError("missing PCI method " + method)
        if HOLD in lkpi or any(k.startswith("i_ddi_npe_") for k in lkpi):
            raise ValueError("unexpected hold or private nexus in refusal-only profile")
    lines = []
    for name, target in PROVIDERS.items():
        refs = lkpi.get(name, set())
        absent = refusal_only and name == HOLD
        if not absent and (len(refs) != 1 or not all(
                r[2] in ("NOTYPE", "FUNC") and
                r[3:] == ("GLOBAL", "DEFAULT", "UND") for r in refs)):
            raise ValueError("linuxkpi: missing or non-strong import " + name)
        owners = {key: {r for r in table.get(name, ()) if r[5] != "UND"}
                  for key, table in providers.items()}
        if {k for k, v in owners.items() if v} != {target} or not strong_func(owners[target]):
            raise ValueError("unexpected kernel provider for " + name)
        if not absent:
            lines.append(name + "\t" + target + "\tGLOBAL FUNC")
    return lines


def check(lkpi: Path, providers: dict, report: Path):
    def read(path):
        return selected(sp.check_output(["readelf", "-Ws", str(path)], text=True, errors="replace"))
    lines = resolve(read(lkpi), {k: read(p) for k, p in providers.items()})
    report.write_text("\n".join(lines) + "\n")
    return lines


def check_tl05(lkpi: Path, pci: Path, providers: dict, report: Path,
               label: str, manifest: Path):
    """Check both native ELF files. Never infer the profile from missing imports."""
    if label not in TL05 or not manifest.is_file() or manifest.is_symlink() or (
            hashlib.sha256(manifest.read_bytes()).hexdigest() != TL05[label]):
        raise ValueError("unreviewed PCI source manifest")
    if set(providers) != {"unix", "genunix"}:
        raise ValueError("unexpected SDK provider set")

    def read(path):
        if not path.is_file() or path.is_symlink():
            raise ValueError("missing or non-regular ELF " + str(path))
        return selected(sp.check_output(["readelf", "-Ws", str(path)], text=True, errors="replace"))

    sdk = {k: read(p) for k, p in providers.items()}
    lines = _resolve(read(lkpi), sdk, True)
    if pci.samefile(lkpi) or _resolve(read(pci), sdk, True) != lines:
        raise ValueError("object/module PCI linkage mismatch")
    report.write_text("\n".join(lines) + "\n")
    return {"imports": lines, "profile": "TL05-C893-REFUSAL-ONLY",
            "checked_sdk_functions": len(PROVIDERS), "absent_import": HOLD}
