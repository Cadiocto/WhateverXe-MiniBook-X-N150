"""Read-only checks on the extracted GPU-RUN009 archive. Python 3.10+ without -O."""
import hashlib, json, pathlib, posixpath, re, shlex, struct, sys
from collections import Counter
if not __debug__:
    raise SystemExit("Run without -O")
base = pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '.')
def read(p): return json.loads(p.read_bytes())
def sha(b): return hashlib.sha256(b).hexdigest()
M = read(base/'GIT-MANIFEST.json')
assert M['head']=='b0d15dbafdf46e3ce40be1645e6f97ec3040c09f'
assert M['base']=='cb5a86a83c6feb8666a590aacd9c8377bd9d3fa3'
d=base/'evidence/R9-U05-17302311923'
old=base/'evidence/R9-U04-17294048280'
facts=base/'gpu-n150/evidence/run009'
t=read(d/'r8-trials.json')
r=read(d/'r9-runtime.json')
review=read(d/'r9-review.json')
assert len(t)==27 and all(stage['status']=='PASS' and stage['rc']==0 for stage in t.values())
assert (d/'packages-before.txt').read_bytes()==(d/'packages-after.txt').read_bytes()
assert "Run-time dependency gl found: YES 26.2.7" in (d/'r8-va_x11.log').read_text()
print("U05: 27 steps PASS, VM package inventory unchanged, libva-glx GL package 26.2.7")
logs=[next((base/'evidence').glob('R8-S06-*/r8-mesa.log')),d/'r8-mesa.log']
w=[p.read_text().count(': warning:') for p in logs]
assert w==[221,14]
print("Mesa warnings, S06 and U05:",w)
media=(d/'r8-media.log').read_text()
b=re.findall(r'^\[\d+/\d+\] Building (?:CXX|C) object (\S+\.o)$',media,re.M)
l=[x for x in shlex.split((d/'media-link.txt').read_text()) if x.endswith('.o')]
B,L=set(b),set(l)
assert len(b)==len(B)==1543 and len(l)==len(L)==1447 and len(B&L)==1446
assert [pathlib.Path(x).name for x in L-B]==['oi_bdf.o']
helper=Counter(o.split('.dir/')[0].split('/')[-1] for o in B-L)
assert helper=={'iHD_drv_video_mos_softlet':57,'iHD_drv_video_SOFTLET_DDI':40}
for f in ['media_interfaces_g12_adln','decode_avc_pipeline_m12','decode_hevc_pipeline_m12','decode_vp9_pipeline_m12','decode_av1_pipeline_g12']:
    assert sum(o.endswith('/'+f+'.cpp.o') for o in B&L)==1
print("Media: 1543 unique compilations, 1446 Intel inputs + oi_bdf.o linked, 97 auxiliary.")
print("ADL-N and AVC, HEVC, VP9, AV1 inputs present. No video decoded by this test.")
seen={}
n=priv=0
for name,item in r['files'].items():
    assert item['ldd']['rc']==0
    for row in item['ldd']['text'].strip().splitlines():
        lib,arrow,path=row.split()
        assert arrow=='=>' and path.startswith('/') and '/prefix/' not in path and '/pack9/' not in path
        resolved = posixpath.normpath(path)
        assert seen.setdefault(lib, resolved) == resolved
        n+=1
        priv+=int('/relocated9/' in path)
nv=sum('/relocated9/' in p for p in seen.values())
assert (len(r['files']),n,priv,len(seen),nv)==(25,568,49,80,15)
print("ldd: 25 ELF, 568 resolved rows, 80 distinct names (15 private and 65 system)")
for name,log in r['startup'].items():
    tabs=[x.split('\t') for x in log['text'].splitlines()]
    assert log['rc']==0 and Counter(x[0] for x in tabs)=={'OPEN':14,'CLOSE':14,'SYMBOL':18}
    assert sorted(x[1] for x in tabs if x[0]=='OPEN')==sorted(x[1] for x in tabs if x[0]=='CLOSE')
    assert all('/relocated9/' in x[1] for x in tabs)
assert set(r['startup'])=={'clients','driver'} and r['binding_rc']==0
for sym in ('drmIoctl','drmGetDevice2','drmFreeDevice'):
    assert any('iHD_drv_video.so to file=' in x and '/libdrm.so.2:' in x and "'"+sym+"'" in x for x in r['bindings'])
