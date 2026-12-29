# SPDX-License-Identifier: MIT
"""Compile unchanged i915 functions against the TL11 host-only primitive mocks."""
from pathlib import Path
import re
import sys

i, test = map(Path, sys.argv[1:])
s = (i / 'i915n_check3.inc').read_text()
execbuf = (i / 'gem/i915_gem_execbuffer.c').read_text()
claim = (i / 'i915n_exec.inc').read_text()
unit = (test / 'first/followup/unit.c').read_text()


def fn(src, name):
    hits = re.findall(r'^static (?:bool|int) ' + name + r'\(.*?^\}', src, re.M | re.S)
    assert len(hits) == 1, name
    return hits[0] + '\n'


def section(src, start, end):
    return src[src.index(start):src.index(end, src.index(start))]


# Retain the same fixture primitives as followup/unit.c. Extend only the two
# mock DRM types used by the real ioctl() body. No edits to kernel functions.
mock = unit[:unit.index('#include "extracted.h"')]
for before, after in (
    ('struct drm_file { bool valid; void *driver_priv; };',
     'struct drm_device { bool dev; };\nstruct drm_file { bool valid; void *driver_priv; };'),
    ('struct { bool dev; } drm;', 'struct drm_device drm;'),
):
    assert mock.count(before) == 1
    mock = mock.replace(before, after)
Path('mocks.h').write_text(mock)
# Reuse the TL11 two-BO topology, never its fabricated session or references.
topology = section(unit, 'so.id = DRM_FIXTURE_HANDLE;', 'assert(!i915n_check3_claim(&eb))')
topology += section(unit, 'ce.engine = &engine;', 'assert(i915n_check3_backing(c, true))')
assert 'c->' not in topology
Path('topology.h').write_text(topology)
ops = section(s, 'static const struct n150_check3_ops check3_ops =', '\n};') + '\n};\n'
assert '.stop = check3_stop' in ops
Path('logic.h').write_text(
    fn(execbuf, 'add_fence_array') + '#include "i915n_guard.inc"\n' +
    fn(claim, 'i915n_check3_claim') + fn(claim, 'i915n_check3_capture') +
    ''.join(fn(s, 'check3_' + name) for name in (
        'current', 'begin', 'bind', 'job', 'readback_valid', 'retired',
        'payload', 'bind_checked', 'retired_checked')) + ops +
    fn(s, 'check3_collect') + fn(s, 'n150_check3_ioctl') + fn(s, 'check3_close_file'))
