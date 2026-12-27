"""CHECK-1A. Read-only inventory for an ordinary OpenIndiana desktop session.
No boot activation, firmware variable access, configuration writes or GPU operations.
All raw names stay local. The displayed report deliberately contains no identifiers.
"""
import os
import re
import stat
import subprocess
import sys
import hashlib

BASELINE = {
  "/boot/defaults/loader.conf": "013eaae527d7034d74be8c36ecf5a2b27dd8b846c6db3ba77c05217a37a09c5f",
  "/boot/forth/beadm.4th": "dd5abdd07f97b559698bec0d8b25edb1526b9efc6e3cbbcbbc530e557279bfc5",
  "/boot/forth/loader.4th": "c6af518d1e2e6d77f747b6d4ea1d6c97414bb06c333b1ff7343a2f95c3e87235",
  "/boot/forth/menu-commands.4th": "9eb56d2d001bc39c9f5b4548a0554072520b7a1a0327e954952afc1051aba1a1",
  "/boot/forth/menusets.4th": "4307bae28e50039af949b7b77287c242f238071b81c9b0551e6f4d1810c0faca",
  "/boot/forth/support.4th": "4de70434c6332d70d88121bcf642f7f7b916cc888faaa4392ad6d4abae78cd9d",
  "/boot/loader.rc": "66b0e03e2106526049c513ab1913d7a294d19d81a00a5a48b0113ee24a7b193b"
}
MISSING = 'не установлено'
ROOT = ('/boot', '/platform', '/etc', '/var', '/opt', '/usr', '/export/home', '/home')

def say(line):
    sys.stdout.buffer.write((line + '\n').encode('utf-8'))
    sys.stdout.buffer.flush()

def run(argv):
    try:
        p = subprocess.run(argv, cwd='/', timeout=15, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={
                'LC_ALL':'C', 'HOME':'/', 'PATH':'/usr/bin:/usr/sbin:/sbin',
                'PYTHONDONTWRITEBYTECODE':'1'})
        if p.returncode==0 and len(p.stdout)<=1024*1024:
            return p.stdout.decode('utf-8','replace').splitlines()
    except (OSError,subprocess.TimeoutExpired):
        pass
    return []

def read_mounts():
    try:
        with open('/etc/mnttab','rb') as f:
            data=f.read(4*1024*1024+1)
        if len(data)<=4*1024*1024:
            return data.decode('utf8','replace').splitlines()
    except OSError:
        pass
    return []

def dataset(s):
    parts=s.split('/')
    return (len(parts)>=2 and bool(re.fullmatch(r'[A-Za-z][A-Za-z0-9_.:-]*',parts[0])) and
        all(p not in ('.','..') and re.fullmatch(r'[a-zA-Z0-9_.:-]+',p) for p in parts[1:]))

def parse_mounts(lines):
    out={}
    for line in lines:
        if not line.strip():continue
        row=line.split('\t')
        if len(row)!=5:
            row=line.split()
        if len(row)!=5:return {}
        src,mp,kind,opts,_=row
        if not mp.startswith('/') or mp in out or '//' in mp or '..' in mp.split('/'):
            return {}
        out[mp]=(src,kind,opts.split(','))
    root=out.get('/')
    if not root or root[1]!='zfs' or not dataset(root[0]):return {}
    return out

def inventory(mounts):
    if not mounts:return [MISSING]*3
    root=mounts['/'][0]
    other=0
    special=0
    points=[]
    for mp,(src,kind,opts) in mounts.items():
        if kind=='zfs' and dataset(src) and (src==root or src.startswith(root+'/')):
            continue
        if kind=='zfs':
            other+=1
        elif kind in ('lofs','autofs','nfs','nfs3','nfs4','smbfs','pcfs','ufs'):
            special+=1
        for key in ROOT:
            if (mp==key or mp.startswith(key+'/') or key.startswith(mp+'/')) and key not in points:
                points.append(key)
    mode=mounts['/'][2]
    access='rw' if 'rw' in mode and 'ro' not in mode else 'ro' if 'ro' in mode and 'rw' not in mode else '?'
    return ['ZFS, '+access, 'вне дерева BE %d, особых монтирований %d'%(other,special),
            ', '.join(sorted(points)) if points else 'по таблице не отмечены']

