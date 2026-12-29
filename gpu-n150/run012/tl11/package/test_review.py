"""Synthetic transient fixtures only. No driver, GitHub action or device access."""
import io
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import review as r


def ctf(paired=True, child=False, compressed=True, shifted=None):
    """Minimal c893 type records, including the long drm_device encoding."""
    strings=bytearray(b'\0')
    def string(name):
        pos=len(strings)
        strings.extend(name.encode()+b'\0')
        return pos
    label,parent=(string('5.11'),string('genunix')) if child else (0,0)
    records=bytearray(struct.pack('<IHHI',string('int'),1<<11,4,32))
    private = set(r.NPE_SIZES) if paired else set()
    for tag in sorted(r.DDI_TYPES|{'drm_device'}|private):
        size=8528 if tag=='drm_device' else r.NPE_SIZES.get(tag,8)
        fields=[('x',8 if tag==shifted else 0)]
        if tag=='dev_info':
            size=1304 if paired else 720
            if paired:
                fields.append(('devi_npe_audit',5760))
        records+=struct.pack('<IHH',string(tag),6<<11|len(fields),size)
        for field,bits in fields:
            if size>=8192:
                records+=struct.pack('<IHHII',string(field),1,0,0,bits)
            else:
                records+=struct.pack('<IHH',string(field),1,bits)
    header=struct.pack('<HBB8I',0xcff1,2,int(compressed),label,parent,0,0,0,0,len(records),len(strings))
    body=bytes(records+strings)
    return header+(r.zlib.compress(body) if compressed else body)


def elf(kernel=True, executable=False, deps=(), definitions=(), imports=(),
        paired=True, child=False, shifted=None):
    """Minimal ELF-shaped bytes with non-executable test content."""
    names=b'\0.text\0.symtab\0.dynamic\0.strtab\0.SUNW_ctf\0.rela.text\0.dynsym\0'
    strings=bytearray(b'\0')
    def string(name):
        pos=len(strings)
        strings.extend(name.encode()+b'\0')
        return pos
    dynamic=b''.join(struct.pack('<QQ',1,string(s)) for s in deps)
    dynamic+=struct.pack('<4Q',0x60000027,int(kernel),0,0)
    symbols=bytes(24)
    for sym in sorted(definitions):
        symbols+=struct.pack('<IBBHQQ',string(sym),18,0,1,1,1)
    for sym in sorted(imports):
        symbols+=struct.pack('<IBBHQQ',string(sym),16,0,0,0,0)
    sections=[('.text',1,6,b'fixture',0,0),('.symtab',2,0,symbols,4,24),
              ('.dynamic',6,0,dynamic,4,16),('.strtab',3,0,strings,0,0),
              ('.SUNW_ctf',1,0,ctf(paired,child,shifted=shifted),0,0),('.strtab',3,0,names,0,0),
              ('.rela.text',4,0,struct.pack('<QQq',1,2,0),8 if executable else 2,24)]
    if executable:
        sections.append(('.dynsym',11,0,symbols,4,24))
    count=1+len(sections)
    data=bytearray(b'\x7fELF\2\1\1\6'+b'\0'*8)
    data+=struct.pack('<HHIQQQIHHHHHH',2 if executable else 1,62,1,0,0,64,0,64,0,0,64,count,6)
    headers=bytearray(64)
    values=bytearray()
    for name,kind,flags,body,link,size in sections:
        headers+=struct.pack('<IIQQQQIIQQ',names.index(name.encode()),kind,flags,0,
                             64+count*64+len(values),len(body),link,int(kind==4 and not executable),1,size)
        values+=body
    return bytes(data+headers+values)


CONTROLLER={'lkpi_npe_probe_check3','lkpi_npe_probe_owner'}
ENTRY=r.CONSOLE|{'lkpi_npe_bind','lkpi_npe_unbind','lkpi_npe_gem_current'}
SRC={'view_v1':True,'data_v1':True,'lkpi_exports':sorted(ENTRY),'commit':'1'*40,'tree':'2'*40,'parent':'3'*40,'review_commit':'4'*40,
     'source_trees':{n:'5'*40 for n in ('A0','A1','gate','ddi')}}
LOG=b'''28 verified c893 blobs
PERSISTENT cancel error: pending choice remains
PERSISTENT remove error: trial selected twice
PERSISTENT read error: unexpected delayed trial
HOST ONLY.
65536 schedules, 9920 repeat, 10880 delayed, 4096 clean volatile returns
'''
DOCS={'BOOT/'+n:LOG for n in r.BOOT}


