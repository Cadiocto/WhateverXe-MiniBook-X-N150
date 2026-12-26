#!/usr/bin/env python3
"""Run the final PCI functions unchanged on pthreads with synthetic DDI callbacks."""
import os, re, sys, tempfile, subprocess
from pathlib import Path

here = Path(__file__).resolve().parent / "tl01"
def match(s, pattern):
    m = re.findall(pattern, s, re.M | re.S)
    if len(m) != 1:
        raise ValueError((pattern, len(m)))
    return m[0] + "\n"

def functions(s, names):
    return "".join(match(s, r"^(?:static )?(?:bool|void|int|uint32_t|struct lkpi_pdev \*)\n" +
                         name + r"\([^;{}]*?\)\n\{.*?^\}\n") for name in names.split())

def run(src, scenarios=("",)):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'unit.c'
        path.write_text(src)
        subprocess.run(["gcc","-O1","-g","-pthread","-std=gnu11","-Wall","-Wextra",
                        "-Werror","-Wno-unused-parameter","-fno-sanitize-recover=all",
                        "-fsanitize=address,undefined","-no-pie","-I",here,path,"-o",path.stem],
                       cwd=d,check=True)
        for case in scenarios:
            argv=[path.with_suffix("")]+([case] if case else [])
            subprocess.run(argv,timeout=15,check=True,
                           env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0"))

def pci_code(root):
    s=(Path(root)/"usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c").read_text()
    decls="".join(match(s, "^"+k+r" \{.*?^\};") for k in (
        "enum lkpi_master_state","struct lkpi_pci_grant","struct lkpi_pci_pending","struct lkpi_pdev"))
    dual="lkpi_pci_release_ready(" in s
    if dual:
        decls='#define LKPI_TWO_PHASE 1\n'+decls
    prod=functions(s,"lkpi_cfg_handle_status" if dual else "lkpi_maps_close")
    prod+=functions(s,"lkpi_pdev")
    if "lkpi_pci_revoke_capability(" in s:
        # Use the actual admission and final-close checks, including the c893 refusal.
        decls+="#define LKPI_REVOKE_REQUIRED 1\n#define B_FALSE false\n"
        for flag in ("READY","STOP","FAULT","UNBIND","USERS"):
            decls+=match(s,r"^#define[ \t]+LKPI_IO_"+flag+r"[ \t]+[^\n]+$")
        prod+=functions(s,"lkpi_io_owner lkpi_io_read lkpi_pci_memory_fault "
                          "lkpi_io_final lkpi_pci_revoke_capability")
    prod+=functions(s,"""
        lkpi_cfg_check lkpi_cfg_status lkpi_cfg_read_locked lkpi_cfg_read
        lkpi_command_read_locked lkpi_cfg_write_raw lkpi_cfg_write lkpi_pci_master_quarantine_locked
        lkpi_pci_master_hold_locked lkpi_pci_probe_permitted lkpi_pci_transition_locked
        lkpi_pci_busmaster_claim lkpi_pci_busmaster_release lkpi_pci_command_update
        lkpi_pci_busmaster_owned lkpi_pci_busmaster_quarantined lkpi_pci_teardown_block
        pci_read_config_word pci_enable_device pci_clear_master pci_disable_device lkpi_pci_fm_fini lkpi_pci_free
        lkpi_pci_reserve_node lkpi_pci_detach_take lkpi_pci_finish_callback lkpi_pci_close_config
        """)
    if dual:
        prod+=functions(s,"lkpi_pci_dev_release lkpi_pci_devres_begin "
                          "lkpi_pci_drained_locked lkpi_pci_release_ready")
    prod+=functions(s,"lkpi_pci_any_attached_locked lkpi_pci_release lkpi_pci_attach lkpi_pci_detach")
    return decls,prod

if __name__=="__main__":
    decls,prod=pci_code(sys.argv[1])
    cases=("",)
    if "LKPI_TWO_PHASE" in decls:
        cases+=("post-remove", "map-pin", "mutated", "unused-grant", "pending-dma", "generic")
    if "LKPI_REVOKE_REQUIRED" in decls:
        cases+=("pending-irq",)
    run('#include "ddi.h"\n'+decls+'#include "fixture.h"\nstatic bool dma_idle=true;\n'
        '#define lkpi_dma_device_close(d) dma_idle\n'+prod+'#include "owner.c"\n', cases)
