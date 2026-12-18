"""Reconstruct every inexact Mesa/X server hunk and track explicit decisions."""
import ast
import json
from pathlib import Path
import re
import sys

DECISIONS={
 'patch-src_egl_drivers_dri2_platform__drm.c.patch':('anchor','gbm_format_get_name(visuals'),
 'patch-src_mesa_main_context.c.patch':('anchor','one_time_fini(void)'),
 'patch-src_gallium_drivers_freedreno_freedreno__util.h.patch':('omit','non-Iris driver excluded'),
 'patch-src_gallium_drivers_nouveau_nouveau__vp3__video.c.patch':('omit','non-Iris driver excluded'),
 'patch-src_gallium_drivers_vc4_vc4__bufmgr.c.patch':('omit','non-Iris driver excluded'),
 '14-signal-handler.patch':('omit','not in isolated server profile'),
 '18-hotkey.patch':('omit','not in isolated server profile'),
 '22-record-regset.patch':('anchor','#undef ERR'),
 '26-add-input-dev-in-multi-session.patch':('omit','not in isolated server profile')
}


def inventory(prior):
    records=[]
    for target in ('mesa','xorg'):
        path=prior/('build-'+target+'.log')
        cmd=src=None
        for line in path.read_text(errors='replace').splitlines():
            if ' $ [' in line:
                cmd=ast.literal_eval(line.split(' $ ',1)[1])
                src=None
            if line.startswith('patching file '):
                src=line.removeprefix('patching file ')
            if 'with fuzz' not in line:
                continue
            if not src or not cmd or '-i' not in cmd:
                raise ValueError('missing origin')
            name=Path(cmd[cmd.index('-i')+1]).name
            records.append(dict(target=target,name=name,source=src,hunk=line,
                                disposition=DECISIONS[name][0]))
    if set(DECISIONS)!={r['name'] for r in records} or len(records)!=10:
        raise ValueError('inexact hunk inventory')
    return records


def trace(ev,records):
    report={}
    for target in ('mesa','xorg'):
        path=ev/('r8-'+target+'.log')
        if not path.exists():
            continue
        log=path.read_text(errors='replace')
        if re.search(r'Hunk #.*with fuzz',log):
            raise ValueError('inexact '+target)
        for line in log.splitlines():
            if ' $ [' not in line:
                continue
            cmd=ast.literal_eval(line.split(' $ ',1)[1])
            if Path(cmd[0]).name=='patch' and ('--fuzz=0' not in cmd or
                    Path(cmd[cmd.index('-i')+1]).name in DECISIONS):
                raise ValueError('unexpected patch command')
        for rec in records:
            if rec['target']!=target:
                continue
            name=rec['name']
            mode,needle=DECISIONS[name]
            seen=(needle+' '+name in log if mode=='omit' else
                  '/'+rec['source']+'\n' in log and needle in log)
            report[name]=mode if seen else 'UNVERIFIED'
    return report


if __name__=='__main__':
    records=inventory(Path(sys.argv[1]))
    print(json.dumps(records if len(sys.argv)==2 else trace(Path(sys.argv[2]),records),indent=2))
