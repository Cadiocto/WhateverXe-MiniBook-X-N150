"""Collect native results without executing anything from proto."""
from pathlib import Path
import hashlib
import shutil
import subprocess as sp
import sys
import os

work, workspace = map(Path, sys.argv[1:])
src = work/'drm'
out = workspace/'evidence'
scratch = workspace/'static-inputs'
intel = src/'usr/src/uts/intel'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def inventory(name, base, paths):
    with (out/name).open('w') as stream:
        for f in sorted(paths):
            if f.is_file():
                print(digest(f), str(f.relative_to(base)), sep='  ', file=stream)


def record(label, *cmd):
    with (out/label).open('w') as f:
        rc = sp.run(cmd, stdout=f, stderr=sp.STDOUT).returncode
    with (out/'native-tools.tsv').open('a') as f:
        print(label, rc, sep='\t',file=f)
    return rc


ctf = shutil.which('ctfdump')
sdk = work/'sdk'
gate = work/'gate'
if (gate/'.git').is_dir():
    others = sp.check_output(['git','-C',str(gate),'ls-files','--others','-z','--','usr/src/uts'])
    headers = (gate/f for f in others.decode().split('\0') if f.endswith(('.h','.inc')))
    inventory('gate-generated.sha256',gate,headers)
inventory('sdk.sha256', sdk, sdk.rglob('*'))
inventory('objects.sha256', src, intel.rglob('*.o'))
inventory('proto.sha256', src, (src/'proto').rglob('*'))
inventory('mapfiles.sha256', src, src.rglob('*.mapfile'))
for f in list(intel.rglob('*.flags.mk'))+list(intel.rglob('linux-inputs.txt'))+list(intel.rglob('*.argv'))+[
        src/'target/check/facade-gcc.out', src/'proto/root_i386/LICENSE.i915n', src/'proto/root_i386/LICENSE.drm_kms']:
    if f.is_file():
        dest = out/'generated'/f.relative_to(src)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,dest)
with (out/'headers-used.txt').open('w') as f:
    headers = set()
    for dep in intel.rglob('*.d'):
        headers.update(word for word in dep.read_text(errors='replace').replace('\\\n',' ').split() if word.endswith('.h'))
    print(*sorted(headers),sep='\n',file=f)
record('source-after-collect.txt',sys.executable,str(Path(__file__).with_name('verify.py')),str(work/'original.sha256')) if Path.cwd()==src else None
for name in ['drm_core','linuxkpi','drm_helpers','drm_kms','display','headless','virtio_gpu',
             'rdrmnull','cdrmnull','linuxkpi_selftest','drm_helpers_test']:
    mod = {'rdrmnull':'virtio_gpu','linuxkpi_selftest':'linuxkpi','drm_helpers_test':'drm_helpers'}.get(name,name)
    elf = intel/mod/'obj64'/name
    if name in ('display','headless'):
        elf = intel/'i915n'/(name+'64')/'i915n'
    if not elf.is_file():
        continue
    (scratch/'modules').mkdir(exist_ok=True)
    shutil.copyfile(elf, scratch/'modules'/name)
    d = out/name
    d.mkdir(exist_ok=True)
    for flag in ('e','d','c','s','r'):
        record(name+'/elfdump-'+flag+'.txt','/usr/bin/elfdump','-'+flag,str(elf))
    record(name+'/nm.txt','/usr/bin/nm',str(elf))
    if ctf and 'SUNW_ctf' in (d/'elfdump-c.txt').read_text(errors='replace'):
        record(name+'/ctf.txt',ctf,'-t',str(elf))
        record(name+'/ctf-stat.txt',ctf,'-S',str(elf))
root = os.getenv('GPU_PROVIDER_ROOT')
if root:
    with (out/'providers.tsv').open('w') as f:
        for rel in ('platform/i86pc/kernel/amd64/unix','kernel/amd64/genunix',
                    'kernel/fs/amd64/specfs','kernel/misc/amd64/gfx_private',
                    'platform/i86pc/kernel/misc/amd64/gfx_private','kernel/misc/amd64/virtio',
                    'usr/kernel/misc/amd64/gfx_private','kernel/misc/amd64/ctf'):
            file = Path(root)/rel
            if file.is_file():
                (scratch/'providers').mkdir(exist_ok=True)
                dest = scratch/'providers'/file.name
                if dest.exists() and digest(dest)!=digest(file):
                    raise RuntimeError('ambiguous provider '+rel)
                shutil.copyfile(file,dest)
                print(rel, digest(file), sep='\t',file=f)
                if ctf:
                    record(file.name+'-ctf.txt',ctf,'-t',str(file))
print('Native collection finished')
