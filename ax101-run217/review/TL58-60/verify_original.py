"""Read-only comparison of the exact reviewed handoff against the captured GitHub receipt."""
from pathlib import Path
import sys,hashlib,zipfile,io,json
if len(sys.argv)!=2 or not __debug__: raise SystemExit('usage: python3 -IB verify_original.py PATH_TO_ORIGINAL_HANDOFF')
here=Path(__file__).resolve().parent
g=json.loads((here/'evidence/github.json').read_text())
r=g['record']
def sha(d):return hashlib.sha256(d).hexdigest()
raw=Path(sys.argv[1]).read_bytes()
assert sha(raw)==r['handoff']['sha256']=='a589c6c920e263511fe72bdcc90eef64d532e5c4b94f7d7d445b9a05a3418694'
def load(blob):
    z=zipfile.ZipFile(io.BytesIO(blob))
    assert len(set(z.namelist()))==len(z.namelist()) and z.testzip() is None
    return z
z=load(raw)
rows=z.read('SHA256SUMS').decode().splitlines()
assert len(rows)==147
for line in rows:
    digest,name=line.split('  ',1)
    assert sha(z.read(name))==digest
for n,digest in r['parts_sha256'].items():assert sha(z.read(n))==digest
print('ORIGINAL=PASS',len(raw),sha(raw),len(rows),'FILES',len(r['parts_sha256']),'PARTS')
src=load(z.read('Sources.zip'))
assert {f.filename for f in src.infolist() if not f.is_dir()}=={b[0] for b in g['blobs']}
for n,mode,h in g['blobs']:
    d=src.read(n)
    assert hashlib.sha1(b'blob '+str(len(d)).encode()+b'\0'+d).hexdigest()==h,n
print('GIT_BLOB_CONTENT=PASS',len(g['blobs']),g['src'],g['head'])
nm='AX101-RUN217-RC5-TL57-Installer.zip'
d=z.read(nm)
assert sha(d)=='8abbba54ce649ff55579bdb57eb5d79c67383abe9cb524febd2fda2441ffd0ef'
assert sha(d).encode() in z.read('INSTALL.txt') and nm.encode() in z.read('INSTALL.txt')
app=load(d)
old=load(z.read('Recovery/TL42/AX101-RUN217-Installer.zip'))
pfx='AX101-RUN217-Installer/'
assert old.read(pfx+'iwx')==app.read(pfx+'iwx') and sha(app.read(pfx+'iwx'))==r['iwx_sha256']
for archive in (old,app):
    assert r['firmware_pin_sha256'].encode() in archive.read(pfx+'BUILD.txt')
names=[q.filename for q in app.infolist() if q.filename.startswith(pfx+'app/') and not q.is_dir()]
assert len(names)==12
for n in names:
    f=Path(n).name
    assert (here/'baseline-1.4.13'/f).read_bytes()==app.read(n)==src.read('ax101-run217/app/'+f)
print('INSTALLER=PASS',sha(d),'APP',len(names),'IWX_SAME',r['iwx_sha256'],'FW_PIN',r['firmware_pin_sha256'])
