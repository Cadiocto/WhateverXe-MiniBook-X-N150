#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Negative controls. Mutate only disposable copies of staged sources."""
from pathlib import Path
import resource
import shutil
import subprocess as sp
import sys
import tempfile

here = Path(__file__).resolve().parent
tree = Path(sys.argv[1]).resolve(strict=True)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    d = base/'usr/src/contrib/linux/drivers/gpu/drm/i915'
    k = base/'usr/src/uts/common/io/linuxkpi/src'
    for folder, files in (
        (d, ('check3_abi.h','check3_session.h','i915n_check3.inc','i915_driver.c','i915_pci.c')),
        (k, ('lkpi_irq.c','lkpi_pci.c','lkpi_drm.c')),
    ):
        folder.mkdir(parents=True)
        for name in files:
            shutil.copyfile(tree/folder.relative_to(base)/name, folder/name)
    sp.run(['bash', here/'poststop.sh', base], check=True)
    for f,old,new,name in [
        (k/'lkpi_drm.c','if (lkpi_npe_cutoff(dev, 0) == 0)','if (lkpi_npe_cutoff(dev, 0) != 0)', 'ignored private users'),
        (d/'i915_driver.c', 'if (!free_irq(irq, i915))', 'if (!free_irq(irq, i915) && false)', 'ignore handler error'),
        (d/'i915_driver.c','d->msi_enabled != msi || pci_irq_vector(d, 0) != irq ||\n\t    !i915n_unbinding(i915, generation)', 'd->msi_enabled != msi || pci_irq_vector(d, 0) != irq', 'missed late generation check'),
        (d/'i915_driver.c','pci_irq_vector(d, 0) != irq || pci_irq_vector(d, 1) != -EINVAL ||', 'pci_irq_vector(d, 0) != irq ||', 'extra vector allowed'),
        (d/'i915_driver.c','if (i915n_private_release(i915, generation))', 'if (!i915n_private_release(i915, generation))','premature success'),
        (d/'i915_driver.c','gt->ggtt->vm.scratch[0] ||', 'false ||','scratch left behind'),
        (d/'i915_driver.c','if (atomic_read_acquire(&life->private_objects) != 1)', 'if (0)','other alias live'),
        (d/'i915_driver.c','atomic_read_acquire(&life->private_objects) ||','false ||','RCU owner left behind'),
        (d/'i915_driver.c','!life->ptes_restored || !life->pte_shadow ||','!life->pte_shadow ||','PTEs still active'),
        (d/'i915_driver.c','ret = i915n_uncore_dispose(i915);', 'pci_set_drvdata(d, NULL); ret = i915n_uncore_dispose(i915);','premature detach'),
        (k/'lkpi_pci.c','lp->lp_idle_done != generation || lp->lp_drain_done != generation ||\n\t    !(__atomic_load_n(&s->submit_gate, __ATOMIC_ACQUIRE) & 2U) ||','lp->lp_idle_done != generation || lp->lp_drain_done != generation ||', 'open visitor gate'),
        (k/'lkpi_irq.c', 'lkpi_irq_hw_disable(v) != 0 || !lkpi_pci_unbind_ok(v->lv_pdev) ||','lkpi_irq_hw_disable(v) != 0 ||','missed fault between DDI calls')
    ]:
        orig=f.read_text()
        if orig.count(old) != 1:
            raise RuntimeError('source mismatch: '+name)
        try:
            f.write_text(orig.replace(old,new))
            p=sp.run(['bash', here/'poststop.sh', base],text=True,capture_output=True)
            if p.returncode != 134 or 'Assertion' not in p.stderr:
                raise RuntimeError('control failed: '+name+' '+p.stderr)
            print('rejected:', name, flush=True)
        finally:
            f.write_text(orig)
