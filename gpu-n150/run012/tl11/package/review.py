#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline review only. Never executes artifacts, installs modules or changes boot state."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import subprocess as sp
import tempfile
import zipfile
import zlib

REPO = 'Cadiocto/WhateverXe-MiniBook-X-N150'
BRANCH = 'agent/oi-intel-n150-gpu'
REPO_ID = 1455406919
TL = 'gpu-n150/run012/tl11'
GATE = 'c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'
GATE_TREE = '9d4100ed5e07833d4ccabb21341749c11dbfb6ee'
DDI = '3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b'
PROFILES = ('paired', 'stock')
LABELS = ('A0', 'A1')
MODULES = ('drm_core', 'linuxkpi', 'drm_helpers', 'drm_kms', 'headless', 'display')
COUNTS = {'A0-headless': 158, 'A0-display': 292, 'A1-headless': 165, 'A1-display': 299}
PROVIDERS = {
    'rootnex': 'platform/i86pc/kernel/drv/amd64/rootnex',
    'npe': 'platform/i86pc/kernel/drv/amd64/npe',
    'unix': 'platform/i86pc/kernel/amd64/unix',
    'gfx_private': 'platform/i86pc/kernel/misc/amd64/gfx_private',
    'genunix': 'kernel/amd64/genunix',
    'specfs': 'kernel/fs/amd64/specfs',
    'vgatext': 'kernel/drv/amd64/vgatext',
    'iommulib': 'kernel/misc/amd64/iommulib',
}
# Direct module dependencies from the c893 SDK, i915 flags and the paired
# vgatext/npe overlay. Match the complete names, including the directory.
# A matching string in an acceptance report alone cannot authorize an edge.
NEEDED = {
    'unix': ('dtracestubs', 'genunix'), 'genunix': (), 'specfs': ('fs/fifofs',),
    'gfx_private': ('misc/pci_autoconfig',), 'vgatext': ('misc/gfx_private',),
    'npe': ('misc/pcie',), 'rootnex': ('misc/iommulib', 'misc/acpica'), 'iommulib': (),
    'drm_core': ('fs/specfs',), 'linuxkpi': ('misc/drm_core',),
    'drm_helpers': ('misc/linuxkpi',),
    'drm_kms': ('misc/drm_core', 'misc/linuxkpi', 'misc/drm_helpers'),
    'headless': ('misc/drm_core', 'misc/linuxkpi', 'misc/drm_helpers'),
    'display': ('misc/drm_core', 'misc/linuxkpi', 'misc/drm_helpers',
                'misc/drm_kms', 'misc/gfx_private'),
}
PAIRED_ADDS = {'vgatext': ('drv/npe', 'misc/linuxkpi'),
               'linuxkpi': ('drv/rootnex',), 'npe': ('drv/rootnex',)}
# These are normal OS dependencies outside the eight SDK providers.
EXTERNAL = ('dtracestubs', 'fs/fifofs', 'misc/acpica', 'misc/pci_autoconfig', 'misc/pcie')
NEXUS = {'i_ddi_npe_'+suffix for suffix in ('buffer_v1', 'bar_v1', 'retire_v2', 'data_v1')}
VIEW = 'i_ddi_npe_view_v1'
FREE = 'i_ddi_npe_dma_free_checked'
NPE_IMPORTS = {
    'npe': {'i_ddi_npe_offer_v1','i_ddi_npe_isolate_v1'},
    'rootnex': {FREE,'i_ddi_npe_retire_pin_locked','iommulib_npe_pin','iommulib_npe_unpin'},
}
MAPS = {
    'drm_core': ('common/io/drm/drm_core/drm_core.mapfile',),
    'linuxkpi': ('common/drm/drm_facade.mapfile','intel/linuxkpi/obj64/private.mapfile'),
    'drm_helpers': ('intel/linuxkpi/obj64/linuxkpi.mapfile','common/io/drm_helpers/drm_helpers/private.mapfile',
                    'common/io/drm_helpers/drm_helpers/drm_helpers_scope.mapfile'),
    'drm_kms': ('common/drm/drm_facade.mapfile','intel/linuxkpi/obj64/linuxkpi.mapfile',
                'common/io/drm_helpers/drm_helpers/drm_helpers.mapfile','common/io/drm_kms/private.mapfile',
                'intel/drm_kms/obj64/scope.mapfile'),
    'headless': ('common/drm/drm_facade.mapfile','intel/linuxkpi/obj64/linuxkpi.mapfile',
                 'common/io/drm_helpers/drm_helpers/drm_helpers.mapfile','intel/io/i915n/private.mapfile'),
}
MAPS['display'] = ('common/io/drm_kms/drm_kms.mapfile',) + MAPS['headless']
CONSOLE = {'lkpi_npe_'+suffix for suffix in ('prepare', 'accept', 'cancel', 'drain_command')}
PRIVATE = ('lkpi_npe_', 'i_ddi_npe_', 'npe_display_', 'vgatext_npe_', 'iommulib_npe_',
           'i915n_check3_', 'immu_retire_', 'immu_isolate_', 'immu_qinv_exclude')
