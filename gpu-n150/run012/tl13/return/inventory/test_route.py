# SPDX-License-Identifier: MIT
"""Read synthetic disk sectors only. No device I/O, mounting or boot."""
from pathlib import Path
import hashlib
import json
import stat
import struct
import sys
import types
import unittest
from unittest.mock import patch
import uuid
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
import delta as d

ESP = uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b').bytes_le
GUID = bytes(range(16))
START, LENGTH, DISK = 2048, 131072, 160000
ACTIVE = (GUID, 1, START, LENGTH)
LOADER = b'fixture' * 1100


def option(fault='',name='/EFI/illumos/loader64.efi'):
    hd = struct.pack('<BBHIQQ16sBB',4,1,42,1,START,LENGTH,GUID,2,2)
    raw = (name+'\0').encode('utf-16le')
    path = struct.pack('<BBH',4,4,len(raw)+4)+raw
    extra = b'\x03\x12\x0a\0'+bytes(6)
    normal = hd+path
    nodes = {'reverse':path+hd, 'after':normal+extra, 'middle':hd+extra+path,
             'full':extra+normal, 'no-file':hd, 'double':normal+path}.get(fault,normal)
    nodes += b'\x7f\xff\x04\0'
    return struct.pack('<IH',1,len(nodes))+'private\0'.encode('utf-16le')+nodes


