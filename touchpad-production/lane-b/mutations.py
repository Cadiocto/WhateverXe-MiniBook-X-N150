"""One change at a time in disposable copies. Require a specific test failure."""
from pathlib import Path
import tempfile, subprocess, sys, shutil, shlex
here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    base=Path('usr/src/uts/intel')
    for leaf in ('tp_iichid','intel_lpss_i2c'):
        shutil.copytree(src/base/leaf,root/base/leaf)
    hid=['bash',here/'hid.sh',root,src]
    life=['python3',here/'lifecycle.py',root]
    log=['python3',here/'logging.py',root]
    for name,before,after,cmd,needle in [
        ('intel_lpss_i2c','raw & ~expected','raw & ~expected & ~4096U',log,'unexpected-raw S2=0 STOP+error=0 FAIL'),
        ('tp_ihid_wire','wire_length <= 2U','wire_length < 2U',hid,'FAIL wire-length'),
        ('tp_iichid_input','frame.contacts[i].active &&','0 && frame.contacts[i].active &&',hid,'FAIL preserve-primary'),
        ('tp_ihid_illumos_adapter','i2c_bus_unlock(txn);','if (!txn) i2c_bus_unlock(txn);',life,'entered&&!locked'),
        ('tp_iichid','mp = *reserve;','mp = NULL;',life,'!remaining&&tp_iichid_emit_event')]:
        file=root/base/('intel_lpss_i2c' if cmd==log else 'tp_iichid')/(name+'.c')
        old=file.read_text()
        if old.count(before)!=1: raise SystemExit('anchor '+name)
        file.write_text(old.replace(before,after))
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        print(name,shlex.join(map(str,cmd)),r.returncode,r.stdout,r.stderr)
        if not r.returncode or needle not in r.stdout+r.stderr:raise SystemExit('not killed as expected '+name)
        print('KILLED',name)
        file.write_text(old)
