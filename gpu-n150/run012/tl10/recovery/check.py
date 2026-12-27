"""Offline loader regression. Input is a verified source archive, never a disk."""
from pathlib import Path
import hashlib
import subprocess as sp
import sys
import tarfile
import tempfile

here = Path(__file__).resolve().parent
archive = Path(sys.argv[1])
files = {}
with tarfile.open(archive, 'r:xz') as t:
    for row in (here/'sources.sha1').read_text().splitlines():
        sha, path = row.split()
        blob = t.extractfile(path).read()
        if hashlib.sha1(b'blob %d\0' % len(blob) + blob).hexdigest() != sha:
            sys.exit('wrong pinned blob: ' + path)
        files[path.removeprefix('usr/src/')] = blob.decode()
print(f'{len(files)} verified c893 blobs', flush=True)

def block(path, start, end):
    source = files[path]
    a = source.index(start)
    b = source.index(end, a) + len(end)
    return '#line %d "%s"\n%s\n' % (1 + source.count('\n',0,a), path, source[a:b])

def function(path, start):
    return block('boot/'+path, start, '\n}')

dev = 'uts/common/fs/zfs/sys/'
efi = 'efi/loader/main.c'
zfs = 'libsa/zfs/zfs.c'
env = 'libsa/environment.c'
headers = (
    block(dev+'vdev_impl.h', '#define\tVDEV_LABELS\t', '\n') +
    block(dev+'vdev_impl.h', '#define\tVDEV_PAD_SIZE\t', '\n') +
    block(dev+'zfs_bootenv.h', '#define\tBOOTENV_VERSION', '#define\tOS_NVSTORE\t\tBOOTENV_OS ":" "nvstore"') +
    block('boot/libsa/stand.h', '#define\tEV_DYNAMIC\t', '\n};') +
    block('boot/'+env, 'struct env_var *environ', ' = NULL;') +
    function(env,'struct env_var\t*\nenv_getenv(') +
    function(env,'int\nenv_setenv(') +
    function(env,'int\nsetenv(') +
    function(env,'int\nenv_noset(') +
    function(env,'int\nenv_nounset('))
impl = (
    block('lib/libzfsbootenv/common/lzbe_device.c', 'int\nlzbe_set_boot_device(', '\n}') +
    block('lib/libzfsbootenv/common/lzbe_device.c', 'int\nlzbe_get_boot_device(', '\n}') +
    function('libsa/zfs/zfsimpl.c', 'static int\nvdev_write_bootenv_impl(') +
    function(zfs, 'int\nzfs_get_bootenv(') +
    function(zfs, 'int\nzfs_set_bootenv(') +
    function(zfs, 'int\nzfs_get_bootonce(') +
    function('efi/libefi/devicename.c', 'int\nefi_setcurrdev(') +
    function(efi, 'static void\nset_currdev(') +
    function(efi, 'static void\nset_currdev_devdesc(') +
    function(efi, 'static bool\nprobe_zfs_currdev('))
with tempfile.TemporaryDirectory() as d:
    out = Path(d)
    (out/'headers.inc').write_text(headers)
    (out/'loader.inc').write_text(impl)
    sp.run(['gcc', '-std=gnu11', '-O1', '-Werror', '-Wall', '-Wextra',
            '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
            '-fno-omit-frame-pointer', '-no-pie', '-I'+d, str(here/'loader.c'),
            '-o', str(out/'check')], check=True)
    sp.run([str(out/'check')], check=True)
