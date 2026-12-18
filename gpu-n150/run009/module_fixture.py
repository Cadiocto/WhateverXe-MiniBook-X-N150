"""Optional host-only fixture. Pass the verified xorg-server-21.1.25 source directory."""
from pathlib import Path
import tempfile,subprocess as sp,sys
import module9 as m
src=Path(sys.argv[1])/'hw/xfree86/common'
h=(src/'xf86Module.h').read_text()
header=h[h.index('#define ABI_CLASS_NONE'):h.index('/*',h.index('#define MODINFOSTRING2'))]
body=h[h.index('typedef struct {',h.index('/* This structure is expected')):h.index('} XF86ModuleVersionInfo;')+len('} XF86ModuleVersionInfo;')]
with tempfile.TemporaryDirectory() as d:
 for n,(k,label,v) in m.VERSIONS.items():
  file=Path(d)/n
  c='typedef unsigned char CARD8;typedef unsigned short CARD16;typedef unsigned int CARD32;\n'+header+'\n'+body+'\nXF86ModuleVersionInfo VersRec={"a","b",MODINFOSTRING1,MODINFOSTRING2,12101025,'+','.join(map(str,v))+',ABI_CLASS_'+k+',ABI_'+k+'_VERSION,0,{0}};'
  sp.run(['gcc','-fPIC','-shared','-xc','-','-o',file],input=c,text=True,check=True)
  result=m.record(n,file.read_bytes())
  m.require(result['abi']==m.ABI[k] and result['version']==v,'fixture')
  print(n,result['abi'])
