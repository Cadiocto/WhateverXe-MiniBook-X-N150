# SPDX-License-Identifier: MIT
"""Observe the installed boot environment twice without privileged operations."""
import base64
import hashlib
import json
import os
import re
import stat
import sys
import zlib

import check1a as c
import probe

UNKNOWN = 'нет данных'
HOLD = 'HOLD. Физический возврат и GPU не подтверждены.'
FILES = ('/boot/loader.conf', '/boot/loader.conf.local')
BOOT = 'unix:0:system_misc:boot_time'
MOD = '/usr/sbin/modinfo'


def overrides(path):
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return 'нет файла', None
    except OSError:
        return UNKNOWN, None
    if not stat.S_ISREG(st.st_mode) or st.st_size > 131072:
        return UNKNOWN, None
    try:
        with open(path, 'rb') as f:
            current = os.fstat(f.fileno())
            if (st.st_dev, st.st_ino) != (current.st_dev, current.st_ino):
                return UNKNOWN, None
            data = f.read(131073)
            if len(data) != st.st_size:
                return UNKNOWN, None
    except OSError:
        return UNKNOWN, None
    rows = [s for s in data.lower().splitlines() if not s.lstrip().startswith(b'#')]
    boot_setting = any(re.search(rb'boot|root|currdev|loaddev|include|conf_files|menu|kernel', row)
                       for row in rows)
    return ('проверить загрузку' if boot_setting else 'есть файл',
            hashlib.sha256(data).hexdigest())


def boot_time():
    for path in ('/usr/bin/kstat', '/usr/sbin/kstat'):
        lines = c.run([path, '-p', BOOT])
        if lines:
            if len(lines) == 1 and re.fullmatch(BOOT + r'\s+[1-9][0-9]{8,11}', lines[0]):
                return int(lines[0].split()[1])
            break
    return None


def number(lines):
    if len(lines) == 1 and re.fullmatch('[1-9][0-9]{0,19}', lines[0]):
        n = int(lines[0])
        if n < 2**64:
            return n
    return None


def snapshot():
    mounts = c.parse_mounts(c.read_mounts())
    root = mounts.get('/', ('',))[0]
    boot = c.run(['/usr/sbin/zpool', 'get', '-H', '-o', 'value', 'bootfs',
                  root.split('/')[0]]) if root else []
    guid = number(c.run(['/usr/sbin/zfs','get','-H','-o','value','guid',root])) if root else None
    entries = c.run(['/usr/sbin/beadm','list','-H'])
    be = c.be(root, entries)
    # The current BE UUID is stable across reboots. Its size, policy and
    # other entries are not part of this comparison. Keep raw values local.
    be_uuid = next((fields[1] for fields in (line.split(';') for line in entries)
                    if len(fields) == 7 and 'N' in fields[2]), None)
    root_opts = mounts['/'][2] if root else ()
    root_rw = 'rw' in root_opts and 'ro' not in root_opts
    # Child datasets are private to the BE but their mountpoints and
    # access modes can still change after a return.
    children = [(name, src, 'ro' in opts, 'rw' in opts)
                for name, (src, kind, opts) in sorted(mounts.items())
                if name != '/' and kind == 'zfs' and (src == root or src.startswith(root+'/'))]
    hints = c.run(['/sbin/devprop','-s','zfs-bootonce'])
    table = c.run([MOD])
    mods = probe.modules(table)
    # A missing core or ambiguous module name must never imply stock.
    if mods and (not {'unix', 'genunix'} <= mods or
            any(not re.fullmatch(r'[A-Za-z0-9._+-]+', row.split()[5])
                for row in table if row.split() and row.split()[0] != 'Id')):
        mods = None
    active = sorted(row.split()[5] for row in table if len(row.split()) >= 6 and
                    row.split()[5] in ('iwx', 'xhci', 'usba')) if mods else None
    names = [name for name, (src, kind, opts) in sorted(mounts.items())
             if (kind == 'zfs' and src != root and not src.startswith(root+'/'))
             or kind in ('lofs','autofs','nfs','nfs3','nfs4','smbfs','pcfs','ufs')]
    shared = [(n, mounts[n][0], mounts[n][1],
               'ro' in mounts[n][2], 'rw' in mounts[n][2]) for n in names]
    return dict(root=root, guid=guid, bootfs=c.bootfs(root,boot), be=be,
                modules=sorted(mods) if mods else None, optional=active,
                shared=shared, efi=c.prop('efi-systype'),
                root_rw=root_rw, children=children, be_uuid=be_uuid,
                bootonce=any(line.strip() for line in hints),
                loader=[c.digest(path) for path in c.BASELINE],
                loader_efi=c.digest('/boot/loader64.efi'),
                overrides=[overrides(path) for path in FILES],
                rotfb=c.digest(probe.FALLBACK), kernel=os.uname().version,
                boot_time=boot_time())


