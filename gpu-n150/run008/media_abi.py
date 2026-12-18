"""Static token comparison, never send a command or infer kernel support."""
from pathlib import Path
import hashlib
import json
import re
import sys

HERE=Path(__file__).resolve().parent
PINS=json.loads((HERE.parent/'run006/stack-pins.json').read_text())
NAMES=r'(?:DRM_IOCTL|I915_PARAM)_[A-Z0-9_]+'
LITERALS=re.compile(r"""//[^\n]*|/\*.*?\*/|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'""",re.S)
MACRO=re.compile(r'^[ \t]*#[ \t]*define[ \t]+('+NAMES+r')[ \t]+(.+)$',re.M)
TOKEN=re.compile(r'[A-Za-z0-9_]+|[^\s]')


def stripped(text):
    return LITERALS.sub(' ',text.replace('\\\n',''))


def definitions(headers,names):
    rows={}
    for text in headers:
        for name,value in MACRO.findall(stripped(text)):
            if name in names:
                if name in rows:
                    raise ValueError('duplicate '+name)
                rows[name]=' '.join(TOKEN.findall(value))
    return rows


def audit(media,port,target):
    files={}
    def read(base,name,label):
        raw=(base/name).read_bytes()
        files[label+'/'+name]=hashlib.sha256(raw).hexdigest()
        return raw.decode()
    m='media_softlet/linux/common/os/i915/'
    src=stripped(read(media,m+'mos_bufmgr.c','media'))
    names=sorted(set(re.findall(r'\b'+NAMES+r'\b',src)))
    h='i915_drm.h'
    media_dir=m+'include/uapi/'
    port_dir='usr/src/uts/common/drm/'
    target_dir='usr/src/contrib/linux/include/uapi/drm/'
    tables={}
    for label,base,path in [('media',media,media_dir),('port',port,port_dir),('target',target,target_dir)]:
        tables[label]=definitions([read(base,path+n,label) for n in
            ([h] if label=='target' else [h,'drm.h','drm_mode.h'])],names)
    defs={}
    for k in names:
        values={l:t.get(k) for l,t in tables.items() if l!='target' or k.startswith(
            ('DRM_IOCTL_I915_','I915_PARAM_'))}
        if len(set(values.values()))>1 or None in values.values():
            defs[k]=values
    evidence={}
    for symbol,path,anchor in [
        ('driver','usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c',
         'DRM_IOCTL_DEF_DRV(I915_GETPARAM, i915_getparam_ioctl'),
        ('handler','usr/src/contrib/linux/drivers/gpu/drm/i915/i915_getparam.c',
         'put_user(value, param->value)'),
        ('dispatch',PINS['uapi']['path'],'find(|e| same_number(e.cmd, cmd))')]:
        lines=read(target,path,'target').splitlines()
        lineno,=[i for i,line in enumerate(lines,1) if anchor in line]
        evidence[symbol]=dict(path=path,line=lineno)
    return dict(pins={k:PINS[k]['sha'] for k in ('media','portlib','uapi')},files=files,
                identifiers=names,requests=sum(n.startswith('DRM_IOCTL_') for n in names),
                definitions={k:len(t) for k,t in tables.items()},differences=defs,
                sources=evidence,abi='UNVERIFIED',ioctl='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))


def match_headers(ev):
    """Match the actual before/after hashes from the native job with the source audit."""
    report=json.loads((HERE.parent/'evidence/run008/media-abi.json').read_text())
    rows=[line.split() for line in (ev/'media-edits.diff').read_text().splitlines()
          if line.startswith('UAPI ')]
    if len(rows)!=5 or {r[1] for r in rows}!={'drm.h','drm_mode.h','drm_fourcc.h','drm_sarea.h','i915_drm.h'}:
        raise ValueError('media UAPI set')
    for _,name,old,arrow,new in rows:
        if name in ('drm.h','drm_mode.h','i915_drm.h'):
            if (arrow!='->' or old!=report['files']['media/media_softlet/linux/common/os/i915/include/uapi/'+name]
                or new!=report['files']['port/usr/src/uts/common/drm/'+name]):
                raise ValueError('media header '+name)


def getparam(symbols):
    """Match C++ constants against drm-uapi/src/ioc.rs for illumos LP64."""
    matches=re.findall(r'\boi_getparam_layout<(\d+)u, (\d+)u>\(\)',symbols)
    if len(matches)!=1:
        raise ValueError('missing or ambiguous GETPARAM')
    user,bidir=map(int,matches[0])
    args=(16<<16)|(ord('d')<<8)|(0x40+6)
    if user!=(0x80000000|args) or bidir!=(0xc0000000|args):
        raise ValueError('GETPARAM value')
    return dict(gfx=hex(user),iowr=hex(bidir),bytes=16,offset=8,
                kernel_table='UNVERIFIED',execution='NOT TESTED')
