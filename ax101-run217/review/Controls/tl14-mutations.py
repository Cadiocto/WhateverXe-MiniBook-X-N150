"""Verify that the lifecycle test rejects single deliberately broken behaviours."""
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile

root, src = map(Path, sys.argv[1:])
harness = root / 'tests/tl14.py'
ns = {}
sys.argv = [str(harness), str(src)]
exec(compile(harness.read_text().split('with tempfile.TemporaryDirectory() as td:')[0],
             str(harness), 'exec'), ns)
program = ns['program']
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
mutations = [
 ('iteration releases', '/* Progress only. No state transition, including UID 0. */',
  'ax217_final(sc,pkt->uid,1);'),
 ('UID truncated', 'uid != c->wire_uid', '(uid & 3) != c->wire_uid'),
 ('no rotation', 'c->next_uid : 0;', '0 : 0;'),
 ('accept short final', 'if (len < minsz + sizeof(*notif))', 'if (len < minsz)'),
 ('unknown status', 'status != IWX_SCAN_OFFLOAD_ABORTED))','0))'),
 ('abort ACK releases owner', 'c->aborting = 0;\n\t\twakeup(c);',
  'c->aborting = c->foreground = c->published = 0;\n\t\twakeup(c);'),
 ('abort UID always zero', 'cmd.uid = htole32(c->wire_uid);','cmd.uid = 0;'),
 ('early callback', 'if (!c->submitting)\n\t\tiwx_endscan(sc);','iwx_endscan(sc);'),
 ('early final lost', 'if (!sc->ax217.foreground)\n\t\tiwx_endscan(sc);', '(void)0;'),
 ('post-publication error releases', 'if (err && c->published) {', 'if (err && c->published) { c->published=0;'),
 ('loss timeout reuses', 'if (i >= 20)\n\t\t\treturn ETIMEDOUT;', 'if (i >= 20) return 0;'),
 ('stop loses next UID', 'sc->ax217.since = 0;', 'sc->ax217.since = sc->ax217.next_uid = 0;'),
 ('stale-off allowance', 'if (sc->ax217.disabled)\n\t\treturn ENETDOWN;', 'if (0) return ENETDOWN;'),
 ('ignores detaching', 'if (!err && (c->disabled || (sc->sc_flags &\n\t    (IWX_FLAG_DETACHING | IWX_FLAG_SHUTDOWN))))', 'if (0)'),
]
with tempfile.TemporaryDirectory() as td:
    source, exe = Path(td)/'test.c', Path(td)/'test'
    for name,before,after in [('control', '', '')] + mutations:
        assert before in program, name
        source.write_text(program.replace(before, after))
        subprocess.run(['gcc', '-std=gnu11', '-O0', str(source), '-o', str(exe)], check=True)
        r = subprocess.run([str(exe)], capture_output=True, timeout=5)
        if name == 'control':
            assert not r.returncode and b'TL14_LIFECYCLE=PASS' in r.stdout
        else:
            assert r.returncode == -6 and re.search(br'Assertion .*failed',r.stderr), (name,r)
            print('REJECTED',name)
print('TL14_MUTATIONS=PASS', len(mutations))
