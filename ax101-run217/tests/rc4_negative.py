"""Paired RC3 TL31 / RC4, no sockets, external resolver or device access."""
import sys
from pathlib import Path
from unittest.mock import patch
src=Path(sys.argv[1])
sys.path[:0]=[str(src/'tests'),str(src/'app')]
from fixtures import A,axio,telemetry
from test_rc2 import live
import reach
old='--baseline' in sys.argv
with patch('reach.sys.platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']),patch('reach.route',return_value='iwx',create=True),patch('reach.command',return_value=(0,'')),patch('reach.system',return_value='8.8.8.8',create=True),patch('reach.resolve',return_value='8.8.8.8'),patch('reach.tls',return_value='unreachable',create=True),patch('reach.one',side_effect=['internet','unreachable']):
    v=reach.check(live())
    assert (v['probe'],v['count'])==(('internet',1) if old else ('partial',2)),v
    print('one 204',v['probe'],v['count'])
for field in ('route_id','resolver_id','fw_faults'):
    assert (reach.identity(live())==reach.identity(live(**{field:1})))==old
for line in ('fatal firmware error','could not remove STA (error 11)'):
    assert bool(telemetry.parse_kernel('iwx0: '+line))!=old
assert axio.usable(live(fw_dead=1))==old
print('EXPECTED_RC3_FAILURES=PASS' if old else 'RC4_PATH_CONTROLS=PASS')
