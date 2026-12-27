# SPDX-License-Identifier: MIT
"""Compare the validation decoder against the desktop/video.py fixtures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile

PROFILES = {'h264': 'High', 'hevc': 'Main', 'vp9': 'Profile 0', 'av1': 'Main'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(exe, clips, hardware):
    for codec, profile in PROFILES.items():
        path = clips / (codec + '.mkv')
        data = json.loads(path.with_suffix('.json').read_text())
        require(hashlib.sha256(path.read_bytes()).hexdigest() == data['sha256'], 'clip '+codec)
        require(data['streams'] == [dict(codec_name=codec, profile=profile, width=320,
                                         height=192, pix_fmt='yuv420p')], 'stream '+codec)
        require([f['best_effort_timestamp_time'] for f in data['frames']] ==
                [f'{i / 25:.6f}' for i in range(12)], 'time base '+codec)
        hashes = data['yuv420p_sha256']
        require(len(hashes) == len(set(hashes)) == 12, 'frame digests')
        mode, label = ('--ihd-fd3', 'iHD') if hardware else ('--cpu-reference', 'CPU')
        result = sp.run([exe, mode, codec, path], timeout=75, text=True, capture_output=True,
                        pass_fds=(3,) if hardware else ())
        require(result.returncode == 0, codec+' failed '+result.stderr)
        require(result.stdout.splitlines() ==
                [f'{label} {40000*i} {h}' for i,h in enumerate(hashes)], 'picture '+codec)
        if hardware:
            print(result.stderr, end='')
            require([line for line in result.stderr.splitlines() if line.startswith('VPP ')] ==
                    [f'VPP BGRA PRIME {40000*i} 1920x1200' for i in range(12)], 'output '+codec)
        else:
            # Closed fd 3, not an actual render node. The open input file may
            # receive descriptor 3 in the child and must also be rejected.
            wrong = 'h264' if codec != 'h264' else 'hevc'
            with tempfile.TemporaryDirectory() as tmp:
                short = Path(tmp)/'short.mkv'
                short.write_bytes(path.read_bytes()[:path.stat().st_size//2])
                for args in (['--ihd-fd3',codec,path], [mode,wrong,path], [mode,codec,short]):
                    denied = sp.run([exe, *args], timeout=20, text=True, capture_output=True)
                    require(denied.returncode == 1 and
                            (args[2] == short or not denied.stdout), 'negative '+repr(args))
        print(codec, profile, label, '12/12 frame SHA-256 + PTS verified')
    if not hardware:
        print('12 refusal cases passed. No hardware tested.')
    else:
        print('Decode readback and VPP export verified. Presentation and engine counters are separate.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('probe', type=Path)
    parser.add_argument('clips', type=Path)
    parser.add_argument('--ihd-fd3', action='store_true', help='requires an authorized open render fd 3')
    args = parser.parse_args()
    if args.ihd_fd3:
        os.fstat(3)
    validate(args.probe.resolve(),args.clips.resolve(),args.ihd_fd3)