BOOT = ('evidence/recovery.log','recovery/README-RU.md','recovery/check.py','recovery/restart.inc')
HOLD = """# TL11. Только для независимой технической проверки

**HOLD. Установка и загрузка модулей запрещены.** Цель — OpenIndiana
i86pc/amd64 на Chuwi MiniBook X N150, Intel 8086:46d4, 1e50:8039, rev 00.
Только статическая проверка ELF из нативной сборки в изолированной VM.
Исполнение драйвера внутри VM и работа на физическом GPU не подтверждены.

Файлы .elf предназначены для анализа. Профили paired и stock, наборы A0 и
A1, варианты i915n headless и display несовместимы для одновременной загрузки.
Таблица поставщиков описывает происхождение ELF в SDK. Она не задаёт маршрут
установки. В составе есть критические компоненты ядра. Не заменяйте ими
файлы работающей системы или резервной среды. Профиль Xen исключён.

Материалы BOOT показывают риск повторного либо отложенного старта при
сохранённом bootonce. Зависание до передачи управления ядру исключает помощь
пробной ОС. Доказательств восстановления прошивки, носителя, экрана и ввода
на самом устройстве нет. При неоднозначном выборе загрузочной среды, потере
ROTFB, сети, USB или тачпада испытание останавливается. Физический запуск
требует отдельного согласования владельца.

Внешняя SHA-256 архива необходима для проверки происхождения. Внутренние
SHA256SUMS.txt и TARGET.json связывают представленные данные. Хеши четырёх
оригинальных архивов GitHub сверяются при сборке пакета.

В static.json перечислены прямые зависимости и импорты без поставщика среди
сохранённых ELF. Базовые dtracestubs, fs/fifofs, misc/acpica, misc/pci_autoconfig
и misc/pcie в эти архивы не входят. Совместимость с загруженным ядром требует
отдельной проверки.
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode()


def unique(rows):
    obj = {}
    for key, value in rows:
        require(key not in obj, 'duplicate JSON key '+key)
        obj[key] = value
    return obj


def obj(data):
    return json.loads(data, object_pairs_hook=unique)


def file_digest(path):
    require(path.is_file() and not path.is_symlink(), 'regular file '+path.name)
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def safe(name):
    p = PurePosixPath(name)
    require(p.parts and str(p)==name and not p.is_absolute() and '..' not in p.parts
            and '\\' not in name and ':' not in name and name.isprintable(), 'archive path')


def inventory(z):
    files = set()
    total = 0
    for m in z.infolist():
        suffix = '/' if m.is_dir() else ''
        name = m.filename.removesuffix(suffix)
        safe(name)
        kind = stat.S_IFMT(m.external_attr >> 16)
        require(not m.flag_bits & 1 and m.orig_filename == m.filename and
                kind in (0, stat.S_IFDIR if m.is_dir() else stat.S_IFREG), 'archive member '+name)
        if m.is_dir():
            continue
        total += m.file_size
        require(m.file_size <= 2**31 and total <= 24 * 2**30 and name not in files,
                'duplicate or oversized member '+name)
        files.add(name)
    return files


def read(z, name):
    require(z.getinfo(name).file_size <= 128*2**20, 'oversized review file '+name)
    return z.read(name)


def checksums(rows):
    result = {}
    for line in rows.decode().splitlines():
        h, name = line.split('  ',1)
        safe(name)
        require(re.fullmatch('[a-f0-9]{64}', h) and name not in result, 'checksum row '+name)
        result[name] = h
    return result


def verify_pair(evidence, native):
    manifest = checksums(read(evidence,'SHA256SUMS.txt'))
    expected = {}
    for prefix,z in (('evidence/',evidence), ('outputs/',native)):
        for path in inventory(z):
            key = prefix+path
            if key != 'evidence/SHA256SUMS.txt':
                expected[key] = (z,path)
    require(manifest.keys()==expected.keys(), 'incomplete artifact inventory')
    for key,(z,path) in sorted(expected.items()):
        with z.open(path) as f:
            require(hashlib.file_digest(f, 'sha256').hexdigest()==manifest[key], 'artifact hash '+key)


def git(repo, *args):
    return sp.check_output(['git', '--no-replace-objects', '-C', repo, *args],
            env={**os.environ,'GIT_ALLOW_PROTOCOL':'file','GIT_NO_LAZY_FETCH':'1'})


def source_abi(rows,profile):
    allowed = [NEXUS|{FREE},NEXUS|{FREE,VIEW}]
    if profile=='stock':
        # The stock half of run 2 predates data_v1. Only a separate stock
        # review is valid for this source. No package can use this exception.
        allowed.append((NEXUS-{'i_ddi_npe_data_v1'})|{FREE})
    require(len(rows)==1 and set(rows[0]) in allowed and
            len(rows[0])==len(set(rows[0])), 'unknown source nexus ABI')
    return VIEW in rows[0]


def source(repo, commit, review, profile=None):
    for pin in (commit,review):
        require(re.fullmatch('[0-9a-f]{40}',pin), 'exact Git SHA required')
        require(git(repo,'rev-parse',pin+'^{commit}').decode().strip()==pin,'Git commit')
    git(repo,'merge-base','--is-ancestor',commit,review)
    parents = git(repo,'show','--format=%P','--no-patch',commit).decode().split()
    require(len(parents)==1, 'single trigger parent')
    tree,parent = git(repo,'rev-parse',commit+'^{tree}',commit+'^').decode().split()
    request = TL+'/ci/request.txt'
    require(git(repo,'diff','--name-only',parent,commit).decode().splitlines()==[request]
            and git(repo,'show',commit+':'+request).decode()==parent+'\n', 'trigger parent')
    trees = {n:new for n,old,new in (s.split() for s in
             git(repo,'show',commit+':'+TL+'/trees.txt').decode().splitlines())}
    require(set(trees)=={'A0','A1','gate','ddi'},'tree inventory')
    # Read the trigger's literal ABI list without importing or executing its scripts.
    body = ast.parse(git(repo,'show',commit+':'+TL+'/native/prepare.py')).body
    rows = [ast.literal_eval(node.value) for node in body if isinstance(node,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=='lkpi' for t in node.targets)]
    view_v1 = source_abi(rows,profile)
    exports = [ast.literal_eval(node.value) for node in body if isinstance(node,ast.Assign)
               and any(isinstance(t,ast.Name) and t.id=='private' for t in node.targets)]
    require(len(exports)==1 and isinstance(exports[0],list) and
            len(set(exports[0]))==len(exports[0]) and
            all(isinstance(k,str) and k.startswith('lkpi_npe_') for k in exports[0]),
            'source LinuxKPI ABI')
    docs = {'BOOT/'+name:git(repo,'show',review+':'+TL+'/'+name) for name in BOOT}
    boot_check(docs)
    service = any(isinstance(n,ast.Constant) and n.value=='vgatext_npe_service'
                  for f in body for n in ast.walk(f))
    session = any(isinstance(n,ast.Constant) and n.value=='vgatext_npe_session'
                  for f in body for n in ast.walk(f))
    require(not session or service, 'orphan console session')
    return {**({'session_v1':True} if session else {}),**({'service_v1':True} if service else {}),'commit':commit,'tree':tree,'parent':parent,'review_commit':review,
            'source_trees':trees, 'view_v1':view_v1, 'data_v1':'i_ddi_npe_data_v1' in rows[0],
            'lkpi_exports':sorted(exports[0])},docs


def boot_check(files):
    log = files['BOOT/evidence/recovery.log'].decode()
    for marker in ('28 verified c893 blobs','PERSISTENT cancel error: pending choice remains',
                   'PERSISTENT remove error: trial selected twice',
                   'PERSISTENT read error: unexpected delayed trial',
                   'HOST ONLY.', '65536 schedules, 9920 repeat, 10880 delayed, 4096 clean volatile returns'):
        require(marker in log, 'missing boot evidence '+marker)


def lookup(index, root, src, run, attempt, profiles=PROFILES):
    found, ids = {},set()
    for p in profiles:
        require(p in PROFILES,'unknown profile')
        for role in ('evidence','native'):
            name = f'TL11-{p}-{role}-{run}-{attempt}'
            rows = [r for r in index['artifacts'] if r['name']==name]
            require(len(rows)==1, 'expected exactly one GitHub artifact '+name)
            item = rows[0]
            job = item['workflow_run']
            ident = item['id']
            require(type(ident) is int and ident>0 and ident not in ids, 'artifact id')
            ids.add(ident)
            require(job['repository_id']==job['head_repository_id']==REPO_ID and
                    job['head_branch']==BRANCH and job['head_sha']==src['commit'] and
                    job['id']==run and item['expired'] is False, 'artifact identity '+name)
            path = root/(str(ident)+'.zip')
            require(re.fullmatch('sha256:[0-9a-f]{64}',item['digest']), 'artifact digest')
            require(path.stat().st_size==item['size_in_bytes'] and
                    'sha256:'+file_digest(path)==item['digest'], 'GitHub archive digest '+name)
            found[p+'/'+role] = {k:item[k] for k in ('id','name','size_in_bytes','digest')}
    return found


def target_check(profile, target):
    require(target['platform']=='i86pc' and target['isa']=='amd64' and
            target['profile']==profile and target['gate']==GATE and target['hardware_tested'] is False,
            'platform or hardware status')
    require(set(target['providers'])==set(PROVIDERS) and set(target['modules'])==set(LABELS),
            'target inventory')
    for name,expected in PROVIDERS.items():
        require(target['providers'][name]['path']==expected, 'provider origin '+name)
    for label in LABELS:
        require(set(target['modules'][label])==set(MODULES), 'module set '+label)


# The TL11 SDK uses CTF v2 (c893 usr/src/uts/common/sys/ctf.h). Type
# identifiers are container-local. Compare sizes and member bit positions
# directly, including the 64-bit offsets in the large drm_device struct.
DDI_TYPES = frozenset(('mutex _kthread proc uio iovec ddi_device_acc_attr '
                       'ddi_dma_attr cb_ops dev_ops modldrv modlinkage dev_info').split())


# c893 paired ddi_impldefs.h. A stable offset for dev_info.devi_npe_audit
# alone says nothing about the layout of the embedded retirement state.
NPE_SIZES = {
    'npe_command_history':16, 'npe_token':24, 'npe_slot':24, 'npe_window':248,
    'npe_sample':64, 'npe_source':24, 'npe_display':216, 'npe_aux':32,
    'npe_panel':496, 'npe_retire':512, 'npe_audit':584,
}


def ctf_layout(section, external, name, *, sdk_child=False):
    fmt = struct.Struct('<HBB8I')
    require(len(section)>=fmt.size, 'CTF header '+name)
    magic,version,flags,label,parent,labels,objects,funcs,types,strings,length = fmt.unpack_from(section)
    require((magic,version)==(0xcff1,2) and flags in (0,1) and
            labels<=objects<=funcs<=types<strings and labels%4==types%4==strings%4==0 and
            (objects-labels)%8==funcs%2==0 and length and strings+length<=16*1024**2,
            'CTF offsets or format '+name)
    body = section[fmt.size:]
    if flags:
        stream = zlib.decompressobj()
        try:
            body = stream.decompress(body,strings+length+1)
        except zlib.error as exc:
            raise ValueError('CTF compression '+name) from exc
        # unix reserves exactly the uncompressed size in the image.
        padding = stream.unused_data
        require(stream.eof and not stream.unconsumed_tail and (not padding or
                (name=='unix' and len(section)==fmt.size+strings+length and not any(padding))),
                'CTF stream '+name)
    require(len(body)==strings+length and body[strings]==body[-1]==0,'CTF extent '+name)

    def text(ref):
        table,start = (external,ref & 0x7fffffff) if ref>>31 else (body,strings+ref)
        end = table.find(b'\0',start)
        require(end>=start,'CTF string '+name)
        return table[start:end].decode('ascii')

    if sdk_child or (name in PROVIDERS and name!='genunix'):
        require(text(parent)=='genunix' and text(label)=='5.11','CTF parent '+name)
    else:
        require(not parent and not label,'CTF standalone '+name)
    result = {}
    pos = types
    while pos<strings:
        require(pos+8<=strings,'CTF type header '+name)
        ref,info,size = struct.unpack_from('<IHH',body,pos)
        kind,count = info>>11,info&1023
        pos+=8
        if size==0xffff:
            require(pos+8<=strings,'CTF long size '+name)
            hi,lo = struct.unpack_from('<II',body,pos)
            size = (hi<<32)|lo
            pos+=8
        require(kind<=13 and (kind in (5,6,7,8) or not count),'CTF type '+name)
        if kind in (1,2):
            pos+=4
        elif kind==4:
            pos+=8
        elif kind==5:
            pos+=2*(count+(count&1))
        elif kind==8:
            pos+=8*count
        elif kind in (6,7):
            stride = 8 if size<8192 else 16
            stop = pos+count*stride
            require(stop<=strings,'CTF members '+name)
            tag = text(ref)
            if kind==6 and (tag in DDI_TYPES or tag in NPE_SIZES or tag=='drm_device'):
                require(tag not in result and size and count,'CTF structure '+name+' '+tag)
                members = []
                for off in range(pos,stop,stride):
                    field,_,bits = struct.unpack_from('<IHH',body,off)
                    if stride==16:
                        hi,lo = struct.unpack_from('<II',body,off+8)
                        bits = (hi<<32)|lo
                    require(bits<=size*8,'CTF bit offset '+tag)
                    members.append([text(field),bits])
                result[tag] = [size,members]
            pos=stop
    require(pos==strings,'CTF records '+name)
    return result


# BAR4 in tl13/platform/bar-gate.diff appends a uint32_t to the 8-byte
# aligned npe_display_t, embedded by value in npe_panel_t. Select by the
# locked source tree, never by the ABI asserted by the ELF under review.
BAR4_GATE = '901aced30d99b1f8d83561dc81ceb2fbdfe5e165'
BAR4_SIZES = dict(NPE_SIZES, npe_display=224, npe_panel=504)
BAR4_PANEL = [['display',0], ['driver',224*8], ['naux',232*8],
              ['aux',240*8], ['observe',496*8]]


def compare_layouts(profile, tables, gate=None):
    base = tables['genunix']['layout']
    drm = tables['drm_core']['layout']
    require(DDI_TYPES<=base.keys() and 'drm_device' in drm, 'CTF DDI coverage')
    audit = [offset for field,offset in base['dev_info'][1] if field=='devi_npe_audit']
    # c893 stock dev_info is 720 bytes. The paired overlay appends
    # devi_npe_audit without shifting the OS prefix.
    size = base['dev_info'][0]
    paired = profile=='paired'
    require((audit==[720*8] and size==720+NPE_SIZES['npe_audit']) if paired else (not audit and size==720),
            'CTF dev_info profile')
    if paired:
        widths = BAR4_SIZES if gate == BAR4_GATE else NPE_SIZES
        require(all(tag in base and base[tag][0]==width for tag,width in widths.items()),
                'CTF NPE coverage or size')
        if gate == BAR4_GATE:
            fields = base['npe_display'][1]
            require(fields[-2:]==[['fabric',192*8],['io_base',216*8]]
                    and sum(n=='io_base' for n,_ in fields)==1
                    and base['npe_panel'][1]==BAR4_PANEL, 'CTF BAR4 fields')
    expected = DDI_TYPES.union(NPE_SIZES) if paired else DDI_TYPES
    for owner,t in tables.items():
        fields = t['layout']
        require(paired or not NPE_SIZES.keys() & fields.keys(), 'CTF stock NPE '+owner)
        for tag in expected:
            if owner=='drm_core' or tag in fields:
                require(fields.get(tag)==base[tag],'CTF layout '+owner+' '+tag)
    return {tag:{'size':size,'members':len(fields),'sha256':sha(encode(fields))}
            for tag,(size,fields) in drm.items()}


# Match the amd64 contract enforced by ci/inspect_elf.py. ET_REL offsets
# are relative to sh_info. The unix kernel uses VA and .dynsym instead.
RELOCS = {0:'NONE',1:'64',2:'PC32',4:'PLT32',10:'32',11:'32S',24:'PC64'}


def relocations(headers, section, index, name):
    kinds = set()
    for i,h in enumerate(headers):
        require(h[1]!=9,'unexpected SHT_REL '+name)
        if h[1]!=4:
            continue
        link,dest = h[6:8]
        require(h[9]==24 and h[5]%24==0 and 0<link<len(headers) and
                headers[link][9]==24 and headers[link][5]%24==0,'RELA header '+name)
        if name=='unix':
            require(not dest and headers[link][1]==11,'kernel RELA link')
            targets = [(r[3],r[3]+r[5]) for r in headers if r[2]&2]
        else:
            require(link==index['.symtab'] and 0<dest<len(headers) and
                    headers[dest][1]!=4,'module RELA link '+name)
            limit = headers[dest][5]
        count = headers[link][5]//24
        for offset,info,_ in struct.iter_unpack('<QQq',section(i)):
            symbol,kind = info>>32,info&0xffffffff
            if kind not in RELOCS or symbol>=count:
                raise ValueError('RELA type or symbol '+name)
            kinds.add(kind)
            if not kind:
                continue
            end = offset+(8 if kind in (1,24) else 4)
            if name=='unix':
                require(any(lo<=offset and end<=hi for lo,hi in targets),'kernel RELA address')
            elif end>limit:
                raise ValueError('RELA offset '+name)
    require(kinds-{0},'missing RELA '+name)
    return sorted('R_X86_64_'+RELOCS[k] for k in kinds)


def inspect_elf(data, name, *, sdk_child=False):
    """Parse amd64 section tables directly. ET_REL has no PT_DYNAMIC for readelf -d."""
    require(len(data)>=64 and data[:7]==b'\x7fELF\x02\x01\x01' and data[7] in (0,6),
            'ELF64 LSB '+name)
    kind,machine,version,_,_,offset,_,ehsize,_,_,size,count,names = struct.unpack_from(
        '<HHIQQQIHHHHHH', data,16)
    require(kind==(2 if name=='unix' else 1) and machine==62 and version==1 and
            ehsize==size==64 and 0<names<count and offset+count*size<=len(data),
            'x86_64 kernel ELF '+name)
    headers = [struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)]
    def section(i):
        require(0<i<count,'section index')
        start,length = headers[i][4:6]
        require(start+length<=len(data),'section range')
        return data[start:start+length]
    def string(table, pos):
        end = table.find(b'\0',pos)
        require(0<pos<end,'ELF string offset')
        return table[pos:end].decode('ascii')
    strings = section(names)
    index = {}
    for i, row in enumerate(headers):
        if row[0]:
            key = string(strings, row[0])
            require(key not in index or key not in ('.dynamic', '.symtab', '.text', '.SUNW_ctf'),
                    'duplicate ELF section '+key)
            index[key] = i
    require({'.text','.symtab','.dynamic'}<=index.keys() and
            headers[index['.text']][2]&4 and section(index['.text']),'kernel sections '+name)
    ctf = index.get('.SUNW_ctf')
    require(ctf or (not sdk_child and name not in PROVIDERS and name!='drm_core'),'missing CTF '+name)
    if ctf:
        require(headers[ctf][1]==1 and headers[ctf][6] in (0,index['.symtab']),
                'CTF section '+name)
    i = index['.dynamic']
    require(headers[i][1]==6 and headers[i][9]==16, 'dynamic section header')
    def linked_strings(i):
        link = headers[i][6]
        require(0 < link < count and headers[link][1] == 3, 'ELF string table '+name)
        return section(link)
    table = linked_strings(i)
    values = section(i)
    require(values and len(values)%16==0,'dynamic table size')
    deps = []
    kernel = False
    for tag,val in struct.iter_unpack('<QQ',values):
        if not tag:
            break
        if tag==1:
            deps.append(string(table,val))
        if tag==0x60000027 and val==1:  # DT_SUNW_KMOD in c893 sys/link.h
            kernel=True
    else:
        raise ValueError('unterminated dynamic table')
    require(kernel or name=='unix','missing DT_SUNW_KMOD '+name)
    i = index['.symtab']
    require(headers[i][1] == 2 and headers[i][9] == 24, 'ELF symbol header '+name)
    symbols = section(i)
    table = linked_strings(i)
    require(symbols and len(symbols)%24 == 0, 'ELF symbol table '+name)
    imports, exports, weak, functions = set(), set(), set(), set()
    for pos, info, other, shndx, value, size in struct.iter_unpack('<IBBHQQ', symbols):
        binding, kind = info >> 4, info & 15
        if binding not in (1, 2):
            continue
        sym = string(table, pos)
        if not shndx:
            (imports if binding == 1 else weak).add(sym)
        elif other & 3 in (0, 3):
            require(sym not in exports, 'duplicate global symbol '+name+' '+sym)
            require(shndx<count or shndx in (0xfff1,0xfff2),'symbol section '+name)
            exports.add(sym)
            if binding == 1 and kind == 2:
                require(shndx<count,'function section '+name)
                h = headers[shndx]
                base = h[3] if name=='unix' else 0
                require(h[1]==1 and h[2]&4 and base<=value and
                        value+max(1,size)<=base+h[5], 'function range '+name+' '+sym)
                functions.add(sym)
    require(not imports & exports, 'conflicting ELF symbols '+name)
    return {'deps': deps, 'imports': imports, 'exports': exports, 'weak': weak,
            'functions': functions, 'ctf': bool(ctf),
            'layout': ctf_layout(section(ctf),table,name,sdk_child=sdk_child) if ctf else {},
            'relocations': relocations(headers,section,index,name)}


def elf(data, name):
    return sorted(inspect_elf(data, name)['deps'])


def dependency_check(profile, name, table):
    expected = NEEDED[name] + (PAIRED_ADDS.get(name, ()) if profile == 'paired' else ())
    require(sorted(table['deps']) == sorted(expected), 'DT_NEEDED '+profile+' '+name)


def module_check(name, data, table, accepted):
    required = {'amd64','kmod','needed','entry','instructions','strong_imports','relocations'}
    if name == 'drm_core':
        required.add('ctf')
    require(required <= accepted['checks'].keys() and accepted['result'] == 'PASS' and
            all(v is True for v in accepted['checks'].values()) and not accepted['unresolved'] and
            accepted['size'] == len(data) and accepted['sha256'] == sha(data) and
            accepted['ctf_section'] is table['ctf'] and
            accepted['relocations']==table['relocations'] and accepted['deps'] == table['deps'] and
            all(accepted[k] == len(table[k]) for k in ('imports','exports','weak')) and
            {'_init','_info','_fini'} <= table['functions'], 'module acceptance '+name)


def module_abi(profile, tables, src):
    """Match both directions of private DRM links to the trigger, even when
    a staged profile and two identical mapfiles both omit the same export.
    """
    paired = profile=='paired'
    entries = set(src['lkpi_exports']) if paired else set()
    require(('lkpi_npe_probe_check3' in entries)==('lkpi_npe_probe_owner' in entries),
            'incomplete CHECK-3 controller ABI')
    require(('lkpi_npe_receipt_v1' in entries)==('lkpi_npe_snapshot_v1' in entries),
            'incomplete terminal ABI')
    gem = {'drm_illumos_gem_private_ready','drm_illumos_gem_private_finish'}
    init = {'drm_illumos_gem_private_init'}
    register = {'drm_illumos_npe_register'} if src['data_v1'] else set()
    revoke = {'drm_illumos_gem_revoke_mappings'}
    wrappers = {'lkpi_drm_private_init','lkpi_drm_private_done'}
    publish = {'lkpi_pci_private_drm','lkpi_pci_publish_private'}
    holds = {'mod_hold_dev_by_major','mod_rele_dev_by_major'}
    imports = {m:set() for m in MODULES}
    exports = {m:set() for m in MODULES}
    # Stock also exports the refusal entry when present in the source.
    exports['drm_core'] = gem | init | register | revoke
    exports['linuxkpi'] = wrappers | entries
    imports['linuxkpi'] = init
    for mode in ('headless','display'):
        imports[mode] = wrappers | gem | revoke
        if paired:
            exports[mode] = {'i915n_check3_reserve','i915n_check3_cancel'}
    if paired:
        require(src['data_v1'],'unsupported paired ABI')
        imports['drm_core'] = {'i_ddi_npe_map_as_v1','i_ddi_npe_unload_v1'}
        exports['linuxkpi'] |= publish
        imports['linuxkpi'] |= gem | register | holds | NEXUS | {FREE}
        if src['view_v1']:
            imports['linuxkpi'].add(VIEW)
        imports['headless'] |= entries & {'lkpi_npe_'+op for op in (
            'bind','unbind','gem_current','quiesce','probe_epoch','probe_owner','unbinding','cutoff','remove_result','snapshot_v1')}
    prefixes = PRIVATE+('drm_illumos_gem_private_','drm_illumos_npe_','lkpi_drm_private_')
    for name in MODULES:
        t = tables[name]
        for kind,expected in [('imports',imports[name]),('exports',exports[name]),('weak',set())]:
            actual = {s for s in t[kind] if s.startswith(prefixes) or s in holds|publish|revoke}
            if kind=='imports' and name in ('headless','display'):
                require(('lkpi_npe_gem_current' in actual)==('lkpi_npe_gem_current' in expected),
                        'GEM visitor import '+name)
            require(actual==expected, 'module ABI '+name+' '+kind+' '+repr(sorted(actual^expected)))
        require(exports[name]<=t['functions'],'private functions '+name)


def provider_identity(name, found, tables):
    for sym, candidates in found.items():
        if sym.startswith(('drm_illumos_gem_private_', 'drm_illumos_npe_')) or sym=='drm_illumos_gem_revoke_mappings':
            owner='drm_core'
        elif sym.startswith('lkpi_drm_private_'):
            owner='linuxkpi'
        elif sym in ('mod_hold_dev_by_major','mod_rele_dev_by_major'):
            owner='genunix'
        else:
            continue
        require(candidates==[owner] and sym in tables[owner]['functions'] and
                [k for k,t in tables.items() if sym in t['exports']]==[owner],
                'direct provider '+name+' '+sym)


def common_layouts(paired, stock):
    """Check independently built genunix layouts before accepting both profiles."""
    for tag in DDI_TYPES:
        if tag=='dev_info':
            size, fields=stock[tag]
            require(size==720 and paired[tag][0]==size+NPE_SIZES['npe_audit'] and
                    paired[tag][1]==fields+[['devi_npe_audit',8*size]],
                    'CTF dev_info prefix')
        else:
            require(paired[tag]==stock[tag], 'CTF profile mismatch '+tag)


def resolve(profile, tables, linkage, owners, src, resolution=None):
    """Match each module only with the kernel and its own direct DT_NEEDED links.
    Providers in the base OS can depend on components outside the SDK.
    Record these gaps, but never exempt a private symbol or the console.
    """
    require(tables.keys() == NEEDED.keys(), 'dependency inventory')
    view_v1 = src['view_v1']
    owner_abi = 'lkpi_npe_receipt_v1' in src.get('lkpi_exports', ())
    console = CONSOLE | {'npe_display_isolate'}
    if owner_abi:
        console |= {'lkpi_npe_'+s for s in ('data_alloc', 'data_discard', 'probe_check3', 'receipt_v1', 'shutdown', 'submit')}
    paired = profile == 'paired'
    edges, gaps, rows = {}, {}, {}
    for name,t in tables.items():
        dependency_check(profile, name, t)
        edges[name] = t['deps']
        allowed = ['unix','genunix'] + [s.rsplit('/',1)[-1] for s in t['deps'] if s not in EXTERNAL]
        candidates = [m for m in dict.fromkeys(allowed) if m != name]
        found = {s: [m for m in candidates if s in tables[m]['exports']] for s in sorted(t['imports'])}
        missing = [s for s,where in found.items() if not where]
        for s in t['imports'] | t['exports'] | t['weak']:
            if not s.startswith(PRIVATE):
                continue
            require(paired and s not in t['weak'], 'unexpected private symbol '+name+' '+s)
            if s in t['imports']:
                require(len(found[s]) == 1 and s in tables[found[s][0]]['functions'],
                        'private provider '+name+' '+s)
        if name in PROVIDERS and name!='vgatext':
            expected = NPE_IMPORTS.get(name,set()) if paired else set()
            require({s for s in found if s.startswith(PRIVATE)}==expected,
                    'SDK private imports '+name)
        if name in MODULES:
            require(not missing, 'unresolved '+name+' '+repr(missing))
            provider_identity(name,found,tables)
            listing = ''.join(s+'\t'+','.join(found[s])+'\n' for s in sorted(found)).encode()
            if resolution:
                require(resolution(name) == listing, 'resolution.tsv '+name)
            rows[name] = {'count':len(found), 'sha256':sha(listing)}
        elif name == 'vgatext':
            require(not missing and found == linkage['console'], 'console resolution')
            for s in ('gfxp_fb_attach', 'gfxp_fb_detach', 'gfxp_fb_ioctl'):
                require(found.get(s) == ['gfx_private'], 'console entry '+s)
            for s in found:
                if s.startswith('gfxp_fb_'):
                    require(found[s] == ['gfx_private'], 'framebuffer provider '+s)
            private = {s for s in found if s.startswith(PRIVATE)}
            require(private == (console if paired else set()),
                    'console private imports')
        elif missing:
            gaps[name] = missing
    for s,owner in owners.items():
        require([m for m,t in tables.items() if s in t['exports']] == [owner] and
                s in tables[owner]['functions'], 'non-unique SDK provider '+s)
    actual = {s for m in PROVIDERS for s in tables[m]['exports'] if s.startswith(PRIVATE)}
    require(actual == owners.keys() and bool(actual) == paired, 'SDK private definitions')
    nexus = NEXUS | ({VIEW} if view_v1 else set())
    # Check the whole owner contract, including entries without a consumer.
    # An omitted declaration in both the manifest and ELF must not pass.
    plan = {
        'rootnex':nexus | NPE_IMPORTS['npe'] | {'immu_retire_batch','immu_retire_confirm',
                                               'immu_isolate_batch','immu_qinv_exclude'},
        'genunix':{FREE,'i_ddi_npe_retire_pin_locked','i_ddi_npe_detach_held',
                   'i_ddi_npe_map_as_v1','i_ddi_npe_unload_v1'},
        'npe':{'npe_display_isolate','npe_display_transfer'},
        'vgatext':{'vgatext_npe_transfer'},
        'iommulib':{'iommulib_npe_pin','iommulib_npe_unpin'},
    }
    if owner_abi:
        plan['vgatext'].add('vgatext_npe_check3')
        if src.get('service_v1'):
            plan['vgatext'].add('vgatext_npe_service')
            if src.get('session_v1'):
                plan['vgatext'].add('vgatext_npe_session')
    require(type(view_v1) is bool and
            owners==({s:m for m,names in plan.items() for s in names} if paired else {}),
            'source nexus provider plan')
    expected = {'lkpi_pci.o': sorted(nexus) if paired else [],
                'linuxkpi': sorted(nexus | {'i_ddi_npe_dma_free_checked'}) if paired else []}
    require(linkage['consumers'] == expected and
            sorted(s for s in tables['linuxkpi']['imports'] if s.startswith('i_ddi_npe_')) ==
            expected['linuxkpi'], 'private consumers')
    module_abi(profile,tables,src)
    return {'needed':edges, 'external_modules':list(EXTERNAL),
            'ctf_layouts': compare_layouts(profile,tables,src.get('source_trees',{}).get('gate')),
            'sdk_imports_without_packaged_provider':gaps, 'strong_resolution':rows}


def sdk_inputs(ev, output, plan, manifest, target):
    """Reconcile the VM's original SDK with the copies saved by the collector."""
    for key,expected in (('sdk-gate-commit.txt',GATE),('sdk-gate-tree.txt',GATE_TREE),
                         ('sdk-ddi-map-sha256.txt',DDI),('gate-mode.txt','non-DEBUG')):
        require(ev(key).decode().splitlines()==[expected], 'SDK pin '+key)
    receipts = {}
    for key in ('gate-generated.sha256','sdk-provider-sha256.txt'):
        data = ev(key)
        require(data and data==output('shared/sdk/'+key), 'SDK collection '+key)
        receipts[key] = sha(data)
    require(all(p.startswith('usr/src/uts/') and p.endswith(('.h','.inc'))
                for p in checksums(ev('gate-generated.sha256'))), 'generated SDK inventory')
    # gate_sdk_a01.sh takes an early snapshot of these four providers.
    # providers.tsv later records all eight including the console and nexus.
    base = '/var/tmp/oi-gpu-a01/input/gate/proto/root_i386/'
    entries = [line.split('  ',1) for line in ev('sdk-provider-sha256.txt').decode().splitlines()]
    require(sorted(entries)==sorted([target['providers'][n]['sha256'],base+PROVIDERS[n]]
                for n in ('unix','genunix','specfs','gfx_private')), 'original SDK providers')
    headers = checksums(ev('sdk-files.sha256'))
    require(set(manifest['headers'])=={'drm.h','drm_mode.h'} and
            all(headers['drm/'+k]==v for k,v in manifest['headers'].items()) and
            {'sys/ddi.h','sys/sunddi.h','sys/conf.h','sys/ddi_impldefs.h'} <= headers.keys(),
            'SDK headers')
    if plan['profile']=='paired':
        require(headers['sys/ddi_impldefs.h']==plan['overlay']['usr/src/uts/common/sys/ddi_impldefs.h'][1],
                'paired SDK ddi_impldefs.h')
    return receipts


