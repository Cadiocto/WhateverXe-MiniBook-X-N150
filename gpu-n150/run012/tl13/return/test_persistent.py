# SPDX-License-Identifier: MIT
"""No VM. Synthetic continuity fields over TL12 control, never a new receipt."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import persistent as p


def flash(extra=()):
    blob=bytearray(4096)
    blob[40:44]=b'_FVH'
    struct.pack_into('<H',blob,48,72)
    struct.pack_into('<16sIBB',blob,72,p.STORE,4096-72,90,254)
    pos=100
    for name,val,state in [('BootOrder',b'\1\0',63), ('Boot0001',bytes(8),63),*extra]:
        encoded=(name+'\0').encode('utf-16le')
        struct.pack_into('<HB',blob,pos,0x55aa,state)
        struct.pack_into('<II16s',blob,pos+36,len(encoded),len(val),p.GLOBAL)
        pos+=60
        blob[pos:pos+len(encoded)+len(val)]=encoded+val
        pos=(pos+len(encoded)+len(val)+3)&~3
    blob[pos:]=b'\xff'*(4096-pos)
    return blob


class Test(unittest.TestCase):
    def test_vars(self):
        boot=p.boot_route(flash())
        self.assertEqual(p.boot_route(flash([('BootNext',b'\0\0',60)])),boot)
        for option in [('BootNext',b'\0\0',63),('BootOrder',b'\0\0',63),
                       ('Boot0001',b'\0\0',62),('Boot0001',b'\0\0',63)]:
            with self.assertRaises(ValueError):
                p.boot_route(flash([option]))
        for offset in (40,72,92,100,136,140):
            bad=flash()
            bad[offset:offset+4]=b'\xff'*4
            with self.assertRaises(ValueError):
                p.boot_route(bad)

    def test_qmp(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            media=p.Media.__new__(p.Media)
            media.stock=path/'stock'
            media.vars=path/'vars.fd'
            media.transient=path/'cold'
            media.other=path/'other'
            media.trial=path/'copy.qcow2'
            for f in (media.stock,media.vars,media.trial):
                f.touch()
            blocks=[{'inserted':{'file':str(f),'ro':f==p.CODE}}
                    for f in (p.CODE,media.vars,media.trial)]
            media.transient.touch()
            blocks[2]['inserted']['image']={'filename':str(media.trial),'format':'qcow2',
                'backing-filename':str(media.other),
                'backing-image':{'filename':str(media.other),'format':'qcow2'}}
            media.confirm(path,'early',blocks,{})
            wrong=deepcopy(blocks)
            wrong[2]['inserted']['image']['backing-image']['filename']=str(media.stock)
            with self.assertRaises(ValueError):
                media.confirm(path,'early',wrong,{})
            for mode,data in [('cold',blocks),('early',blocks[:-1]),
                              ('early',blocks+blocks[:1])]:
                with self.assertRaises(ValueError):
                    media.confirm(path,mode,data,{})
            blocks[0]['inserted']['ro']=False
            with self.assertRaises(ValueError):
                media.confirm(path,'early',blocks,{})

    def test_receipt(self):
        doc=json.loads((p.RUN/'tl12/evidence/return-13.json').read_text())
        with self.assertRaises(ValueError):
            p.verify(doc)
        doc.update(status=p.STATUS,trial_base_unchanged=True,guest_dataset='UNVERIFIED',
                   physical_return='UNVERIFIED')
        for i,row in enumerate(doc['runs']):
            if row['mode']=='cold':
                row.update(banner_probes=1,banner_repeats=0)
            row.update(protected_cold=True,stock_before='d'*64,stock_after='d'*64,flash_before=str(i)*64,
                       flash_after=str(i+1)*64,boot_route='f'*64,boot_next_absent=True,
                       shared_flash=True,excluded=True,disk='stock' if row['mode']=='cold' else 'trial')
        self.assertEqual(p.verify(doc),p.STATUS)
        with self.assertRaises(ValueError):
            p.receipt.check(doc)
        rejected=0
        for key in ('status','trial_base_unchanged','guest_dataset','base_unchanged',
                    'network','physical_return','candidate_installed','physical_gpu','image'):
            trial=deepcopy(doc)
            trial[key]=None
            with self.assertRaises(ValueError):
                p.verify(trial)
            rejected+=1
        for i in range(8):
            for key in ['stock_before','stock_after','flash_before','flash_after','boot_route',
                        'protected_cold','boot_next_absent','excluded','shared_flash','disk','running','ok','id']:
                trial=deepcopy(doc)
                trial['runs'][i][key]='wrong'
                with self.assertRaises(ValueError):
                    p.verify(trial)
                rejected+=1
        for key in ('flash_before','flash_after','stock_before','stock_after','boot_route'):
            trial=deepcopy(doc)
            trial['runs'][3][key]='e'*64
            with self.assertRaises(ValueError):
                p.verify(trial)
            rejected+=1
        print('Rejected',rejected,'synthetic mutations')


if __name__=='__main__':
    unittest.main(verbosity=2)
