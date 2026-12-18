import re
import unittest
from media_abi import definitions, stripped, NAMES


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
