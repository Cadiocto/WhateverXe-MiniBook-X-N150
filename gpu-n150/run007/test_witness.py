"""Cross-check only pure parsing. All test inputs are fabricated in memory."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import struct
import subprocess as sp
import tempfile
import unittest

from test_vbt import fixture, links, mode, seq, section
from vbt import inventory

HERE = Path(__file__).resolve().parent


def artificial(slot=0, mounting=0):
    child = bytearray(45)
    child[4] = 40
    struct.pack_into('<H',child,7,0x1400)
    child[21] = 21
    link = bytearray(links())
    struct.pack_into('<IH',link,122*slot+2,0x1190 | (mounting<<14),12)
    struct.pack_into('<5H',link,732+10*slot,*range(slot+1,slot+6))
    pwm = bytearray(273)
    pwm[0] = 6
    pwm[1+6*slot] = pwm[113+slot] = 2
    pwm[257+slot] = 8
    struct.pack_into('<H',pwm,2+6*slot,1000+slot)
    struct.pack_into('<H',pwm,129+4*slot,210)
    struct.pack_into('<H',pwm,193+4*slot,11)
    dt = b'\x1c\0'+b''.join(mode(130000+i) for i in range(6))
    payload = seq(slot,b'\x02\x04'+struct.pack('<I',100+slot)+b'\0')
    return [(2,child),(40,bytes([slot])),(43,pwm),(52,link),(53,section(payload)),(58,dt)]


class Witness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        headers = HERE/'upstream/whateverxe'
        meta = json.loads((HERE.parent/'evidence/run007/whateverxe.json').read_text())
        if meta['commit']!='7d4c5d2e1b0588ace7018ed4cdc55ad550af56f4':
            raise ValueError('macOS reference revision')
        for name in ['kern_dsi_profile.hpp','kern_dsi_sequence.hpp','LICENSE.txt']:
            path = ('WhateverXe/' if name.endswith('.hpp') else '')+name
            if hashlib.sha256((headers/name).read_bytes()).hexdigest()!=meta['files'][path]['sha256']:
                raise ValueError(name)
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.exe = Path(tmp.name)/'witness'
        sp.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-pedantic',
                '-I'+str(headers),HERE/'profile_witness.cpp','-o',cls.exe],check=True)

    def decode(self, raw):
        result = sp.run([self.exe],input=raw,stdout=sp.PIPE)
        self.assertIn(result.returncode,(0,1))
        if result.returncode:
            self.assertFalse(result.stdout)
            return None
        return tuple(map(int,result.stdout.split()))

    def test_six_slots_four_mountings(self):
        for slot in range(6):
            for turn in range(4):
                raw = fixture(artificial(slot,turn),256)
                oi,ref = inventory(raw),self.decode(raw)
                self.assertEqual(ref[:3],(oi.selected,*oi.active))
                self.assertEqual(Fraction(ref[3]*1000,ref[4]*ref[5]),oi.refresh)
                self.assertEqual(ref[6:8],(oi.link.lanes,oi.link.rotation_code))
                self.assertEqual(ref[8:13],tuple(x*100 for x in oi.link.delays_100us))
                self.assertEqual(ref[13:],(1000+slot,11,210,8,100+slot))
                self.assertEqual((oi.selected,oi.link.rotation_code,oi.transport,oi.permitted),
                                 (slot,turn,'UNKNOWN',False))

    def test_inconsistent_v3_and_adjacent_dtd(self):
        for n in [0,1,17,19,23,0xffffffff]:
            rows = artificial()
            raw = rows[4][1]
            rows[4] = 53,raw[:1]+struct.pack('<I',n)+raw[5:]
            buf = fixture(rows,256)
            self.assertIsNone(self.decode(buf))
            with self.assertRaises(ValueError):
                inventory(buf)

    def test_inventory_is_weaker_than_panel_profile(self):
        for index,offset,value in [(0,21,0),(2,257,16),(2,193,240),(3,6,8)]:
            rows = artificial()
            rows[index][1][offset] = value
            buf = fixture(rows,256)
            self.assertIsNone(self.decode(buf))
            self.assertFalse(inventory(buf).permitted)

    def test_checksum_is_mandatory_even_if_reference_records_only(self):
        buf = bytearray(fixture(artificial(),256))
        buf[26] ^= 1
        self.assertIsNotNone(self.decode(buf))
        with self.assertRaises(ValueError):
            inventory(bytes(buf))
