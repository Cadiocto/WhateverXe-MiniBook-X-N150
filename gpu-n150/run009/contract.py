"""Recognize only the ordered, isolated assembly. No implicit R8 ABC fallback."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
GPU=HERE.parent
sys.path.insert(0,str(GPU/'run008'))
import build
from desktop import require

ROOT=Path('/var/tmp/oi-gpu.native/components')
PC={'libdrm':'2.4.134','gl':'26.2.7','egl':'26.2.7','gbm':'26.2.7'}
VA={'libva':'1.22.0','libva-drm':'1.22.0','libva-x11':'1.22.0','libva-glx':'1.22.0','igdgmm':'12.5.0'}
STEPS=build.plan('AB')[:-1]+['server9','libva','va_x11','gmmlib','uapi','media',
                             'interlock','relocate','final']


def check_plan(scope,rows):
    require(scope=='UNIFIED' and list(rows)==STEPS,'unified scope/order')
    for key in STEPS:
        r=rows[key]
        require(r.get('status')=='PASS' and r.get('rc')==0 and not r.get('error'),key+' did not pass')
    for name,v in {**PC,**{k:v for k,v in VA.items() if k in build.PC}}.items():
        require(rows['final']['pkg'].get(name)==v,'pkg '+name)


def check_pc(records,root,packages):
    require(set(records)==set(packages),'pc set')
    for name,version in packages.items():
        row=records[name]
        require(row['version']==version and Path(row['dir'])==root/'lib/pkgconfig',name+' origin')
        require(Path(row['lib'])==root/'lib',name+' libdir')