def inputs(profile, override=None, lost=None, extra=None, visitor=True, consumer='headless', view=True, move=None,
           shifted=(None,None,None),missing_import=None,controller=None):
    paired=profile=='paired'
    edges={n:list(deps + (r.PAIRED_ADDS.get(n,()) if paired else ())) for n,deps in r.NEEDED.items()}
    edges.update(override or {})
    private={
        'rootnex':r.NEXUS|{'i_ddi_npe_offer_v1','i_ddi_npe_isolate_v1',
                          'immu_retire_batch','immu_retire_confirm','immu_isolate_batch','immu_qinv_exclude'},
        'genunix':{'i_ddi_npe_dma_free_checked','i_ddi_npe_retire_pin_locked','i_ddi_npe_detach_held',
                   'i_ddi_npe_map_as_v1','i_ddi_npe_unload_v1'},
        'npe':{'npe_display_isolate','npe_display_transfer'},
        'vgatext':{'vgatext_npe_transfer'},
        'iommulib':{'iommulib_npe_pin','iommulib_npe_unpin'},
    } if paired else {}
    nexus=r.NEXUS | ({r.VIEW} if view else set())
    if paired and view:
        private['rootnex'].add(r.VIEW)
    if move:
        symbol,old,new=move
        private[old].remove(symbol)
        private[new].add(symbol)
    owners={s:n for n,v in private.items() for s in v}
    exports={n:set(private.get(n,())) for n in edges}
    imports={n:{} for n in edges}
    exports['gfx_private']={'gfxp_fb_attach','gfxp_fb_ioctl','gfxp_fb_detach'}
    imports['vgatext']={s:['gfx_private'] for s in exports['gfx_private']}
    for n in r.MODULES:
        exports[n].update(('_init','_info','_fini'))
    exports['drm_core'].add('test_symbol')
    imports['linuxkpi']['test_symbol']=['drm_core']
    gem={'drm_illumos_gem_private_ready','drm_illumos_gem_private_finish'}
    revoke='drm_illumos_gem_revoke_mappings'
    register='drm_illumos_npe_register'
    init='drm_illumos_gem_private_init'
    holds={'mod_hold_dev_by_major','mod_rele_dev_by_major'}
    wrappers={'lkpi_drm_private_init','lkpi_drm_private_done'}
    exports['drm_core'].update(gem|{init,register,revoke})
    exports['linuxkpi'].update(wrappers)
    imports['linuxkpi'][init]=['drm_core']
    exports['genunix'].update(holds)
    for mode in ('headless','display'):
        imports[mode].update({s:['linuxkpi'] for s in wrappers})
        imports[mode].update({s:['drm_core'] for s in gem|{revoke}})
    if paired:
        imports['npe']={'i_ddi_npe_offer_v1':['rootnex'],'i_ddi_npe_isolate_v1':['rootnex']}
        imports['rootnex']={'i_ddi_npe_dma_free_checked':['genunix'],
                            'i_ddi_npe_retire_pin_locked':['genunix'],
                            'iommulib_npe_pin':['iommulib'],'iommulib_npe_unpin':['iommulib']}
        exports['linuxkpi'].update(r.CONSOLE|{'lkpi_npe_bind','lkpi_npe_unbind',
                                             'lkpi_pci_private_drm','lkpi_pci_publish_private'})
        imports['headless'].update({s:['linuxkpi'] for s in ('lkpi_npe_bind','lkpi_npe_unbind')})
        for mode in ('headless','display'):
            exports[mode].update(('i915n_check3_reserve','i915n_check3_cancel'))
        imports['drm_core'].update({s:['genunix'] for s in ('i_ddi_npe_map_as_v1','i_ddi_npe_unload_v1')})
        imports['linuxkpi'].update({s:['drm_core'] for s in gem|{register}})
        imports['linuxkpi'].update({s:['genunix'] for s in holds})
        if controller:
            exports['linuxkpi'].update(CONTROLLER)
            imports[controller]['lkpi_npe_probe_owner']=['linuxkpi']
        if visitor:
            exports['linuxkpi'].add('lkpi_npe_gem_current')
            if consumer:
                imports[consumer]['lkpi_npe_gem_current']=['linuxkpi']
        imports['vgatext'].update({s:['linuxkpi'] for s in r.CONSOLE})
        imports['vgatext']['npe_display_isolate']=['npe']
        imports['linuxkpi'].update({s:[n] for s,n in owners.items() if s in nexus|{r.FREE}})
    if missing_import:
        del imports[missing_import[0]][missing_import[1]]
    if lost:
        exports[lost[0]].remove(lost[1])
    if extra:
        exports[extra[0]].add(extra[1])
    run='\n'.join([SRC['commit'],'12','1',profile,SRC['tree'],SRC['parent']])+'\n'
    trial={'result':'PASS','failures':[],'source_set':'A0','target_gate':r.GATE,
           'target_gate_tree':r.GATE_TREE,'schema':'OI-N150-GPU-RUN012-A0-INDEPENDENT-GUEST-ACCEPT-1'}
    sdk={'gate':r.GATE,'profile':'non-DEBUG','ddi_map_sha256':r.DDI}
    overlay=b'test' if paired else b''
    report={'schema':'OI-N150-GPU-RUN012-TL11-STATIC-ACCEPT-1','result':'PASS',
            'head':SRC['commit'],'profile':profile,'native_counts':r.COUNTS,
            'hardware':'NOT TESTED','driver_load':'NOT TESTED','runtime_abi':'UNVERIFIED',
            'target_sdk':sdk,'independent_a0_guest_acceptance':trial,
            'gate_overlay':r.sha(overlay),'sets':{}}
    target={'platform':'i86pc','isa':'amd64','profile':profile,'gate':r.GATE,
            'hardware_tested':False,'providers':{},'modules':{}}
    collection={'schema':'OI-N150-GPU-RUN012-A01-COLLECT-1','collection_errors':[],
                'native_hardware':'NOT TESTED','sets':{}}
    plan={'profile':profile,'gate_files_checked':True,'pin':r.GATE,
          'inputs':SRC['source_trees'],'module_trees':dict(SRC['source_trees']),
          'gate_cppflags':'-DTEST' if paired else '',
          'symbols':{k:sorted(v) for k,v in private.items()},
          'units':{'A0':[158,292],'A1':[165,299]}}
    if paired:
        for label in r.LABELS:plan['module_trees'][label]='6'*40
    plan['symbols']['linuxkpi']=sorted(exports['linuxkpi'] & (ENTRY|CONTROLLER))
    plan['overlay']={'usr/src/uts/common/sys/ddi_impldefs.h':['test','a'*64]}
    plan['units_checked']=plan['units']
    manifest={'schema':'OI-N150-GPU-RUN012-TL11-INPUTS-1','head':SRC['commit'],
              'profile':profile,'pins':{'gate':r.GATE},'provenance':{}}
    e={'run.txt':run.encode(),'STATUS.txt':b'Job success\nGuest success\nHardware NOT TESTED\n',
       'GUEST-A01-STATUS.txt':b'PASS','guest-a01.exit':b'guest-a01-complete\t0\ttest',
       'collect-a01.exit':b'0','A0-independent-acceptance.json':r.encode(trial),
       'gate-after.diff':overlay,'gate-tl11.diff':overlay,'profile.json':r.encode(plan)}
    manifest['headers']={'drm.h':'a'*64,'drm_mode.h':'a'*64}
    sdk_files=''.join('a'*64+'  '+name+'\n' for name in ('sys/ddi.h','sys/conf.h','sys/sunddi.h',
            'sys/ddi_impldefs.h','drm/drm.h','drm/drm_mode.h')).encode()
    e['sdk-files.sha256']=e['a0-sdk-files.sha256']=e['a1-sdk-files.sha256']=sdk_files
    e['gate-mode.txt']=b'non-DEBUG\n'
    e['sdk-gate-commit.txt']=r.GATE.encode()+b'\n'
    e['sdk-gate-tree.txt']=r.GATE_TREE.encode()+b'\n'
    e['sdk-ddi-map-sha256.txt']=r.DDI.encode()+b'\n'
    o={'shared/sdk/sdk-files.sha256':sdk_files}
    o['shared/sdk/gate-generated.sha256']=e['gate-generated.sha256']=b'a'*64+b'  usr/src/uts/a.h\n'
    for n in ('profile.json','inputs.sha256','A0.sha256','A1.sha256','INPUTS.json',
              'baseline-A0.sha256','baseline-A1.sha256'):
        val=e.setdefault(n,n.encode())
        o['source-proof/'+n]=val
        manifest['provenance'][n]=r.sha(val)
    rows=[]
    for n,path in r.PROVIDERS.items():
        data=elf(executable=n=='unix',deps=edges[n],definitions=exports[n],imports=imports[n],
                 paired=paired,child=n!='genunix',
                 shifted=shifted[2] if shifted[:2]==('SDK',n) else None)
        o['shared/sdk/providers/'+n]=data
        target['providers'][n]={'path':path,'sha256':r.sha(data)}
        rows.append(f'{n}\t{path}\t{r.sha(data)}\n')
    o['shared/sdk/providers.tsv']=''.join(rows).encode()
    o['shared/sdk/sdk-provider-sha256.txt']=e['sdk-provider-sha256.txt']=''.join(
        target['providers'][n]['sha256']+'  /var/tmp/oi-gpu-a01/input/gate/proto/root_i386/'+
        r.PROVIDERS[n]+'\n' for n in ('unix','genunix','specfs','gfx_private')).encode()
    report['link_maps']={}
    report['rust_source_archive_link_traces']={}
    for label in r.LABELS:
        private_map=nexus|{'i_ddi_npe_dma_free_checked','mod_hold_dev_by_major',
                            'mod_rele_dev_by_major'} if paired else set()
        for key, names in [('linuxkpi.mapfile',plan['symbols']['linuxkpi']),('private.mapfile',private_map)]:
            raw=('global:\n'+''.join(s+'  { FLAGS = EXTERN };\n' for s in sorted(names))+'};\n').encode()
            for dest in ('generated','objects'):
                o[label+'/'+dest+'/linuxkpi/obj64/'+key]=raw
        archive=b'!<arch>\nfixture'
        rust={'result':'PASS','source_set':label,'archive':{'path':'/test/'+label+'/drm_module.a',
              'sha256':r.sha(archive),'size':len(archive)}}
        o[label+'/rust/drm_module.a']=archive
        groups=collection['sets'][label]={'rust_trace':rust, 'link_maps':{'invocations':6,'maps':6},
            'drm_module.a':{'status':'PRESENT','size':len(archive),'sha256':r.sha(archive)}}
        report['sets'][label]={}
        report['link_maps'][label]={}
        target['modules'][label]={}
        base='a01-static-review/'+label+'-'
        bindings={'manifest':r.sha(e[label+'.sha256']),'profile':profile,
                  'providers':owners,'console':imports['vgatext'],
                  'consumers':{'lkpi_pci.o':sorted(nexus) if paired else [],
                      'linuxkpi':sorted(s for s in imports['linuxkpi'] if s.startswith('i_ddi_npe_'))}}
        e[base+'pci-linkage.json']=r.encode(bindings)
        if label=='A0':
            e['A0-guest-pci-linkage.json']=r.encode(bindings)
        invocations=[]
        for n in r.MODULES:
            data=elf(deps=edges[n],definitions=exports[n],imports=imports[n],paired=paired,
                     shifted=shifted[2] if shifted[:2]==(label,n) else None)
            o[label+'/modules/'+n]=data
            target['modules'][label][n]=r.sha(data)
            variant=n in ('headless','display')
            tag=n+'64/i915n' if variant else n
            rel='usr/src/uts/intel/'+('i915n/'+tag if variant else n+'/obj64/'+n)
            output='/test/pair/'+label+'/'+rel
            groups[n]={'sha256':r.sha(data),'path':rel,'size':len(data),'ctf_section':True}
            item=report['sets'][label][n]={'result':'PASS',
                'checks':{k:True for k in ('amd64','kmod','needed','entry','instructions',
                                            'strong_imports','relocations','ctf')},
                'unresolved':[],'relocations':['R_X86_64_PC32'],'size':len(data),'sha256':r.sha(data),'deps':edges[n],
                'ctf_section':True,'imports':len(imports[n]),'exports':len(exports[n]),'weak':0}
            e[base+n+'.json']=r.encode(item)
            e[base+n+'-resolution.tsv']=''.join(
                sym+'\t'+','.join(imports[n][sym])+'\n' for sym in sorted(imports[n])).encode()
            argv=['/usr/bin/ld','-m','-ztype=kmod']
            for dep in edges[n]:
                argv+=['-N',dep]
            if n=='drm_core':
                argv+=['-z','allextract',rust['archive']['path'],'-z','defaultextract']
            else:
                argv+=['-z','defs','-M','/test/gate/usr/src/uts/common/mapfiles/ddi.mapfile']
            for relmap in r.MAPS[n]:
                argv+=['-M','/test/pair/'+label+'/usr/src/uts/'+relmap]
            argv+=['-o',output]
            filename=n+'-link.txt'
            raw=(n+' links '+('drm_module.a' if n=='drm_core' else 'fixture')).encode()
            link='link-maps/maps/'+filename
            o[label+'/'+link]=e['link-maps/'+label+'/'+filename]=raw
            invocations.append({'argv':argv,'output':output,'returncode':0,
                'map':'/tmp/'+filename,'map_size':len(raw),'map_sha256':r.sha(raw)})
            report['link_maps'][label][tag]={'argv':argv,'map':link,'sha256':r.sha(raw)}
            if n=='drm_core':
                argv_file=('\n'.join(['capture.py']+argv[2:])+'\n').encode()
                o[label+'/objects/drm_core/obj64/drm_core.argv']=argv_file
                rust.update({'final_drm_core':{'sha256':r.sha(data)},
                             'link_map':{'sha256':r.sha(raw)},'rust_link_argv':{'sha256':r.sha(argv_file)}})
        report['rust_source_archive_link_traces'][label]=rust
        e[label+'-rust-trace.json']=o[label+'/rust/rust-trace.json']=r.encode(rust)
        o[label+'/link-maps/invocations.jsonl']=b''.join(
            r.json.dumps(row).encode()+b'\n' for row in invocations)
    o['collection.json']=r.encode(collection)
    o['TARGET.json']=r.encode(target)
    e['a01-static-review/acceptance.json']=r.encode(report)
    e['tl11-manifest.json']=r.encode(manifest)
    return e,o


