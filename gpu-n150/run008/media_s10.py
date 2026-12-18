"""Use the same codec selector as common and gen12. Verify the complete job delta."""
import hashlib
from pathlib import Path
import re
import shlex

PINS={
    'Xe_HPM':'bd80cd23455c389c2881ae3b6186431f78eff6cf913c441e8e2d20d4f3e7b8cc',
    'Xe_XPM':'7fc625d766a307f2f78ff3f6ce5442d6d5f6f3bdba72039e5267704c59928e4c'
}
UTILS='747133ccd06844bee626fa3d81a8c11dee5275ed561a31e416ac09548b396464'
PREFIX='media_driver/CMakeFiles/iHD_drv_video_CODEC.dir/agnostic/Xe_M/'
UNITS=('codechal_decode_vc1_','codechal_kernel_olp_mdf_')
VC1={PREFIX+family+'/codec/hal/'+unit+family.lower()+'.cpp.o'
     for family in PINS for unit in UNITS}
S09_GRAPH='e158540dbc82b3076d844a11a85705fbf9c2513914f3b5972e06bd84c0ba3d08'
S09_LINK='6d02b5350359d74d799e24ed805025fc8f4d726adbd976023632db1fe8730432'


def guarded(text,family):
    first=text.index('set (TMP_DEC_SOURCES_')
    end=text.index('\n)',text.index('set (TMP_DEC_HEADERS_',first))+2
    group=text[first:end]
    paths={unit+family.lower()+ext for unit in UNITS for ext in ('.cpp','.h')}
    found=re.findall(r'\$\{CMAKE_CURRENT_LIST_DIR\}/([^\s]+)',group)
    if family not in PINS or sorted(found)!=sorted(paths):
        raise ValueError('unexpected VC1 source group')
    return (text[:first]+'if("${VC1_Decode_Supported}" STREQUAL "yes")\n'+
            '\n'.join('    '+s for s in group.splitlines())+'\nendif()'+text[end:])


def apply(root,log,edit):
    for family,digest in PINS.items():
        path=root/'media_driver/agnostic/Xe_M'/family/'codec/hal/media_srcs.cmake'
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('unexpected '+family+' CMake input')
        text=path.read_text()
        edit(path,[(text,guarded(text,family))],log)
    # The SunOS linker translates --no-undefined to -z defs, already in
    # MEDIA_LINK_FLAGS. Keep the explicit flag and reject any weaker plan.
    utils=root/'Tools/bldsys/include/utils.cmake'
    if hashlib.sha256(utils.read_bytes()).hexdigest()!=UTILS:
        raise ValueError('link macro')
    old='''    target_link_libraries(
        ${TARGET_NAME}
        -Wl,--no-undefined
    )'''
    new='''    if(NOT (CMAKE_SYSTEM_NAME STREQUAL "SunOS" AND "${TARGET_NAME}" STREQUAL "iHD_drv_video"
            AND MEDIA_LINK_FLAGS MATCHES "-z,defs"))
        target_link_libraries(${TARGET_NAME} -Wl,--no-undefined)
    endif()'''
    edit(utils,[(old,new)],log)


def fingerprint(units):
    return hashlib.sha256(('\n'.join(sorted(units))+'\n').encode()).hexdigest()


def match_after(before,after,count,digest):
    if (len(before)!=count or len(set(before))!=count or not VC1<=set(before)
        or fingerprint(before)!=digest or sorted(set(before)-VC1)!=sorted(after)):
        raise ValueError('unexpected VC1 delta')


def sets(listing,command):
    graph=[line.split(': ',1)[0] for line in listing.splitlines()
           if re.search(r'\.o: C(?:XX)?_COMPILER__iHD_drv_video_',line)]
    linked=[f for f in shlex.split(command) if f.endswith('.o') and Path(f).name!='oi_bdf.o']
    return graph,linked


def verify_plan(listing,command):
    graph,linked=sets(listing,command)
    match_after(graph+list(VC1),graph,1547,S09_GRAPH)
    match_after(linked+list(VC1),linked,1450,S09_LINK)
    args=shlex.split(command)
    flags='-Wl,-z,record,-z,defs,-z,text,-z,now'
    if (args.count(flags)!=1 or '-Wl,--no-undefined' in args or 'nodefs' in command
        or 'allow-shlib-undefined' in command or '-fstack-protector' not in args):
        raise ValueError('unexpected SunOS link flags')
    return dict(compilations=len(graph),linked_objects=len(linked),excluded=sorted(VC1))
