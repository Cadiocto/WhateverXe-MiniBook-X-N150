#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Linux software measurement. Require all output PTS and NV12 hashes."""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import resource
import subprocess as sp
import sys
import time

PROFILES = {'h264':'High','hevc':'Main','vp9':'Profile 0','av1':'Main'}
COUNT = 300
LOOPS = 25


def require(ok):
    if not ok:
        raise ValueError('incomplete or different reference decode')


def validate(text, hashes):
    require(len(hashes)==12 and len(set(hashes))==12)
    header = text.splitlines()
    for tag in ('#hash: SHA256','#tb 0: 1/25','#media_type 0: video',
                '#codec_id 0: rawvideo','#dimensions 0: 320x192'):
        require(header.count(tag)==1)
    data = '\n'.join(x for x in header if not x.startswith('#'))
    table = list(csv.reader(io.StringIO(data),strict=True,skipinitialspace=True))
    require(len(table)==COUNT)
    for i,record in enumerate(table):
        require(record==['0',str(i),str(i),'1','92160',hashes[i%len(hashes)]])
    return hashlib.sha256(data.encode('ascii')).hexdigest()


def cpu():
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    return round(1e6*(usage.ru_utime+usage.ru_stime))


def sample(path, hashes):
    cmd=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-hwaccel','none',
         '-threads','1','-stream_loop',str(LOOPS-1),'-i',str(path),'-map','0:v:0','-an',
         '-filter_threads','1','-threads','1','-fps_mode','passthrough',
         '-pix_fmt','nv12','-f','framehash','-hash','sha256','pipe:1']
    base=cpu()
    start=time.monotonic_ns()
    text=sp.check_output(cmd,timeout=60).decode('ascii')
    wall=(time.monotonic_ns()-start)//1000
    used=cpu()-base
    require(0<wall and 0<used)
    digest=validate(text,hashes)
    return digest,dict(cpu_us=used,wall_us=wall)


def measure(directory,codec):
    path=directory/(codec+'.mkv')
    info=json.loads(path.with_suffix('.json').read_text('ascii'))
    require(info['sha256']==hashlib.sha256(path.read_bytes()).hexdigest())
    stream,=info['streams']
    require((stream['profile'],stream['codec_name'],stream['width'],stream['height'],
             stream['pix_fmt'])==(PROFILES[codec],codec,320,192,'yuv420p'))
    hashes=info['nv12_sha256']
    require(all(re.fullmatch('[0-9a-f]{64}',s) for s in hashes))
    times=[]
    recorded=set()
    for _ in range(3):
        trace,run=sample(path,hashes)
        times.append(run)
        recorded.add(trace)
    require(len(recorded)==1)
    return dict(codec=codec,profile=stream['profile'],frames_per_loop=len(hashes),
                loops=LOOPS,frames_per_run=COUNT,pts_step_us=40000,runs=times,
                framehash_rows_sha256=recorded.pop(),
                median_cpu_us=sorted(t['cpu_us'] for t in times)[1])


if __name__=='__main__':
    data=[measure(Path(sys.argv[1]),codec) for codec in PROFILES]
    print(json.dumps(dict(samples=data,scope='Software FFmpeg including launch, 25 loops, NV12 '
                          'conversion and frame hashing. No pacing, X server, audio or VA.'),
                     sort_keys=True,indent=2))
