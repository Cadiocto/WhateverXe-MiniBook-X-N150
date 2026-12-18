"""GPU-RUN004. Read installed files only. Run with /usr/bin/python3 -I -B."""
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import time
import zipfile
import zlib

PROVIDERS = ('platform/i86pc/kernel/amd64/unix', 'kernel/amd64/genunix',
             'kernel/fs/amd64/specfs', 'platform/i86pc/kernel/misc/amd64/gfx_private',
             'kernel/misc/amd64/gfx_private', 'usr/kernel/misc/amd64/gfx_private')
TYPES = 'mutex _kthread proc uio iovec ddi_device_acc_attr ddi_dma_attr cb_ops dev_ops modldrv modlinkage dev_info'.split()
WATCH = ('alloc_pages', 'makespecvp', 'specfind')
HEADERS = 'sys/devops.h sys/ddi.h sys/sunddi.h sys/types.h sys/proc.h sys/thread.h sys/dma_engine.h sys/modctl.h sys/conf.h sys/uio.h sys/ksynch.h sys/elf.h'.split()
ROTFB = 'usr/lib/xorg/modules/drivers/amd64/illumosfb_drv.so'
LIMIT = 128 << 20


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(ok):
    if not ok:
        raise ValueError('unsupported or inconsistent layout')


def string(b, start):
    require(0 <= start < len(b))
    end = b.index(b'\0', start)
    return b[start:end].decode('ascii', 'replace')


def layout(b, external=b''):
    # illumos sys/ctf.h v2. Offsets in header are relative to uncompressed body.
    magic, ver, flags, _, _, _, _, _, pos, end, size = struct.unpack_from('<HBB8I', b)
    require((magic, ver) == (0xcff1, 2) and flags in (0, 1) and pos <= end and end+size <= LIMIT)
    data = b[36:]
    if flags:
        dec = zlib.decompressobj()
        data = dec.decompress(data, end+size+1)
        require(dec.eof and not dec.unused_data)
    require(len(data) == end+size)

    def label(n):
        return string(external if n >> 31 else data[end:], n & 0x7fffffff)

    result = {}
    while pos < end:
        name, info, width = struct.unpack_from('<IHH', data, pos)
        pos += 8
        k, count = info >> 11, info & 1023
        require(k <= 13)
        if width == 65535 and k in (0, 1, 2, 4, 6, 7, 8):
            hi, lo = struct.unpack_from('<II', data, pos)
            pos += 8
            width = hi << 32 | lo
        stride = 8 if width < 8192 else 16
        if k == 6 and label(name) in TYPES:
            tag = label(name)
            require(tag not in result)
            fields = {}
            for i in range(count):
                off = pos+i*stride
                key, _, bit = struct.unpack_from('<IHH', data, off)
                if stride == 16:
                    hi, lo = struct.unpack_from('<II', data, off+8)
                    bit = hi << 32 | lo
                field = label(key)
                require(field not in fields and re.fullmatch(r'[\w$]+', field) and bit <= width*8)
                fields[field] = bit
            result[tag] = {'bytes':width, 'bits':fields}
        pos += {1:4, 2:4, 4:8, 5:((count+1)//2)*4, 6:stride*count,
                7:stride*count, 8:8*count}.get(k, 0)
    require(pos == end)
    return result


def inspect(b):
    # ELF64 little-endian. Deliberately omit addresses and all binary payloads.
    require(b[:7] == b'\x7fELF\x02\x01\x01')
    typ, machine = struct.unpack_from('<HH', b, 16)
    table, = struct.unpack_from('<Q', b, 40)
    step, count, idx = struct.unpack_from('<HHH', b, 58)
    require(machine == 62 and step == 64 and 0 < idx < count and table+count*step <= len(b))
    sect = [struct.unpack_from('<IIQQQQIIQQ', b, table+i*step) for i in range(count)]

    def section(i):
        start, n = sect[i][4:6]
        require(start+n <= len(b))
        return b[start:start+n]

    names = section(idx)
    symbols = set()
    reloc = collections.Counter()
    result = {'elf64le_machine':machine, 'type':typ, 'sections':{}}
    for i, row in enumerate(sect):
        nm = string(names, row[0])
        if nm in ('.text', '.SUNW_ctf', '.rodata', '.data', '.dynsym', '.symtab'):
            result['sections'][nm] = sha(section(i))
        if nm == '.SUNW_ctf':
            try:
                result['layout'] = layout(section(i), section(sect[row[6]][6]) if row[6] else b'')
            except (ValueError, IndexError, struct.error, zlib.error):
                result['ctf_error'] = 'unsupported'
        if row[1] in (2, 11):
            require(row[9] == 24)
            strings = section(row[6])
            for n, info, other, sh, _, size in struct.iter_unpack('<IBBHQQ', section(i)):
                if info >> 4 not in (1, 2):
                    continue
                key = string(strings, n)
                if re.fullmatch(r'[\w.$]+', key):
                    symbols.add((key, info & 15, info >> 4, other & 3, size, sh not in (0, 65522)))
        if row[1] in (4, 9):
            for entry in struct.iter_unpack('<QQq' if row[1] == 4 else '<QQ', section(i)):
                reloc[str(entry[1] & 0xffffffff)] += 1
    result.update(symbols=sorted(symbols), relocations=dict(reloc))
    return result


def file_info(path, elf=False):
    with open(path, 'rb') as f:
        st = os.fstat(f.fileno())
        require(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= LIMIT)
        b = f.read(LIMIT+1)
        after = os.fstat(f.fileno())
        require(len(b) == st.st_size and st.st_mtime_ns == after.st_mtime_ns)
    result = {'sha256':sha(b), 'mtime':int(st.st_mtime), 'size':len(b)}
    if elf:
        result.update(inspect(b))
    return result


def gather():
    u = os.uname()
    data = dict(format=1, script=sha(Path(__file__).read_bytes()), status='TARGET RUNTIME ABI UNVERIFIED',
                kernel=[u.sysname, u.release, u.version, u.machine], tools={}, files={})

    def run(name, *args):
        env = dict(PATH='/usr/bin:/usr/sbin:/sbin', LC_ALL='C', HOME='/', PYTHONDONTWRITEBYTECODE='1')
        try:
            proc = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, timeout=60, cwd='/', env=env)
            data['tools'][name] = proc.returncode
            return proc.stdout.decode('utf-8', 'replace').splitlines() if proc.returncode == 0 else []
        except (OSError, subprocess.TimeoutExpired) as e:
            data['tools'][name] = type(e).__name__
            return []

    data['isa'] = run('isainfo', '/usr/bin/isainfo', '-kv')
    data['active_be'] = []
    for line in run('beadm', '/usr/sbin/beadm', 'list', '-H'):
        a = line.split(';')
        if len(a) >= 4 and 'N' in a[2] and a[3] == '/':
            data['active_be'].append(sha(a[0].encode()))
    data['boot_time'] = [int(x) for x in run('kstat', '/usr/bin/kstat', '-p',
                         'unix:0:system_misc:boot_time') for x in x.split()[-1:] if x.isdigit()]
    data['loaded'] = []
    for line in run('modinfo', '/usr/sbin/modinfo'):
        a = line.split()
        if len(a) >= 6 and a[0].isdigit() and a[5] in ('unix','genunix','gfx_private','specfs','vgatext','iwx','chuwipad','i915n'):
            data['loaded'].append(a[5])
    data['packages'] = []
    for line in run('pkg', '/usr/bin/pkg', 'list', '-Hv', 'system/kernel', 'system/header'):
        m = re.match(r'^pkg://[^/]+/(system/(?:kernel|header)@[\w.:,+-]+)\s', line)
        if m:
            data['packages'].append(m[1])
    for rel in PROVIDERS + (ROTFB,) + tuple('usr/include/'+p for p in HEADERS):
        try:
            rec = file_info('/'+rel, rel in PROVIDERS)
            if rel in PROVIDERS:
                for tool in ('/usr/bin/ctfdump','/opt/onbld/bin/i386/ctfdump'):
                    if os.access(tool, os.X_OK):
                        lines = run('functions:'+rel, tool, '-f', '/'+rel)
                        rec['ctf_functions'] = [x.strip() for x in lines if any(
                            re.search(r'\b'+key+r'\b', x) for key in WATCH) and '/' not in x]
                        break
            data['files'][rel] = rec
        except (OSError, ValueError, IndexError, struct.error) as e:
            data['files'][rel] = {'error':type(e).__name__}
    return data


