#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the real TL11 providers against the existing simulated transport."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

if not __debug__ or len(sys.argv) != 2:
    raise SystemExit('python3 -IB test.py PROJECT_ROOT')
here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve() / 'gpu-n150/run012'
os.environ.update(LC_ALL='C', ASAN_OPTIONS='detect_leaks=0', UBSAN_OPTIONS='halt_on_error=1')


def load(file):
    spec = importlib.util.spec_from_file_location(file.stem, file)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


check = load(here/'review.py')
prior = load(here.parent/'lead-cross/review/oi-check/bound_review.py')
# Chosen by the synthetic test before capture. Never infer the expected
# attempt from files produced by this fixture.
A = ('0000001f000000210000002500000027', 12)
B = ('0000001f000000210000002500000029', 12)


def change(text, start, replacement):
    assert text.count(start) == 1, start
    return text.replace(start, replacement)


def run_fixture(src, directory, other=False, late=False):
    a = src / 'tl11/first'
    directory.mkdir(mode=0o700)
    (directory/'owner').mkdir()
    fixture = (a/'transport_test.c').read_text()
    fixture = change(fixture, 'if (IS("busy")) assert(!n150_open',
                     'if (IS("busy") || IS("nominal")) assert(!n150_open')
    fixture = change(fixture, '#if defined(__sun)',
                     (here/'owner-fixture.inc').read_text() + '\n#if defined(__sun)')
    dispatch = 'int err = n150_check3_dispatch(&s, m, &ops, &marker);'
    fixture = change(fixture, dispatch, dispatch + '\n    if (!err) record_dispatch(m->op);')
    if other:
        fixture = change(fixture, '{{31, 33, 37, 39}}', '{{31, 33, 37, 41}}')
    # Preserve the stock fixture's late write for one negative control.
    capture = (a/'capture_test.inc').read_text()
    capture = change(capture, 'uint32_t words[FIRST_SIZE];', 'uint32_t *words = owner_buffer;')
    capture = change(capture, 'sizeof words', 'sizeof owner_buffer')
    if not late:
        capture = change(capture, '    words[0] ^= 1;\n    assert(observed[0] != words[0]);',
                         '    assert(observed[0] == words[0]);')
    (directory/'capture_test.inc').write_text(capture)
    (directory/'test.c').write_text(fixture)
    sp.run(['gcc', '-O1', '-Wall', '-Wextra', '-Werror', '-std=gnu11', '-I'+str(a),
            '-I'+str(root/'tl06/display/rotate'), '-DCHECK3_QUALIFICATION',
            '-DCHECK3_CAPTURE', '-DCHECK3_FIXTURE', '-DCHECK3_LINK_IRIS',
            '-Dioctl=__wrap_ioctl', '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
            '-fno-sanitize-recover=all', '-no-pie', a/'first.c', a/'providers.c', 'test.c',
            '-l:libEGL.so.1', '-l:libGLESv2.so.2', '-ldl', '-o', 'fixture'], cwd=directory, check=True)
    sp.run(['./fixture', 'nominal'], cwd=directory, check=True)
    return ([(directory/'check3'/f).read_bytes() for f in check.CLIENT] +
            [(directory/'owner'/f).read_bytes() for f in check.OWNER])


def classify(inputs, expected=A):
    result = check.correlate(*inputs, *expected)
    assert result.hardware == 'NOT_VERIFIED' and result.disposition == 'HOLD'
    return result.verdict


def old(inputs):
    return prior.correlate(check.tl11, *inputs[:4], inputs[5],
                           '0000001f000000210000002500000027', 12)


def mismatch(inputs, field, original, expected=A):
    changed = inputs.copy()
    changed[field] = original
    return classify(changed, expected)


