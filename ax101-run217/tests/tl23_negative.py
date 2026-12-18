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
    ('reuse blind polls','if (c->checking == 2 && evidence)', 'if (0)'),
    ('accept foreign BMISS','if (le32toh(mbn->mac_id) !=', 'if (0 && le32toh(mbn->mac_id) !='),
    ('restore sparse blind spot','if (!last || c->leaving','if ((!c->suspect && c->heard < 3) || !last || c->leaving'),
    ('fail forever','c->trials >= 7','c->trials > 7'),
    ('age alone','if (evidence && now - last','if (now - last'),
    ('ignore own traffic','if (c->tx_ok > last)','if (0)'),
    ('erase published UID','c->losses++;','c->published=0; c->losses++;'),
    ('count rejection as accepted','c->probe_reject++;','c->probes++;'),
    ('premature fallback','12000000000ULL','7000000000ULL'),
]
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    (dest/h).parent.mkdir(parents=True)
    shutil.copyfile(base/h,dest/h)
    def run(text):
        (dest/c).write_text(text)
        return subprocess.run([sys.executable,'-B',tests/'tl23_radio.py',dest],
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             env=dict(os.environ,LC_ALL='C'),timeout=30)
    assert run(source).returncode==0
    for name,before,after in mutations:
        assert source.count(before)==1,(name,source.count(before))
        r=run(source.replace(before,after))
        assert r.returncode and b'Assertion' in r.stdout and b'SIGABRT' in r.stdout,(name,r.stdout[-300:])
        print('REJECTED',name)
    print('TL23_MUTATIONS=PASS',len(mutations))