def lkpi_inputs(label, output, tables, symbols):
    # Derive the ABI from this run's staged source plan. The earlier TL11
    # builds predate gem_current and must not be evaluated against today's ABI.
    entries = set(symbols['linuxkpi'])
    require(len(entries)==len(symbols['linuxkpi']) and
            all(s.startswith('lkpi_npe_') for s in entries) and
            entries=={s for s in tables['linuxkpi']['exports'] if s.startswith('lkpi_npe_')} and
            entries <= tables['linuxkpi']['functions'], 'LinuxKPI export plan '+label)
    for mode in ('headless','display'):
        imports = {s for s in tables[mode]['imports'] if s.startswith('lkpi_npe_')}
        require(('lkpi_npe_gem_current' in imports)==
                (mode=='headless' and 'lkpi_npe_gem_current' in entries),
                'GEM visitor import '+label+' '+mode)
    nexus = NEXUS | ({'i_ddi_npe_view_v1'} if 'i_ddi_npe_view_v1' in symbols.get('rootnex',()) else set())
    private = nexus | {'i_ddi_npe_dma_free_checked','mod_hold_dev_by_major',
                       'mod_rele_dev_by_major'} if entries else set()
    result = {}
    for name,expected in (('linuxkpi.mapfile',entries),('private.mapfile',private)):
        file = '/linuxkpi/obj64/'+name
        data = output(label+'/generated'+file)
        require(data and data==output(label+'/objects'+file), 'mapfile copies '+label+' '+name)
        actual = []
        public = False
        for line in data.decode().splitlines():
            if line.strip() in ('global:', 'local:', '};'):
                public = line.strip()=='global:'
            fields = line.split()
            if fields and fields[0].startswith(('lkpi_npe_','i_ddi_npe_',
                    'mod_hold_dev_by_major','mod_rele_dev_by_major')):
                require(public and fields[1:]==['{','FLAGS','=','EXTERN','};'], 'scope '+name)
                actual.append(fields[0])
        require(sorted(actual)==sorted(expected), 'mapfile entries '+label+' '+name)
        result[name] = sha(data)
    return result


