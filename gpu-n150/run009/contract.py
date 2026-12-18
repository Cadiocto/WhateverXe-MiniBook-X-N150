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

LIBS=('libGL.so.1','libEGL.so.1','libgbm.so.1','libdrm.so.2','libva.so.2','libva-drm.so.2',
      'libva-x11.so.2','libva-glx.so.2')
API={
 'libdrm.so.2':['drmIoctl','drmGetDevice2','drmFreeDevice'],
 'libGL.so.1':['glGetString','glXQueryVersion'],'libEGL.so.1':['eglQueryString'],
 'libgbm.so.1':['gbm_create_device'],'libva.so.2':['vaInitialize'],
 'libva-drm.so.2':['vaGetDisplayDRM'],'libva-x11.so.2':['vaGetDisplay'],
 'libva-glx.so.2':['vaGetDisplayGLX'],'libigdgmm.so.12':['InitializeGmm'],
 'dri/iHD_drv_video.so':['__vaDriverInit_1_22','mosdrmIoctl','drmIoctl','drmGetDevice2'],
 'gbm/dri_gbm.so':['gbmint_get_backend'],'dri/iris_dri.so':['__driDriverGetExtensions_iris'],'libgallium-26.2.7.so':[]}
AUX=['libSPIRV-Tools.so','libfontenc.so.1','libXfont2.so.2','libxkbfile.so.1',
     'libxcvt.so.0','libxcb-errors.so.0']
MODULES={'lib/xorg/modules/drivers/modesetting_drv.so':'drivers/modesetting/.libs/modesetting_drv.so',
         'lib/xorg/modules/extensions/libglx.so':'dixmods/.libs/libglx.so',
         'lib/xorg/modules/libglamoregl.so':'glamor_egl/.libs/libglamoregl.so',
         'bin/Xorg':'Xorg'}
RUNTIME=list(MODULES)+['lib/'+a for a in list(API)+AUX]+['bin/xkbcomp','lib/joint9.so']
ABI={'VIDEODRV':[25,2],'XINPUT':[24,4],'EXTENSION':[10,0],'ANSIC':[0,4]}
