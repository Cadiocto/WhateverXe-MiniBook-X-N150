"""One host-side C test and one XARP layout test. No module or actual ioctl."""
from pathlib import Path
import argparse,subprocess,sys,json,tempfile,os
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from check import sha,unpack_hold,require
driver=root/'reference/iwx'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--app',type=Path,help='trusted app/ for XARP packing, defaults to frozen 1.4.12')
args=parser.parse_args()
pins=json.loads((driver/'source.json').read_text())['after']
meta=json.loads((driver/'provenance.json').read_text())
for name,target in [('run106-generated-iwx-source.c','if_iwx_illumos.c'),('run106-generated-iwxvar.h','dev/pci/if_iwxvar.h')]:
    p=driver/name
    require(sha(p.read_bytes())==pins['src/ports/wifi/iwx/build/'+target]==meta['paths']['ax101-run106-artifacts/'+name],name)
    print('IDENTICAL',name,sha(p.read_bytes()),flush=True)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    unpack_hold(p/'hold')
    app=args.app.resolve() if args.app else p/'hold/baseline-1.4.12'
    require((app/'priv.py').is_file(),'missing priv.py')
    (p/'app').symlink_to(app,target_is_directory=True)
    subprocess.run([sys.executable,'-IB',str(root/'tools/rc4-bgqueue.py'),str(driver/'run106-generated-iwx-source.c')],check=True,timeout=90)
    subprocess.run([sys.executable,'-IB',str(root/'tools/rc5-abi.py'),str(p/'hold/reference'),str(p)],check=True,timeout=90)
print('HOST_ONLY=PASS')