def native_links(label, groups, report, ev, output, tables, symbols):
    """Match the two original archives with ld's inputs and the actual ELF."""
    root = label+'/link-maps/'
    records = [obj(line) for line in output(root+'invocations.jsonl').splitlines() if line.strip()]
    require(len(records)==len(MODULES) and groups['link_maps']=={'invocations':6,'maps':6},
            'link invocation count '+label)
    rust = groups['rust_trace']
    require(rust == report['rust_source_archive_link_traces'][label] ==
            obj(ev(label+'-rust-trace.json')) == obj(output(label+'/rust/rust-trace.json')) and
            rust['source_set'] == label and rust['result'] == 'PASS', 'Rust trace '+label)
    archive = output(label+'/rust/drm_module.a')
    entry = groups['drm_module.a']
    require(entry['status']=='PRESENT' and archive.startswith(b'!<arch>\n') and
            entry['size']==rust['archive']['size']==len(archive) and
            entry['sha256']==rust['archive']['sha256']==sha(archive), 'Rust archive '+label)
    del archive
    maps = {}
    mapfiles = lkpi_inputs(label,output,tables,symbols)
    for name in MODULES:
        variant = name in ('headless','display')
        tag = name+'64/i915n' if variant else name
        rel = 'usr/src/uts/intel/'+('i915n/'+tag if variant else name+'/obj64/'+name)
        subset = [row for row in records if row['output'].endswith('/'+label+'/'+rel)]
        require(len(subset)==1 and groups[name]['path']==rel, 'link output '+label+' '+name)
        record = subset[0]
        accepted = report['link_maps'][label][tag]
        args = record['argv']
        require(record['returncode']==0 and args==accepted['argv'] and
                args[:2]==['/usr/bin/ld','-m'] and args.count('-o')==1 and
                ('-o',record['output']) in zip(args,args[1:]), 'ld invocation '+label+' '+name)
        providers = [b for a,b in zip(args,args[1:]) if a=='-N']
        require(providers==tables[name]['deps'] and
                len(providers)==sum(a.startswith('-N') for a in args), 'ld dependencies '+name)
        # Require the complete mapfile list, including the Gate map and module
        # scopes. A matching -M/-z pair cannot excuse a second, conflicting flag.
        uts = PurePosixPath(record['output']).parents[3]
        require(uts.is_absolute() and '..' not in uts.parts and uts.parents[3].name=='pair',
                'native source root '+name)
        wanted = [str(uts/rel) for rel in MAPS[name]]
        if name!='drm_core':
            wanted.append(str(uts.parents[4]/'gate/usr/src/uts/common/mapfiles/ddi.mapfile'))
        maps_used = [b for a,b in zip(args,args[1:]) if a=='-M']
        zflags = [b for a,b in zip(args,args[1:]) if a=='-z']
        require(sorted(maps_used)==sorted(wanted) and
                sum(a.startswith('-M') for a in args)==len(wanted) and
                zflags==(['allextract','defaultextract'] if name=='drm_core' else ['defs']) and
                [a for a in args if a.startswith('-z') and a!='-z']==['-ztype=kmod'],
                'ld mapfiles or flags '+label+' '+name)
        basename = PurePosixPath(record['map']).name
        link_map = output(root+'maps/'+basename)
        require(accepted['map']=='link-maps/maps/'+basename and
                link_map==ev('link-maps/'+label+'/'+basename) and
                record['map_size']==len(link_map)>0 and
                record['map_sha256']==accepted['sha256']==sha(link_map), 'link map '+name)
        maps[name] = record['map_sha256']
        if name == 'drm_core':
            argv = output(label+'/objects/drm_core/obj64/drm_core.argv')
            require(sha(argv)==rust['rust_link_argv']['sha256'] and
                    argv.decode().splitlines()[1:]==args[2:] and
                    rust['link_map']['sha256']==maps[name] and
                    rust['final_drm_core']['sha256']==groups[name]['sha256'] and
                    [s for s in args if s.endswith('/drm_module.a')]==[rust['archive']['path']] and
                    b'drm_module.a' in link_map, 'Rust input linkage '+label)
    return {'drm_module.a':entry['sha256'], 'link_maps':maps, 'mapfiles':mapfiles}


