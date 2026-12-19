"""Reproduce an extra real-time poll without modifying any test or application.
The synthetic clock remains still while the local client waits. Not a pass
criterion for the 80-step comparison: that comparison still requires exact seq.
"""
import json
import os
from pathlib import Path
import sys
import time
from contextlib import redirect_stdout
from io import StringIO

assert __debug__ and sys.platform == 'linux' and os.geteuid()
tests, app = map(lambda p: Path(p).resolve(strict=True), sys.argv[1:])
sys.argv[1:] = [str(app)]
sys.path.insert(0, str(tests))
from traffic62 import scene, step, endpoint, C, manager

assert Path(manager.__file__).resolve().parent == app

def control(fetch, delayed):
    log = StringIO()
    with scene(worker=True) as b, redirect_stdout(log):
        m = b.c
        m.visible = False
        polls = []
        work = m.work
        def trace(seq, kind, args):
            polls.append([seq, kind, b.t])
            return work(seq, kind, args)
        m.work = trace
        def client():
            before = len(polls)
            tick = b.t
            if delayed:
                with m.cv:
                    assert m.cv.wait_for(lambda: len(polls)>before and m.active is None, 5)
            data = fetch()
            assert tick == b.t
            print('DURING_LOCAL_CLIENT', delayed, 'period', m.period, 'events', polls[before:], file=sys.stderr)
            return data
        step(b, C, client)
    row = json.loads(log.getvalue().split(' ', 1)[1])
    print('DELAYED', delayed, 'seq', row['seq'], 'work', polls)
    return row

with endpoint() as fetch:
    fast = control(fetch, False)
    slow = control(fetch, True)
assert slow['seq'] == fast['seq'] + 1
for row in (slow, fast):
    del row['seq'], row['wall_ms'], row['loopback']['local_tls_ms']
assert slow == fast
print('POLL_CONTROL66=REPRODUCED one additional poll with unchanged model time and actions')
