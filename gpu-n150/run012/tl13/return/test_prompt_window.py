# SPDX-License-Identifier: MIT
"""Deterministic timing regression. No guest or OCR results are synthesized for review."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tl11/recovery/lab'))
import return_vm as vm


def run(duration, prior=False):
    ticks=[0.]
    observed=[]
    end=.001+duration
    seen={'kernel','os'}
    data={'mode':'cold','single_overlay':True}
    class Guest:
        def poll(self):
            return None
    def advance(s):
        ticks[0]+=s+.0001
    def command(p,cmd,**a):
        if cmd=='query-status':
            return dict(running=True,status='running')
        assert cmd=='screendump'
        dest=Path(a['filename'])
        if observed:
            advance(.008)
        observed.append(ticks[0])
        dest.write_text('prompt' if .001 <= ticks[0] < end else 'cursor')
    def waiting(*_,timeout):
        advance(timeout)
        return type('Wait',(),dict(done=ticks[0]>.8))
    def match(p):
        return Path(p).read_text()=='prompt'
    interval=vm.watch_interval
    with tempfile.TemporaryDirectory() as d, patch.object(vm,'qmp',side_effect=command), \
         patch.object(vm,'ocr',return_value='ordinary'), patch.object(vm,'magnify',return_value=b'frame'), \
         patch.object(vm.console_pixels,'match',side_effect=match), patch.object(vm.cf,'wait',side_effect=waiting), \
         patch.object(vm.time,'monotonic',side_effect=lambda:ticks[0]), patch.object(vm.time,'sleep',side_effect=advance), \
         patch.object(vm,'watch_interval',side_effect=(lambda row:.035) if prior else interval):
        ok=vm.sample_screen(Guest(),Path(d),data,seen,100,watch=True)
    if ok and vm.goal('cold',seen):
        assert observed[-1]-observed[-2]>=.45 and data['raster_pairs']==1
        assert data['confirmed_pre_ocr_pair'] and data['session_frames']==2
        return True
    return False


if __name__=='__main__':
    assert not run(.480,True) and run(.480)
    for n in (0,.120,.440,.449):
        assert not run(n)
    assert run(.8,True) and run(.8)
    assert vm.watch_interval({'watch_frames':550})==.035
    print('480 ms simulated prompt, 8 ms QMP: previously missed, now paired. Four short windows refused.')
