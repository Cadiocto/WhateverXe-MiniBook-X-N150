#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline review only. Never executes artifacts, installs modules or changes boot state."""
import argparse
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

REPO = 'Cadiocto/WhateverXe-MiniBook-X-N150'
BRANCH = 'agent/oi-intel-n150-gpu'
REPO_ID = 1455406919
TL = 'gpu-n150/run012/tl11'
GATE = 'c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'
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


def source(repo, commit, review):
    for pin in (commit,review):
        require(re.fullmatch('[0-9a-f]{40}',pin), 'exact Git SHA required')
        require(git(repo,'rev-parse',pin+'^{commit}').decode().strip()==pin,'Git commit')
    git(repo,'merge-base','--is-ancestor',commit,review)
    tree,parent = git(repo,'rev-parse',commit+'^{tree}',commit+'^').decode().split()
    request = TL+'/ci/request.txt'
    require(git(repo,'diff','--name-only',parent,commit).decode().splitlines()==[request]
            and git(repo,'show',commit+':'+request).decode().strip()==parent, 'trigger parent')
    trees = {n:new for n,old,new in (s.split() for s in
             git(repo,'show',commit+':'+TL+'/trees.txt').decode().splitlines())}
    require(set(trees)=={'A0','A1','gate','ddi'},'tree inventory')
    docs = {'BOOT/'+name:git(repo,'show',review+':'+TL+'/'+name) for name in BOOT}
    boot_check(docs)
    return {'commit':commit,'tree':tree,'parent':parent,'review_commit':review,
            'source_trees':trees},docs


def boot_check(files):
    log = files['BOOT/evidence/recovery.log'].decode()
    for marker in ('28 verified c893 blobs','PERSISTENT cancel error: pending choice remains',
                   'PERSISTENT remove error: trial selected twice',
                   'PERSISTENT read error: unexpected delayed trial',
                   'HOST ONLY.', '65536 schedules, 9920 repeat, 10880 delayed, 4096 clean volatile returns'):
        require(marker in log, 'missing boot evidence '+marker)


def lookup(index, root, src, run, attempt):
    found, ids = {},set()
    for p in PROFILES:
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


def elf(data, name):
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
    index = {string(strings,row[0]):i for i,row in enumerate(headers) if row[0]}
    require({'.text','.symtab','.dynamic'}<=index.keys() and
            headers[index['.text']][2]&4 and section(index['.text']),'kernel sections '+name)
    if name=='drm_core':
        require('.SUNW_ctf' in index and section(index['.SUNW_ctf']),'drm_core CTF')
    i = index['.dynamic']
    require(headers[i][1]==6 and headers[i][9]==16, 'dynamic section header')
    table = section(headers[i][6])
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
    return sorted(deps)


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
    require(bool(owners)==paired,'unexpected provider plan')
    collection = obj(output('collection.json'))
    require(collection['schema']=='OI-N150-GPU-RUN012-A01-COLLECT-1' and
            collection['collection_errors']==[] and collection['native_hardware']=='NOT TESTED',
            'incomplete native collection')
    target = obj(output('TARGET.json'))
    target_check(profile,target)
    proof = {'native_counts':report['native_counts'],'gate_overlay':sha(overlay),
             'acceptance_sha256':sha(ev(report_path)), 'sdk_sha256':sha(sdk),
             'guest_sha256':sha(ev('A0-independent-acceptance.json')),
             'original_inventory_sha256':sha(ev('SHA256SUMS.txt')),
             'input_hashes':manifest['provenance'], 'target_sdk':report['target_sdk'],
             'module_trees':plan['module_trees'], 'source_trees':plan['inputs'], 'providers':owners,
             'hardware':report['hardware'], 'driver_load':report['driver_load'],
             'runtime_abi':report['runtime_abi'], 'sets':report['sets']}
    files = {'TARGET.json':output('TARGET.json'), 'static.json':encode(proof),
             'providers.tsv':output('shared/sdk/providers.tsv')}
    sdk_rows = [r.split('\t') for r in files['providers.tsv'].decode().splitlines()]
    require(len(sdk_rows)==len(PROVIDERS), 'provider row count')
    for name,origin in PROVIDERS.items():
        data = output('shared/sdk/providers/'+name)
        elf(data,name)
        require([name,origin,sha(data)] in sdk_rows and
                target['providers'][name]['sha256']==sha(data), 'provider digest '+name)
        files['providers/'+name+'.elf']=data
    for label in LABELS:
        groups = collection['sets'][label]
        require(groups['rust_trace']['result']=='PASS' and
                groups['drm_module.a']['status']=='PRESENT','Rust archive '+label)
        bindings = ev('a01-static-review/'+label+'-pci-linkage.json')
        files[label+'/bindings.json'] = bindings
        linkage = obj(bindings)
        require(linkage['profile']==profile and linkage['manifest']==sha(ev(label+'.sha256')) and
                linkage['providers']==owners and
                linkage['console']['gfxp_fb_attach']==['gfx_private'], 'linkage proof '+label)
        for name in MODULES:
            data = output(label+'/modules/'+name)
            deps = elf(data,name)
            accepted = report['sets'][label][name]
            require({'amd64','kmod','needed','entry','instructions','strong_imports','relocations'}
                    <=set(accepted['checks']) and deps==sorted(accepted['deps']) and accepted['result']=='PASS' and accepted['checks'] and
                    all(value is True for value in accepted['checks'].values()) and
                    not accepted['unresolved'] and accepted['size']==len(data) and
                    accepted['sha256']==groups[name]['sha256']==target['modules'][label][name]==sha(data),
                    'module acceptance '+label+'/'+name)
            files[label+'/'+name+'.elf']=data
    return {'profiles/'+profile+'/'+name:value for name,value in files.items()}


