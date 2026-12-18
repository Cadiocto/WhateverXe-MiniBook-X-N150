"""Reconcile the iHD Ninja output, the private headers and the build-only ABI."""
from pathlib import Path
import json
import re
import shlex
import sys
import decode
import desktop
import media_abi
import pat
import va_port
from desktop import require

ROOT=Path('/var/tmp/oi-gpu.native/components/media-build')
RECORD=Path(__file__).resolve().parents[1]/'evidence/run008'


def focus(row,text):
    targets=row['focus_targets']
    expected={Path(x).name for x in va_port.TARGETS}
    require(expected<=set(row['focus']) and len(expected)==10,'S04 regression list')
    require(len(targets)==len(set(targets)) and len(targets)>=len(expected),'Ninja target set')
    complete=text.split(" $ ['ninja', '-j3'",1)[0].split(" $ ['ninja', '-j2', '-k', '10']",1)[0]
    lines=re.findall(r'^\[(\d+)/(\d+)\] Building C(?:XX)? object (\S+)\s*$',complete,re.M)
    require([(int(i),int(n)) for i,n,_ in lines]==[(i+1,len(targets))
                  for i in range(len(targets))],'Ninja object count')
    require(sorted(name for _,_,name in lines)==sorted(targets),'Ninja object identity')
    failed=re.findall(r'^FAILED: (\S+)[ \t]*$',complete,re.M)
    require(set(failed)<=set(targets) and len(failed)==len(set(failed)),'unknown failed object')
    require((not failed)==(row.get('focus_pass') is True),'focus outcome')
    return dict(count=len(targets),passed=len(targets)-len(failed),failed=failed,
                old_failures_compiled=sorted(n for n in expected if
                            all(Path(p).name!=n+'.o' for p in failed)))


def private_header(ev,uapi,media):
    manifest=json.loads((RECORD/'SET_PAT.json').read_text())
    digest=manifest['private']
    lines=(ev/'media-edits.diff').read_text().splitlines()
    require(['PRIVATE i915_drm.h '+pat.GFX+' -> '+digest]==
            [s for s in lines if s.startswith('PRIVATE ')],'header log')
    require(uapi['private_header']==digest==media['private_header'],'UAPI mismatch')
    return digest


def audit(ev):
    media,log=desktop.read(ev,'media')
    uapi,abi=desktop.read(ev,'uapi')
    stage=json.loads((ev/'request.json').read_text())['stage']
    media_abi.match_headers(ev)
    targets=va_port.graph_targets(ROOT,media['focus'],(ev/'media-ninja-targets.txt').read_text())
    require(targets==media['focus_targets'] and
            ['ninja','-j2','-k','0']+targets in media['commands'],'CMake/Ninja mapping')
    result={'stage':stage,'focus':focus(media,log),'uapi':uapi['status'],'media':media['status'],
            'runtime':'NOT TESTED'}
    if stage=='R8-S07':
        require(result['focus']['passed']==18 and len(targets)==20 and
                all(x.endswith('/mos_bufmgr.c.o') for x in result['focus']['failed']) and
                uapi['status']==media['status']=='FAIL','S07 status')
        diagnostics=(RECORD/'R8-S07-errors.log').read_text().splitlines()
        require(len(diagnostics)==9 and all(line in abi+log for line in diagnostics),'S07 evidence')
        return result
    result['header']=private_header(ev,uapi,media)
    if uapi['status']=='PASS':
        observed=media_abi.getparam(abi)
        require(observed==uapi['getparam'] and '-Werror' in uapi['commands'][0],'native probe')
        result['getparam']=observed
    if (ev/'media-adln.json').exists():
        rows=json.loads((ev/'media-adln.json').read_text())
        units=set(decode.UNITS)|{'decode_'+c+'_pipeline_'+('g12' if c=='av1' else 'm12')
                                 for c,_,_ in decode.CODECS.values()}
        require({Path(r['file']).stem for r in rows}==units,'ADLN sources')
        flags={'-DIGFX_GEN12_ADLN_SUPPORTED'}|{'-D_'+c.upper()+'_DECODE_SUPPORTED'
                                             for c,_,_ in decode.CODECS.values()}
        require(all(flags<=set(shlex.split(r['command'])) for r in rows),'ADLN codec flags')
        result['adln']=sorted(units)
        result['flags']=sorted(flags)
        if media.get('focus_pass') and (ev/'media-link.txt').exists():
            import ninja_review
            result['graph']=ninja_review.summary(ev,stage,log,media,rows)
    if media['status']=='PASS':
        require(result['focus']['passed']==len(targets) and 'adln' in result,'input coverage')
        require(re.fullmatch(r'[0-9a-f]{64}',media['iHD']),'iHD digest')
        require(re.search(r'^\w+ T __vaDriverInit_1_22(?:@\S+)?$',log,re.M),'libva 1.22 entry')
        deps=desktop.dynamic(log)['iHD_drv_video.so']
        require('libigdgmm.so.12' in deps['needed'],'GmmLib dependency')
        result['elf']=dict(sha256=media['iHD'],entry='__vaDriverInit_1_22',**deps)
    return result


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
