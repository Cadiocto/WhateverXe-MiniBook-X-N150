"""Audit the entire iHD build graph. The link command alone is only a plan."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import shlex
from desktop import require

ROOT=Path('/var/tmp/oi-gpu.native/components/media-build')


def partition(graph,objects,planned,excluded=0):
    require(len(graph)==len(set(graph))==1547-excluded,'Ninja graph size')
    require(sorted(objects)==sorted(graph),'incomplete or repeated compilation')
    linked=set(planned)
    require(len(linked)==len(planned)==1450-excluded and linked<=set(graph),'link object identity')
    extra=Counter(Path(n).parts[2] for n in set(graph)-linked)
    require(extra=={'iHD_drv_video_mos_softlet.dir':57,'iHD_drv_video_SOFTLET_DDI.dir':40},
            'unexpected omitted group')
    # Catch a swap between groups even if all aggregate counts stayed unchanged.
    require(not any(Path(n).parts[2] in extra for n in linked),'auxiliary object in link')
    return dict(sorted(extra.items()))


def summary(ev,stage,log,media,rows):
    graph=[line.split(': ',1)[0] for line in (ev/'media-ninja-targets.txt').read_text().splitlines()
           if re.search(r'\.o: C(?:XX)?_COMPILER__iHD_drv_video_',line)]
    objects=re.findall(r'^\[\d+/\d+\] Building C(?:XX)? object (\S+)$',log,re.M)
    line=(ev/'media-link.txt').read_text()
    require(len(line.splitlines())==1,'one iHD link')
    args=shlex.split(line)
    fixed=stage.startswith(('R9-U','R10-X','R11-N')) or int(stage[4:])>=10
    if fixed:
        import media_s10
        delta=media_s10.verify_plan((ev/'media-ninja-targets.txt').read_text(),line)
        require(delta==media['vc1_delta'],'native VC1 delta')
    else:
        require('-Wl,--no-undefined' in args,'prior link check')
    require(args[args.index('-o')+1]=='media_driver/iHD_drv_video.so' and
            set(('-Wl,-z,record,-z,defs,-z,text,-z,now',
                 '-fstack-protector','-ligdgmm'))<=set(args),'link flags')
    planned=[n for n in args if n.endswith('.o') and Path(n).name!='oi_bdf.o']
    auxiliary=partition(graph,objects,planned,4 if fixed else 0)
    require(media['entries']==len(objects),'CMake count')
    require(all(str(Path(r['output']).relative_to(ROOT)) in planned for r in rows),
            'ADLN coverage in planned link')
    failures=re.findall(r'^FAILED: (\S+)',log,re.M)
    bad=[n for n in failures if n.endswith('.o')]
    require(set(bad)<=set(graph) and len(bad)==len(set(bad)),'object failures')
    result=dict(objects=len(objects),compiled=len(objects)-len(bad),failed=bad,
                driver_inputs=len(planned),auxiliary=auxiliary,
                driver_object_failures=sum(n in planned for n in bad),
                command_sha256=hashlib.sha256(line.encode()).hexdigest(),
                linked=media['status']=='PASS')
    if stage=='R8-S08':
        require(len(bad)==9 and len(failures)==9 and not result['linked'],'S08 failure')
    else:
        errors=Path(__file__).resolve().parents[1]/'evidence/run008/R8-S08-errors.log'
        previous=re.findall(r'^FAILED: (\S+)',errors.read_text(),re.M)
        require(len(previous)==9 and set(previous)<=set(media['focus_targets']),'S08 targets')
        require(sum(Path(n).name=='oi_bdf.o' for n in args)==1,'native BDF object')
        result['bdf']=True
        import desktop
        before=log.split(" $ ['cmake', '-S', 'media'",1)[0]
        require(re.findall(r'^ +U (\w+)$',before,re.M)==['drmFreeDevice','drmGetDevice2']
                and desktop.dynamic(before)['bdf-link.so']['needed']==['libdrm.so.2','libc.so.1']
                and "'gcc', '-shared', '-m64', '-Wl,-z,defs'" in before,'BDF inputs')
    if stage=='R8-S09':
        import media_s10 as baseline
        require(baseline.fingerprint(graph)==baseline.S09_GRAPH and
                baseline.fingerprint(planned)==baseline.S09_LINK and baseline.VC1<=set(planned),
                'S09 objective baseline')
        errors=Path(__file__).resolve().parents[1]/'evidence/run008/R8-S09-errors.log'
        raw=errors.read_text().splitlines()
        symbols=[s.split() for s in raw if s.startswith('_Z')]
        require(failures==['media_driver/iHD_drv_video.so'] and not result['linked']
                and all(s in log for s in raw) and len({s[0] for s in symbols})==len(symbols)==17
                and all('CodechalDecodeVc1' in name and obj in baseline.VC1
                        and obj.endswith('/codechal_decode_vc1_xe_xpm.cpp.o')
                        for name,obj in symbols),'S09 unresolved references')
    if fixed:
        result['delta_from_S09']=delta
    if result['linked']:
        require(not failures and 'Linking CXX shared library media_driver/iHD_drv_video.so' in log,
                'no successful shared link')
    return result
