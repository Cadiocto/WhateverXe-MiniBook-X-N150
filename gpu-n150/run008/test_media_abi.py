import re
import unittest
from media_abi import definitions, stripped, NAMES


def gnu_nm(sp):
    """Select GNU nm explicitly; Solaris /usr/bin/nm lacks GNU-only switches."""
    import shutil
    from pathlib import Path

    candidates = [Path('/usr/gnu/bin/nm')]
    fallback = shutil.which('nm')
    if fallback:
        candidates.append(Path(fallback))
    for candidate in candidates:
        if not candidate.is_file():
            continue
        version = sp.run([str(candidate), '--version'], stdout=sp.PIPE,
                         stderr=sp.STDOUT, text=True)
        if version.returncode == 0 and 'GNU' in version.stdout:
            return str(candidate)
    raise AssertionError('GNU nm is required for -C --defined-only symbol inspection')


class Declarations(unittest.TestCase):
    def test_code_and_diagnostics(self):
        src=r'''call(DRM_IOCTL_A, I915_PARAM_X);
        // I915_PARAM_Y
        /* DRM_IOCTL_TEST */
        log("error \"DRM_IOCTL_B\"");
        printf("DRM_IOCTL_I915_GEM_APERTURE failed: %s");
        '''
        self.assertEqual(re.findall(NAMES,stripped(src)),['DRM_IOCTL_A','I915_PARAM_X'])

    def test_distinct_direction(self):
        key='DRM_IOCTL_I915_GETPARAM'
        code='#define '+key+' DRM_IOW(\\\n BASE + 6, T )'
        a=definitions([code],[key])
        self.assertEqual(a,{key:'DRM_IOW ( BASE + 6 , T )'})
        self.assertNotEqual(a,definitions([code.replace('IOW','IOWR')],[key]))
        with self.assertRaises(ValueError):
            definitions([code,code],[key])

    def test_native_constant_record(self):
        import subprocess as sp
        import tempfile
        from pathlib import Path
        from media_abi import getparam
        with tempfile.TemporaryDirectory() as d:
            obj=Path(d)/'control.o'
            src=('template<unsigned U, unsigned R> void oi_getparam_layout() {}\n'
                 'template void oi_getparam_layout<0x80106446,0xc0106446>();')
            sp.run(['g++','-std=c++17','-Wall','-Werror','-x','c++','-c','-','-o',obj],
                   text=True,input=src,check=True)
            out=sp.check_output([gnu_nm(sp),'-C','--defined-only',obj],text=True)
            self.assertEqual(getparam(out)['gfx'],'0x80106446')
            for invalid in ('',out+out,out.replace(str(0x80106446),str(0xc0106446)),
                            out.replace(str(0xc0106446),str(0xc0086446))):
                with self.assertRaises(ValueError):
                    getparam(invalid)
