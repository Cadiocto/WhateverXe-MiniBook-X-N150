# SPDX-License-Identifier: MIT
"""Use the recorded #6 shape with synthetic attribution events. No device I/O."""
import base64
import re
import runpy
import sys
import zipfile
from pathlib import Path

audit = runpy.run_path(str(Path(__file__).with_name('auxiliary.py')))['audit']
with zipfile.ZipFile(sys.argv[1]) as z:
    text = z.read('iris.log').decode()
record, = re.findall(r'^TL13_RECORD (\S+)$', text, re.M)
raw = base64.b64decode(record, validate=True)
event = 'TL13_AUX 1 0 1 1 0xfffffffeffe00000 2097152 aux-map'
submit = 'CPU shim EXECBUFFER2 #1 flags=0xc1801 context=1 objects=9 bytes=768 fences=1'
pair = [event, submit]
data = audit(raw, pair * 2)
assert data['objects'][0]['pages'] == 512 and data['objects'][0]['index'] == 7
bad = [text.splitlines(), pair, pair * 3, pair + [event], [event] * 2 + [submit] * 2,
       [submit, event] * 2, pair + [event, submit.replace('objects=9', 'objects=8')]]
for i in range(8):
    fields = event.split()
    fields[i] = 'other' if i in (0, 7) else str(int(fields[i], 0) + 1)
    bad.append(pair + [' '.join(fields), submit])
for lines in bad:
    try:
        audit(raw, lines)
    except ValueError:
        continue
    raise AssertionError('accepted invalid events')
print(f'Synthetic aux-map attribution on #6: paired control, {len(bad)} refusals. No live evidence.')
