"""Compare boot and driver baselines. No device opens, reboot or privileged steps."""
import hashlib
import os
import re
import sys

import check1a as c

FALLBACK = '/usr/lib/xorg/modules/drivers/amd64/illumosfb_drv.so'
ROTFB12 = 'db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720'
TRACK = {'unix', 'genunix', 'i915n', 'vgatext'}


def modules(lines):
    found = set()
    for line in lines:
        a = line.split()
        if not a or a[0] == 'Id':
            continue
        if not (len(a) >= 6 and a[0].isdigit() and
                re.fullmatch(r'[0-9A-Fa-f]+', a[1]) and
                re.fullmatch(r'[0-9A-Fa-f]+', a[2])):
            return None
        if a[5] in TRACK:
            found.add(a[5])
    return frozenset(found) if found & {'unix', 'genunix'} else None


def snapshot():
    m = c.parse_mounts(c.read_mounts())
    root = m.get('/', ('',))[0]
    boot = c.run(['/usr/sbin/zpool', 'get', '-H', '-o', 'value', 'bootfs',
                  root.split('/')[0]]) if root else []
    flags = c.be(root, c.run(['/usr/sbin/beadm', 'list', '-H']))
    return (root, c.bootfs(root, boot), flags, c.inventory(m),
            c.prop('efi-systype'), bool(c.prop('zfs-bootonce')),
            c.loader(), c.digest(FALLBACK), modules(c.run(['/usr/sbin/modinfo'])),
            os.uname().version)


def report(before, after, prior=None):
    say = c.say
    if before != after:
        say('Данные изменились во время проверки. Сравнение невозможно. HOLD.')
        return 3
    root, fs, flags, parts, bits, once, loader, fb, mods, kernel = after
    say('Корень  ' + parts[0] + '  |  bootfs  ' + fs)
    say('Среды  ' + flags)
    say('Разделы  ' + parts[1] + '  |  отдельно  ' + parts[2])
    say('efi-systype  ' + (bits+' бита' if bits in ('32','64') else c.MISSING))
    say('loader64.efi  ' + loader[1])
    say('Файлы c893  ' + loader[0])
    say('Признак zfs-bootonce этой загрузки  ' + ('обнаружен' if once else 'нет данных'))
    say('ROTFB #12 на диске  ' + ('совпадает' if fb == ROTFB12 else
        ('другой файл' if fb else c.MISSING)))
    if mods is None:
        say('i915n  нет надёжных данных modinfo')
    elif 'i915n' in mods:
        say('i915n загружен. Само присутствие модуля не доказывает работу GPU.')
    else:
        say('i915n отсутствует в modinfo. Ускорение через него сейчас не активно.')
    say('vgatext  ' + (c.MISSING if mods is None else
        ('загружен' if 'vgatext' in mods else 'не найден в списке')))
    if (root and flags.startswith('N и R согласованы') and fs == 'совпадает' and
            not once and fb == ROTFB12 and mods and 'vgatext' in mods and
            'i915n' not in mods):
        fields = [root, kernel, fs, flags, fb, bits, *loader, *parts]
        token = hashlib.sha256('\0'.join(fields).encode('utf-8')).hexdigest()[:24]
        say('Метка для сравнения штатной среды  ' + token)
        status = 0
        if prior is not None:
            if token == prior:
                say('Метка совпала. Проверены только перечисленные признаки.')
            else:
                status = 3
                say('Метка изменилась. Причину расхождения нужно проверить.')
    else:
        say('Для метки исходной среды есть расхождения или недостаточно данных.')
        status = 3
    say('Активный EFI, BootNext и метки пула не подтверждены.')
    say('Возврат и исполнение на GPU не проверялись. HOLD. Перезагрузка не нужна.')
    return status


def main(prior=None):
    u = os.uname()
    if u.sysname != 'SunOS' or u.machine != 'i86pc':
        c.say('Нужна установленная OpenIndiana x86. Проверки не выполнялись.')
        return 2
    if os.getuid() == 0 or os.geteuid() == 0 or os.getuid() != os.geteuid():
        c.say('Только обычный пользователь, без su, sudo и pfexec.')
        return 2
    if c.run(['/usr/bin/zonename']) != ['global']:
        c.say('Глобальная зона не подтверждена. Проверка остановлена.')
        return 2
    c.say('OI N150  CHECK-1A+  |  Только чтение')
    return report(snapshot(), snapshot(), prior)


if __name__ == '__main__':
    sys.exit(main())