class Disk:
    """Sparse fixture. The second GPT ends at actual capacity, not at a header hint."""
    def __init__(self,fault='',sector=512):
        self.sector = sector
        self.size = DISK*sector
        self.data = {}
        self.reads = []
        table = bytearray(16384)
        struct.pack_into('<16s16sQQ',table,0,ESP,GUID,START,START+LENGTH-1)
        struct.pack_into('<16s16sQQ',table,128,b'z'*16,
                         GUID if fault=='duplicate' else b'r'*16,
                         START+LENGTH-int(fault=='overlap'),DISK-100)
        for primary in (True,False):
            last = DISK-1
            index,other = (1,last) if primary else (last,1)
            key = b'd'*16
            if fault=='backup-guid' and not primary:
                key = b'b'*16
            if fault=='backup-table' and not primary:
                table[80] = 4
            if fault=='backup-position' and primary:
                other -= 1
            first = 2 if primary else last-len(table)//sector
            base = 2+len(table)//sector
            if fault=='inside-header':
                base = 1
            if fault=='outside-usable':
                base = START+1
            header = bytearray(sector)
            struct.pack_into('<8sIIIIQQQQ16sQIII',header,0,b'EFI PART',65536,92,0,0,
                             index,other,base,last-len(table)//sector-1,key,first,
                             128,128,zlib.crc32(table))
            struct.pack_into('<I',header,16,zlib.crc32(header[:92]))
            self.put(index,header)
            self.put(first,table)

    def put(self,lba,content):
        for off in range(0,len(content),self.sector):
            self.data[lba+off//self.sector] = content[off:off+self.sector].ljust(self.sector,b'\0')

    def read(self,off,n):
        s=self.sector
        assert off%s==n%s==0 and 0<=off<off+n<=self.size
        self.reads.append((off//s,n//s))
        return b''.join(self.data.get(i,bytes(s)) for i in range(off//s,(off+n)//s))


def match(disk,blob,disks=('c0d0s0',),*,detail=False,local=LOADER):
    # Mirror firmware()'s fallback for unsupported EFI inputs.
    try:
        private=d.route({'BootCurrent':b'\1\0','BootOrder':b'\1\0','Boot0001':blob}.get)[1]
    except ValueError:
        return d.UNKNOWN
    def media(fd,command,buf,mutate):
        assert (fd,command,len(buf),mutate)==(9,0x042a,16,True)
        struct.pack_into('<IIQ',buf,0,0,disk.sector,DISK)
    with patch.object(d.os,'open',return_value=9), patch.object(d.os,'close'), \
         patch.object(d.fcntl,'ioctl',side_effect=media), \
         patch.object(d.c,'digest',return_value=hashlib.sha256(local).hexdigest() if local else None), \
         patch.object(d.os,'fstat',return_value=types.SimpleNamespace(st_mode=stat.S_IFCHR,st_size=disk.size)), \
         patch.object(d.os,'pread',side_effect=lambda fd,n,off:disk.read(off,n)):
        if detail:
            return d.observe_esp(private,(disks,[]))
        return d.esp_match(private,(disks,[]))


class TestRoute(unittest.TestCase):
    def test_bad_match(self):
        for case in ('reverse','after','middle','inside-header','outside-usable','overlap','duplicate'):
            with self.subTest(case=case):
                self.assertNotEqual(match(Disk(case),option(case)),'one-root-disk-match')

    def test_pair(self):
        for sector in (512,4096):
            with self.subTest(sector=sector):
                disk=Disk(sector=sector)
                self.assertEqual(match(disk,option()),'one-root-disk-match')
                self.assertEqual(match(disk,option('full')),'one-root-disk-match')
                self.assertEqual(match(disk,option(),('c0d0s0','c0d0s1')),'one-root-disk-match')
                self.assertNotEqual(match(disk,option(),('c0d0s0','c1d0s0')),'one-root-disk-match')
                for case in ('backup-guid','backup-table','backup-position'):
                    with self.subTest(case=case):
                        self.assertEqual(match(Disk(case,sector),option()),d.UNKNOWN)
                for pos in (1,2,DISK-1,DISK-2):
                    disk.data[pos][17]^=1
                    self.assertEqual(match(disk,option()),d.UNKNOWN)
                    disk.data[pos][17]^=1

    def test_names(self):
        for name in ('/EFI/../loader64.efi','/EFI//loader64.efi','/EFI/./loader64.efi',
                     'EFI/illumos/loader64.efi','/EFI/illumos/other\0loader64.efi'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                d.load_option(option(name=name))
        for kind in ('no-file','double'):
            with self.assertRaises(ValueError):
                d.load_option(option(kind))


class TestLoader(unittest.TestCase):
    def volume(self,sector=512,fat32=True,case=''):
        disk=Disk(sector=sector)
        unit=1 if fat32 else 4
        width=4 if fat32 else 2
        n=unit*sector
        table=LENGTH*width//sector
        root_entries=0 if fat32 else 128
        boot=bytearray(sector)
        boot[510:512]=b'\x55\xaa'
        struct.pack_into('<HBHBH',boot,11,sector,unit,32,2,root_entries)
        struct.pack_into('<H',boot,22,0 if fat32 else table)
        struct.pack_into('<II',boot,32,LENGTH,table)
        if fat32:
            struct.pack_into('<I',boot,44,2)
        if case=='oversize':
            struct.pack_into('<I',boot,32,LENGTH+1)
        if case=='fat-small':
            struct.pack_into('<I',boot,36,1)
        disk.put(START,boot)
        root=START+32+2*table
        data=root+root_entries*32//sector
        fat=bytearray(sector)
        def fat_set(idx,val):
            fat[idx*width:(idx+1)*width]=val.to_bytes(width,'little')
        eof=(1<<(width*8))-1
        for idx in (2,3,4):
            fat_set(idx,eof)
        def directory(name,first,size=0):
            row=bytearray(32)
            row[:11]=name
            row[11]=32 if size else 16
            struct.pack_into('<HI',row,26,first,size)
            return row
        disk.put(root,directory(b'EFI        ',3))
        disk.put(data+unit,directory(b'ILLUMOS    ',4))
        file=directory(b'LOADER64EFI',5,len(LOADER))
        if case=='duplicate':
            file=file*2
        if case=='different':
            file[1]=ord('Z')
        if case=='too-long':
            struct.pack_into('<I',file,28,2**24+1)
        if case=='directory':
            file[11]|=16
        if case=='long':
            file=bytearray(11)+bytes([15])+bytearray(20)+file
            file[0]=65
        disk.put(data+2*unit,file)
        for i,offset in enumerate(range(0,len(LOADER),n)):
            # Every second cluster is deliberately unused.
            idx=5+2*i
            disk.put(data+(idx-2)*unit,LOADER[offset:offset+n])
            fat_set(idx,eof if offset+n>=len(LOADER) else idx+2)
        if case in ('eof','cycle','bad','cross','free','overflow','trailing'):
            if case=='trailing':
                fat_set(idx,idx+2)
            else:
                fat_set(5,dict(eof=eof,cycle=5,bad=eof-8,cross=3,free=0,overflow=LENGTH+1)[case])
        disk.put(START+32,fat)
        if case=='mirrors':
            fat[5*width]^=1
        disk.put(START+32+table,fat)
        return disk

    def test_stability(self):
        disks=self.volume()
        local=b'changed'
        first=match(disks,option(),detail=True,local=local)
        second=match(disks,option(),detail=True,local=b'another change')
        self.assertEqual(first[:2],second[:2])
        self.assertNotEqual(first[2],second[2])
        rows=['pool/ROOT/stock / zfs rw 0']
        def capture(data):
            firmware=d.route({'BootCurrent':b'\1\0','BootOrder':b'\1\0','Boot0001':option()}.get)
            with patch.object(d.c,'read_mounts',return_value=rows), \
                 patch.object(d.c,'run',return_value=['pool/ROOT/stock']), \
                 patch.object(d,'labels',return_value=({},([],[]))), \
                 patch.object(d,'firmware',return_value=firmware), \
                 patch.object(d,'observe_esp',return_value=data), \
                 patch.object(d,'overrides',return_value=('absent',None)):
                return d.snapshot()
        a,b=capture(first),capture(second)
        self.assertEqual(a[0],b[0])
        self.assertNotEqual(a,b)
        self.assertEqual(a[0]['hardware'],'HOLD')
        self.assertEqual(a[0]['recovery'],d.UNKNOWN)
        self.assertEqual(a[0]['efi']['esp_loader'],'different')
        for field in ('private','pool/ROOT','c0d0',hashlib.sha256(local).hexdigest()):
            self.assertNotIn(field,json.dumps(a[0]))

    def test_alias(self):
        from esp_loader import find_entry
        short=b'LOADER64EFI'
        def lfn(name,alias):
            stamp=0
            for b in alias:
                stamp=(((stamp>>1) | ((stamp&1)<<7))+b)&255
            raw=(name+'\0').encode('utf-16le')
            return b'\x41'+raw[:10]+bytes([15,0,stamp])+raw[10:22]+bytes(2)+raw[22:]+alias+bytes(21)
        entry=lfn('Loader64.efi',short)
        self.assertEqual(find_entry(entry,short,False,True),(0,0))
        for bad in (lfn('Loader65.efi',short),lfn('Loader64.efi',b'LOADER65EFI')):
            with self.assertRaises(ValueError):
                find_entry(bad,short,False,True)

    def test_digest(self):
        for sector in (512,4096):
            for fat32 in (False,True):
                with self.subTest(sector=sector,fat32=fat32):
                    disk=self.volume(sector,fat32)
                    ident,file,proof=match(disk,option(),detail=True)
                    self.assertEqual((ident,file),('one-root-disk-match','same-as-boot-file'))
                    self.assertEqual(proof[-1],(hashlib.sha256(LOADER).hexdigest(),)*2)
                    self.assertEqual(match(disk,option(),detail=True,local=b'X')[1],'different')
                    self.assertEqual(match(disk,option(),detail=True,local=None)[1],d.UNKNOWN)
                    self.assertEqual(match(disk,option(name='/EFI/BOOT/BOOTX64.EFI'),detail=True)[1],d.UNKNOWN)
                    for start,count in disk.reads:
                        if START<=start<START+LENGTH:
                            self.assertLessEqual(start+count,START+LENGTH)

    def test_refused(self):
        for case in ('oversize','fat-small','duplicate','different','too-long','directory','long',
                     'cycle','eof','cross','mirrors','bad','overflow','free','trailing'):
            with self.subTest(case=case):
                disk=self.volume(case=case)
                ident,file,_=match(disk,option(),detail=True)
                self.assertEqual((ident,file),('one-root-disk-match',d.UNKNOWN))
                for start,count in disk.reads:
                    if START<=start<START+LENGTH:
                        self.assertLessEqual(start+count,START+LENGTH)

    def test_no_geometry(self):
        for size in (0,DISK*512,DISK*512-1):
            with patch.object(d.fcntl,'ioctl',side_effect=PermissionError()):
                with self.assertRaises(PermissionError):
                    d.geometry(9,types.SimpleNamespace(st_size=size))
            def media(fd,command,buf,mutate):
                struct.pack_into('<IIQ',buf,0,0,512,DISK)
            with patch.object(d.fcntl,'ioctl',side_effect=media):
                stat=types.SimpleNamespace(st_size=size)
                if size%512:
                    with self.assertRaises(ValueError):
                        d.geometry(9,stat)
                else:
                    self.assertEqual(d.geometry(9,stat),(512,DISK*512))


if __name__=='__main__':
    unittest.main(verbosity=2)
