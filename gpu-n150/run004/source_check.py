"""Fail closed on changes to the pinned platform chain and guard rails."""
import hashlib
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def audit(base):
    linux = 'contrib/linux/'
    i = linux+'drivers/gpu/drm/i915/'
    k = 'uts/common/io/linuxkpi/'
    d = 'uts/intel/io/i915n/'
    files = {}

    def ordered(p, *needles):
        f = base/'usr/src'/p
        b = f.read_bytes()
        files[p] = hashlib.sha256(b).hexdigest()
        body = b.decode()
        at = 0
        for term in needles:
            pos = body.find(term, at)
            require(pos >= 0, p+' '+term)
            at = pos+len(term)
        return body

    ordered(linux+'include/drm/intel/pciids.h', '#define INTEL_ADLN_IDS', '0x46D4', '/* RPL-S */')
    ordered(i+'i915_pci.c','#define GEN12_FEATURES','GEN(12)', 'intel_device_info adl_p_info',
            'GEN12_FEATURES', 'PLATFORM(INTEL_ALDERLAKE_P)', 'ppgtt_size = 48',
            'dma_mask_size = 39', 'INTEL_ADLN_IDS(INTEL_VGA_DEVICE, &adl_p_info)')
    ordered(i+'intel_device_info.c','subplatform_n_ids[]','INTEL_ADLN_IDS(ID)',
            'find_devid(devid, subplatform_n_ids','BIT(INTEL_SUBPLATFORM_N)')
    ordered(i+'intel_step.c','adlp_n_revids[]','[0x0] = { COMMON_STEP(A0) }',
            'IS_ALDERLAKE_P_N(i915)', 'revids = adlp_n_revids')
    ordered(i+'display/intel_display_device.c', '#define XE_LPD_FEATURES', 'ip.ver = 13',
            'xe_lpd_display =', 'XE_LPD_FEATURES','adlp_adln_ids[]','INTEL_ADLN_IDS(ID)',
            'adl_p_adl_n_steppings[]','[0x0] = STEP_D0','adl_p_desc =',
            '.pciidlist = adlp_adln_ids','STEP_INFO(adl_p_adl_n_steppings)',
            '.info = &xe_lpd_display', 'INTEL_ADLN_IDS(INTEL_DISPLAY_DEVICE, &adl_p_desc)')
    ordered(i+'i915_driver.c','int i915_driver_probe(', 'pci_enable_device(pdev)',
            'i915_driver_create(pdev, ent)', 'GRAPHICS_VER(i915) > 9',
            'return -ENODEV;', 'i915_driver_early_probe', 'intel_gt_probe_all', 'i915_driver_mmio_probe')
    ordered(d+'illumos/i915_illumos.c', 'i915n_attach(', 'i915n_con_attach_early(dip)',
            'lkpi_pci_attach(dip', 'i915n_con_attach_undo(dip)')
    pci = ordered(k+'src/lkpi_pci.c', 'lkpi_intel_gen9[]', 'LKPI_INTEL_BDSM',
                  '0x5c', 'lkpi_intel_stolen(struct pci_dev', 'gen == 0',
                  'pci_read_config_dword(pdev, LKPI_INTEL_BDSM', 'lkpi_intel_stolen(pdev)')
    require('46d4' not in pci.lower(), 'legacy decoder changed')
    aliases = ordered(d+'i915n.aliases').splitlines()
    active = [a for a in aliases if a and not a.startswith('#')]
    require(len(active)==len(set(active))==183 and not any('46d4' in a.lower() for a in active), 'aliases')
    return files


if __name__ == '__main__':
    for path, digest in sorted(audit(Path(sys.argv[1])).items()):
        print(digest, ' usr/src/'+path)
    print('ADL-N 12/A0, media 12/A0, display 13/D0, aliases=183, 46D4 absent, Gen12 blocked')
