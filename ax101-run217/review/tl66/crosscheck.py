"""Supplemental combinations, outside the 647 methods and the frozen 88 cases.
Use the *extracted* source tests and an explicit application directory.
Linux, simulated radio, client, clock and web. No privileged operations.
"""
import itertools
import os
from pathlib import Path
import sys

assert __debug__ and sys.platform == 'linux' and os.geteuid()
tests, app = map(lambda p: Path(p).resolve(strict=True), sys.argv[1:])
sys.argv[1:] = [str(app)]
sys.path.insert(0, str(tests))
from boot66 import (A, B, C, axio, check, controller, dispatch, enabled, flow,
                    label, live, manager, no_side_effects, priv, settle, storage)
from boot64 import boot

for module in (axio, controller, manager, priv, storage):
    assert Path(module.__file__).resolve().parent == app, module

# All three waits overlap. The ACK arrives before, during or after the last wait.
plans = [
    dict(rejected=(0, 1.25), carrier=1.5, busy=3, dad=4, ack=6),
    dict(rejected=(.25, 1), carrier=3, busy=4, dad=6.5, ack=6),
    dict(rejected=(0, .5, 1.25), carrier=4, busy=7, dad=7.5, ack=6),
    dict(rejected=(.25, 1.5), carrier=4, busy=15.999, dad=16, ack=6),
]
for idx, spec in enumerate(plans, 1):
    for dst, manual in itertools.product((A, B, C), (False, True)):
        with flow(dst, auto=not manual, **spec) as b:
            boot(b, dst, manual)
            no_side_effects(b, True)
            assert all(not s['tentative'] and s['dhcp_recv'] > s['dhcp_bad']
                       for key, s, _ in b.events if key == 'ready')
            assert b.c.pending_lease['client']['bad'] == len(spec['rejected'])
            enabled(b)
            settle(b)
            assert check(b, dst, b.sample(), 'ok')['result'] == 'internet'
            assert b.steps == ['wpa', 'ACK'] and not b.c.prefs['switch']
            print('COLD_MIX', idx, label(dst), 'manual' if manual else 'auto', 'PASS')
    for home in (A, B):
        with flow(C, **spec) as b:
            boot(b, C)
            no_side_effects(b, True)
            b.lose(True, home, poll=False)
            b.s.update(ip=False, address='', ack_match=False, gateway='',
                       gateways=[], route=False, onlink=False)
            for _ in range(16):
                b.tick(2)
                dispatch(b, 'poll')
                if live(b, home):
                    break
            assert live(b, home), (idx, label(home), b.steps)
            assert not b.c.prefs['switch']
            enabled(b)
            settle(b)
            assert check(b, home, b.sample(), 'ok')['result'] == 'internet'
            assert b.steps == ['wpa', 'ACK', 'drop', 'wpa', 'cache', 'start', 'ACK']
            assert not any(b.ops(op) for op in ('open', 'renew', 'radio_off', 'radio_on'))
            print('RETURN_MIX', idx, label(home), 'PASS')
print('MIXED66=PASS 24 cold + 8 returns')
