import copy,json,struct,unittest
import module9 as m
from contract import GPU,ABI


class Xorg(unittest.TestCase):
    def test_inputs(self):
        data=json.loads((GPU/'evidence/run009/input.json').read_text())
        self.assertEqual(data['baseline'],m.BASE)
        self.assertEqual(set(data['modules']),{'kbd','mouse','hotkey'})
        for row in data['modules'].values():
            self.assertTrue(row['version_compatible'] and m.compatible(row['abi'],ABI['XINPUT']))
            self.assertEqual(row['loaded_by_new_server'],'NOT TESTED')
        for v in ([23,0],[24,5],[25,0]):
            self.assertFalse(m.compatible(v,ABI['XINPUT']))
        self.assertFalse(m.compatible([23,0],ABI['VIDEODRV']))

    def test_record(self):
        records={}
        for name,(kind,label,version) in m.VERSIONS.items():
            raw=bytearray(128)
            raw[:6]=b'\x7fELF\x02\x01'
            raw[16:20]=b'\x03\x00\x3e\x00'
            raw[40:48]=m.MAGIC
            major,minor=ABI[kind]
            struct.pack_into('<IBBH8xI',raw,48,12101025,*version,major<<16|minor)
            raw+=label.encode()+b'\x00'
            records[name]=m.record(name,raw)
            for bad in (raw+m.MAGIC,raw.replace(m.MAGIC,b''),raw[:-1],raw[:57]):
                with self.assertRaises(ValueError):
                    m.record(name,bad)
        hashes={k:v['sha256'] for k,v in records.items()}
        self.assertEqual(m.check(records,hashes),records)
        for key in ('abi','version','sha256','current','kind','marker'):
            tmp=copy.deepcopy(records)
            tmp['libglx.so'][key]=0
            with self.assertRaises(ValueError):
                m.check(tmp,hashes)
