"""Negative and positive checks for the one-shot AnyVM TCG override."""
import unittest
from prepare import force_tcg_args


MARKER='    args.push("-d"); // Background/daemon'


class TcgOverride(unittest.TestCase):
    def test_injects_tcg_and_long_boot_before_daemon(self):
        source='const args = [];\n'+MARKER+'\n'
        result=force_tcg_args(source)
        self.assertIn('args.push("--tcg");',result)
        self.assertIn('args.push("--boot-timeout-sec", "1800");',result)
        self.assertLess(result.index('args.push("--tcg");'),result.index(MARKER))

    def test_preserves_existing_vm_arguments(self):
        source='args.push("--cpu", "4");\n'+MARKER+'\n'
        result=force_tcg_args(source)
        self.assertIn('args.push("--cpu", "4");',result)
        self.assertEqual(result.count('args.push("--tcg");'),1)
        self.assertEqual(result.count('args.push("--boot-timeout-sec", "1800");'),1)

    def test_refuses_unrecognized_launcher(self):
        with self.assertRaisesRegex(RuntimeError,'launcher daemon argument marker'):
            force_tcg_args('const args = [];')

    def test_refuses_duplicate_injection_point(self):
        source=MARKER+'\n'+MARKER+'\n'
        with self.assertRaisesRegex(RuntimeError,'launcher daemon argument marker'):
            force_tcg_args(source)


if __name__=='__main__':
    unittest.main()
