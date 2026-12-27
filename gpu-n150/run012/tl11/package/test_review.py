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


def elf(kernel=True, executable=False):
    """Minimal ELF-shaped bytes with non-executable test content."""
    names=b'\0.text\0.symtab\0.dynamic\0.strtab\0.SUNW_ctf\0'
    strings=b'\0test/dependency\0'
    dynamic=struct.pack('<6Q',1,1,0x60000027,int(kernel),0,0)
    sections=[('.text',1,6,b'fixture',0,0),('.symtab',2,0,b'fixture',4,24),
              ('.dynamic',6,0,dynamic,4,16),('.strtab',3,0,strings,0,0),
              ('.SUNW_ctf',1,0,b'fixture',0,0),('.strtab',3,0,names,0,0)]
    data=bytearray(b'\x7fELF\2\1\1\6'+b'\0'*8)
    data+=struct.pack('<HHIQQQIHHHHHH',2 if executable else 1,62,1,0,0,64,0,64,0,0,64,7,6)
    headers=bytearray(64)
    values=bytearray()
    for name,kind,flags,body,link,size in sections:
        headers+=struct.pack('<IIQQQQIIQQ',names.index(name.encode()),kind,flags,0,
                             64+7*64+len(values),len(body),link,0,1,size)
        values+=body
    return bytes(data+headers+values)


SRC={'commit':'1'*40,'tree':'2'*40,'parent':'3'*40,'review_commit':'4'*40,
     'source_trees':{n:'5'*40 for n in ('A0','A1','gate','ddi')}}
LOG=b'''28 verified c893 blobs
PERSISTENT cancel error: pending choice remains
PERSISTENT remove error: trial selected twice
PERSISTENT read error: unexpected delayed trial
HOST ONLY.
65536 schedules, 9920 repeat, 10880 delayed, 4096 clean volatile returns
'''
DOCS={'BOOT/'+n:LOG for n in r.BOOT}


def inputs(profile):
    paired=profile=='paired'
    run='\n'.join([SRC['commit'],'12','1',profile,SRC['tree'],SRC['parent']])+'\n'
    trial={'result':'PASS','failures':[]}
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
          'symbols':{'npe':['dummy'] if paired else []},
          'units':{'A0':[158,292],'A1':[165,299]}}
    if paired:
        for label in r.LABELS:plan['module_trees'][label]='6'*40
    plan['units_checked']=plan['units']
    manifest={'schema':'OI-N150-GPU-RUN012-TL11-INPUTS-1','head':SRC['commit'],
              'profile':profile,'pins':{'gate':r.GATE},'provenance':{}}
    e={'run.txt':run.encode(),'STATUS.txt':b'Job success\nGuest success\nHardware NOT TESTED\n',
       'GUEST-A01-STATUS.txt':b'PASS','guest-a01.exit':b'guest-a01-complete\t0\ttest',
       'collect-a01.exit':b'0','A0-independent-acceptance.json':r.encode(trial),
       'gate-after.diff':overlay,'gate-tl11.diff':overlay,'sdk-files.sha256':b'test',
       'a0-sdk-files.sha256':b'test','a1-sdk-files.sha256':b'test','profile.json':r.encode(plan)}
    o={'shared/sdk/sdk-files.sha256':b'test'}
    for n in ('profile.json','inputs.sha256','A0.sha256','A1.sha256','INPUTS.json',
              'baseline-A0.sha256','baseline-A1.sha256'):
        val=e.setdefault(n,n.encode())
        o['source-proof/'+n]=val
        manifest['provenance'][n]=r.sha(val)
    rows=[]
    for n,path in r.PROVIDERS.items():
        data=elf(executable=n=='unix')
        o['shared/sdk/providers/'+n]=data
        target['providers'][n]={'path':path,'sha256':r.sha(data)}
        rows.append(f'{n}\t{path}\t{r.sha(data)}\n')
    o['shared/sdk/providers.tsv']=''.join(rows).encode()
    for label in r.LABELS:
        collection['sets'][label]={'rust_trace':{'result':'PASS'},'drm_module.a':{'status':'PRESENT'}}
        report['sets'][label]={}
        target['modules'][label]={}
        e['a01-static-review/'+label+'-pci-linkage.json']=r.encode({
            'manifest':r.sha(e[label+'.sha256']),'profile':profile,
            'providers':{'dummy':'npe'} if paired else {},'console':{'gfxp_fb_attach':['gfx_private']}})
        for n in r.MODULES:
            data=elf()
            o[label+'/modules/'+n]=data
            target['modules'][label][n]=r.sha(data)
            collection['sets'][label][n]={'sha256':r.sha(data)}
            report['sets'][label][n]={'result':'PASS','checks':{k:True for k in ('amd64','kmod','needed','entry','instructions','strong_imports','relocations')},
                 'unresolved':[],'size':len(data),'sha256':r.sha(data),'deps':['test/dependency']}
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


def extract(e,o):
    with zipfile.ZipFile(io.BytesIO(archive(e))) as ev, zipfile.ZipFile(io.BytesIO(archive(o))) as out:
        return r.extract(SRC,'paired',12,1,ev,out)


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

    def test_malformed(self):
        for data in (b'',elf(False),elf(executable=True),elf()[:100],elf().replace(b'.text',b'.test')):
            with self.assertRaises(ValueError):r.elf(data,'drm_core')
        for path in ('../tmp','/abs','a//b','./a','a\\b','a\nb'):
            with self.assertRaises(ValueError):r.safe(path)
        with self.assertRaises(ValueError):r.obj(b'{"x":1,"x":2}')


if __name__=='__main__':
    unittest.main(verbosity=2)
