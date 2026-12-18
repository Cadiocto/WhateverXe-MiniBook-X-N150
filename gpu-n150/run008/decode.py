"""Reproduce the 46D4 source path and distinguish it from actual VA profiles."""
from pathlib import Path
import hashlib
import json
import re
import sys
import desktop
from media_abi import PINS, stripped

CODECS={'H.264':('avc','FtrAVCVLDLongDecoding','avcDecoding'),
        'HEVC':('hevc','FtrIntelHEVCVLDMainDecoding','hevcDecoding'),
        'VP9':('vp9','FtrVP9VLDDecoding','vp9Decoding'),
        'AV1':('av1','FtrIntelAV1VLDDecoding8bit420','adv0Decoding')}
UNITS=('media_interfaces_g12_adln','media_libva_caps_g12','media_sysinfo_g12','media_sku_wa_g12')


def sources(media,drm):
    files={}
    def read(base,name):
        raw=(base/name).read_bytes()
        files[name]=hashlib.sha256(raw).hexdigest()
        return ' '.join(stripped(raw.decode()).split())
    def need(text,*keys):
        for key in keys:
            if key not in text:
                raise ValueError(key)
    d='media_driver/linux/gen12/ddi/'
    info=read(media,d+'media_sysinfo_g12.cpp')
    card=info.split('static struct GfxDeviceInfo adlnGt1Info = {',1)[1].split('};',1)[0]
    need(card,'.productFamily = IGFX_ALDERLAKE_N','.hasLLC = 0')
    need(info,'RegisterDevice(0x46D4, &adlnGt1Info)')
    need(read(media,d+'media_libva_caps_g12.cpp'),
         'RegisterCaps<MediaLibvaCapsG12>((uint32_t)IGFX_ALDERLAKE_N)')
    need(read(media,'media_driver/media_interface/media_interfaces_m12_adln/media_interfaces_g12_adln.cpp'),
         'Register<CodechalInterfacesG12Tgllp>((uint32_t)IGFX_ALDERLAKE_N)')
    sku=read(media,d+'media_sku_wa_g12.cpp')
    adln=sku.split('static bool InitAdlnMediaSku(',1)[1].split('static bool InitAdlnMediaWa',1)[0]
    need(adln,'if (!InitTglMediaSku(')
    need(sku,'RegisterDevice(IGFX_ALDERLAKE_N, &adlnDeviceInit)', '.InitMediaFeature = InitAdlnMediaSku')
    table=sku.split('static struct LinuxCodecInfo tglCodecInfo =',1)[1].split('};',1)[0]
    block=sku.split('static bool InitTglMediaSku(',1)[1].split('if (drvInfo->hasBsd)',1)[1]
    need(block,'LinuxCodecInfo *codecInfo = &tglCodecInfo')
    for codec,flag,field in CODECS.values():
        need(table,'.'+field+' = 1,')
        need(block,'MEDIA_WR_SKU(skuTable, '+flag+', codecInfo->'+field+');')
    mos=read(media,'media_softlet/linux/common/os/i915/mos_bufmgr.c')
    need(mos,'drvInfo->hasBsd = 0; if (mos_get_param(fd, I915_PARAM_HAS_BSD, &retValue)) { drvInfo->hasBsd = !!retValue;',
         'gp.param = I915_PARAM_CHIPSET_ID;')
    handler=read(drm,'usr/src/contrib/linux/drivers/gpu/drm/i915/i915_getparam.c')
    need(handler,'case I915_PARAM_HAS_BSD: value = !!intel_engine_lookup_user(i915, I915_ENGINE_CLASS_VIDEO, 0);')
    return dict(commits={k:PINS[k]['sha'] for k in ('media','uapi')},files=files,
                device='46D4',family='IGFX_ALDERLAKE_N',gate='I915_PARAM_HAS_BSD',
                codecs={k:v[1] for k,v in CODECS.items()},runtime='NOT TESTED')


def controls(text):
    # S04 logged full commands for failed objects only. Never extrapolate these
    # flags to successful units, and never infer profile availability from them.
    commands=[line.split() for line in text.splitlines() if line.startswith('/usr/gcc/14/bin/g++ ')]
    flags=['-DIGFX_GEN12_ADLN_SUPPORTED']+['-D_'+c.upper()+'_DECODE_SUPPORTED'
                                         for c,_,_ in CODECS.values()]
    if len(commands)!=10 or any(not set(flags)<=set(c) for c in commands):
        raise ValueError('S04 command sample')
    seen={}
    for unit in (*UNITS,*('decode_'+c+'_pipeline_'+('g12' if c=='av1' else 'm12')
                         for c,_,_ in CODECS.values())):
        matches=re.findall(r'^\[(\d+)/1549\] Building CXX object (\S+/'+unit+r'\.cpp\.o)$',text,re.M)
        if len(matches)!=1 or 'FAILED: '+matches[0][1] in text:
            raise ValueError(unit)
        seen[unit]=int(matches[0][0])
    return dict(stage='R8-S04',observed=seen,failed_commands=len(commands),sample_flags=flags,
                link='NOT REACHED',profiles='NOT TESTED')


def replay(ev):
    row,log=desktop.read(ev,'media')
    if row['status']!='FAIL':
        raise ValueError('wrong baseline')
    result=controls(log)
    for marker in ('-DIGFX_GEN12_ADLN_SUPPORTED','-D_AV1_DECODE_SUPPORTED',
                   'media_sysinfo_g12.cpp.o','decode_vp9_pipeline_m12.cpp.o'):
        try:
            controls(log.replace(marker,'removed'))
        except ValueError:
            continue
        raise ValueError('accepted missing '+marker)
    return result


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    print(json.dumps(replay(*args) if len(args)==1 else sources(*args),indent=2))
