"""Private SunOS adaptations, only for the eight S08 compilation units."""
import hashlib
from pathlib import Path
import json

FILES=json.loads(Path(__file__).with_name('s09-files.json').read_text())
TARGETS={Path(p).name for p in FILES if p.endswith(('.c','.cpp'))}
BDF='''    MOS_OS_CHK_NULL_RETURN(mosCtx);
    MOS_OS_CHK_NULL_RETURN(adapterBDF);
    unsigned int address[3] = {};
    if (oi_media_pci_bdf(mosCtx->fd, address) != 0)
        return MOS_STATUS_INVALID_HANDLE;
    adapterBDF->Data = 0;
    adapterBDF->Bus = address[0];
    adapterBDF->Device = address[1];
    adapterBDF->Function = address[2];'''


def adapt(name,text):
    def replace(src,dst,count=1):
        nonlocal text
        if text.count(src)!=count:
            raise ValueError('S09 anchor '+name+' '+src)
        text=text.replace(src,dst)
    if name=='decode_hevc_reference_frames.cpp':
        for k in ('m','n'):
            replace('for (int8_t '+k+' =','for (signed char '+k+' =')
        replace('RefFrameList[dupIdx]','RefFrameList[static_cast<int>(dupIdx)]')
    elif name=='decode_av1_reference_frames.cpp':
        replace('            int8_t refFrameIdx = picParams.m_refFrameMap[refPicIndex].FrameIdx;',
                '            signed char refFrameIdx = picParams.m_refFrameMap[refPicIndex].FrameIdx;')
    elif name=='vphal_render_vebox_memdecomp.cpp':
        g='#if !defined(LINUX) && !defined(ANDROID) && !EMUL && !_VULKAN'
        replace(g,g+' && !defined(__sun)',3)
    elif name=='vp_allocator.cpp':
        g='#if !EMUL && !LINUX && !ANDROID'
        replace(g,g+' && !defined(__sun)')
    elif name=='hal_kerneldll_next.c':
        g='#if (!LINUX && !ANDROID)'
        replace(g,g+' && !defined(__sun)',2)
    elif name=='DepGraph.h':
        replace('DepGraph(Collection &_C, unsigned P) : C(_C), Policy(P)',
                'DepGraph(Collection &collectionArg, unsigned P) : C(collectionArg), Policy(P)')
    elif name=='mos_interface.cpp':
        replace('#include "drm_device.h"', '''#if defined(__sun)
extern "C" int oi_media_pci_bdf(int, unsigned int *);
#else
#include "drm_device.h"
#endif''')
        begin=text.index('    drmDevicePtr device;',text.index('MOS_STATUS MosInterface::GetAdapterBDF('))
        end=text.index('\n    return MOS_STATUS_SUCCESS;',begin)
        old=text[begin:end]
        if 'drmGetDevice(mosCtx->fd, &device)' not in old or 'drmFreeDevice(&device)' not in old:
            raise ValueError('BDF implementation')
        replace(old,'#if defined(__sun)\n'+BDF+'\n#else\n'+old+'#endif\n')
    else:
        raise ValueError(name)
    return text


def apply(root,log,edit):
    for rel,digest in FILES.items():
        p=root/rel
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError('S09 source '+rel)
        if p.name in ('DepGraph.cpp','PatchInfoLinker.cpp'):
            continue  # Both include the audited header. Do not edit these files.
        old=p.read_text()
        edit(p,[(old,adapt(p.name,old))],log)
    top=root/'media_driver/media_top_cmake.cmake'
    anchor='set_target_properties(${LIB_NAME_STATIC} PROPERTIES OUTPUT_NAME ${LIB_NAME})'
    edit(top,[(anchor,anchor+'''
if(CMAKE_SYSTEM_NAME STREQUAL "SunOS")
    set_source_files_properties("${OI_BDF_OBJECT}" PROPERTIES EXTERNAL_OBJECT TRUE)
    target_sources(${LIB_NAME} PRIVATE "${OI_BDF_OBJECT}")
    target_link_libraries(${LIB_NAME} "${OI_DRM_LIBRARY}")
endif()''')],log)