def provider_check(tsv, target):
    rows = [r.split('\t') for r in tsv.decode().splitlines()]
    require(len(rows) == len(PROVIDERS) and all(
        [name, origin, target['providers'][name]['sha256']] in rows
        for name,origin in PROVIDERS.items()), 'provider provenance')


def identities(src, profile, run, attempt, evidence):
    require(read(evidence,'run.txt').decode().splitlines()==
            [src['commit'],str(run),str(attempt),profile,src['tree'],src['parent']], 'run identity')
    require(read(evidence,'STATUS.txt')==b'Job success\nGuest success\nHardware NOT TESTED\n' and
            read(evidence,'GUEST-A01-STATUS.txt').strip()==b'PASS' and
            read(evidence,'guest-a01.exit').split(b'\t')[:2]==[b'guest-a01-complete',b'0'] and
            read(evidence,'collect-a01.exit').strip()==b'0', 'unsuccessful VM or host run')


def extract(src, profile, run, attempt, evidence, native):
    identities(src, profile, run, attempt, evidence)
    verify_pair(evidence, native)
    ev = lambda name: read(evidence,name)
    output = lambda name: read(native,name)
    report_path = 'a01-static-review/acceptance.json'
    report = obj(ev(report_path))
    require(report['schema']=='OI-N150-GPU-RUN012-TL11-STATIC-ACCEPT-1' and
            report['result']=='PASS' and report['profile']==profile and
            report['head']==src['commit'] and report['native_counts']==COUNTS and
            report['hardware']==report['driver_load']=='NOT TESTED' and
            report['runtime_abi']=='UNVERIFIED', 'host static verdict')
    require(report['target_sdk']=={'gate':GATE,'profile':'non-DEBUG','ddi_map_sha256':DDI},
            'native SDK mismatch')
    independent = report['independent_a0_guest_acceptance']
    require(independent==obj(ev('A0-independent-acceptance.json')) and
            independent['schema']=='OI-N150-GPU-RUN012-A0-INDEPENDENT-GUEST-ACCEPT-1' and
            independent['source_set']=='A0' and independent['target_gate']==GATE and
            independent['target_gate_tree']==GATE_TREE and
            independent['result']=='PASS' and not independent['failures'], 'guest A0 independence')
    overlay = ev('gate-after.diff')
    require(overlay==ev('gate-tl11.diff') and bool(overlay)==(profile=='paired') and
            sha(overlay)==report['gate_overlay'], 'wrong Gate delta')
    sdk = ev('sdk-files.sha256')
    require(sdk and sdk==output('shared/sdk/sdk-files.sha256')==
            ev('a0-sdk-files.sha256')==ev('a1-sdk-files.sha256'), 'different target SDK')
    manifest = obj(ev('tl11-manifest.json'))
    require(manifest['schema']=='OI-N150-GPU-RUN012-TL11-INPUTS-1' and
            manifest['head']==src['commit'] and manifest['profile']==profile and
            manifest['pins']['gate']==GATE, 'host input manifest')
    for name in ('profile.json','inputs.sha256','A0.sha256','A1.sha256','INPUTS.json',
                 'baseline-A0.sha256','baseline-A1.sha256'):
        value = output('source-proof/'+name)
        require(sha(value)==manifest['provenance'][name], 'source proof '+name)
        if name in ('profile.json','inputs.sha256','A0.sha256','A1.sha256'):
            require(value==ev(name),'guest input '+name)
    plan = obj(ev('profile.json'))
    require(plan['profile']==profile and plan['gate_files_checked'] is True and
            plan['pin']==GATE and plan['inputs']==src['source_trees'] and
            plan['units']==plan['units_checked']=={'A0':[158,292],'A1':[165,299]},'staged sources')
    paired=profile=='paired'
    require(bool(plan['gate_cppflags'])==paired and plan['module_trees']['ddi']==plan['inputs']['ddi'] and
            all((plan['module_trees'][n]!=plan['inputs'][n])==paired for n in LABELS),
            'mixed stock and paired source trees')
    owners = {sym:module for module,syms in plan['symbols'].items() if module in PROVIDERS for sym in syms}
    require(bool(owners)==paired and len(owners)==sum(len(syms) for m,syms in plan['symbols'].items()
            if m in PROVIDERS),'unexpected or duplicate provider plan')
    collection = obj(output('collection.json'))
    require(collection['schema']=='OI-N150-GPU-RUN012-A01-COLLECT-1' and
            collection['collection_errors']==[] and collection['native_hardware']=='NOT TESTED',
            'incomplete native collection')
    target = obj(output('TARGET.json'))
    target_check(profile,target)
    proof = {'native_counts':report['native_counts'],'gate_overlay':sha(overlay),
             'sdk_inputs':sdk_inputs(ev,output,plan,manifest,target),
             'acceptance_sha256':sha(ev(report_path)), 'sdk_sha256':sha(sdk),
             'guest_sha256':sha(ev('A0-independent-acceptance.json')),
             'original_inventory_sha256':sha(ev('SHA256SUMS.txt')),
             'input_hashes':manifest['provenance'], 'target_sdk':report['target_sdk'],
             'module_trees':plan['module_trees'], 'source_trees':plan['inputs'], 'providers':owners,
             'hardware':report['hardware'], 'driver_load':report['driver_load'],
             'runtime_abi':report['runtime_abi'], 'sets':report['sets']}
    files = {'TARGET.json':output('TARGET.json'),
             'providers.tsv':output('shared/sdk/providers.tsv')}
    provider_check(files['providers.tsv'],target)
    native_files = inventory(native)
    prefix = 'shared/sdk/providers/'
    require({k for k in native_files if k.startswith(prefix)} == {prefix+n for n in PROVIDERS},
            'unexpected SDK provider')
    providers = {}
    for name in PROVIDERS:
        data = output(prefix+name)
        providers[name] = inspect_elf(data,name)
        require(target['providers'][name]['sha256']==sha(data), 'provider digest '+name)
        files['providers/'+name+'.elf']=data
    proof['dependencies'], proof['link_inputs'] = {}, {}
    for label in LABELS:
        prefix = label+'/modules/'
        require({k for k in native_files if k.startswith(prefix)} == {prefix+n for n in MODULES},
                'unexpected module '+label)
        groups = collection['sets'][label]
        base = 'a01-static-review/'+label+'-'
        bindings = ev(base+'pci-linkage.json')
        files[label+'/bindings.json'] = bindings
        linkage = obj(bindings)
        require(linkage['profile']==profile and linkage['manifest']==sha(ev(label+'.sha256')) and
                linkage['providers']==owners and (label!='A0' or
                linkage==obj(ev('A0-guest-pci-linkage.json'))), 'linkage proof '+label)
        tables = dict(providers)
        for name in MODULES:
            data = output(prefix+name)
            tables[name] = inspect_elf(data,name)
            accepted = report['sets'][label][name]
            module_check(name,data,tables[name],accepted)
            require(accepted==obj(ev(base+name+'.json')) and
                    accepted['ctf_section'] is groups[name]['ctf_section'] and
                    accepted['size']==groups[name]['size'] and
                    accepted['sha256']==groups[name]['sha256']==target['modules'][label][name],
                    'collection mismatch '+label+'/'+name)
            files[label+'/'+name+'.elf']=data
        proof['dependencies'][label] = resolve(profile,tables,linkage,owners,src,
                                               lambda name:ev(base+name+'-resolution.tsv'))
        proof['link_inputs'][label] = native_links(label,groups,report,ev,output,tables,
                                                  plan['symbols'])
    require(proof['dependencies']['A0']['ctf_layouts']==proof['dependencies']['A1']['ctf_layouts'],
            'CTF A0/A1 mismatch')
    files['static.json'] = encode(proof)
    return {'profiles/'+profile+'/'+name:value for name,value in files.items()}