def bootfs(root, lines):
    if not dataset(root) or len(lines)!=1 or not dataset(lines[0]):return MISSING
    return 'совпадает' if root==lines[0] else 'РАЗЛИЧАЮТСЯ'

def be(root,rows):
    flags=[]; temp=False; names=set()
    for line in rows:
        a=line.split(';')
        if len(a)!=7 or not a[0] or a[0] in names:return MISSING
        names.add(a[0])
        mark='' if a[2]=='-' else a[2]
        if any(c not in 'NRT' for c in mark) or len(set(mark))!=len(mark):return MISSING
        temp=temp or 'T' in mark
        flags.append((a[0],mark,a[3]))
    if temp:return 'есть T, требуется разбор'
    n=[(name,mp) for name,f,mp in flags if 'N' in f]
    r=[name for name,f,mp in flags if 'R' in f]
    if len(n)!=1 or len(r)!=1 or n[0][1]!='/' or not dataset(root):return MISSING
    if n[0][0]!=r[0] or n[0][0]!=root.split('/')[-1]:
        return 'РАСХОЖДЕНИЕ'
    return 'N и R согласованы с именем корня, T не показана'

def prop(name):
    lines=run(['/sbin/devprop','-s',name])
    return lines[0].strip() if len(lines)==1 else ''

def digest(path):
    try:
        st=os.lstat(path)
        if not stat.S_ISREG(st.st_mode) or not 1<=st.st_size<=16*1024*1024:return None
        with open(path,'rb') as f:
            a=os.fstat(f.fileno())
            if (a.st_dev,a.st_ino)!=(st.st_dev,st.st_ino):return None
            b=f.read(st.st_size+1)
        t=os.lstat(path)
        if len(b)==st.st_size and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns):
            return hashlib.sha256(b).hexdigest()
    except OSError:
        pass
    return None

def loader():
    counts=[0,0,0]
    for path,sha in BASELINE.items():
        value=digest(path)
        counts[2 if value is None else int(value!=sha)]+=1
    binary=digest('/boot/loader64.efi')
    return ('совпало %d, отличается %d, без данных %d'%tuple(counts),
            'файл прочитан, SHA-256 '+binary[:16]+'…' if binary else MISSING)

def main():
    if len(sys.argv)!=1:
        say('Запуск без аргументов.')
        return 2
    u=os.uname()
    if u.sysname!='SunOS' or u.machine!='i86pc':
        say('Нужна установленная OpenIndiana x86. Проверки не выполнялись.')
        return 2
    if os.getuid()==0 or os.geteuid()==0:
        say('Только обычный пользователь, без su, sudo и pfexec.')
        return 2
    if run(['/usr/bin/zonename'])!=['global']:
        say('Глобальная зона не подтверждена. Проверка остановлена. HOLD.')
        return 2
    say('OI N150  CHECK-1A  |  Только чтение')
    first_rows=read_mounts()
    mounts=parse_mounts(first_rows)
    root=mounts.get('/',('',))[0]
    lines=run(['/usr/sbin/zpool','get','-H','-o','value','bootfs',root.split('/')[0]]) if root else []
    fs=bootfs(root,lines)
    flags=be(root,run(['/usr/sbin/beadm','list','-H']))
    bits=prop('efi-systype')
    hint=prop('zfs-bootonce')
    data,efi=loader()
    again=read_mounts()
    if not mounts or again!=first_rows:
        fs=flags=MISSING
        mounts={}
    a,b,c=inventory(mounts)
    say('Корень  '+a+'  |  bootfs  '+fs)
    say('Среды  '+flags)
    say('Разделы  '+b)
    say('Проверить отдельно  '+c)
    say('efi-systype  '+(bits+' бита' if bits in ('32','64') else MISSING))
    say('loader64.efi  '+efi)
    say('Файлы c893  '+data)
    say('Признак zfs-bootonce этой загрузки  '+('обнаружен' if hint else 'нет данных'))
    say('Активный EFI, BootNext и состояние меток не подтверждены.')
    say('Возврат и GPU не проверялись. HOLD. Перезагрузка не нужна.')
    return 0

if __name__=='__main__':
    sys.exit(main())
