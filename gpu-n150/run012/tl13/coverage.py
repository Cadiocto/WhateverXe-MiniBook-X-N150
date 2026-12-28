"""Read-only comparison of TL12 fixtures and observed CPU-shim metadata. Run from repo root."""
import json
from pathlib import Path
import re
import subprocess

def require(test, error):
    if not test:
        raise ValueError(error)

def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()

base = Path('gpu-n150/run012')
w, v = base/'tl12', base/'tl11'
print('Checkout', git('rev-parse', 'HEAD'))
unit = (v/'first/followup/unit.c').read_text()
builder = (w/'iris/build.py').read_text()
require("section(unit, 'so.id = DRM_FIXTURE_HANDLE;'" in builder and 'verify' in unit, 'TL11 fixture linkage changed, re-evaluate')
fixture = re.search(r'\.buffer_count\s*=\s*(\d+),\s*\.batch_len\s*=\s*(\d+)',unit)
require(fixture, 'fixture layout')
shape=tuple(map(int,fixture.groups()))
obs=json.loads((w/'evidence/iris-2.json').read_text())
second=json.loads((w/'evidence/iris-3.json').read_text())
require(obs['sha256']==second['observed_sha256'] and obs['source']=='CPU shim only','record mismatch')
objs=obs['objects']
pages=sum(obj['pages'] for obj in objs)
writable=[obj['index'] for obj in objs if obj['writable']]
require(pages==obs['pages']==second['pages'] and writable==second['write_indexes'],'inconsistent observer results')
observed=(len(objs),obs['batch_bytes'])
print('TL11 unit reused in TL12 flow (object count, batch bytes):',shape)
print('Mesa CPU replay (object count, batch bytes):',observed,'pages',pages,'writable indexes',writable)
print('Same geometry:',shape==observed)
print('Tracked C, includes and diffs mentioning the platform function:')
files=git('grep','-l','-F','vgatext_npe_check3','--','*.c','*.h','*.inc','*.diff')
print(files)
print('This measures a coverage gap, not GPU support. Check production consumers and the linked final image separately.')