def package_files(src,run,attempt,records,docs,archives):
    files = {**docs,'HOLD-RU.md':HOLD.encode()}
    for profile in PROFILES:
        def path(role):
            return archives/(str(records[profile+'/'+role]['id'])+'.zip')
        with zipfile.ZipFile(path('evidence')) as evidence, zipfile.ZipFile(path('native')) as native:
            files.update(extract(src,profile,run,attempt,evidence,native))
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
    require(meta['schema']=='TL11-NATIVE-REVIEW-1' and meta['state']=='HOLD' and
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
    for profile in PROFILES:
        prefix = 'profiles/'+profile+'/'
        expected.update(prefix+n for n in ('TARGET.json','static.json','providers.tsv'))
        target = obj(files[prefix+'TARGET.json'])
        target_check(profile,target)
        proof = obj(files[prefix+'static.json'])
        require(proof['native_counts']==COUNTS and proof['source_trees']==meta['source']['source_trees'] and
                proof['target_sdk']['gate']==GATE and proof['driver_load']==proof['hardware']=='NOT TESTED',
                'inconsistent source or device status')
        for label in LABELS:
            expected.add(prefix+label+'/bindings.json')
            linkage = obj(files[prefix+label+'/bindings.json'])
            require(linkage['providers']==proof['providers'] and linkage['profile']==profile and
                    linkage['manifest']==proof['input_hashes'][label+'.sha256'],'bindings '+label)
            for name in MODULES:
                path = prefix+label+'/'+name+'.elf'
                expected.add(path)
                require(elf(files[path],name)==sorted(proof['sets'][label][name]['deps']),'module deps '+name)
                require(sha(files[path])==target['modules'][label][name]==proof['sets'][label][name]['sha256'],
                        'module mismatch '+path)
        for name,record in target['providers'].items():
            path = prefix+'providers/'+name+'.elf'
            expected.add(path)
            elf(files[path],name)
            require(sha(files[path])==record['sha256'],'provider mismatch '+path)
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
    b=modes.add_parser('build')
    for name in ('repo','index','archives','out'):
        b.add_argument('--'+name,required=True,type=Path)
    for name in ('head','review-head'):
        b.add_argument('--'+name,required=True)
    b.add_argument('--run',type=int,required=True)
    b.add_argument('--attempt',type=int,default=1)
    v=modes.add_parser('verify')
    v.add_argument('archive',type=Path)
    v.add_argument('sha256')
    args=parser.parse_args()
    if args.mode=='verify':
        result=verify(args.archive,args.sha256)
        print('Verified offline review, HOLD',result['source']['commit'],result['run'])
        return
    require(args.run>0 and args.attempt>0,'run/attempt')
    src,docs=source(args.repo,args.head,args.review_head)
    records=lookup(obj(args.index.read_bytes()),args.archives,src,args.run,args.attempt)
    files=package_files(src,args.run,args.attempt,records,docs,args.archives)
    print(write(files,args.out),args.out.name)
    print('HOLD. Static review only. No driver execution, installation or activation.')


if __name__=='__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, UnicodeError, sp.CalledProcessError,
            zipfile.BadZipFile, RuntimeError) as error:
        raise SystemExit('HOLD: '+str(error)) from None
