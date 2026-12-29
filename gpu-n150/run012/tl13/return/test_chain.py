# SPDX-License-Identifier: MIT
"""QMP fixture for the exact media depth of the isolated stock rehearsal."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import persistent as p


def image(*files):
    row={'filename':str(files[0]),'format':'qcow2'}
    if len(files)>1:
        row.update({'backing-filename':str(files[1]),'backing-image':image(*files[1:])})
    return row


class Test(unittest.TestCase):
    def test_reports(self):
        old=json.loads(Path(__file__).with_name('return-18.json').read_text())['report']
        self.assertEqual(p.verify(old),p.STATUS)
        doc=deepcopy(old)
        doc.update(status=p.CHAIN_STATUS, frozen_start=old['runs'][0]['stock_before'],
                   frozen_end=old['runs'][-1]['stock_after'])
        for row in doc['runs']:
            cold=row['mode']=='cold'
            row.update(qcow2_layers=3 if cold else 2,base_role='stock' if cold else 'stock-copy')
        self.assertEqual(p.verify(doc),p.CHAIN_STATUS)
        for key in ('frozen_start','frozen_end','status','candidate_profile'):
            bad=deepcopy(doc)
            bad[key]=p.STATUS if key=='status' else 'mismatch'
            with self.assertRaises(ValueError):
                p.verify(bad)
        for index,row in enumerate(doc['runs']):
            for key in ('base_role','qcow2_layers','native_run'):
                bad=deepcopy(doc)
                bad['runs'][index][key]='wrong'
                with self.assertRaises(ValueError):
                    p.verify(bad)

    def test_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            m=p.Media.__new__(p.Media)
            for name in ('stock','vars','transient','other','trial','base'):
                setattr(m,name,root/name)
                (root/name).touch()
            (root/'vars.fd').hardlink_to(m.vars)
            disk=root/'copy.qcow2'
            for mode in ('cold','early'):
                disk.unlink(missing_ok=True)
                disk.hardlink_to(m.transient if mode=='cold' else m.trial)
                blocks=[{'inserted':{'file':str(f),'ro':f==p.CODE}}
                        for f in (p.CODE,root/'vars.fd',disk)]
                chain=[disk,m.stock,m.base] if mode=='cold' else [disk,m.other]
                blocks[-1]['inserted']['image']=image(*chain)
                m.confirm(root,mode,blocks,{})
                for fault in ('foreign-parent','missing-leaf','format','top','alternate-path','extra-parent'):
                    bad=deepcopy(blocks)
                    top=bad[-1]['inserted']['image']
                    backing=top['backing-image']
                    if fault=='foreign-parent':
                        backing.update(image(chain[1],root/'unrelated'))
                    elif fault=='missing-leaf':
                        if mode!='cold':
                            continue
                        del backing['backing-image']
                    elif fault=='format':
                        backing['format']='raw'
                    elif fault=='top':
                        top['filename']=str(root/'not-this-overlay')
                    elif fault=='alternate-path':
                        top['full-backing-filename']=str(root/'other-root')
                    else:
                        top.update(image(*chain,root/'extra'))
                    with self.subTest(mode=mode,fault=fault),self.assertRaises(ValueError):
                        m.confirm(root,mode,bad,{})


if __name__=='__main__':
    unittest.main(verbosity=2)