def inventory(e,o):
    e['SHA256SUMS.txt']=''.join(r.sha(data)+'  '+prefix+n+'\n'
           for prefix,group in [('evidence/',e),('outputs/',o)] for n,data in group.items()
           if n!='SHA256SUMS.txt').encode()


def archive(values):
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w') as z:
        for name,value in values.items():
            z.writestr(name,value)
    return f.getvalue()


def extract(e,o,profile="paired",src=SRC):
    with zipfile.ZipFile(io.BytesIO(archive(e))) as ev, zipfile.ZipFile(io.BytesIO(archive(o))) as out:
        return r.extract(src,profile,12,1,ev,out)


class Offline(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)
            items=[]
            for profile in r.PROFILES:
                e,o=inputs(profile)
                inventory(e,o)
                for role,values in [('evidence',e),('native',o)]:
                    i=1+len(items)
                    data=archive(values)
                    (dst/f'{i}.zip').write_bytes(data)
                    items.append({'id':i,'name':f'TL11-{profile}-{role}-12-1','expired':False,
                        'size_in_bytes':len(data),'digest':'sha256:'+r.sha(data),
                        'workflow_run':{'id':12,'repository_id':r.REPO_ID,'head_repository_id':r.REPO_ID,
                                        'head_branch':r.BRANCH,'head_sha':SRC['commit']}})
            index={'artifacts':items}
            records=r.lookup(index,dst,SRC,12,1)
            files=r.package_files(SRC,12,1,records,DOCS,dst)
            digest=r.write(files,dst/'synthetic.invalid')
            self.assertEqual(digest,r.write(files,dst/'repeat.invalid'))
            self.assertTrue(r.verify(dst/'synthetic.invalid',digest)['installable'] is False)
            with self.assertRaises(ValueError):r.verify(dst/'synthetic.invalid','0'*64)
            with self.assertRaises(ValueError):r.write(files,dst/'synthetic.invalid')
            for changed in ({'id':2},{'expired':True},{'digest':'sha256:'+'1'*64},
                            {'workflow_run':{**items[0]['workflow_run'],'head_branch':'main'}}):
                alt={'artifacts':[{**items[0],**changed}]+items[1:]}
                with self.assertRaises(ValueError):r.lookup(alt,dst,SRC,12,1)
            for bad in ({'BOOT/evidence/recovery.log':b''},{'rogue':b'x'},
                        {'profiles/paired/A0/headless.elf':b''}):
                with self.assertRaises(ValueError):r.write({**files,**bad},dst/'blocked')
                self.assertFalse((dst/'blocked').exists())

    def test_one_profile_is_not_a_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)
            items=[]
            e,o=inputs('stock')
            inventory(e,o)
            for i,(role,data) in enumerate((('evidence',archive(e)),('native',archive(o))),1):
                (dst/f'{i}.zip').write_bytes(data)
                items.append({'id':i,'name':f'TL11-stock-{role}-12-1','expired':False,
                    'size_in_bytes':len(data),'digest':'sha256:'+r.sha(data),
                    'workflow_run':{'id':12,'repository_id':r.REPO_ID,'head_repository_id':r.REPO_ID,
                                    'head_branch':r.BRANCH,'head_sha':SRC['commit']}})
            index={'artifacts':items}
            records=r.lookup(index,dst,SRC,12,1,('stock',))
            single=r.profile_files(SRC,12,1,records,dst,'stock')
            self.assertTrue(all(k.startswith('profiles/stock/') for k in single))
            with self.assertRaises(ValueError):
                r.lookup(index,dst,SRC,12,1)
            with self.assertRaises((ValueError,KeyError)):
                r.write(single,dst/'rejected')
            self.assertFalse((dst/'rejected').exists())

    def test_refusals(self):
        for kind in ('status','digest','extra','platform','profile','host','sdk','counts',
                     'module','provider','overlay','provenance','archive','linkage','boot'):
            with self.subTest(case=kind):
                e,o=inputs('paired')
                if kind=='status':e['STATUS.txt']=b'Job failure'
                if kind=='extra':o['../other']=b'no'
                if kind=='platform':o['TARGET.json']=o['TARGET.json'].replace(b'i86pc',b'i86xpv')
                if kind=='profile':e['run.txt']=e['run.txt'].replace(b'paired',b'stock')
                if kind=='host':e['a01-static-review/acceptance.json']=e['a01-static-review/acceptance.json'].replace(b'PASS',b'FAIL')
                if kind=='sdk':e['a1-sdk-files.sha256']=b'changed'
                if kind=='counts':e['a01-static-review/acceptance.json']=e['a01-static-review/acceptance.json'].replace(b'158',b'159')
                if kind=='module':o['A0/modules/drm_core']=elf(False)
                if kind=='provider':o['shared/sdk/providers/npe']=elf()+b'changed'
                if kind=='overlay':e['gate-after.diff']=b''
                if kind=='provenance':o['source-proof/inputs.sha256']=b'changed'
                if kind=='archive':o['collection.json']=o['collection.json'].replace(b'PRESENT',b'MISSING')
                if kind=='linkage':e['a01-static-review/A0-pci-linkage.json']=b'{}'
                if kind=='boot':e['guest-a01.exit']=b'incomplete'
                inventory(e,o)
                if kind=='digest':o['A0/modules/display']+=b'changed'
                with self.assertRaises((ValueError,KeyError)):extract(e,o)

    def test_dependency_regression(self):
        # Even a complete self-consistent report with matching hashes, argv,
        # dynamic table and manifest must not introduce or remove these links.
        for profile in r.PROFILES:
            for name in sorted(r.NEEDED):
                with self.subTest(profile=profile,role=name):
                    e,o=inputs(profile,override={name:['test/dependency']})
                    inventory(e,o)
                    with self.assertRaisesRegex(ValueError, 'DT_NEEDED'):
                        extract(e,o,profile)
            for name in r.PAIRED_ADDS:
                with self.subTest(profile=profile,flip=name):
                    wrong=list(r.NEEDED[name]+(r.PAIRED_ADDS[name] if profile=='stock' else ()))
                    e,o=inputs(profile,override={name:wrong})
                    inventory(e,o)
                    with self.assertRaisesRegex(ValueError, 'DT_NEEDED'):
                        extract(e,o,profile)
        e,o=inputs('paired',override={'npe':['misc/pcie','drv/rootnex','drv/rootnex']})
        inventory(e,o)
        with self.assertRaisesRegex(ValueError, 'DT_NEEDED'):
            extract(e,o)

    def test_private_provider_contract(self):
        self.assertEqual(sum(map(len,r.NPE_IMPORTS.values())),6)
        for owner,names in r.NPE_IMPORTS.items():
            for sym in names:
                with self.subTest(owner=owner,missing=sym):
                    e,o=inputs('paired',missing_import=(owner,sym))
                    inventory(e,o)
                    with self.assertRaisesRegex(ValueError,'SDK private imports '+owner):
                        extract(e,o)
        # Both manifest and provider ELF agree, but a private export
        # without an in-package consumer still belongs to the pinned SDK.
        for move in [('immu_retire_batch','rootnex','genunix'),
                     ('i_ddi_npe_detach_held','genunix','rootnex'),
                     ('npe_display_transfer','npe','rootnex'),
                     ('vgatext_npe_transfer','vgatext','rootnex')]:
            with self.subTest(move=move):
                e,o=inputs('paired',move=move)
                inventory(e,o)
                with self.assertRaisesRegex(ValueError,'source nexus provider plan'):
                    extract(e,o)

    def test_direct_resolution(self):
        # A definition in another module cannot satisfy a missing direct import.
        for removed, extra in [(('drm_core','test_symbol'),('drm_kms','test_symbol')),
                                (('gfx_private','gfxp_fb_attach'),('genunix','gfxp_fb_attach')),
                                (('npe','npe_display_isolate'),None),
                                (None,('genunix','npe_display_isolate'))]:
            with self.subTest(removed=removed,extra=extra):
                e,o=inputs('paired',lost=removed,extra=extra)
                inventory(e,o)
                with self.assertRaises(ValueError):
                    extract(e,o)

    def test_link_evidence(self):
        for side,key in [('e','A0-guest-pci-linkage.json'),
                         ('e','a01-static-review/A1-linuxkpi-resolution.tsv'),
                         ('e','link-maps/A0/headless-link.txt'),
                         ('o','A0/link-maps/invocations.jsonl'),
                         ('o','A1/objects/drm_core/obj64/drm_core.argv'),
                         ('o','A1/rust/drm_module.a'),('e','A0-rust-trace.json'),
                         ('o','shared/sdk/providers/extra'),('o','A1/modules/unplanned')]:
            with self.subTest(path=key):
                e,o=inputs('paired')
                (e if side=='e' else o)[key]=b'{}'
                inventory(e,o)
                with self.assertRaises((ValueError, KeyError)):
                    extract(e,o)

    def test_sdk_and_maps(self):
        for profile in r.PROFILES:
            for key in ('A1/generated/linuxkpi/obj64/linuxkpi.mapfile',
                        'A0/objects/linuxkpi/obj64/private.mapfile',
                        'shared/sdk/gate-generated.sha256','shared/sdk/sdk-provider-sha256.txt'):
                with self.subTest(profile=profile,path=key):
                    e,o=inputs(profile)
                    o[key]=b'edited'
                    inventory(e,o)
                    with self.assertRaises(ValueError):
                        extract(e,o,profile)
            for key in ('gate-mode.txt','sdk-gate-tree.txt','sdk-ddi-map-sha256.txt','sdk-gate-commit.txt'):
                e,o=inputs(profile)
                e[key]=b'edited'
                inventory(e,o)
                with self.assertRaises(ValueError):
                    extract(e,o,profile)
        # A previous build lacks the new export. It still has to match its own plan.
        e,o=inputs('paired',visitor=False)
        inventory(e,o)
        extract(e,o,src={**SRC,'lkpi_exports':sorted(ENTRY-{'lkpi_npe_gem_current'})})
        with self.assertRaisesRegex(ValueError,'module ABI linuxkpi'):
            extract(e,o)
        for mode in ('display',None):
            e,o=inputs('paired',consumer=mode)
            inventory(e,o)
            with self.assertRaisesRegex(ValueError,'GEM visitor import'):
                extract(e,o)
        for edit in ('local','duplicate','missing','consumer','header'):
            with self.subTest(change=edit):
                e,o=inputs('paired')
                if edit=='consumer':
                    for data,path in [(o,'A0/link-maps/invocations.jsonl'),
                                      (e,'a01-static-review/acceptance.json')]:
                        data[path]=data[path].replace(b'/obj64/linuxkpi.mapfile',b'/obj64/other.mapfile')
                elif edit=='header':
                    changed=e['sdk-files.sha256'].replace(b'a'*64+b'  sys/ddi_impldefs.h',
                                                         b'b'*64+b'  sys/ddi_impldefs.h')
                    e['sdk-files.sha256']=e['a0-sdk-files.sha256']=e['a1-sdk-files.sha256']=changed
                    o['shared/sdk/sdk-files.sha256']=changed
                else:
                    for dest in ('generated','objects'):
                        path='A0/'+dest+'/linuxkpi/obj64/linuxkpi.mapfile'
                        row=b'lkpi_npe_gem_current  { FLAGS = EXTERN };\n'
                        o[path]=o[path].replace(row,{'local':b'local:\n'+row,'duplicate':row*2,
                                                     'missing':b''}[edit])
                inventory(e,o)
                with self.assertRaises(ValueError):
                    extract(e,o)

    def test_view_and_nexus_provider(self):
        # A consistent older ABI is acceptable only for a matching trigger.
        for view in (False,True):
            e,o=inputs('paired',view=view)
            inventory(e,o)
            extract(e,o,src={**SRC,'view_v1':view})
            with self.assertRaisesRegex(ValueError,'source nexus provider plan'):
                extract(e,o,src={**SRC,'view_v1':not view})
        for sym in sorted(r.NEXUS | {r.VIEW, r.FREE}):
            old,new=('genunix','rootnex') if sym==r.FREE else ('rootnex','genunix')
            with self.subTest(wrong_owner=sym):
                e,o=inputs('paired',move=(sym,old,new))
                inventory(e,o)
                # rootnex already imports FREE. Defining it there too is
                # rejected while parsing that ELF, before owner comparison.
                reason='conflicting ELF symbols rootnex' if sym==r.FREE else 'source nexus provider plan'
                with self.assertRaisesRegex(ValueError,reason):
                    extract(e,o)
        for label in r.LABELS:
            for dest in ('generated','objects','both'):
                e,o=inputs('paired')
                for which in ('generated','objects'):
                    if dest in (which,'both'):
                        key=f'{label}/{which}/linuxkpi/obj64/private.mapfile'
                        o[key]=o[key].replace(b'i_ddi_npe_view_v1',b'i_ddi_npe_view_v2')
                inventory(e,o)
                with self.assertRaisesRegex(ValueError,'mapfile (copies|entries)'):
                    extract(e,o)
        for lost,extra in [(('rootnex',r.VIEW),None),(None,('genunix',r.VIEW))]:
            e,o=inputs('paired',lost=lost,extra=extra)
            inventory(e,o)
            with self.assertRaisesRegex(ValueError,'private provider'):
                extract(e,o)

    def test_hidden_link_arguments(self):
        for edit in (b'"-z", "nodefs"', b'"-M", "/unplanned.mapfile"',
                     b'"-znodefs"', b'"-M/extra.mapfile"'):
            with self.subTest(flag=edit):
                e,o=inputs('paired')
                for data,key in [(o,'A0/link-maps/invocations.jsonl'),
                                (o,'A1/link-maps/invocations.jsonl'),
                                (e,'a01-static-review/acceptance.json')]:
                    data[key]=data[key].replace(b'"defs"',b'"defs", '+edit)
                inventory(e,o)
                with self.assertRaisesRegex(ValueError,'ld mapfiles or flags'):
                    extract(e,o)

    def test_private_abi(self):
        for extra in [('drm_core','lkpi_npe_illegal'),('headless','i915n_check3_unused'),
                      ('display','npe_display_orphan'),('linuxkpi','drm_illumos_npe_extra')]:
            with self.subTest(extra=extra):
                e,o=inputs('paired',extra=extra)
                inventory(e,o)
                with self.assertRaisesRegex(ValueError,'module ABI'):
                    extract(e,o)
        for missing in [('drm_core','i_ddi_npe_unload_v1'),('headless','lkpi_npe_bind'),
                        ('linuxkpi','drm_illumos_npe_register'),('linuxkpi','mod_hold_dev_by_major'),
                        ('display','drm_illumos_gem_revoke_mappings')]:
            with self.subTest(missing=missing):
                e,o=inputs('paired',missing_import=missing)
                inventory(e,o)
                with self.assertRaisesRegex(ValueError,'module ABI'):
                    extract(e,o)
        for mode in ('headless','display'):
            for entry in ('i915n_check3_cancel','i915n_check3_reserve'):
                e,o=inputs('paired',lost=(mode,entry))
                inventory(e,o)
                with self.assertRaisesRegex(ValueError,'module ABI'):
                    extract(e,o)
        e,o=inputs('stock',lost=('drm_core','drm_illumos_npe_register'))
        inventory(e,o)
        with self.assertRaisesRegex(ValueError,'module ABI'):
            extract(e,o,'stock')
        extract(e,o,'stock',src={**SRC,'view_v1':False,'data_v1':False})

    def test_controller(self):
        src={**SRC,'lkpi_exports':sorted(ENTRY|CONTROLLER)}
        for mode in ('headless','display',None):
            e,o=inputs('paired',controller=mode)
            inventory(e,o)
            if mode=='headless':
                extract(e,o,src=src)
            else:
                with self.assertRaisesRegex(ValueError,'module ABI'):
                    extract(e,o,src=src)
            if mode:
                with self.assertRaisesRegex(ValueError,'module ABI'):
                    extract(e,o,src=SRC)
        e,o=inputs('paired',controller='headless')
        inventory(e,o)
        for key in CONTROLLER:
            with self.assertRaisesRegex(ValueError,'incomplete CHECK-3'):
                extract(e,o,src={**SRC,'lkpi_exports':sorted(ENTRY|{key})})

    def test_unique_facade_provider(self):
        for sym in ('drm_illumos_gem_private_ready','lkpi_drm_private_done','mod_hold_dev_by_major'):
            e,o=inputs('paired',extra=('unix',sym))
            inventory(e,o)
            with self.assertRaisesRegex(ValueError,'direct provider'):
                extract(e,o)

    def test_common_prefix(self):
        stock=r.ctf_layout(ctf(False),b'', 'genunix')
        paired=r.ctf_layout(ctf(True),b'', 'genunix')
        r.common_layouts(paired,stock)
        for tag in r.DDI_TYPES:
            with self.assertRaisesRegex(ValueError,'CTF'):
                r.common_layouts(r.ctf_layout(ctf(True,shifted=tag),b'','genunix'),stock)

    def test_old_stock_only(self):
        old=sorted((r.NEXUS-{'i_ddi_npe_data_v1'})|{r.FREE})
        self.assertFalse(r.source_abi([old],'stock'))
        for profile in ('paired',None):
            with self.assertRaisesRegex(ValueError,'source nexus ABI'):
                r.source_abi([old],profile)
        for profile in ('stock','paired',None):
            with self.assertRaisesRegex(ValueError,'source nexus ABI'):
                r.source_abi([old+[r.VIEW]],profile)
            self.assertTrue(r.source_abi([old+['i_ddi_npe_data_v1',r.VIEW]],profile))

    def test_ctf_payload(self):
        for compressed in (True,False):
            raw=ctf(compressed=compressed)
            self.assertEqual(r.ctf_layout(raw,b'', 'drm_core')['drm_device'],[8528,[['x',0]]])
            for bad in (b'fixture',raw[:30],raw[:-1],raw+b'\x00',b'??'+raw[2:],
                        raw[:2]+b'\x03'+raw[3:],raw[:3]+b'\x02'+raw[4:],
                        raw[:24]+struct.pack('<I',1)+raw[28:],
                        raw[:32]+struct.pack('<I',1<<30)+raw[36:],
                        raw[:40]+b'\xff\xff'+raw[42:]):
                with self.subTest(compressed=compressed,bytes=len(bad)):
                    with self.assertRaisesRegex(ValueError,'CTF'):
                        r.ctf_layout(bad,b'','drm_core')
        child=ctf(child=True,compressed=False)
        with self.assertRaisesRegex(ValueError,'CTF parent'):
            r.ctf_layout(child.replace(b'genunix',b'unknown'),b'','npe')
        with self.assertRaisesRegex(ValueError,'CTF standalone'):
            r.ctf_layout(child,b'','genunix')
        compressed=ctf(child=True)
        padded=compressed.ljust(len(child),b'\0')
        r.ctf_layout(padded,b'','unix')
        with self.assertRaisesRegex(ValueError,'CTF stream'):
            r.ctf_layout(padded[:-1]+b'X',b'','unix')

    def test_ctf_private_layouts(self):
        self.assertEqual(len(r.NPE_SIZES),11)
        for tag in sorted(r.NPE_SIZES):
            with self.subTest(shifted=tag):
                e,o=inputs('paired',shifted=('A1','drm_core',tag))
                inventory(e,o)
                with self.assertRaisesRegex(ValueError,'CTF layout drm_core '+tag):
                    extract(e,o)
        for profile in r.PROFILES:
            core=r.inspect_elf(elf(paired=profile=='paired'),'drm_core')
            kernel=r.inspect_elf(elf(paired=profile=='paired'),'genunix')
            tables={'genunix':kernel,'drm_core':core}
            if profile=='stock':
                core['layout']['npe_audit']=[584,[['x',0]]]
                with self.assertRaisesRegex(ValueError,'CTF stock NPE'):
                    r.compare_layouts(profile,tables)
            else:
                kernel['layout']['npe_audit'][0]-=8
                core['layout']['npe_audit'][0]-=8
                with self.assertRaisesRegex(ValueError,'CTF NPE coverage or size'):
                    r.compare_layouts(profile,tables)
                del kernel['layout']['npe_audit']
                with self.assertRaisesRegex(ValueError,'CTF NPE coverage or size'):
                    r.compare_layouts(profile,tables)

    def test_ctf_bar4_gate(self):
        import copy
        old = r.inspect_elf(elf(paired=True),'genunix')
        current = copy.deepcopy(old)
        new = current['layout']
        new['npe_display'] = [224, [['fabric',1536],['io_base',1728]]]
        new['npe_panel'] = [504, [['display',0],['driver',1792],['naux',1856],
                                  ['aux',1920],['observe',3968]]]

        def check(a,b,gate):
            return r.compare_layouts('paired',{'genunix':a,'drm_core':b},gate)
        check(old,old,None)
        check(current,current,r.BAR4_GATE)
        for a,b,gate in ((old,current,r.BAR4_GATE),(current,old,r.BAR4_GATE),
                         (old,old,r.BAR4_GATE),(current,current,None)):
            with self.assertRaises(ValueError):
                check(a,b,gate)
        for tag in ('npe_display','npe_panel'):
            for idx in range(len(new[tag][1])):
                other = copy.deepcopy(current)
                other['layout'][tag][1][idx][1] += 8
                for a,b in ((other,current),(current,other),(other,other)):
                    with self.assertRaises(ValueError):
                        check(a,b,r.BAR4_GATE)
            for size in (new[tag][0]-8,new[tag][0]+8):
                other = copy.deepcopy(current)
                other['layout'][tag][0] = size
                with self.assertRaises(ValueError):
                    check(other,other,r.BAR4_GATE)

    def test_ctf_layout_crosscheck(self):
        # The modified ELF, its digests and acceptance reports all agree.
        # Compare with genunix, other SDK definitions and the other DRM set.
        for change in [('A0','drm_core','proc'),('A1','drm_core','drm_device'),
                       ('SDK','genunix','mutex'),('SDK','npe','dev_info'),
                       ('SDK','rootnex','dev_ops')]:
            with self.subTest(change=change):
                e,o=inputs('paired',shifted=change)
                inventory(e,o)
                with self.assertRaisesRegex(ValueError,'CTF (layout|A0/A1)'):
                    extract(e,o)
        for profile in r.PROFILES:
            data=elf(paired=profile=='stock')
            table=r.inspect_elf(data,'drm_core')
            with self.assertRaisesRegex(ValueError,'CTF dev_info profile'):
                r.compare_layouts(profile,{'drm_core':table,'genunix':table})

    def test_relocations_and_entry(self):
        data=elf(definitions=('_init',))
        symbol=struct.unpack_from('<Q',data,64+2*64+24)[0]+24
        section=64+7*64
        rela=struct.unpack_from('<Q',data,section+24)[0]
        self.assertEqual(r.inspect_elf(data,'drm_core')['relocations'],['R_X86_64_PC32'])
        for off,fmt,value,reason in (
                (symbol+8,'Q',7,'function range'),(symbol+16,'Q',7,'function range'),
                (symbol+6,'H',999,'symbol section'),(section+4,'I',9,'unexpected SHT_REL'),
                (section+40,'I',4,'RELA header'),(section+44,'I',65535,'module RELA link'),
                (section+56,'Q',16,'RELA header'),(rela,'Q',4,'RELA offset'),
                (rela+8,'I',127,'RELA type'),(rela+12,'I',2,'RELA type'),
                (rela+8,'I',1,'RELA offset'),(rela+8,'I',0,'missing RELA')):
            with self.subTest(offset=off,value=value):
                changed=bytearray(data)
                struct.pack_into('<'+fmt,changed,off,value)
                with self.assertRaisesRegex(ValueError,reason):
                    r.inspect_elf(changed,'drm_core')
        e,o=inputs('paired')
        for key in ('a01-static-review/acceptance.json','a01-static-review/A1-display.json'):
            e[key]=e[key].replace(b'R_X86_64_PC32',b'R_X86_64_64')
        inventory(e,o)
        with self.assertRaisesRegex(ValueError,'module acceptance'):
            extract(e,o)

    def test_malformed(self):
        for data in (b'',elf(False),elf(executable=True),elf()[:100],elf().replace(b'.text',b'.test')):
            with self.assertRaises(ValueError):r.elf(data,'drm_core')
        for path in ('../tmp','/abs','a//b','./a','a\\b','a\nb'):
            with self.assertRaises(ValueError):r.safe(path)
        with self.assertRaises(ValueError):r.obj(b'{"x":1,"x":2}')


if __name__=='__main__':
    unittest.main(verbosity=2)
