"""Offline checks for the disposable return lab."""
from pathlib import Path
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import return_vm as vm


class Disk(unittest.TestCase):
    def test_timeout_does_not_confirm_kernel(self):
        from unittest.mock import patch
        data={}
        with patch.object(vm.sp,'run',side_effect=vm.sp.TimeoutExpired('ocr',4)):
            missed=vm.screen_markers('image',data)
        self.assertEqual(missed,set())
        self.assertEqual(data,{'missing_frames':1})
        self.assertFalse(vm.goal('after-kernel',{'loader'}|missed))
        self.assertFalse(vm.goal('cold',{'os'}|missed))

    def test_isolation(self):
        for efi in (False,True):
            args=vm.vm_args(Path('/case-one'),efi)
            self.assertEqual(args[args.index('-nic')+1],'none')
            self.assertIn('accel=kvm',args[args.index('-machine')+1])
            self.assertIn('-no-reboot',args)
            self.assertIn('-S',args)
            self.assertEqual(args.count('-drive'),3 if efi else 1)
            self.assertNotIn(vm.IMAGE, ' '.join(args))
            self.assertNotIn('/dev/', ' '.join(args))
            self.assertNotIn('vfio', ' '.join(args))
            self.assertEqual(' '.join(args).count('/case-one/copy.qcow2'),1)
            self.assertEqual(' '.join(args).count('case-one/vars.fd'),int(efi))

    def test_partitions(self):
        data=bytearray(4096)
        self.assertFalse(vm.has_esp(data))
        data[512:520]=b'EFI PART'
        with self.assertRaises(ValueError):
            vm.has_esp(data)
        struct.pack_into('<QII',data,512+72,2,2,128)
        self.assertFalse(vm.has_esp(data))
        data[1152:1168]=vm.ESP
        self.assertTrue(vm.has_esp(data))
        struct.pack_into('<I',data,512+80,0xffffffff)
        with self.assertRaises(ValueError):
            vm.has_esp(data)

    def test_milestones(self):
        self.assertFalse(vm.goal('cold',vm.markers('login:')))
        a=vm.markers('\x1b[0mWelcome to OpenIndiana')
        self.assertTrue(vm.goal('at-loader',a))
        self.assertFalse(vm.goal('cold',a))
        a.update(vm.markers('SunOS Release 5.11'))
        self.assertTrue(vm.goal('after-kernel',a))
        self.assertFalse(vm.goal('at-loader',a))
        a.update(vm.markers('openindiana login: '))
        self.assertTrue(vm.goal('cold',a))
        self.assertFalse(vm.goal('after-kernel',a))
        self.assertFalse(vm.goal('cold',a|vm.markers('panic[cpu0]')))
        self.assertFalse(vm.goal('cold',vm.markers('OpenIndiana recovery shell')))
        self.assertFalse(vm.goal('cold',vm.markers('cannot mount root login: SunOS Release 5.11')))

    def test_release(self):
        self.assertTrue((vm.CI/'prepare.py').is_file())
        self.assertEqual(vm.HASH,'9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82')
        pins=vm.json.loads((vm.CI/'pins.json').read_text())
        self.assertEqual(pins['release'],'2.1.6')
        self.assertEqual(len([s for s,_ in pins['image'] if s.startswith(vm.IMAGE+'.zst')]),3)


if __name__=='__main__':
    unittest.main(verbosity=2)
