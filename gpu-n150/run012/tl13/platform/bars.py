#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the Gate image producer and LinuxKPI property decoder on the same record."""
from pathlib import Path
import sys
import os
import tempfile
import subprocess as sp
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parent/'linux'))
from review_host import copy_gate, git, PATCHES, ROOT


def part(src,first,last):
    a=src.index(first)
    return src[a:src.index(last,a)]


def window(src,name):
    return ('static npe_window_t '+name+'(npe_display_t frozen) {\n'
            'struct {npe_window_t nr_window;} z={0}; __typeof__(z) *r=&z; uint_t i;\n'+
            part(src,'r->nr_window.cpu_limit = frozen.limit;', 'r->nr_bar_image = &r->nr_window;')+
            'return r->nr_window;\n}\n')


gate,pair=map(Path,sys.argv[1:])
with tempfile.TemporaryDirectory() as work:
    w=Path(work)
    copy_gate(gate,w)
    git(w,'init','-q')
    git(w,'add','-f','.')
    for path in PATCHES:
        git(w,'apply','--index','--whitespace=error-all',ROOT/path)
    assert git(w,'write-tree')=='7b2d6fe241bde941308ef2b6fa922129e6807490'
    u=w/'usr/src/uts'
    src=u/'i86pc/io/immu_dvma.c'
    old=src.read_text()
    git(w,'apply','--index','--whitespace=error-all',d/'bar-gate.diff')
    assert git(w,'write-tree')=='78b944f40adf0e2e0d1cbd4f3ab0672591ef2504'
    git(w,'apply','--index','--whitespace=error-all',d.parent/'drain/gate.diff')
    assert git(w,'write-tree')==(ROOT/'tl11/trees.txt').read_text().splitlines()[2].split()[2]
    h=(u/'common/sys/ddi_impldefs.h').read_text()
    g=src.read_text()
    git(w,'apply','--index','-R',d.parent/'drain/gate.diff')
    git(w,'apply','--index','-R',d/'bar-gate.diff')
    assert git(w,'write-tree')=='7b2d6fe241bde941308ef2b6fa922129e6807490'
    for v in ('A0','A1'):
        lk=pair/v/'usr/src/uts/common/io/linuxkpi'
        s=(lk/'src/lkpi_pci.c').read_text()
        constants='\n'.join(line for line in (lk/'include/linux/pci.h').read_text().splitlines()
            if line.startswith('#define') and line.split()[1] in
            ('PCI_NUM_RESOURCES','PCI_STD_NUM_BARS','PCI_ROM_RESOURCE'))
        (w/'image.h').write_text(constants+'\n'+
            part(h,'typedef struct npe_token {','typedef int (*npe_recipient_t)')+
            part(s,'struct lkpi_bar_slot {','struct lkpi_bar_translation {')+
            part(s,'static int\nlkpi_pci_reg_bar(', 'static bool\nlkpi_bar_read(')+
            window(old,'before')+window(g,'after'))
        print(v,flush=True)
        sp.run(['gcc','-std=gnu11','-O1','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
                '-fno-sanitize-recover=all','-no-pie','-I',w,'-I',ROOT.parent/'tests/fixtures',
                d/'bars.c','-o',w/'test'],check=True)
        sp.run([w/'test'],env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),check=True)
