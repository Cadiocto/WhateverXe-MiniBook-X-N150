# SPDX-License-Identifier: MIT
"""Generate 8-bit 4:2:0 reference streams. This run cannot qualify a hardware decoder."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys

out = Path(sys.argv[1])
width, height, count = 320, 192, 12
frame_bytes = width * height * 3 // 2
if not __debug__:
    raise RuntimeError("assertions required")
base = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror']
clips = {
    'h264': ['libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '17'],
    'hevc': ['libx265', '-profile:v', 'main', '-preset', 'fast', '-crf', '17',
             '-x265-params', 'pools=none:frame-threads=1:log-level=error'],
    'vp9': ['libvpx-vp9', '-cpu-used', '4', '-crf', '20', '-b:v', '0'],
    'av1': ['libaom-av1', '-cpu-used', '8', '-crf', '22', '-b:v', '0'],
}


def digests(raw):
    assert len(raw) == frame_bytes * count
    return [hashlib.sha256(raw[i:i + frame_bytes]).hexdigest()
            for i in range(0, len(raw), frame_bytes)]


for name, args in clips.items():
    path = out / (name + '.mkv')
    sp.run(base + ['-f', 'lavfi', '-i', f'testsrc2=size={width}x{height}:rate=25',
                   '-frames:v', str(count), '-pix_fmt', 'yuv420p', '-c:v', *args,
                   '-threads', '1', '-n', path], check=True, timeout=60)
    metadata = json.loads(sp.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=codec_name,profile,width,height,pix_fmt:frame=best_effort_timestamp_time',
        '-of', 'json', path], timeout=30))
    s, = metadata['streams']
    assert (s['codec_name'], s['width'], s['height'], s['pix_fmt']) == (
        name, width, height, 'yuv420p')
    pts = [float(f['best_effort_timestamp_time']) for f in metadata['frames']]
    assert pts == [i / 25 for i in range(count)]
    decode = base + ['-hwaccel', 'none', '-threads', '1', '-i', path,
                     '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt']
    planar = sp.check_output(decode + ['yuv420p', 'pipe:1'], timeout=30)
    ref = digests(planar)
    assert len(set(ref)) == count
    # NV12 is the common 8-bit video surface. Validate UV order and plane
    # boundaries independently of ffmpeg's pixel conversion on output.
    nv12 = sp.check_output(decode + ['nv12', 'pipe:1'], timeout=30)
    plane = width * height
    yuv = bytearray()
    for i in range(0, len(nv12), frame_bytes):
        frame = nv12[i:i + frame_bytes]
        yuv.extend(frame[:plane])
        yuv.extend(frame[plane::2])
        yuv.extend(frame[plane + 1::2])
    assert digests(yuv) == ref
    metadata.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    yuv420p_sha256=ref, nv12_sha256=digests(nv12),
                    reference='CPU only, hardware untested')
    path.with_suffix('.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(name, s['profile'], 'CPU YUV420p = NV12 after deinterleave', count,
          'frames, unique hashes in display order, 40 ms PTS spacing')
