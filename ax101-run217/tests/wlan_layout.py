"""Compare the C ABI against WlanAttr using the exact illumos-gate header."""
from pathlib import Path
import tempfile,hashlib,sys,subprocess,ctypes
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from survey import WlanAttr
h=Path(sys.argv[1]).read_bytes()
assert hashlib.sha1(b'blob '+str(len(h)).encode()+b'\0'+h).hexdigest()=='2176910d354b54ad0f63fdf506e94be5238e1588'
text=h.decode()
def portion(start,end):
    return text[text.index(start):text.index(end,text.index(start))]
code='#include <stdint.h>\n#include <stddef.h>\ntypedef unsigned int uint_t;\n'
code+=portion('#define\tDLADM_WLAN_MAX_ESSID_LEN','typedef struct dladm_wlan_ess {')
code+=portion('typedef enum {\n\tDLADM_WLAN_SECMODE_NONE', '} dladm_wlan_attr_t;')+'} dladm_wlan_attr_t;\n'
for name,cname in zip([n for n,t in WlanAttr._fields_],
                      'valid essid bssid secmode strength mode speed auth bsstype channel'.split()):
    code+=f'_Static_assert(offsetof(dladm_wlan_attr_t,wa_{cname})=={getattr(WlanAttr,name).offset},"{name}");\n'
code+=f'_Static_assert(sizeof(dladm_wlan_attr_t)=={ctypes.sizeof(WlanAttr)},"size");\n'
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['gcc','-std=c11','-x','c','-fsyntax-only','-'],cwd=d,input=code.encode(),check=True)
print('libdlwlan.h blob=2176910d354b54ad0f63fdf506e94be5238e1588 WlanAttr size and all 10 offsets PASS')
