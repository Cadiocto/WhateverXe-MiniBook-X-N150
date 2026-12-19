import copy
import unittest
import closure9 as c


class Consumers(unittest.TestCase):
    def setUp(self):
        self.name = 'libdrm.so.2'
        self.child = c.PRIVATE[self.name]
        self.parent = 'bin/Xorg'
        self.system = 'libc.so.1'
        def entry(n, needs, paths):
            tags = dict(NEEDED=needs, RUNPATH=[c.runpath(n)], RPATH=[c.runpath(n)])
            if n == self.child:
                tags['SONAME'] = [self.name]
            return dict(tags=tags, paths=paths, ldd_rc=0)
        target = {self.system:'/lib/64/libc.so.1'}
        main = {**target, self.name:str(c.MOVED/self.child)}
        self.files = {self.parent:entry(self.parent, [self.name], main),
                      self.child:entry(self.child, [self.system], target)}

    def compute(self):
        records = {n:dict(rc=0, text=''.join(k+' => '+v+'\n' for k,v in row['paths'].items()))
                   for n,row in self.files.items()}
        return c.closure(self.files, records)

    def test_direct_and_transitive(self):
        result = self.compute()
        self.assertEqual((result['direct'], result['rows'], result['private_rows']), (2,3,1))
        self.assertEqual(result['providers'][self.system]['direct'], [self.child])

    def test_consistent_soname_across_consumers(self):
        # Keep the parent's recursive paths consistent. Only the independent
        # executable observes a second path for the same system library.
        leaf = copy.deepcopy(self.files[self.child])
        del leaf['tags']['SONAME']
        for key in ('RPATH', 'RUNPATH'):
            leaf['tags'][key] = [c.runpath('bin/xkbcomp')]
        leaf['paths'][self.system] = '/usr/lib/64/libc.so.1'
        self.files['bin/xkbcomp'] = leaf
        with self.assertRaisesRegex(ValueError, 'mixed providers'):
            self.compute()

    def test_missing_nested(self):
        del self.files[self.parent]['paths'][self.system]
        with self.assertRaisesRegex(ValueError, 'lost dependency'):
            self.compute()

    def test_duplicate_and_truncated(self):
        line = 'libc.so.1 => /lib/64/libc.so.1\n'
        for raw in (line+line, line+'partial', '', line.replace('/64/', '/32/'),
                    line.replace('/64/', '/64/wrong/'), line.replace('1 =>', '3 =>')):
            with self.assertRaises(ValueError):
                c.provider_map(raw)

    def test_system_instead_of_private(self):
        self.files[self.parent]['paths'][self.name] = '/usr/lib/64/'+self.name
        with self.assertRaisesRegex(ValueError, 'non-private'):
            self.compute()

    def test_metadata(self):
        for key in ('SONAME','RPATH','RUNPATH','NEEDED'):
            tags = self.files[self.child]['tags']
            original = tags[key]
            tags[key] = ['other']
            with self.assertRaises(ValueError):
                self.compute()
            tags[key] = original
