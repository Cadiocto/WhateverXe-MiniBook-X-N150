#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline, independent validation of software observations. No device input."""
import argparse
import struct
from pathlib import Path

FRAME = struct.Struct("<4I3072I3072I")
COUNT = 4
POINTS = (0, 1023, 1024, 1534, 1535, 1536, 2047, 2048, 3071)


def verify(data):
    if len(data) != COUNT * FRAME.size:
        raise ValueError("record size")
    seen = set()
    for words in FRAME.iter_unpack(data):
        trial = words[:4]
        if not any(trial) or trial in seen:
            raise ValueError("invalid or repeated frame")
        seen.add(trial)
        for i in range(3072):
            expected = trial[i % 4] ^ 0xc93f7801 ^ ((i * 0x3c6ef35f) & 0xffffffff)
            if words[4+i] != expected:
                raise ValueError("wrong render")
            if i == 1535:
                expected ^= 0x9e3779b9
            if words[4+3072+i] != expected:
                raise ValueError("wrong compute")


def controls(data):
    yield data[:-1]
    yield data+b'\0'
    for k in range(COUNT):
        start = k*FRAME.size
        target = start+16+12288
        bad = bytearray(data)
        bad[start:start+16] = bytes(16)
        yield bad
        for offset in (start+16, target):
            for word in POINTS:
                bad = bytearray(data)
                bad[offset+word*4] ^= 1
                yield bad
        for j in range(COUNT):
            if k != j:
                other = j*FRAME.size+16+12288
                bad = bytearray(data)
                bad[target:target+12288] = data[other:other+12288]
                yield bad
        if k:
            bad = bytearray(data)
            bad[start:start+FRAME.size] = data[:FRAME.size]
            yield bad


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    opt = parser.parse_args()
    with opt.path.open('rb') as f:
        data = f.read(COUNT*FRAME.size+1)
    verify(data)
    rejected = 0
    for bad in controls(data):
        try:
            verify(bad)
        except ValueError:
            rejected += 1
        else:
            raise RuntimeError("incorrect software record accepted")
    print(f"Offline CPU records: {COUNT} pairs, {COUNT*3072*2} words, "
          f"{rejected} altered records rejected.")


if __name__ == '__main__':
    main()
