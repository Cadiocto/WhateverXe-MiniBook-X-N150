"""Run against ephemeral copies. Require runtime assertion failures, not compiler errors."""
from pathlib import Path
import tempfile, subprocess, sys, shutil, resource, os
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
base=Path(sys.argv[1])
tests=Path(__file__).resolve().parent
iwx=Path('src/ports/wifi/iwx')
c=iwx/'build/if_iwx_illumos.c'
h=iwx/'build/dev/pci/if_iwxvar.h'
g=iwx/'iwx_glue.c'
source=(base/c).read_text()
mutations=[
    ('early timeout','++c->mgt_ticks >= IEEE80211_TRANS_WAIT','++c->mgt_ticks >= 1'),
    ('repeat forever','c->mgt_retry || !(ic->ic_flags','0 || !(ic->ic_flags'),
    ('superseded timer','sc->ns_nstate != ic->ic_state ||','0 ||'),
    ('foreign open','memcmp(ic->ic_des_bssid, ic->ic_bss->ni_bssid, 6)','0'),
    ('reauth open on loss','next = IEEE80211_S_SCAN;\n\t\t}','next = IEEE80211_S_AUTH;\n\t\t}'),
    ('no directed fallback','ic->ic_scan_count >= 2','ic->ic_scan_count >= 1'),
    ('no timeout recovery','c->mgt_retry = 1;', 'c->mgt_retry = 0;')
]
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    (dest/h).parent.mkdir(parents=True)
    for f in (h,g):
        shutil.copyfile(base/f,dest/f)
    def run(text):
        (dest/c).write_text(text)
        return subprocess.run([sys.executable,'-B',tests/'rc3_join.py',dest],
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             env=dict(os.environ,LC_ALL='C'),timeout=60)
    assert run(source).returncode==0
    for name,before,after in mutations:
        assert source.count(before)==1,(name,source.count(before))
        r=run(source.replace(before,after))
        assert r.returncode and b'Assertion' in r.stdout and b'SIGABRT' in r.stdout,(name,r.stdout[-300:])
        print('REJECTED',name)
    print('RC3_MUTATIONS=PASS',len(mutations))
