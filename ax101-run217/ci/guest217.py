"""OpenIndiana-only ABI smoke tests in the build guest. No RF, DNS or external connections."""
from pathlib import Path
import ctypes,sys,os,socket,ssl,tempfile,subprocess
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
import reach,survey,telemetry,priv,manager,desktop,storage,axio
assert sys.platform=='sunos5' and os.uname().version=='illumos-c893fd03ad'
assert axio.V=='1.4.8 RUN217-RC4'
for p in root.rglob('*.py'):
    compile(p.read_bytes(),str(p),'exec')
lib=ctypes.CDLL('libdladm.so.1')
for sym in ('dladm_open','dladm_name2info','dladm_get_linkprop','dladm_wlan_scan','dladm_set_linkprop','dladm_close'):
    getattr(lib,sym)
# GET_TAG on an unmanaged loopback. No DHCP_START, DNS, interface
# mutation or packet transmission. 2 means the IPC query failed. Bad
# usage/unknown identifier (3) and absent executables must fail CI.
for name in ('Xid','Yiaddr','Router','ClasslessRoute','DNSserv'):
    result=subprocess.run(['/sbin/dhcpinfo','-i','lo0',name],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
    assert result.returncode in (0,2), (name,result.returncode)
assert os.access('/usr/sbin/route',os.X_OK)
probe=subprocess.run(['/usr/sbin/route','-n','get','127.0.0.1'],timeout=8,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=axio.ENV)
print('OI_LOOPBACK_ROUTE',probe.returncode,reach.route('127.0.0.1'))
assert reach.route('127.0.0.1')!='iwx'
print('OI_DHCPINFO_FIELDS=PASS')
ctx=ssl.create_default_context()
assert ctx.check_hostname and ctx.verify_mode==ssl.CERT_REQUIRED
index=socket.if_nametoindex('lo0')
assert index>0
for typ in (socket.SOCK_DGRAM,socket.SOCK_STREAM):
    with socket.socket(socket.AF_INET,typ) as s:
        s.setsockopt(socket.IPPROTO_IP,reach.BOUND,index)
        s.bind(('127.0.0.1',0))
        assert s.getsockopt(socket.IPPROTO_IP,reach.BOUND)==index
print('OI_UDP_TCP_BOUND_IF_LOOPBACK=PASS')
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()
    j=telemetry.Journal(home/'.local/share/ax101-217')
    assert j('start') and j('probe',probe='unknown')
    t=telemetry.report(home,system=home/'no-service').read_text()
    assert 'tray=2 rejected=0' in t,t[:510]
    print('OI_217_JOURNAL=PASS')
subprocess.run([sys.executable,'-B',str(root/'tests/test217.py')],check=True)
subprocess.run([sys.executable,'-B',str(root/'tests/test_resume.py')],check=True)
subprocess.run([sys.executable,'-B',str(root/'tests/test_tl22.py')],check=True)
subprocess.run([sys.executable,'-B',str(root/'tests/test_stability.py')],check=True)
subprocess.run([sys.executable,'-B',str(root/'tests/repro_scan_after_dhcp.py'),str(root)],check=True)
subprocess.run([sys.executable,'-B',str(root/'tests/test_rc2.py')],check=True)
for suite in ('test_tl31.py','test_rc4.py'):
    subprocess.run([sys.executable,'-B',str(root/'tests'/suite)],check=True)
print('OI_TL31_RC4=PASS')
print('OI_RUN217_RESUME=PASS')
print('OI_RUN217_PYTHON=PASS')
