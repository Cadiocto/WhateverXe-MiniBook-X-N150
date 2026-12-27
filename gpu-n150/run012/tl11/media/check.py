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


def seek(exe, path, codec, hashes, base=0):
    # Between timestamps, at a random access point, backwards, exactly
    # at the last frame and one microsecond beyond it.
    stamps = [base+40000*i for i in range(len(hashes))]
    for cut in (stamps[len(stamps)//2]+1, stamps[len(stamps)//3], stamps[0]+1,
                stamps[-1], stamps[-1]+1):
        wanted = [f'CPU {stamp} {digest}' for stamp,digest in zip(stamps,hashes)
                  if stamp >= cut]
        result = sp.run([exe,'--cpu-seek',codec,path,str(cut)],timeout=30,
                        text=True,capture_output=True)
        require(result.returncode == int(not wanted) and result.stdout.splitlines() == wanted,
                f'{codec} seek to {cut}, expected {len(wanted)} pictures: {result.stderr}')
    print(f'{codec} CPU seek, preroll and EOF verified, base PTS {base}')


def playback(exe, path, hashes, tmp, avsync):
    # Remux at a ten-hour PTS offset. Video is the second stream, with
    # reordered frames, three GOPs and a separate audio track to skip.
    movie = Path(tmp)/'movie.mkv'
    sp.run(['ffmpeg','-nostdin','-v','error','-stream_loop','2','-i',path,
            '-f','lavfi','-i','anullsrc=r=8000:d=1.44','-map','1:a','-map','0:v',
            '-c:v','copy','-c:a','pcm_s16le','-output_ts_offset','36000','-n',movie],
           timeout=30, check=True)
    result = sp.run([exe,'--cpu-playback','h264',movie], timeout=30, text=True,
                    capture_output=True, check=True)
    require(result.stdout.splitlines() ==
            [f'CPU {36000000000+40000*i} {h}' for i,h in enumerate(hashes*3)],
            'playback PTS or final frames')
    seek(exe, movie, 'h264', hashes*3, 36000000000)
    if avsync:
        sp.run([avsync, movie], timeout=30, check=True)
    print('H.264 CPU playback with audio track, 36 frames at ten-hour PTS offset verified')


def validate(exe, clips, hardware, avsync=None):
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
            seek(exe, path, codec, hashes)
            wrong = 'h264' if codec != 'h264' else 'hevc'
            with tempfile.TemporaryDirectory() as tmp:
                if codec == 'h264':
                    playback(exe, path, hashes, tmp, avsync)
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
    parser.add_argument('--avsync',type=Path,help='CPU-only lookahead test executable')
    parser.add_argument('--ihd-fd3', action='store_true', help='requires an authorized open render fd 3')
    args = parser.parse_args()
    if args.ihd_fd3:
        os.fstat(3)
    validate(args.probe.resolve(),args.clips.resolve(),args.ihd_fd3,args.avsync)
