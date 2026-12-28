#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only contract test, w/o an EGL library, DRM descriptor, device or actual stat."""
from pathlib import Path
import runpy
import subprocess as sp
import sys
import tempfile

if not __debug__:
    raise SystemExit('Do not disable assertions')
root = Path(sys.argv[1]).resolve() / 'gpu-n150/run012'
pair = Path(sys.argv[2]).resolve()
pins = runpy.run_path(str(root/'tl13/vm/account.py'))['measure'](pair)
for a in ('A0', 'A1'):
    src = pair/a/'usr/src'
    priv = (src/'contrib/linux/drivers/gpu/drm/i915/i915_driver.c').read_text()
    guard = priv.split('static int i915_driver_probe_reserved(',1)[1].split('\n}',1)[0]
    assert guard.index('GRAPHICS_VER(i915) > 9') < guard.index('i915n_private_prepare(i915)')
    prep = priv.split('static int i915n_private_prepare(',1)[1].split('\n}',1)[0]
    assert '!i915->drm.registered || i915->drm.primary || i915->drm.render ||' in prep
    drm = src/'uts/common/io/drm'
    backend = (drm/'drm-core/src/device.rs').read_text()
    attach = backend.split('pub fn attach_private(',1)[1].split('\n    }',1)[0]
    assert 'Self::attach_inner(dev, None, driver, ctx)' in attach
    minors = backend.split('let (card, render) = if let Some(n) = &node {',1)[1].split('};',1)[0]
    assert '(None, None)' in minors
    ffi = (drm/'drm_core/src/ffi/device.rs').read_text()
    register = ffi.split('fn drm_illumos_npe_register(',1)[1].split('\n}',1)[0]
    assert 'Device::attach_private(' in register and '(*dev).render = ptr::null_mut();' in register
    print(a, pins[a], 'private C/Rust registration has no render minor', flush=True)

with tempfile.TemporaryDirectory() as work:
    src = Path(work)/'src'
    sp.run(['bash', str(root/'tl12/client/stage.sh'), str(src)], check=True, stdout=sp.DEVNULL)
    client = (src/'tl11/first/first.c').read_text()
    assert 'iris_node(d,t->device)' in client and 'if (!context_ok(t))' in client
    begin = client.index('static bool\niris_node(')
    end = client.index('\n}', begin)+2
    (Path(work)/'real.inc').write_text(client[begin:end]+'\n')
    sp.run(['gcc', '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-fno-sanitize-recover=all',
            '-fsanitize=address,undefined', '-no-pie', '-I'+work,
            str(Path(__file__).with_name('identity.c').resolve()), '-o', 'test'], cwd=work, check=True)
    sp.run(['./test'], cwd=work, check=True)