def marker(data, salt):
    # The per-session salt and the root dataset GUID keep raw names,
    # disk identifiers and boot times out of both the log and the token.
    identity = {k:v for k,v in data.items() if k != 'boot_time'}
    encoded = json.dumps(identity, sort_keys=True, separators=(',',':')).encode('ascii')
    stable = hashlib.sha256(salt + encoded).digest()[:16]
    stamp = hashlib.sha256(salt + stable + str(data['boot_time']).encode('ascii')).digest()[:8]
    return stable, stamp


def token(body):
    checksum = zlib.crc32(body).to_bytes(4, 'big')
    return base64.urlsafe_b64encode(body + checksum).decode('ascii').rstrip('=')


def parse(text):
    if re.fullmatch('[a-zA-Z0-9_-]{48}|[a-zA-Z0-9_-]{59}', text):
        raw = base64.urlsafe_b64decode(text+'===')
        body = raw[:-4]
        if len(body) == 40 and body[24:32] == body[32:40]:
            raise ValueError('repeated boot')
        if token(body) == text:
            return body
    raise ValueError('marker')


def yes(ok):
    return 'да' if ok else 'нет'


def report(first, second, prior):
    c.say('OI N150 • Штатная система • Только чтение')
    if first != second:
        c.say('Два снимка разошлись. Сравнение остановлено.')
        c.say(HOLD)
        return 3
    d = first
    m = d['modules']
    vgt = m is not None and 'vgatext' in m
    kernel = re.search(r'(?<![a-f0-9])c893fd03ad(?![a-f0-9])', d['kernel']) is not None
    c.say('bootfs  ' + d['bootfs'] + '   |   BE  ' + d['be'])
    c.say('Корень с явным rw  ' + (yes(d['root_rw']) if d['root'] else UNKNOWN))
    c.say('GUID корня доступен  ' + yes(d['guid']) +
          '   |   время загрузки доступно  ' + yes(d['boot_time']))
    c.say('Версия c893  ' + yes(kernel) + '   |   файл ROTFB №12  ' +
          (yes(d['rotfb'] == probe.ROTFB12) if d['rotfb'] else UNKNOWN))
    if m is None:
        c.say('Модули  ' + UNKNOWN)
    else:
        c.say('Загружены  ' + ', '.join(n+' '+yes(n in m or n in d['optional'])
                                       for n in ('i915n','vgatext','iwx','xhci','usba')))
    c.say('EFI 64  ' + (yes(d['efi'] == '64') if d['efi'] else UNKNOWN) + '   |   zfs-bootonce  ' +
          ('обнаружен' if d['bootonce'] else UNKNOWN))
    c.say('BootCurrent, BootOrder, BootNext, ESP и метки ZFS не подтверждены.')
    c.say('Файлы c893  %d/7   |   loader64.efi прочитан  %s' %
          (sum(a == b for a,b in zip(d['loader'], c.BASELINE.values())),yes(d['loader_efi'])))
    c.say('loader.conf, loader.conf.local  ' + ', '.join(s for s,_ in d['overrides']))
    if d['root']:
        c.say('Возможные общие монтирования  %d   |   без явного ro  %d' %
              (len(d['shared']), sum(not item[3] or item[4] for item in d['shared'])))
    else:
        c.say('Монтирования  ' + UNKNOWN)
    if not (d['root'] and d['root_rw'] and d['guid'] and d['boot_time'] and kernel and vgt and
            'i915n' not in m and d['rotfb'] == probe.ROTFB12 and
            d['bootfs'] == 'совпадает' and d['be'].startswith('N и R согласованы') and
            not d['bootonce'] and d['efi'] == '64' and d['loader_efi'] and
            d['loader'] == list(c.BASELINE.values()) and all(s != UNKNOWN for s,_ in d['overrides'])):
        c.say('Сведений для метки недостаточно или обнаружено расхождение.')
        c.say(HOLD)
        return 3
    salt = prior[:8] if prior else os.urandom(8)
    stable, stamp = marker(d, salt)
    if prior and (prior[8:24] != stable or stamp in (prior[24:32], prior[32:40])):
        c.say('Признаки системы изменились или время загрузки уже встречалось.')
        c.say(HOLD)
        return 3
    body = (prior or salt+stable) + stamp
    count = (len(body)-24)//8
    c.say('Согласованные наблюдения с разным временем загрузки  %d/3' % count)
    if count < 3:
        c.say('Метка только для локального сравнения')
        c.say(token(body))
    c.say(HOLD)
    return 0


def main(compare):
    if (sys.platform != 'sunos5' or os.uname().machine != 'i86pc' or
            not os.getuid() or os.getuid() != os.geteuid() or
            c.run(['/usr/bin/zonename']) != ['global']):
        c.say('Только штатная OpenIndiana i86pc, глобальная зона и обычная учётная запись. HOLD.')
        return 2
    prior = None
    if compare:
        c.say('Введите метку предыдущего наблюдения')
        try:
            prior = parse(sys.stdin.readline(62).strip())
        except (ValueError, EOFError):
            c.say('Метка повреждена. HOLD.')
            return 2
    return report(snapshot(), snapshot(), prior)
