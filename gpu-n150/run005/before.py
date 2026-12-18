"""Reproduce TL-GPU-001 ONLY against the accepted 34f65383 tree passed as argv[1]."""
import sys
import hashlib
from pathlib import Path
src = Path(sys.argv[1])/'gpu-n150/run004'
if hashlib.sha256((src/'safety.py').read_bytes()).hexdigest() != 'c71fdf7f20a7b0dbf8eab5e50f1663bc18852b381135bc053acb3460bca1b255':
    raise ValueError('expected RUN004 implementation')
sys.path.insert(0,str(src))
from test_safety import screen, regions, mapping, va
from safety import Device
dev = Device(1,screen,regions,'verified')
dev.create('a',mapping)
dev.bind('a','ppgtt',1,va)
dev.bind('a','ppgtt',2,va)
token = dev.submit(2,va,'a')
print('TL-GPU-001 FAIL: context 2 without grant, submit returned',token)
if token != (1,2,1):
    raise ValueError('unexpected witness')
sys.exit(1)
