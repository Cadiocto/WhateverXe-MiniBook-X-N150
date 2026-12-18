"""Static trace only. Record decisions and source identities, not the upstream files."""
from pathlib import Path
import hashlib,json,sys
from contract import require,GPU
from source9 import references
I='usr/src/contrib/linux/drivers/gpu/drm/i915/'
B='usr/src/uts/common/'
R=B+'io/drm/'
M=Path('media_softlet/linux/common/os/i915/mos_bufmgr.c')
KEY='a59fb9533b4113f3dd19ab9a144fcaeb2b01dfb9aa95a4eafcac5a39d2e5bb3a'
KERNEL={
  I+'i915_pci.c':['INTEL_ADLN_IDS(INTEL_VGA_DEVICE, &adl_p_info)','GEN(12),','BIT(VCS0)'],
  I+'gem/i915_gem_create.c':['ext_set_pat(', 'GRAPHICS_VER_FULL(i915) < IP_VER(12, 70)',
                            'ext.pat_index > max_pat_index','[I915_GEM_CREATE_EXT_SET_PAT]'],
  I+'i915_driver.c':['DRM_IOCTL_DEF_DRV(I915_GETPARAM, i915_getparam_ioctl, DRM_RENDER_ALLOW)'],
  'usr/src/contrib/linux/include/uapi/drm/i915_drm.h':['DRM_IOWR(DRM_COMMAND_BASE + DRM_I915_GETPARAM,'],
  B+'drm/drm_ioctl.h':['.cmd = DRM_IOCTL_##ioctl'],
  B+'io/linuxkpi/include/asm/ioctl.h':['<sys/ioccom.h>','_IOC_DIR(cmd)'],
  R+'drm-core/src/ioctl.rs':['same_number(e.cmd, cmd)','cmd & table_cmd & ioc::IOC_IN',
                            'cmd & table_cmd & ioc::IOC_OUT'],
  R+'drm_core/src/cdriver.rs':['SizePlan::new(entry.cmd, cmd)','a.copy_in_struct(',
                              'with_frame(','a.copy_out_struct('],
  I+'i915_getparam.c':['case I915_PARAM_HAS_BSD:', 'I915_ENGINE_CLASS_VIDEO, 0',
                       'I915_ENGINE_CLASS_COPY, 0','put_user(value, param->value)'],
  B+'io/linuxkpi/include/linux/uaccess.h':['put_user(x, ptr)','copy_to_user((ptr)','drm_copy_to_user(']
}
MOS={str(M):['static bool support_pat_index = true','if (!support_pat_index)',
             'support_pat_index && alloc->ext.pat_index != PAT_INDEX_INVALID',
             'bufmgr_gem->has_bsd = ret == 0;', 'bufmgr_gem->has_blt = ret == 0;',
             'bufmgr_gem->has_llc = *gp.value;','drvInfo->hasBsd = !!retValue;']}


def trace(root):
    rec=references(root/'uapi',KERNEL)
    m=references(root/'media',MOS)
    require(m[str(M)]['sha256']==KEY,'Intel revision')
    f=(root/'uapi'/(I+'gem/i915_gem_create.c')).read_text()
    guard=f.split('if (GRAPHICS_VER_FULL(i915) < IP_VER(12, 70))',1)[1]
    require(guard.lstrip().startswith('return -ENODEV;'),'PAT rejection')
    f=(root/'uapi'/(I+'i915_getparam.c')).read_text()
    require('!!intel_engine_lookup_user' in f.split('case I915_PARAM_HAS_BSD:')[1].split('break;')[0],
            'BSD result')
    f=(root/'uapi'/(I+'i915_pci.c')).read_text()
    require('GEN12_FEATURES' in f.split('struct intel_device_info adl_p_info = {')[1].split('};')[0],
            'ADL path')
    pins=json.loads((GPU/'evidence/run008/media-abi.json').read_text())['pins']
    return dict(pins=pins,kernel=rec,media=m,adln='GEN12, SET_PAT unavailable before 12.70',
                bsd='query success may return zero',hardware='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(trace(Path(sys.argv[1])),indent=2,sort_keys=True))
