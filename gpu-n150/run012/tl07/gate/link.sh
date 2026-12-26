#!/bin/bash
set -euo pipefail
input=$(realpath "$1"); d=$(realpath "$2"); dev=$(realpath "$3"); out=$(realpath -m "$4")
for a in A0 A1;do
 python3 -IB - "$input/checks/remap-objects.py" "$dev/$a" "$d/r/work/r/work/restored/run/TL01/tools/gate" "$out/$a" lkpi_pci lkpi_dma <<'PY'
import sys,pathlib
sys.argv=sys.argv[1:]
p=pathlib.Path(sys.argv[0])
s=p.read_text()
assert s.count('linuxkpi*) more=(')==1
exec(compile(s.replace('linuxkpi*) more=(', 'linuxkpi*) more=(-DLKPI_NPE_CHECKED_FREE -DLKPI_NPE_RETIRE '),p,'exec'))
PY
 python3 -IB - "$out" "$a" <<'PY'
from pathlib import Path
import subprocess as sp,sys
out=Path(sys.argv[1]); a=sys.argv[2]
def nm(f,flag):
 return {w.split()[-1] for w in sp.check_output(['nm','-g',flag,f],text=True).splitlines() if len(w.split())>=2}
pci,=(out/a).rglob('lkpi_pci.o')
dma,=(out/a).rglob('lkpi_dma.o')
g=out/'retire'
pair=out/(a+'-combined.o')
sp.run(['ld','-r','-o',pair,pci,dma,g/'immu_dvma.o',g/'immu_qinv.o',g/'immu_regs.o',g/'sunddi.o',g/'devcfg.o'],check=True)
for f,fn in [(pci,'i_ddi_npe_retire_v2'),(dma,'i_ddi_npe_dma_free_checked'),(g/'immu_dvma.o','immu_retire_batch'),(g/'immu_dvma.o','i_ddi_npe_retire_pin_locked')]:
 assert fn in nm(f,'--undefined-only') and fn in nm(pair,'--defined-only') and fn not in nm(pair,'--undefined-only')
print(a,'Gate + LinuxKPI PCI, DMA and QI host relocatable link PASS')
PY
done
# Link the real private LinuxKPI routines into a host-only executable
# with the v2 Gate implementation. Unused kernel methods are discarded.
here=$(dirname "$(realpath "$0")")
gate=$d/r/work/r/work/restored/run/TL01/tools/gate
for a in A0 A1;do
  (
    set -- "$dev/$a" "$gate" linuxkpi
    source <(sed '/^res=0/,$d' "$gate/../syntax.sh")
    gcc "${base[@]:1}" -DLKPI_NPE_RETIRE -DLKPI_NPE_CHECKED_FREE \
      '-DKBUILD_MODNAME="linuxkpi"' '-DKBUILD_BASENAME="lkpi_pci"' \
      -I"$l/src" "${end[@]}" -mcmodel=small -ffunction-sections -fdata-sections \
      -c "$here/bridge.c" -o "$out/retire/bridge-$a.o"
  )
done
