"""Verify the frozen outer ZIP and extracted tree. Usage: python3 -IB tl57-audit-zip.py HANDOFF.zip /path/to/extracted. Requires Pillow."""
from pathlib import Path
import hashlib, json, zipfile, re, sys, io
from PIL import Image
assert __debug__
root=Path(sys.argv[2])
archive=Path(sys.argv[1])
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def valid(z):
    assert z.testzip() is None
    assert len(set(z.namelist()))==len(z.infolist())
    for name in z.namelist():
        assert not name.startswith('/') and '..' not in Path(name).parts and '\\' not in name
assert digest(archive)=='a589c6c920e263511fe72bdcc90eef64d532e5c4b94f7d7d445b9a05a3418694'
with zipfile.ZipFile(archive) as z:
    valid(z)
    assert len(z.infolist())==148
    for name in z.namelist(): assert z.read(name)==(root/name).read_bytes()
print('OUTER=PASS 148 files')
zs=sorted(root.rglob('*.zip'))
for p in zs:
    with zipfile.ZipFile(p) as z:
        valid(z)
print('COMPONENT_ZIPS=PASS',len(zs))
with zipfile.ZipFile(root/'Screenshots.zip') as z:
    png=[n for n in z.namelist() if n.endswith('.png')]
    assert len(png)==130
    for n in png:
        with Image.open(io.BytesIO(z.read(n))) as im:
            im.load()
            assert im.width>80 and im.height>80
    print('GTK_ARCHIVED_PNG=PASS',len(png))
with zipfile.ZipFile(root/'Logs.zip') as z:
    for log in ('tl57','tl55','tl52','local','package','gui','validation','pair','guard','patch','process','extra'):
        assert len(z.read(log+'.log'))>0
    for location in ('source','installer'):
        body=z.read('tl57/return/'+location+'-return.log').decode().splitlines()
        values=[json.loads(line) for line in body if line.startswith('{')]
        assert len(values)==8
        assert all(v['passed'] and v['local'] and v['selected'] and v['policy'] and not v['errors'] for v in values)
        assert [v['probe'] for v in values].count('internet')==4
        assert [v['probe'] for v in values].count('partial')==4
        assert all((v['probe']=='internet') == v['id'].endswith('-accessible') for v in values)
        print('RETURN_WEB=PASS',location,'internet=4 partial=4')
        body=z.read('tl57/strict/'+location+'-pairs.log').decode().splitlines()
        matrix=[json.loads(line) for line in body if line.startswith('{')]
        assert len(matrix)==144
        assert all(not v.get('errors') for v in matrix)
        print('PAIRS=PASS',location,len(matrix))
print('LOGS_PRESENT=PASS')
with zipfile.ZipFile(root/'Sources.zip') as z:
    assert z.comment.decode()=='15d755b02ac23b33dcaae2b9298ee8d19358510d'
    assert z.read('ax101-run217/review/TL57-IWX-RU.md')==(root/'IWX-RU.md').read_bytes()
    assert z.read('ax101-run217/review/TL56-57/CONTRACT-RU.md')==(root/'CONTRACT-RU.md').read_bytes()
    assert b"V = '1.4.13 RUN217-RC5-TL57'" in z.read('ax101-run217/app/axio.py')
    assert b'1.4.13' in z.read('ax101-run217/app/tray.py')
print('SOURCE_AND_RELEASE=PASS')
print('FINAL_INTEGRITY=PASS')
