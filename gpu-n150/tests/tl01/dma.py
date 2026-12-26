"""TL01 negative control and full LinuxKPI cookie checks. No target access."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_lkpi_busmaster_integration_patch import functions,run
for i,tree in enumerate(sys.argv[1:]):
    assert i in (0,1)
    src=(Path(tree)/'usr/src/uts/common/io/linuxkpi/src/lkpi_dma.c').read_text()
    prod=functions(src,"lkpi_dma_reachable "+("lkpi_dma_cookie_span " if i else "")+"lkpi_dma_bind")
    run('#include "dma.h"\n'+prod+f'#define CHECKED {i}\n#include "dma.c"\n')
assert len(sys.argv)==3