def profile_files(src,run,attempt,records,archives,profile):
    def path(role):
        return archives/(str(records[profile+'/'+role]['id'])+'.zip')
    with zipfile.ZipFile(path('evidence')) as evidence, zipfile.ZipFile(path('native')) as native:
        return extract(src,profile,run,attempt,evidence,native)


def package_files(src,run,attempt,records,docs,archives):
    files = {**docs,'HOLD-RU.md':HOLD.encode()}
    for profile in PROFILES:
        files.update(profile_files(src,run,attempt,records,archives,profile))
    meta = {'schema':'TL11-NATIVE-REVIEW-1','state':'HOLD','platform':'i86pc','isa':'amd64',
            'device':'0000:00:02.0 8086:46d4 1e50:8039 rev 00','repo':REPO,'branch':BRANCH,
            'run':run,'attempt':attempt,'source':src,'artifacts':records,
            'native_build':'STATIC_PASS','vm_driver':'NOT_TESTED','physical_gpu':'NOT_TESTED',
            'boot':'HOST_ONLY_REPEAT_AND_DELAY_OBSERVED','installable':False}
    files['TARGET.json']=encode(meta)
    files['SHA256SUMS.txt']=''.join(sha(files[n])+'  '+n+'\n' for n in sorted(files)).encode()
    return files


