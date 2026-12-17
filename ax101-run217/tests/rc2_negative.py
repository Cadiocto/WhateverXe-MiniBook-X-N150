"""Host-only mutation checks in a disposable copy. The driver checkout is read-only."""
from pathlib import Path
import tempfile, subprocess, sys, shutil, resource, os
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
base=Path(sys.argv[1])
tests=Path(__file__).resolve().parent
c=Path('src/ports/wifi/iwx/build/if_iwx_illumos.c')
h=Path('src/ports/wifi/iwx/build/dev/pci/if_iwxvar.h')
source=(base/c).read_text()
mutations=[
    ('unrelated transmitter','if (!home || memcmp(f + 10, home, 6))','if (!home)'),
    ('single strike','if (c->attempts >= 2 && now - last >= 4000000000ULL)','if (c->attempts >= 1)'),
    ('failed probe counts','IEEE80211_FC0_SUBTYPE_PROBE_REQ, 0) == 0) {','IEEE80211_FC0_SUBTYPE_PROBE_REQ, 0) != 0) {'),
    ('abandon survey protection','if (c->survey_end && c->published && now < c->survey_end)','if (0)'),
    ('mask lost final forever','if (c->survey_end && c->published && now < c->survey_end)','if (c->published)'),
    ('accept truncated beacon','beacon = len >= 36','beacon = len >= 24'),
    ('shutdown rearm','c->disabled || c->leaving || (sc->sc_flags &','c->disabled || c->leaving || (0 &'),
    ('increment storm','ic->ic_state != IEEE80211_S_RUN || !ic->ic_bss ||\n\t    c->disabled','!ic->ic_bss ||\n\t    c->disabled'),
]
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    (dest/h).parent.mkdir(parents=True)
    shutil.copyfile(base/h,dest/h)
    def run(text):
        (dest/c).write_text(text)
        return subprocess.run([sys.executable,'-B',tests/'rc2_radio.py',dest],
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             env=dict(os.environ,LC_ALL='C'),timeout=30)
    assert run(source).returncode==0
    for name,before,after in mutations:
        assert source.count(before)==1,(name,source.count(before))
        r=run(source.replace(before,after))
        assert r.returncode and b'Assertion' in r.stdout and b'SIGABRT' in r.stdout,(name,r.stdout[-300:])
        print('REJECTED',name)
    print('RC2_RADIO_MUTATIONS=PASS',len(mutations))
