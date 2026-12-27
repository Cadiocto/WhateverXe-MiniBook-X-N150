# SPDX-License-Identifier: MIT
"""Independent CPU conversion of the actual validation frames, no GPU access."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys


class NV12(c.Structure):
    _fields_ = [('y', c.c_void_p), ('uv', c.c_void_p), ('ys', c.c_uint), ('uvs', c.c_uint)]


def matrices(lib, command, vf, src):
    for matrix, standard in [('bt601', 1), ('bt709', 2)]:
        for label, code in [('tv', 1), ('pc', 2)]:
            filters = vf.replace('bt601',matrix).replace('in_range=tv','in_range='+label)
            b = sp.check_output(command+['-vf',filters,'-frames:v','1','-f','rawvideo',
                                         '-pix_fmt','bgra','pipe:1'], timeout=30)
            if len(b)!=1920*1200*4:
                raise ValueError('incomplete color fixture')
            for m,r in [(standard,code),(3-standard,code),(standard,3-code)]:
                rc = lib.n150_check_matrix(c.byref(src),b,7680,m,r)
                if (rc==0) != (m==standard and r==code):
                    raise ValueError(f'{matrix} {label} mismatch for VA standard {m}, range {r}')
    print('CPU BT.601 and BT.709 full/limited range, eight wrong-label controls verified')


def check(lib, clips, codec):
    file = clips/(codec+'.mkv')
    hashes = json.loads(file.with_suffix('.json').read_text())['nv12_sha256']
    command = ['ffmpeg', '-v', 'error', '-nostdin', '-filter_threads', '1', '-threads', '1',
               '-hwaccel', 'none', '-i', file, '-fps_mode', 'passthrough']
    raw = sp.check_output(command+['-f','rawvideo','-pix_fmt','nv12','pipe:1'], timeout=30)
    vf = ('scale=1920:1152:flags=neighbor:in_color_matrix=bt601:in_range=tv:out_range=pc,'
          'format=bgra,pad=1920:1200:0:24:black')
    if codec=='h264':
        block = c.create_string_buffer(raw[:320*192*3//2])
        matrices(lib,command,vf,NV12(c.addressof(block),c.addressof(block)+320*192,320,320))
    with sp.Popen(command+['-vf',vf,'-f','rawvideo','-pix_fmt','bgra','pipe:1'],stdout=sp.PIPE) as p:
        try:
            for index in range(12):
                n = 320*192*3//2
                nv = raw[index*n:(index+1)*n]
                if hashlib.sha256(nv).hexdigest() != hashes[index]:
                    raise ValueError('reference mismatch')
                block = c.create_string_buffer(nv)
                src = NV12(c.addressof(block),c.addressof(block)+320*192,320,320)
                b = p.stdout.read(1920*1200*4)
                if len(b)!=1920*1200*4 or lib.n150_check_colors(c.byref(src),b,7680):
                    raise ValueError(f'{codec} frame {index}: sampled color or geometry')
                if index == 0:
                    swapped = bytearray(b)
                    swapped[0::4], swapped[2::4] = b[2::4], b[0::4]
                    for corrupt in (bytes(swapped), b'\xff'+b[1:], b[:3]+b'\0'+b[4:]):
                        if not lib.n150_check_colors(c.byref(src),corrupt,7680):
                            raise ValueError('accepted channel, bar or alpha corruption')
            if p.stdout.read(1) or p.wait(timeout=15):
                raise ValueError('unexpected stream tail')
        finally:
            if p.poll() is None:
                p.kill()
    print(codec, '12 CPU BT.601 conversions validated, three corruption controls')


if __name__ == '__main__':
    lib = c.CDLL(str(Path(sys.argv[1]).resolve()))
    lib.n150_check_colors.argtypes = [c.POINTER(NV12),c.c_char_p,c.c_uint32]
    lib.n150_check_colors.restype = c.c_int
    lib.n150_check_matrix.argtypes = lib.n150_check_colors.argtypes+[c.c_int,c.c_uint8]
    lib.n150_check_matrix.restype = c.c_int
    for codec in ('h264','hevc','vp9','av1'):
        check(lib, Path(sys.argv[2]), codec)
