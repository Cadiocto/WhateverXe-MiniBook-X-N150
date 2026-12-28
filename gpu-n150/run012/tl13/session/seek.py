#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU playback of remuxed clips with non-zero start PTS and variable frame rate."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys
import tempfile


def video(probe,clips,work,codec,prior):
    movie=work/(codec+'.mkv')
    source=clips/movie.name
    info=json.loads(source.with_suffix('.json').read_text('ascii'))
    hashes=info['yuv420p_sha256']
    if (hashlib.sha256(source.read_bytes()).hexdigest()!=info['sha256']
            or len(hashes)!=12 or len(set(hashes))!=12):
        raise ValueError('fixture '+codec)
    # Stream copy keeps the original B-frame order and picture hashes.
    sp.run(['ffmpeg','-v','error','-nostdin','-xerror','-i',source,'-map','0:v:0',
            '-c','copy','-bsf:v','setts=pts=PTS+floor(PTS/80)*40:dts=DTS+floor(DTS/80)*40',
            '-output_ts_offset','36000','-n',movie],check=True,timeout=30)
    frames=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','frame=best_effort_timestamp_time','-of','json',movie],
        timeout=30))['frames']
    base=36000000000
    pts=[base+40000*(i+i//2) for i in range(len(hashes))]
    if [x['best_effort_timestamp_time'] for x in frames]!=[
            f'{p//1000000}.{p%1000000:06d}' for p in pts]:
        raise ValueError('wrong timeline '+codec)
    first=(1,base-1)
    cuts=first+(0,base,base+1,pts[1],pts[1]+1,pts[2]-1,pts[2],pts[2]+1,
                pts[-1]-1,pts[-1],pts[-1]+1)
    for cut in cuts:
        result=sp.run([probe,'--cpu-seek',codec,movie,str(cut)],text=True,
                      capture_output=True,timeout=30)
        expected=[f'CPU {p} {digest}' for p,digest in zip(pts,hashes) if p>=cut]
        if prior and cut in first:
            expected=[]
        if result.returncode!=int(not expected) or result.stdout.splitlines()!=expected:
            raise ValueError(f'{codec} bad seek at {cut} us, rc {result.returncode}')
    note='reproduced 2 pre-start failures' if prior else 'including 2 pre-start seeks'
    print(f'{codec} 40/80 ms CPU VFR, +10 h, {len(cuts)} cuts, {note}')


if __name__=='__main__':
    if len(sys.argv)!=3 and not (len(sys.argv)==4 and sys.argv[3]=='--prior'):
        sys.exit('usage: seek.py PROBE CLIPS [--prior]')
    with tempfile.TemporaryDirectory() as work:
        for name in ('h264','hevc','vp9','av1'):
            video(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),
                  Path(work),name,len(sys.argv)==4)