def write_report(data, out):
    files = data['files']
    rows = ['GPU-RUN004. Только чтение файлов на диске.', data['status'],
            'Идентичность работающему ядру и происхождение dirty не доказаны.',
            'Проверьте содержимое перед передачей. Не публикуйте этот ZIP в GitHub.',
            'Загруженные имена по modinfo: '+', '.join(data['loaded']),
            'BE с активным корнем: '+str(len(data['active_be'])),
            'Наличие файлов (некоторые пути gfx_private альтернативные):']
    for path in PROVIDERS + (ROTFB,):
        item = files[path]
        rows.append(path+' '+item.get('sha256', item.get('error', '?')))
    g = files[PROVIDERS[1]].get('layout', {})
    rows.append('genunix CTF: %d/12 структур, %d смещений' %
                (len(g), sum(len(x['bits']) for x in g.values())))
    rows.append('Статус команд (0 = выполнено): '+json.dumps(data['tools'], sort_keys=True))
    rows.append('symbols = [name, ELF type, binding, visibility, size, defined].')
    payload = {'REPORT.txt':('\n'.join(rows)+'\n').encode(),
               'abi.json':(json.dumps(data, sort_keys=True, indent=1)+'\n').encode()}
    payload['SHA256SUMS.txt'] = ''.join(sha(b)+'  '+p+'\n' for p,b in payload.items()).encode()
    with zipfile.ZipFile(out, 'x', zipfile.ZIP_DEFLATED) as z:
        for name, body in payload.items():
            z.writestr(name, body)
    with zipfile.ZipFile(out) as z:
        require(all(z.read(k) == v for k,v in payload.items()))


if __name__ == '__main__':
    if os.uname().sysname != 'SunOS' or len(sys.argv) != 1:
        sys.exit('Требуется OpenIndiana amd64. Запуск без параметров.')
    os.umask(0o077)
    output = 'GPU-RUN004-CHUWI-'+time.strftime('%Y%m%d-%H%M%S')+'.zip'
    write_report(gather(), output)
    print('Готово. Передайте только', output)