def test(a, b, late):
    assert classify(a, A) == classify(b, B) == 'REVIEW_ONLY'
    assert classify(a, B) == classify(b, A) == 'WRONG_SESSION'
    assert classify(a, (A[0], 13)) == classify(b, (B[0], 13)) == 'WRONG_SESSION'
    assert check.correlate(*a).verdict == check.correlate(*b).verdict == 'NO_ANCHOR'
    invalid = [None, '', '0'*32, A[0].upper(), A[0][:-1], A[0]+'0', A[0].encode()]
    for bad in invalid:
        assert classify(a, (bad, A[1])) == 'NO_ANCHOR'
    for bad in (None, 0, -1, 1 << 64, True, 12.0, '12'):
        assert classify(a, (A[0], bad)) == 'NO_ANCHOR'
    print('Two whole stale pairs, two wrong generations, two missing and 14 malformed anchors rejected.')
    assert old(late) == 'REVIEW_ONLY' and classify(late) == 'READBACK_CHANGED'
    for x, y, anchor in ((a, b, A), (b, a, B)):
        assert mismatch(x, 4, y[4], anchor) == 'WRONG_SESSION'
        assert mismatch(x, 5, y[5], anchor) == 'UNPAIRED'
        assert mismatch(x, 6, y[6], anchor) == 'READBACK_CHANGED'
    print('Two nominal REVIEW_ONLY. Two stale jobs, two alien receipts, two foreign final reads rejected.')
    print('Late word 0 in original CPU fixture: REVIEW_ONLY -> READBACK_CHANGED.')
    # Same ID, same generation, internally consistent alternate binding in
    # every client message and the terminal record, but not the original JOB.
    swaps = 0
    for offset, first in [(32, 0), (36, 1), (40, 2), (48, 0), (64, 0), (72, 0), (80, 0),
                          (88, 0), (128, 1), (136, 1), (160, 2), (168, 2), (176, 2)]:
        pair = a.copy()
        frames = bytearray(a[1])
        for stage in range(first, 5):
            frames[224*stage + offset] ^= 2
        terminal = bytearray(a[5])
        terminal[offset] ^= 2
        pair[1], pair[5] = bytes(frames), bytes(terminal)
        assert old(pair) == 'REVIEW_ONLY' and classify(pair) == 'WRONG_SESSION', offset
        swaps += 1
    print(f'Same ID and generation, different binding: previous model accepted {swaps}, current accepted 0.')
    count = 0
    for i, stride in [(1, 1), (2, 4), (3, 1), (4, 1), (5, 1), (6, 4)]:
        for index in range(0, len(a[i]), stride):
            changed = bytearray(a[i])
            changed[index] ^= 1
            assert mismatch(a, i, bytes(changed)) != 'REVIEW_ONLY', (i, index)
            count += 1
    for i, data in enumerate(a):
        for changed in (None, b'', data[:-1], data+b'X'):
            assert mismatch(a, i, changed) != 'REVIEW_ONLY', (i, changed)
    print(f'{count} one-bit changes and 28 missing/malformed inputs rejected.')
    for j in range(4):
        case = a.copy()
        terminal = bytearray(a[5])
        terminal[224 + j*4] = 16
        case[5] = bytes(terminal)
        decision = check.correlate(*case, *A)
        assert decision.verdict == 'OWNER_ERROR' and decision.receipt_present
        assert (decision.primary, decision.first_cleanup, decision.stop_error,
                decision.release_error) == tuple(16 if k == j else 0 for k in range(4))
        stale = check.correlate(*case, *B)
        assert stale.verdict == 'WRONG_SESSION' and stale.receipt_present
        assert (stale.primary, stale.first_cleanup, stale.stop_error, stale.release_error) == (None,)*4
    print('All four owner error fields retained independently.')


def files(d):
    client, owner = d/'check3', d/'owner'
    for anchor, code, verdict in ((A, 13, 'REVIEW_ONLY'), (B, 12, 'WRONG_SESSION'),
                                  (None, 12, 'NO_ANCHOR')):
        flags = ['--current-id', anchor[0], '--generation', str(anchor[1])] if anchor else []
        output = sp.run([sys.executable, '-IB', here/'review.py', client, owner, *flags], capture_output=True)
        assert output.returncode == code and json.loads(output.stdout)['verdict'] == verdict
    assert check.review(client, client, *A).verdict == 'INVALID_INPUT'
    (owner/'final.bin').unlink()
    assert check.review(client, owner, *A).verdict == 'NO_FINAL_READBACK'
    (owner/'final.bin').symlink_to(client/'words.bin')
    assert check.review(client, owner, *A).verdict == 'INVALID_INPUT'
    (owner/'final.bin').unlink()
    os.link(client/'words.bin', owner/'final.bin')
    assert check.review(client, owner, *A).verdict == 'INVALID_INPUT'
    print('CLI REVIEW_ONLY exit 13. Shared directory, missing, symbolic and hard-linked final copy rejected.')


with tempfile.TemporaryDirectory() as work:
    tmp = Path(work)
    src = tmp/'source'
    sp.run(['bash', root/'tl12/client/stage.sh', src], check=True, stdout=sp.DEVNULL)
    a = run_fixture(src, tmp/'a')
    b = run_fixture(src, tmp/'b', other=True)
    late = run_fixture(src, tmp/'late', late=True)
    test(a, b, late)
    files(tmp/'a')
    print('Linux CPU fixture only. No physical submission or owner evidence. HOLD.')
