"""Offline comparison. Pass before and after repo roots. Uses synthetic frames only."""
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch


def load(root):
    lab = Path(root).resolve() / 'gpu-n150/run012/tl11/recovery/lab'
    for name in ('console_pixels', 'return_vm'):
        sys.modules.pop(name, None)
    sys.path.insert(0, str(lab))
    import return_vm as module
    assert Path(module.console_pixels.__file__).parent == lab
    return module


def frames():
    bg, fg = b'\x02\x00\x02', b'\x02\x01\x02'
    yield None
    yield b'??'
    yield b'P6\n8 8\n255\n'
    yield b'P6\n2 1\n255\n'+bg+fg
    for width in (0, 1, 79, 80, 120, 480, 481, 510):
        for height in (1, 5, 6, 14, 32, 33):
            yield (b'P6\n512 80\n255\n' + (bg + fg * width + bg * (511 - width)) * height +
                   bg * (512 * (80 - height)))


def run(vm, file, txt, reply):
    state = {'mode': 'cold', 'single_overlay': True, 'screen': {}}
    outcomes = []
    with patch.object(vm.sp, 'run', side_effect=[reply] * 2):
        for _ in range(2):
            seen = {'os', 'kernel'}
            vm.observe_session(state, seen, state.pop('session_frames', 0), txt, txt, file)
            outcomes.append((sorted(seen), vm.goal('cold', seen)))
    n = sum(v for k, v in state['screen'].items() if k.startswith('stripe-cause-'))
    if vm is after:
        assert n == state['screen'].get('stripe-unavailable', 0)
    state.pop('stripe_last_unavailable', None)
    state['screen'] = {k:v for k,v in state['screen'].items() if not k.startswith('stripe-cause-')}
    return outcomes, state


before, after = map(load, sys.argv[1:])
samples = [before.sp.CompletedProcess([], status, out, b'') for status, out in (
    (0, b''), (0, b' '), (0, b'root@openindiana:~#'), (0, b'failed'), (1, b'xx'))]
samples.append(before.sp.TimeoutExpired('ocr', 4))
texts = ['Last login: yesterday\n'+row for row in ('?', 'error', 'root@openindiana:~#')]
total = positive = 0
with tempfile.TemporaryDirectory() as root:
    frame = Path(root) / 'frame.ppm'
    for i, data in enumerate(frames(), 1):
        if data is not None:
            frame.write_bytes(data)
        a,b = before.console_pixels, after.console_pixels
        assert a.match(frame) == b.match(frame)
        assert a.raster(frame) == b.raster(frame)
        assert a.bottom_row(a.raster(frame)) == b.bottom_row(b.raster(frame))
        for txt in texts:
            for reply in samples:
                result = run(before, frame, txt, reply)
                assert result == run(after, frame, txt, reply)
                total += 1
                positive += result[0][1][1]
print(i, 'frame inputs,', total, 'two-frame cases,', positive, 'positive,', total-positive,
      'negative, zero changes to prior decisions and counters')
