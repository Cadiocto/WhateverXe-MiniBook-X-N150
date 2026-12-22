#!/usr/bin/env python3
"""Optional owner diagnostic. No GPU access. No device opens without --read-cpuid."""
import json
import os
import struct
import sys

EXT = 0x80000000
WIDTH = 0x80000008


def sample(read_leaf):
    def eax(leaf):
        raw = read_leaf(leaf)
        if len(raw) != 16:
            raise ValueError('short cpuid record')
        return struct.unpack('<4I', raw)[0]

    maximum = eax(EXT)
    if maximum < WIDTH or maximum == 0xffffffff:
        raise ValueError('no usable extended address-size leaf')
    value = eax(WIDTH)
    bits = value & 0xff
    if not 32 <= bits <= 52:
        raise ValueError('width outside ADL-N checker envelope')
    return {'max_extended': hex(maximum), 'leaf_80000008_eax': hex(value),
            'pa_bits_advertised': bits, 'fits_archived_window_width': bits >= 39}


def main():
    if sys.argv[1:] != ['--read-cpuid']:
        print('No access. An approved read requires --read-cpuid as an ordinary OI user.')
        return 2
    info = os.uname()
    if (info.sysname != 'SunOS' or info.machine != 'i86pc' or
            struct.calcsize('P') != 8 or os.getuid() == 0 or os.geteuid() != os.getuid()):
        print('STOP: expected an unprivileged 64-bit process on SunOS i86pc')
        return 2
    try:
        page = os.sysconf('SC_PAGE_SIZE')
        if page != 4096:
            raise ValueError('unexpected page size')
        fd = os.open('/dev/cpu/self/cpuid', os.O_RDONLY)
        try:
            # illumos cpuid(4D) takes a leaf number as the byte offset.
            record = sample(lambda leaf: os.pread(fd, 16, leaf))
        finally:
            os.close(fd)
    except OSError as err:
        print('STOP: cpuid unavailable, errno=%s' % err.errno)
        return 1
    except (ValueError, OverflowError) as err:
        print('STOP: %s' % err)
        return 1
    record.update(page_size=page, same_uts_version=info.version == 'illumos-c893fd03ad-dirty',
                  effective_os_limit='UNVERIFIED', gpu='NOT ACCESSED')
    print(json.dumps(record, sort_keys=True))
    return 0 if record['fits_archived_window_width'] else 1


if __name__ == '__main__':
    sys.exit(main())
