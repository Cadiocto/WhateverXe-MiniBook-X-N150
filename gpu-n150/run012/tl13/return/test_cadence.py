# SPDX-License-Identifier: MIT
"""Same two real-time sample thresholds, including the cost of the raster probe."""
from pathlib import Path
import tempfile
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tl11/recovery/lab'))
import return_vm as vm


def pair(window, cost, old):
    with tempfile.TemporaryDirectory() as d:
        current=Path(d)/'visible.ppm'
        current.write_text('prompt')
        elapsed=[cost]
        def tick(delay):
            elapsed[0]+=delay
        def status(proc):
            tick(.001)
            return True
        def dump(proc,cmd,filename):
            assert cmd=='screendump' and not current.exists()
            tick(.008)
            Path(filename).write_text('prompt' if elapsed[0]<window else 'cursor')
        with patch.object(vm,'qmp',side_effect=dump), patch.object(vm,'live_guest',status), \
             patch.object(vm.time,'monotonic',side_effect=lambda:elapsed[0]), \
             patch.object(vm.time,'sleep',side_effect=tick):
            if old:
                tick(.45+.010)
                return elapsed[0]<window
            previous,interval=vm.capture_pair(None,current,0,10)
            assert .45<=interval<=3 and previous.read_text()=='prompt'
            return current.read_text()=='prompt'


for cost in (.028,.05,.1,.2):
    assert not pair(.475,cost,True)
    assert pair(.475,cost,False)
    assert not pair(.45,cost,False)
    assert not pair(.449,cost,False)
    assert pair(1,cost,False)
print("20 timing cases, no input, 450 ms floor unchanged.")
