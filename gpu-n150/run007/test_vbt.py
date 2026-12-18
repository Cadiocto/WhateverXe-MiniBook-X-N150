"""Generated in memory. Sizes and clocks are artificial test vectors."""
from fractions import Fraction
from struct import pack
import unittest
import hashlib
from pathlib import Path
import tempfile
import subprocess as sp
from vbt import inventory, sequences, configuration


def record(i, payload):
    return pack('<BI',i,len(payload))+payload


def seq(panel=0,ops=b'\x02\x04'+bytes(4)+b'\0'):
    return record(panel,record(3,ops)+b'\0')


def section(groups):
    return record(3,groups)


def mode(clock=130000,width=1200):
    return pack('<I10H4x',clock,width,100,10,20,1920,80,10,8,1,1)


def links():
    configs = b''.join(pack('<HIH114x',0x1234+i,0x5080,(3-i%4)<<2) for i in range(6))
    return configs+bytes(10)+pack('<5H',1,2,3,4,5)+bytes(40+24+6)


def blocks():
    return [(40,b'\0'),(52,links()),(53,section(seq())),(58,b'\x1c\0'+mode())]


def fixture(rows,version=229):
    data = b''.join(pack('<BH',k,0 if k==53 else len(v))+v for k,v in rows)
    bdb = pack('<16sHHH',b'BIOS_DATA_BLOCK ',version,22,22+len(data))+data
    vbt = pack('<20sHHH2xI16x',b'$VBT synthetic',1,48,48+len(bdb),48)+bdb
    return vbt[:26]+bytes([-sum(vbt)%256])+vbt[27:]


class VBT(unittest.TestCase):
    def test_inventory_is_not_authorization(self):
        r = inventory(fixture(blocks()))
        self.assertEqual((r.active,r.refresh),((1200,1920),Fraction(50)))
        self.assertEqual(r.panels,((0,((3,(2,)),)),))
        self.assertFalse(r.permitted or r.backlight_block)
        self.assertEqual(r.transport,'UNKNOWN')

    def test_second_panel_index_and_distinct_rate(self):
        rows = [(40,b'\1'),(43,b'opaque'),(52,links()),(53,section(seq(1)+seq())),
                (58,b'\x1c\0'+mode()+mode(131001))]
        r = inventory(fixture(rows))
        self.assertEqual((r.selected,r.refresh),(1,Fraction(131001,2600)))
        self.assertTrue(r.backlight_block)
        self.assertEqual((r.link.config_id,r.link.lanes,r.link.delays_100us),
                         (0x1235,3,(1,2,3,4,5)))
        self.assertFalse(r.permitted)

    def test_all_prefixes_and_bad_checksum(self):
        buf = fixture(blocks())
        for n in range(len(buf)):
            with self.assertRaises(ValueError):
                inventory(buf[:n])
        for bad in (bytearray(buf),buf+b'\0',buf[:-1]+b'\1'):
            with self.assertRaises(ValueError):
                inventory(bad)

    def test_missing_and_duplicate(self):
        rows = blocks()
        for i,row in enumerate(rows):
            for bad in (rows[:i]+rows[i+1:],rows+[row]):
                with self.assertRaises(ValueError):
                    inventory(fixture(bad))
        with self.assertRaises(ValueError):
            inventory(fixture(rows,228))

    def test_mipi_layout_against_pinned_header(self):
        src = Path(__file__).resolve().parent
        hdr = src/'upstream/intel_dsi_vbt_defs.h'
        self.assertEqual(hashlib.sha256(hdr.read_bytes()).hexdigest(),
                         '7fbcf6a94dd0ded194f8cb8b2faa3ffa4edb08b3ba0c6da5622d2d23ba1aa14a')
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root/'linux').mkdir()
            (root/'linux/types.h').touch()
            sp.run(['gcc','-m64','-std=c11','-Wall','-Wextra','-Werror','-pedantic',
                    '-I'+work,src/'layout.c','-o',root/'layout'],check=True)
            sizes, slot = sp.check_output([root/'layout']).split(b'\n',1)
        self.assertEqual(sizes,b'122 10 11 12 7')
        self.assertEqual(slot,links()[:122])
        link = configuration(slot+links()[122:],0)
        self.assertEqual((link.lanes,link.transfer_mode,link.color_format,link.rotation_code),
                         (4,2,4,1))

    def test_invalid_link_fields_and_size(self):
        for raw in [links()[:-1],bytes(822),links()[:6]+b'\x03'+links()[7:],
                    links()[:2]+bytes(4)+links()[6:]]:
            rows = blocks()
            rows[1] = 52,raw
            with self.assertRaises(ValueError):
                inventory(fixture(rows))

    def test_bad_mode(self):
        for data in [b'\0\0',b'\x1c\0'+mode(0),b'\x1c\0'+mode(width=0),
                     b'\x1c\0'+mode()[:-1],b'\x1c\0'+mode()*25]:
            with self.assertRaises(ValueError):
                inventory(fixture(blocks()[:-1]+[(58,data)]))

    def test_sequence_ids_and_extents(self):
        for data in (seq(6),seq()+seq(),seq(1),seq()[:-1],seq()+b'\0',
                     record(0,record(12,b'\0')+b'\0'),
                     record(0,record(2,b'\0')*2+b'\0')):
            rows = blocks()
            rows[2] = 53,section(data)
            with self.assertRaises(ValueError):
                inventory(fixture(rows))

    def test_element_bounds(self):
        for ops in (b'',b'\x01',b'\x01\xff\0',b'\x02\x01\0\0',
                    b'\x07\x01\0\0',b'\0\0'):
            with self.assertRaises(ValueError):
                sequences(section(seq(ops=ops)))

    def test_version_and_nested_lengths(self):
        for raw in (b'\4',b'\2',b'\3\xff\xff\xff\xff',section(seq())[:-1]):
            rows = blocks()
            rows[2] = 53,raw
            with self.assertRaises(ValueError):
                inventory(fixture(rows))

    def test_v3_wire_bytes_and_next_block(self):
        # Literal fixture independent of section(), record() and seq().
        fixed = bytes.fromhex("03 12000000 00 0d000000 03 07000000 0204 00000000 00 00")
        self.assertEqual(len(fixed),23)
        self.assertEqual(sequences(fixed),{0:((3,(2,)),)})
        rows = blocks()
        rows[2] = 53,fixed
        for layout in [rows,rows[:2]+[rows[-1],rows[2]]]:
            self.assertEqual(inventory(fixture(layout)).blocks,(40,52,53,58))
        for n in [0,1,13,17,19,23,0xffffffff]:
            bad = fixed[:1]+pack('<I',n)+fixed[5:]
            with self.assertRaises(ValueError):
                sequences(bad)
            with self.assertRaises(ValueError):
                inventory(fixture(rows[:2]+[(53,bad),rows[-1]]))
