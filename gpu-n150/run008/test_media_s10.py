import unittest
from media_s10 import VC1, UNITS, PINS, fingerprint, guarded, match_after


class CodecSelection(unittest.TestCase):
    def test_exact_delta(self):
        keep=['adln.cpp.o','av1.cpp.o','hevc.cpp.o','avc.cpp.o','vp9.cpp.o']
        before=keep+sorted(VC1)
        def verify(rows):
            match_after(before,rows,9,fingerprint(before))
        verify(list(reversed(keep)))
        for bad in (keep[1:],keep+keep[:1],before,keep+['other.o'],keep[:-1]+keep[:1]):
            with self.assertRaises(ValueError):
                verify(bad)
        with self.assertRaises(ValueError):
            match_after(before,keep,9,'0'*64)

    def test_condition(self):
        for family in PINS:
            def group(label,ext):
                return ('set (TMP_DEC_'+label+'_\n'+
                    ''.join('    ${CMAKE_CURRENT_LIST_DIR}/'+u+family.lower()+ext+'\n'
                            for u in UNITS)+')\n')
            raw=group('SOURCES','.cpp')+group('HEADERS','.h')+'OTHER\n'
            result=guarded(raw,family)
            self.assertTrue(result.startswith('if("${VC1_Decode_Supported}" STREQUAL "yes")\n'))
            self.assertTrue(result.endswith('endif()\nOTHER\n'))
            self.assertEqual(result.count('codechal_'),4)
            with self.assertRaises(ValueError):
                guarded(raw.replace('vc1','av1'),family)
