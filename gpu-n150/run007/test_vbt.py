"""Generated in memory. Sizes and clocks are artificial test vectors."""
from fractions import Fraction
from struct import pack
import unittest
from vbt import inventory, sequences


def record(i, payload):
    return pack('<BI',i,len(payload))+payload


def seq(panel=0,ops=b'\x02\x04'+bytes(4)+b'\0'):
    return record(panel,record(3,ops)+b'\0')


def section(groups):
    return record(3,groups)[:1]+pack('<I',5+len(groups))+groups


def mode(clock=130000,width=1200):
    return pack('<I10H4x',clock,width,100,10,20,1920,80,10,8,1,1)


def blocks():
    return [(40,b'\0'),(52,b'opaque'),(53,section(seq())),(58,b'\x1c\0'+mode())]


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
        rows = [(40,b'\1'),(43,b'opaque'),(52,b'opaque'),(53,section(seq(1)+seq())),
                (58,b'\x1c\0'+mode()+mode(131001))]
        r = inventory(fixture(rows))
        self.assertEqual((r.selected,r.refresh),(1,Fraction(131001,2600)))
        self.assertTrue(r.backlight_block)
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
