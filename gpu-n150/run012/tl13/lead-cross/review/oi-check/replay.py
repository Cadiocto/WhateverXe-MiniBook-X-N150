#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Host-only cross-check on a TL13 checkout. No GPU or new CI run."""
import importlib.util
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

if not __debug__ or len(sys.argv) != 2:
    raise SystemExit('Use python3 -IB replay.py OI_CHECKOUT_ROOT')
here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve() / 'gpu-n150/run012'
os.environ.update(LC_ALL='C', ASAN_OPTIONS='detect_leaks=0', UBSAN_OPTIONS='halt_on_error=1')


def module(name, source):
    spec = importlib.util.spec_from_file_location(name, source)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


correlate = module('bound_review', here/'bound_review.py').correlate
anchor_a = ('0000001f000000210000002500000027', 12)
anchor_b = ('0000001f000000210000002500000029', 12)


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def capture(tmp, src, tag):
    work = tmp/tag
    work.mkdir(mode=0o700)
    a = src/'tl11/first'
    source = (a/'transport_test.c').read_text()
    source = replace_once(source, 'if (IS("busy")) assert(!n150_open',
                          'if (IS("busy") || IS("nominal")) assert(!n150_open')
    source = replace_once(source, '    save_fixture();',
                          (here/'fixture.inc').read_text() + '    save_fixture();')
    if tag == 'b':
        source = replace_once(source, '{{31, 33, 37, 39}}', '{{31, 33, 37, 41}}')
    (work/'test.c').write_text(source)
    sp.run(['gcc', '-O1', '-Wall', '-Wextra', '-Werror', '-std=gnu11', '-I'+str(a),
            '-I'+str(root/'tl06/display/rotate'), '-DCHECK3_QUALIFICATION',
            '-DCHECK3_CAPTURE', '-DCHECK3_FIXTURE', '-DCHECK3_LINK_IRIS',
            '-Dioctl=__wrap_ioctl', '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
            '-fno-sanitize-recover=all', '-no-pie', a/'first.c', a/'providers.c', 'test.c',
            '-l:libEGL.so.1', '-l:libGLESv2.so.2', '-ldl', '-o', 'fixture'], cwd=work, check=True)
    sp.run(['./fixture', 'nominal'], cwd=work, check=True)
    return tuple((work/'check3'/f).read_bytes() for f in
                 ('result.txt', 'frames.bin', 'words.bin', 'status.txt')) + ((work/'owner.bin').read_bytes(),)


with tempfile.TemporaryDirectory(prefix='tl13-correlation-') as name:
    tmp = Path(name)
    src = tmp/'src'
    sp.run(['bash', root/'tl12/client/stage.sh', src], check=True, stdout=sp.DEVNULL)
    sp.run(['bash', src/'build.sh', tmp/'control', tmp/'src.sha256', 'linux-control',
            root/'tl06/display/rotate'], check=True, stderr=sp.PIPE)
    review = module('check3_result', src/'tl11/recovery/preflight/check3_result.py')
    a = capture(tmp, src, 'a')
    b = capture(tmp, src, 'b')
    assert review.classify(*a[:3]) == review.classify(*b[:3]) == 'REVIEW_ONLY'
    assert correlate(review, *a, *anchor_a) == correlate(review, *b, *anchor_b) == 'REVIEW_ONLY'
    assert correlate(review, *a, *anchor_b) == 'WRONG_SESSION'
    assert correlate(review, *b, *anchor_a) == 'WRONG_SESSION'
    assert correlate(review, *a, anchor_a[0], 13) == 'WRONG_SESSION'
    assert correlate(review, *a, None, None) == 'NO_ANCHOR'
    assert correlate(review, *a[:4], b[4], *anchor_a) == 'UNPAIRED'
    assert correlate(review, *b[:4], a[4], *anchor_b) == 'UNPAIRED'
    print('Old REVIEW_ONLY for either internally consistent bundle. 2 matched REVIEW_ONLY,')
    print('2 whole stale bundles, different generation, missing anchor, 2 alien receipts refused.')
    for i, label in ((2, 'words'), (1, 'frame bytes'), (4, 'receipt bytes'), (3, 'status bytes')):
        original = a[i]
        stride = 4 if i == 2 else 1
        for offset in range(0, len(original), stride):
            changed = bytearray(original)
            changed[offset] ^= 1
            case = list(a)
            case[i] = bytes(changed)
            assert correlate(review, *case, *anchor_a) != 'REVIEW_ONLY', (label, offset)
        for malformed in (b'', original[:-1], original+b'\0'):
            case = list(a)
            case[i] = malformed
            assert correlate(review, *case, *anchor_a) != 'REVIEW_ONLY'
        print(f'{label}: {len(original)//stride} single-bit changes rejected, 3 length failures rejected')
    print('CPU fixtures only. No physical submission, timing, ownership or DMA observations. HOLD')