print("2 load orders, each 14 opens, 18 symbol queries, 14 closes. iHD -> 3 private libdrm bindings.")
p=review['glx_partition']
gl=[x.split('\t') for x in r['gl_symbols']['text'].splitlines() if x.startswith('SYMBOL\t')]
assert r['gl_symbols']['rc']==0 and len(gl)==len(set(x[2] for x in gl))==310 and all(x[3].endswith('/relocated9/lib/libGL.so.1') for x in gl)
assert (len(set(p['xorg'])),p['gl'],len(p['system']),p['module_loaded'])==(63,310,31,'NOT TESTED')
print("GLX: 63 + 310 + 31 imports, 310 GL lookups. Server module load NOT TESTED.")
defs=t['server9']['config']
for name in ['XKB_BASE_DIRECTORY','XKB_BIN_DIRECTORY','XKM_OUTPUT_DIR','DRI_DRIVER_PATH','DEFAULT_MODULE_PATH']:
    rows={line for block in defs.values() for line in block if line.startswith('#define '+name+' ')}
    assert len(rows)==1 and '/components/prefix/' in next(iter(rows))
    print("Xorg (compiled default):",next(iter(rows)))
assert t['server9']['abi']['VIDEODRV']==[25,2]
print('Xorg Video ABI 25.2. No Xorg session started.')
# Decode just the three sections and the data layout of the narrow RUN009 XKM fixture.
# Derive the pad positions from the table, not by comparing expected hashes.
def decode(raw):
    pos=0
    def take(fmt):
        nonlocal pos
        s=struct.Struct('<'+fmt)
        out=s.unpack_from(raw,pos)
        pos+=s.size
        return out
    def string():
        nonlocal pos
        n,=take('H')
        out=raw[pos:pos+n]
        pos=(pos+n+3)&~3
        return out.decode('ascii')
    assert take('IBBBBHH')==(0x786b6d0f,22,8,255,3,21,0)
    toc=[take('4H') for _ in range(3)]
    assert [s[0] for s in toc]==[4,0,2]
    pads=[]
    types=[]
    keys={}
    syms={}
    for entry in toc:
        tag,fmt,size,start=entry
        assert fmt==1 and pos==start and take('4H')==entry and string()=='test'
        if tag==4:
            assert take('4B')==(8,255,0,0)
            for i in range(8,256):
                k=take('4s')[0].strip(b'\0')
                if k: keys[i]=k
        elif tag==0:
            cnt,=take('Hxx')
            assert cnt==4
            for _ in range(cnt):
                mods,width,vmods,n,levels,has=take('BBHBBBx')
                pairs=[take('BBH') for _ in range(n)]
                name=string()
                pres=[]
                if has:
                    assert name=='ALPHABETIC'
                    for _ in pairs:
                        pads.append(pos+1)
                        pres.append(take('BxH'))
                types.append((name,mods,width,vmods,pairs,pres,[string() for _ in range(levels)]))
        else:
            assert take('4B')==(8,255,0,0)
            for i in range(8,256):
                h=take('4B')
                if any(h):
                    assert h==(1,1,0,1)
                    syms[i]=(string(),take('I')[0])
        assert pos==start+size
    assert pos==len(raw)==2208
    return (keys,types,syms),pads
a=(d/'map9.xkm').read_bytes()
assert a==(d/'moved9.xkm').read_bytes()
ref,pads=decode(a)
assert pads==[1149,1153] and all(a[i]==0 for i in pads)
assert ref[0]=={38:b'AC01'} and ref[2]=={38:('ONE_LEVEL',97)}
origin=[read(old/'r8-trials.json')['server9']['xkm'],read(old/'r9-runtime.json')['xkm']]
assert not list(old.glob('*.xkm'))
for value,digest in zip((0xf6,0xfa),origin):
    v=bytearray(a)
    for i in pads: v[i]=value
    assert sha(v)==digest and decode(v)==(ref,pads)
    print('U04 reconstruction matches:',sha(v))
for offset,other in [(176,66),(1132,0),(1152,0),(1336,98)]:
    v=bytearray(a)
    v[offset]=other
    assert decode(v)[0]!=ref
assert sum(x.startswith('+') and '= {0}' in x for x in (d/'r9-xkm.diff').read_text().splitlines())==9
for step in ('server9','relocate'):
    z=t[step]['xkm_series']['outputs']
    assert len(z)==4 and set(z.values())=={sha(a)}
print('XKM: 2 reconstructed U04, 2 original U05, 8/8 U05 digests, 4 semantic controls.')
print('One defined key, AC01 = 38, symbol 97. No compatibility section or live keyboard.')
seal=read(facts/'R9-U05-seal.json')
assert len(seal)==11 and seal['original'][:2]==[0,'PASS'] and all(row[:2]==[1,'FAIL'] for k,row in seal.items() if k!='original')
print('Recorded seal: original PASS, 10 expected negative results.')
print('PASS (archive evidence only)')
