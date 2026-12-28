#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare the player with exact native timestamps, not rounded ffprobe text."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile


def video(probe, lookahead, clips, out, codec, prior):
    source = clips / (codec + '.mkv')
    movie = out / (codec + '.mp4')
    info = json.loads(source.with_suffix('.json').read_text('ascii'))
    hashes = info['yuv420p_sha256']
    if (hashlib.sha256(source.read_bytes()).hexdigest() != info['sha256']
            or len(hashes) != 12 or len(set(hashes)) != 12):
        raise ValueError('fixture ' + codec)
    # Copy compressed frames unchanged, keeping B-frame reordering.
    sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-i', source, '-map', '0:v:0',
            '-c', 'copy', '-bsf:v',
            'setts=pts=PTS*3003/40:dts=DTS*3003/40:duration=3003:time_base=1/90000',
            '-video_track_timescale', '90000', '-n', movie], check=True, timeout=30)
    native = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=time_base:frame=best_effort_timestamp', '-of', 'json',
        movie], timeout=30))
    ticks = [3003*i for i in range(12)]
    if (native['streams'][0]['time_base'] != '1/90000' or
            [x['best_effort_timestamp'] for x in native['frames']] != ticks):
        raise ValueError('wrong timeline ' + codec)
    # One tick is 100/9 us. Use integer arithmetic across the entire test.
    numerators = [100*t for t in ticks]
    display = [(t + (4 if prior else 8))//9 for t in numerators]
    cuts = sorted({t//9 + offset for t in numerators for offset in (0,1)})
    earlier = 0
    for cut in cuts:
        result = sp.run([probe, '--cpu-seek', codec, movie, str(cut)], text=True,
                        capture_output=True, timeout=30)
        expected = [f'CPU {p} {digest}' for p, t, digest in zip(display, numerators, hashes)
                    if (p>=cut if prior else t>=cut*9)]
        if result.returncode != int(not expected) or result.stdout.splitlines()!=expected:
            raise ValueError(f'{codec} bad seek at {cut} us, rc {result.returncode}')
        if expected:
            idx = hashes.index(expected[0].split()[-1])
            earlier += numerators[idx] < cut*9
    if earlier != (4 if prior else 0):
        raise ValueError('wrong preroll')
    print(f'{codec} 30000/1001 fps, {len(cuts)} cuts, early frames {earlier}', flush=True)
    sp.run([lookahead, codec, movie], check=True, timeout=30)


if __name__ == '__main__':
    if len(sys.argv)!=4 and not (len(sys.argv)==5 and sys.argv[4]=='--prior'):
        sys.exit('usage: fractional.py PROBE LOOKAHEAD CLIPS [--prior]')
    with tempfile.TemporaryDirectory() as work:
        for name in ('h264', 'hevc', 'vp9', 'av1'):
            video(*(Path(p).resolve() for p in sys.argv[1:4]), Path(work), name,
                  len(sys.argv)==5)
