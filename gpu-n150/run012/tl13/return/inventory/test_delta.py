from pathlib import Path
import ctypes
import json
import struct
import sys
import unittest
from unittest.mock import patch
import uuid
import zlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import delta as d

GUID=bytes(range(16))


def option():
    hd=struct.pack('<BBHIQQ16sBB',4,1,42,1,2048,1024,GUID,2,2)
    path='/EFI/illumos/loader64.efi\0'.encode('utf-16le')
    nodes=hd+struct.pack('<BBH',4,4,len(path)+4)+path+b'\x7f\xff\x04\0'
    return struct.pack('<IH',1,len(nodes))+'private\0'.encode('utf-16le')+nodes


class Test(unittest.TestCase):
    def test_vars(self):
        for exc in (PermissionError,FileNotFoundError):
            with patch.object(d.fcntl,'ioctl',side_effect=exc):
                if exc==FileNotFoundError:
                    self.assertIsNone(d.variable(3,'BootNext'))
                else:
                    with self.assertRaises(PermissionError):
                        d.variable(3,'BootNext')
        def get(fd,code,req,writeback):
            self.assertEqual((fd,code,len(req)),(3,0xc0306504,48))
            text,n,vendor,attr,value,v=d.REQUEST.unpack(req)
            self.assertEqual(ctypes.string_at(text,n),'BootCurrent\0'.encode('utf-16le'))
            self.assertEqual((vendor,attr,v),(d.GLOBAL,0,65536))
            ctypes.memmove(value,b'\x01\0',2)
            struct.pack_into('<Q',req,40,2)
        with patch.object(d.fcntl,'ioctl',side_effect=get):
            self.assertEqual(d.variable(3,'BootCurrent'),b'\1\0')
            with self.assertRaises(ValueError):
                d.variable(3,'unused')

    def test_efi(self):
        sample={'BootCurrent':b'\2\0','BootOrder':b'\1\0\2\0','Boot0002':option()}
        r,_=d.route(sample.get)
        self.assertTrue(r['current_active'])
        self.assertFalse(r['current_first'])
        self.assertNotIn('private',json.dumps(r))
        self.assertEqual(r['boot_next'],'absent')
        sample['BootNext']=b'\1\0'
        self.assertEqual(d.route(sample.get)[0]['boot_next'],'PENDING')
        for n in range(len(option())):
            with self.assertRaises(ValueError):
                d.load_option(option()[:n])
        sample['BootOrder']=b'\1\0\1\0'
        with self.assertRaises(ValueError):
            d.route(sample.get)

    def test_gpt(self):
        for sector in (512,4096):
            data=bytearray(16384)
            pos=2*sector
            esp=uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b').bytes_le
            struct.pack_into('<16s16sQQ',data,pos,esp,GUID,2048,3071)
            struct.pack_into('<8sIIIIQ',data,sector,b'EFI PART',65536,92,0,0,1)
            struct.pack_into('<QIII',data,sector+72,2,1,128,zlib.crc32(data[pos:pos+128]))
            struct.pack_into('<I',data,sector+16,zlib.crc32(data[sector:sector+92]))
            def read(off,n):
                return bytes(data[off:off+n])
            self.assertEqual(d.esp_gpt(read),[d.load_option(option())[1]])
            for off in (sector+16,pos+17):
                data[off]^=1
                with self.assertRaises(ValueError):
                    d.esp_gpt(read)
                data[off]^=1

    def test_leaves(self):
        rows=['config:','NAME STATE READ WRITE CKSUM','mypool ONLINE 0 0 0',
              'mirror-0 ONLINE 0 0 0','/dev/dsk/c0t0d0s0 ONLINE 0 0 0',
              '/dev/dsk/c1tFA12d0s1 ONLINE 0 0 0','errors: No known data errors']
        self.assertEqual(d.leaf_names(rows,'mypool'),['c0t0d0s0','c1tFA12d0s1'])
        for bad in [rows[:-1],rows[:5]+[rows[4]]+rows[5:],
                    rows[:4]+['/dev/dsk/../../a ONLINE 0 0 0']+rows[5:]]:
            with self.assertRaises(ValueError):
                d.leaf_names(bad,'mypool')
        base=bytes(8192)
        boot=b'illumos:bootonce'
        mark=bytes(8)+boot+bytes(8192-8-len(boot))
        with patch.object(d.c,'run',return_value=rows),patch.object(
                d,'inspect_leaf',side_effect=[[(b,i) for i,b in enumerate((base,base,base,mark))],PermissionError()]):
            clean,_=d.labels('mypool/ROOT/stock')
            self.assertEqual(clean['leaves'][0][3]['signature'],'bootonce-marker')
            self.assertEqual(clean['equal_body'],d.UNKNOWN)
            self.assertNotIn('c0t0',json.dumps(clean))

    def test_label(self):
        for endian in ('<','>'):
            head=bytes([1,1])+bytes(9)+bytes([1])
            name=b'illumos:bootonce'
            pair=struct.pack('>III',44,48,16)+name+struct.pack('>III',9,1,3)+b'abc\0'
            self.assertEqual(d.keys(head+pair+bytes(8)),{name})
            for bad in (head+pair+pair+bytes(8),head+pair,head+pair[:30],bytes(64)):
                with self.assertRaises(ValueError):
                    d.keys(bad)
            body=(struct.pack('>Q',1)+head+pair).ljust(8192-40,b'\0')
            before=body+struct.pack(endian+'Q',0x210da7ab10c7a11)
            buf=before+struct.pack(endian+'Q',8192)+bytes(24)
            digest=d.hashlib.sha256(buf).digest()
            if endian=='<':
                digest=b''.join(digest[i:i+8][::-1] for i in range(0,32,8))
            block=before+digest
            self.assertEqual(d.inspect_block(block,8192)['key'],'PENDING')
            self.assertFalse(d.inspect_block(block,8192+262144)['checksum'])

    def test_host_refusal(self):
        with patch.object(d.sys,'platform','linux'),patch.object(d,'snapshot') as sample:
            self.assertEqual(d.main(),2)
            sample.assert_not_called()


if __name__=='__main__':
    unittest.main(verbosity=2)