def audit(files):
    meta = obj(files['TARGET.json'])
    require(meta['schema']=='TL11-NATIVE-REVIEW-1' and meta['source']['data_v1'] is True and
            meta['state']=='HOLD' and
            meta['installable'] is False and meta['platform']=='i86pc' and meta['isa']=='amd64' and
            meta['vm_driver']==meta['physical_gpu']=='NOT_TESTED' and
            meta['boot']=='HOST_ONLY_REPEAT_AND_DELAY_OBSERVED' and
            meta['native_build']=='STATIC_PASS' and meta['repo']==REPO and meta['branch']==BRANCH
            and files['HOLD-RU.md']==HOLD.encode(), 'not a TL11 offline review')
    boot_check(files)
    require(set(meta['artifacts'])=={p+'/'+role for p in PROFILES for role in ('evidence','native')},
            'artifact metadata')
    require(len({record['id'] for record in meta['artifacts'].values()})==4,'artifact id collision')
    for key,record in meta['artifacts'].items():
        name=f"TL11-{key.replace('/','-')}-{meta['run']}-{meta['attempt']}"
        require(record['name']==name and re.fullmatch('sha256:[0-9a-f]{64}',record['digest']),
                'archive metadata '+name)
    expected = {'TARGET.json','HOLD-RU.md','SHA256SUMS.txt'} | {'BOOT/'+n for n in BOOT}
    layouts = {}
    for profile in PROFILES:
        prefix = 'profiles/'+profile+'/'
        expected.update(prefix+n for n in ('TARGET.json','static.json','providers.tsv'))
        target = obj(files[prefix+'TARGET.json'])
        target_check(profile,target)
        proof = obj(files[prefix+'static.json'])
        provider_check(files[prefix+'providers.tsv'],target)
        providers = {}
        for name,record in target['providers'].items():
            path = prefix+'providers/'+name+'.elf'
            expected.add(path)
            providers[name] = inspect_elf(files[path],name)
            require(sha(files[path])==record['sha256'],'provider mismatch '+path)
        layouts[profile]=providers['genunix']['layout']
        require(proof['native_counts']==COUNTS and proof['source_trees']==meta['source']['source_trees'] and
                proof['target_sdk']=={'gate':GATE,'profile':'non-DEBUG','ddi_map_sha256':DDI} and
                proof['driver_load']==proof['hardware']=='NOT TESTED' and proof['runtime_abi']=='UNVERIFIED',
                'inconsistent source or device status')
        for label in LABELS:
            expected.add(prefix+label+'/bindings.json')
            linkage = obj(files[prefix+label+'/bindings.json'])
            require(linkage['providers']==proof['providers'] and linkage['profile']==profile and
                    linkage['manifest']==proof['input_hashes'][label+'.sha256'],'bindings '+label)
            tables = dict(providers)
            for name in MODULES:
                path = prefix+label+'/'+name+'.elf'
                expected.add(path)
                tables[name] = inspect_elf(files[path],name)
                module_check(name,files[path],tables[name],proof['sets'][label][name])
                require(sha(files[path])==target['modules'][label][name],'module mismatch '+path)
            require(proof['dependencies'][label]==resolve(profile,tables,linkage,proof['providers'],meta['source']),
                    'dependency report '+label)
            original = proof['link_inputs'][label]
            require(set(original['link_maps'])==set(MODULES) and
                    set(original['mapfiles'])=={'linuxkpi.mapfile','private.mapfile'} and
                    set(proof['sdk_inputs'])=={'gate-generated.sha256','sdk-provider-sha256.txt'} and
                    all(re.fullmatch('[a-f0-9]{64}', value)
                        for value in (original['drm_module.a'], *original['link_maps'].values(),
                                      *original['mapfiles'].values(), *proof['sdk_inputs'].values())),
                    'link receipt '+label)
        require(proof['dependencies']['A0']['ctf_layouts']==proof['dependencies']['A1']['ctf_layouts'],
                'CTF A0/A1 mismatch')
    common_layouts(layouts['paired'],layouts['stock'])
    require(set(files)==expected,'unexpected package content')
    manifest = checksums(files['SHA256SUMS.txt'])
    require(manifest.keys()==expected-{'SHA256SUMS.txt'},'package checksum inventory')
    for name,value in manifest.items():
        require(sha(files[name])==value,'package checksum '+name)
    return meta


