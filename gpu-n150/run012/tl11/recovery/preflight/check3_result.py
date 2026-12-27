# SPDX-License-Identifier: MIT
"""Offline TL11 review of saved data. No device, network or system commands."""
import argparse
import os
import re
import stat
import struct
import sys

SUMMARY = re.compile(
    rb'(?:Control only, EGL [0-9]+\.[0-9]+, llvmpipe \([ -~]+\)\r?\n)?'
    rb'TL11 id=([0-9a-f]{32}|redacted) rc=([1-9]|1[0-4]) elapsed_ns=([0-9]{1,20}) '
    rb'mismatch=([0-9]{1,10}) exact=([01]) executor=([01]) stop=([01]) '
    rb'cleanup=(-?[0-9]{1,10})(?:\r?\n)?')
CODES = {'CONTROL_ONLY': 10, 'REFUSED': 11, 'INCOMPLETE': 12, 'REVIEW_ONLY': 13}


def saved(path, maximum):
    if not stat.S_ISREG(os.lstat(path).st_mode):
        raise ValueError('regular files only')
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    with os.fdopen(os.open(path, flags), 'rb') as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= maximum:
            raise ValueError('size or type')
        data = f.read(maximum + 1)
        if len(data) != info.st_size:
            raise ValueError('changed file')
        return data


def complete(identifier, frames, words):
    # first/check3_abi.h, check3_session.h. Only completed output frames.
    if len(frames) != 1120 or len(words) != 12288:
        return False
    ids = tuple(int(identifier[i:i+8], 16) for i in range(0, 32, 8))
    end = frames[-224:]
    ctx, handle, sync, pad = struct.unpack_from('<4I', end, 32)
    grant = struct.unpack_from('<6Q8I', end, 48)
    binding = struct.unpack_from('<2Q4I', end, 128)
    job = struct.unpack_from('<3Q', end, 160)
    engine = struct.unpack_from('<4I', end, 184)
    stop = struct.unpack_from('<2Q2I', end, 200)
    if (not all((ctx, handle, sync)) or pad or not all(grant[:6]) or
            grant[6:] != (0, 16, 0x8086, 0x46d4, 0x1e50, 0x8039, 0, 15) or
            not all(binding[:2]) or binding[2:] != (12288, 4096, 4096, 0) or
            not all(job) or engine != (0, 0, 1, 0xf0) or
            stop != (grant[1], grant[1], 0x3c00, 0)):
        return False
    for op, limit in enumerate((128, 160, 184, 200, 224), 1):
        header = struct.pack('<12I', 1, 224, op, 0, *ids, ctx,
                             handle if op >= 2 else 0, sync if op >= 3 else 0, 0)
        expected = header + end[48:limit] + bytes(224-limit)
        if frames[(op-1)*224:op*224] != expected:
            return False
    # run012/tl10/first/policy.h, unchanged data pattern in TL11.
    for i, (actual,) in enumerate(struct.iter_unpack('<I', words)):
        want = ids[i % 4] ^ 0xc93f7801 ^ ((i * 0x3c6ef35f) & 0xffffffff)
        if i == 1535:
            want ^= 0x9e3779b9
        if want != actual:
            return False
    return True


def classify(summary, frames=b'', words=b''):
    match = SUMMARY.fullmatch(summary)
    if not match:
        return 'INCOMPLETE'
    ident = match[1]
    rc, ns, bad, exact, executor, stop, cleanup = map(int, match.groups()[1:])
    if rc <= 12 or cleanup or bad or not exact:
        return 'REFUSED'
    if rc == 13:
        if executor or stop or frames or words or ns >= 30000000000:
            return 'INCOMPLETE'
        return 'CONTROL_ONLY'
    if summary.startswith(b'Control only') or ident == b'redacted' or not int(ident, 16):
        return 'INCOMPLETE'
    if not executor or not stop or not 0 < ns < 100000000:
        return 'REFUSED'
    return 'REVIEW_ONLY' if complete(ident, frames, words) else 'INCOMPLETE'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('summary')
    parser.add_argument('--frames')
    parser.add_argument('--words')
    args = parser.parse_args()
    try:
        result = classify(saved(args.summary, 1024),
                          saved(args.frames, 1120) if args.frames else b'',
                          saved(args.words, 12288) if args.words else b'')
    except (OSError, ValueError, AttributeError):
        result = 'INCOMPLETE'
    print(result, 'HOLD')
    return CODES[result]


if __name__ == '__main__':
    sys.exit(main())
