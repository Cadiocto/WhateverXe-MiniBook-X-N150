#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline review of a TL11 client export against separate current owner records."""
import argparse
from dataclasses import dataclass
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    'check3_result', ROOT / 'tl11/recovery/preflight/check3_result.py')
tl11 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tl11)
CLIENT = {'result.txt': 1024, 'frames.bin': 1120, 'words.bin': 12288, 'status.txt': 320}
OWNER = {'job.bin': 224, 'receipt.bin': 240, 'final.bin': 12288}
COMPLETE = b'primary=14 provider=0 cleanup=0 complete=1\n'


@dataclass(frozen=True)
class Review:
    verdict: str
    receipt_present: bool = False
    primary: int | None = None
    first_cleanup: int | None = None
    stop_error: int | None = None
    release_error: int | None = None
    hardware: str = 'NOT_VERIFIED'
    disposition: str = 'HOLD'


def correlate(summary, frames, words, status, job, receipt, final):
    """The owner supplies JOB before RETIRED, the receipt and a second readback.
    All three must originate outside the client. Never authorize hardware here.
    """
    if type(receipt) is not bytes or len(receipt) != 240:
        return Review('NO_RECEIPT')
    errors = struct.unpack_from('<4i', receipt, 224)

    def report(verdict):
        return Review(verdict, True, *errors)

    if type(job) is not bytes or len(job) != 224:
        return report('NO_CURRENT_JOB')
    if any(type(x) is not bytes for x in (summary, frames, words, status)):
        return report('INCOMPLETE')
    if any(n < 0 or n > 4095 for n in errors):
        return report('INVALID_RECEIPT')
    if any(errors):
        return report('OWNER_ERROR')
    if not 0 < len(summary) <= 1024 or not summary.endswith(b"\n") or status != COMPLETE:
        return report('INCOMPLETE')
    # ABI v1. TL11 checks the precise five-frame sequence, all reserved fields,
    # 46D4 identity, dispatch, both STOP generations and every output word.
    result = tl11.classify(summary, frames, words)
    if result != 'REVIEW_ONLY':
        return report(result)
    # Match the entire pre-retirement JOB. A second valid attempt may have a
    # matching generation but a different grant, file-local handle or fence.
    if frames[448:672] != job:
        return report('WRONG_SESSION')
    # END is returned to the client. The owner appends STOP to RETIRED in
    # its own record. Only the op differs, including after driver removal.
    end = frames[-224:]
    if receipt[:224] != end[:8] + struct.pack('<I', 4) + end[12:]:
        return report('UNPAIRED')
    if type(final) is not bytes or len(final) != 12288:
        return report('NO_FINAL_READBACK')
    if final != words:
        return report('READBACK_CHANGED')
    return report('REVIEW_ONLY')


def read_group(path, sizes, seen):
    """Use one directory descriptor per input source and reject file aliases."""
    directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        yield from read_files(directory, sizes, seen)
    finally:
        os.close(directory)


def read_files(directory, sizes, seen):
    location = os.fstat(directory)
    key = location.st_dev, location.st_ino
    if key in seen:
        raise ValueError('distinct directories required')
    seen.add(key)
    for name, limit in sizes.items():
        try:
            fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
        except FileNotFoundError:
            yield None
            continue
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
                raise ValueError('expected a bounded single file')
            data = os.read(fd, limit + 1)
            after = os.fstat(fd)
            if (len(data) != info.st_size or after.st_size != info.st_size or
                    after.st_ctime_ns != info.st_ctime_ns):
                raise ValueError('file changed')
        finally:
            os.close(fd)
        yield data


def review(client, owner):
    try:
        seen = set()
        return correlate(*read_group(client, CLIENT, seen), *read_group(owner, OWNER, seen))
    except (OSError, ValueError):
        return Review('INVALID_INPUT')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('client', help='TL11 check3 directory')
    parser.add_argument('owner', help='independently retained current owner records')
    args = parser.parse_args()
    decision = review(args.client, args.owner)
    print(json.dumps(vars(decision), sort_keys=True))
    return tl11.CODES.get(decision.verdict, tl11.CODES['INCOMPLETE'])


if __name__ == '__main__':
    sys.exit(main())
