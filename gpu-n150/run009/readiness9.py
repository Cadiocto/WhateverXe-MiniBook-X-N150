"""Cross-check selected R7-R01 linked definitions in two independent ELF listings."""
from pathlib import Path
import json,sys
from contract import require,GPU
from kernel9 import source
COMMON="""i915_driver_probe i915_driver_remove i915_pci_probe intel_gt_init intel_irq_handler
i915_gem_create_ioctl i915_gem_create_ext_ioctl i915_getparam_ioctl i915_gem_prime_import
i915_gem_mmap_offset_ioctl i915_gem_wait_ioctl i915_gem_execbuffer2_ioctl i915_request_add
intel_runtime_pm_get intel_gt_reset intel_display_power_get"""
DISPLAY="""intel_crtc_init intel_bios_init_panel i915_illumos_opregion_vbt
intel_atomic_check intel_atomic_commit icl_dsi_init intel_pwm_enable_backlight
intel_dsi_dcs_init_backlight_funcs mipi_dsi_compression_mode mipi_dsi_picture_parameter_set"""
GROUPS={
'drm_core':'drm_open drm_ioctl drm_gem_object_init dma_fence_signal drm_syncobj_create dma_buf_fd',
'linuxkpi':'alloc_pages dma_map_sg_attrs dma_sync_sg_for_device dma_unmap_sg_attrs dma_buf_attach',
'drm_helpers':'drm_mm_init drm_mm_insert_node_in_range drm_mm_remove_node drm_mm_takedown drm_memcpy_from_wc',
'drm_kms':'drm_mode_addfb2_ioctl drm_mode_page_flip_ioctl drm_atomic_commit drm_atomic_helper_commit drm_vblank_get',
'headless':COMMON,'display':COMMON+' '+DISPLAY}


def read(root,name):
    linux=[]
    native=[]
    for line in (root/(name+'-readelf-symbols.txt')).read_text().splitlines():
        p=line.split()
        if len(p)==8 and p[3]=='FUNC' and p[6]!='UND':
            linux.append((p[7],int(p[1],16),int(p[2],0)))
    for line in (root/name/'elfdump-s.txt').read_text().splitlines():
        p=line.split()
        if len(p)==9 and p[3]=='FUNC' and p[7]!='UNDEF':
            native.append((p[8],int(p[1],16),int(p[2],16)))
    require(linux and sorted(linux)==sorted(native),name+' definition disagreement')
    return linux


def summarize(evidence):
    guest=source(evidence,'R7-R01')
    kernel=json.loads((GPU/'evidence/run009/kernel.json').read_text())['modules']
    result={}
    for name,group in GROUPS.items():
        path=guest/'isolated' if name in ('headless','display') else guest
        digest=json.loads((path/'inspection.json').read_text())[name]['sha256']
        require(kernel[name]['sha256']==digest,'kernel '+name)
        defs=read(path,name)
        sample={}
        for sym in ['_init','_fini']+group.split():
            size,=[length for key,pos,length in defs if key==sym]
            require(size>0,sym)
            sample[sym]=size
        result[name]=dict(sha256=digest,definitions=len(defs),selected_bytes=sample)
        if name=='headless':
            require(not (set(DISPLAY.split()) & {key for key,_,_ in defs}),'mixed display')
    require(result['display']['selected_bytes']['icl_dsi_init']==8,'re-check excluded source')
    return result


if __name__=='__main__':
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2,sort_keys=True))
