"""Contract checks use synthetic source stanzas, not redefined OS identifiers."""
import unittest
from gmm_oi import edited, CONDITION, EDITS


class Port(unittest.TestCase):
    def test_exact_conditions(self):
        for clause, wanted in [('#ifdef __linux__','#if '),('#if defined  __linux__','#if '),
                               ('#elif defined(__linux__)','#elif ')]:
            raw = (clause+'\nBODY\n#endif /*__linux__*/\n').encode()
            self.assertEqual(edited(raw,1).decode(),wanted+CONDITION+'\nBODY\n#endif /*__linux__*/\n')

    def test_keep_exclusions(self):
        for extra in (' && !LHDM',' && !_WIN32'):
            raw = ('#if defined(__linux__)'+extra+'\n#endif\n').encode()
            self.assertEqual(edited(raw,1).decode(),'#if '+CONDITION+extra+'\n#endif\n')
        self.assertEqual((len(EDITS),sum(EDITS.values())),(11,18))

    def test_unknown_or_repeat(self):
        for data in (b'#if defined(__APPLE__)\n',edited(b'#ifdef __linux__\n',1)):
            with self.assertRaises(ValueError):
                edited(data,1)