def verify(path,expected):
    require(file_digest(path)==expected,'external ZIP digest')
    with zipfile.ZipFile(path) as z:
        names=inventory(z)
        require(len(names)<=80 and sum(z.getinfo(n).file_size for n in names)<=2**30,
                'review package size')
        for entry in z.infolist():
            require(not entry.is_dir() and entry.external_attr>>16==0o100644,'package permissions')
        return audit({name:read(z,name) for name in names})


def write(files,out):
    require(not out.exists() and not out.is_symlink() and out.parent.is_dir(),'fresh output required')
    audit(files)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        path=Path(tmp)/'review.zip'
        with zipfile.ZipFile(path,'x') as z:
            for name in sorted(files):
                safe(name)
                entry=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
                entry.external_attr=0o100644 << 16
                entry.create_system=3
                z.writestr(entry,files[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        digest=file_digest(path)
        verify(path,digest)
        os.link(path,out)
    return digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest='mode',required=True)
    for command in ('build','check-profile'):
        b=modes.add_parser(command)
        for name in ('repo','index','archives'):
            b.add_argument('--'+name,required=True,type=Path)
        for name in ('head','review-head'):
            b.add_argument('--'+name,required=True)
        b.add_argument('--run',type=int,required=True)
        b.add_argument('--attempt',type=int,default=1)
        if command=='build':
            b.add_argument('--out',required=True,type=Path)
        else:
            b.add_argument('--profile',required=True,choices=PROFILES)
    v=modes.add_parser('verify')
    v.add_argument('archive',type=Path)
    v.add_argument('sha256')
    args=parser.parse_args()
    if args.mode=='verify':
        result=verify(args.archive,args.sha256)
        print('Verified offline review, HOLD',result['source']['commit'],result['run'])
        return
    require(args.run>0 and args.attempt>0,'run/attempt')
    src,docs=source(args.repo,args.head,args.review_head,getattr(args,'profile',None))
    index=obj(args.index.read_bytes())
    if args.mode=='check-profile':
        p=args.profile
        records=lookup(index,args.archives,src,args.run,args.attempt,(p,))
        files=profile_files(src,args.run,args.attempt,records,args.archives,p)
        proof=obj(files['profiles/'+p+'/static.json'])
        print('HOLD. Single-profile static check only. No package or driver execution.')
        print(p,src['commit'],src['parent'],'run',args.run,'attempt',args.attempt)
        for role,record in sorted(records.items()):
            print(role,record['id'],record['digest'])
        for label in LABELS:
            result = proof['dependencies'][label]
            link = obj(files['profiles/'+p+'/'+label+'/bindings.json'])
            count = sum(row['count'] for row in result['strong_resolution'].values())
            print(label,'verified',len(result['needed']),'ELF roles,',count,
                  'module imports,',len(link['console']),'console imports,',len(link['providers']),
                  'private SDK definitions. drm_module.a',proof['link_inputs'][label]['drm_module.a'])
            layout=result['ctf_layouts']
            print(label,'CTF v2',len(DDI_TYPES),'DDI layouts matched genunix, dev_info',
                  layout['dev_info']['size'],'bytes, drm_device',layout['drm_device']['size'],'bytes')
            print('SDK imports outside direct packaged owners',label,
                  {name:len(missing) for name,missing in result['sdk_imports_without_packaged_provider'].items()})
        print('External OS components',', '.join(EXTERNAL))
        return
    records=lookup(index,args.archives,src,args.run,args.attempt)
    files=package_files(src,args.run,args.attempt,records,docs,args.archives)
    print(write(files,args.out),args.out.name)
    print('HOLD. Static review only. No driver execution, installation or activation.')


if __name__=='__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, UnicodeError, sp.CalledProcessError,
            zipfile.BadZipFile, RuntimeError) as error:
        raise SystemExit('HOLD: '+str(error)) from None
