"""RUN008 and Unified adapters on Intel media-driver 24.4.4 without device access."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from unittest.mock import patch

here = Path(__file__).resolve().parent
gpu = here.parents[2]
if len(sys.argv) not in (3, 4):
    sys.exit('usage: python3 -IB check.py INTEL_MOS_BUFMGR_C A1_DRM_ROOT [TL06_ROOT]')
source, drm = map(lambda x: Path(x).resolve(), sys.argv[1:3])
sys.path.insert(0, str(gpu / 'run009'))
import build9
import cap9
import fences06
import port
import va06

uapi = (drm / 'usr/src/contrib/linux/include/uapi/drm/i915_drm.h').read_bytes()
assert hashlib.sha256(uapi).hexdigest() == '6a6c165125a03132fc6f616cd0dc7938b7d8a81b01073e19f8b9fd4bcbc19e0e'
uapi = uapi.decode()
original = source.read_bytes()
assert hashlib.sha256(original).hexdigest() == cap9.KEY
caps = json.loads((gpu / 'evidence/run009/cap-fixed.json').read_text())


def section(text, first, last):
    i = text.index(first)
    return text[i:text.index(last, i + len(first))]


def exercise(tmp, text, fixed):
    types = ['drm_i915_query_item', 'drm_i915_query', 'i915_engine_class_instance',
             'drm_i915_engine_info', 'drm_i915_query_engine_info']
    enum = section(uapi, 'enum drm_i915_gem_engine_class {', '\n};') + '\n};\n'
    (tmp / 'uapi.h').write_text(enum + ''.join(
        section(uapi, 'struct ' + name + ' {', '\n};') + '\n};\n' for name in types))
    (tmp / 'source.h').write_text(
        section(text, 'static int\nmos_gem_query_items(', '/**') +
        section(text, 'static int mos_i915_read_engines(', 'void mos_gem_select_fixed_engine('))
    sp.run(['g++', '-std=c++17', '-O1', '-Wall', '-Wextra', '-Werror',
            '-Wno-unused-function', *([] if fixed else ['-Wno-unused-variable', '-Wno-sign-compare']),
            '-DFIXED=' + str(int(fixed)), '-I', tmp, '-no-pie', '-fsanitize=address,undefined',
            '-fno-sanitize-recover=all', here / 'system.cpp', '-o', tmp / 'check'], check=True)
    sp.run([tmp / 'check'], timeout=10, check=True, env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'})


def reject(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError('unreviewed input accepted')


class EndOfMos(Exception):
    pass


def prepare(tmp, suite, stage):
    # Exercise the actual Suite.media entry up to unrelated platform adapters.
    job = object.__new__(suite)
    job.base = job.evidence = job.include = tmp
    job.stage = stage
    job.record, job.log, job.env = {}, io.StringIO(), os.environ
    with patch.object(port, 'media', side_effect=EndOfMos) as stop:
        try:
            job.media()
        except EndOfMos:
            pass
        stop.assert_called_once()
    return job.record


with tempfile.TemporaryDirectory() as t:
    tmp = Path(t)
    root = tmp / 'media'
    path = root / fences06.MEDIA
    path.parent.mkdir(parents=True)
    if len(sys.argv) == 4:
        import importlib.util
        baseline = Path(sys.argv[3]).resolve() / 'source/user/gpu-n150/run008'
        path.write_bytes(original)
        for name, func in (('fences06', 'media'), ('va06', 'apply')):
            spec = importlib.util.spec_from_file_location(name, baseline / (name + '.py'))
            previous = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(previous)
            getattr(previous, func)(root, io.StringIO(), port.edit)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == '1b0d47c8d57dd49e3f0fb0afda98a1310e7129dc5b3e45c6d6b62ee6708727f1'
        print('TL06', digest, flush=True)
        exercise(tmp, path.read_text(), False)
        try:
            cap9.apply(root, port.edit, io.StringIO(), os.environ)
        except ValueError as exc:
            assert 'unreviewed MOS' in str(exc)
            print('TL06 cap9 rejected as expected:', exc, flush=True)
        else:
            raise AssertionError('TL06: expected cap9 input mismatch')

    for suite, stage, unified in [(build9.build.Suite, 'R8-S10', False),
                                  (build9.Unified, 'R9-U01', False),
                                  (build9.Unified, 'R12-K02', True)]:
        path.write_bytes(original)
        record = prepare(tmp, suite, stage)
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        assert record['media_sync']['after'] == record['media_va06']['before']
        assert sha == record['media_va06']['after']
        assert record['media_sync']['before'] == (caps['sha256'] if unified else cap9.KEY)
        print(suite.__name__, stage, sha, flush=True)
        if not unified:
            assert 'capabilities' not in record
            assert sha == '50e499c04d1c1eb5c24133914d50b626cff9010c960f2b7b1b0fc01e8cab0b8f'
            plain = path.read_text()
        else:
            assert record['capabilities'] == caps
            assert sha == 'c5a9b220ab1c75867f513284810800cf8dae1ccc84375308b9b7c5aa9b80a576'
            assert path.read_text() == cap9.adapt(plain)
            assert cap9.exercise(cap9.section(path.read_text())) == caps['after']
            print('PASS 36 capability probes, PAT gate, identical composition', flush=True)
            exercise(tmp, path.read_text(), True)

    path.write_bytes(original)
    reject(lambda: fences06.media(root, io.StringIO(), port.edit, after_cap9=True))
    fences06.media(root, io.StringIO(), port.edit)
    reject(lambda: va06.apply(root, io.StringIO(), port.edit, after_cap9=True))
    path.write_bytes(original + b' ')
    reject(lambda: prepare(tmp, build9.build.Suite, 'R8-S10'))
    reject(lambda: prepare(tmp, build9.Unified, 'R12-K02'))
    print('PASS wrong order and source drift rejected')
