#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Observe the relationship between the writable BOs in the no-op shim test."""
from pathlib import Path
import hashlib
import sys


def trace(src):
    if hashlib.sha256(src).hexdigest() != 'd64818ddbf5865e93a070d47cd394710328d10e89ae9df8dc63994449720a107':
        raise ValueError('unexpected Iris backend')
    text = src.decode().replace('#include "iris/iris_context.h"',
        '#include "iris/iris_context.h"\n#include "iris/iris_resource.h"')
    point = '   free(index_for_handle);'
    if text.count(point)!=1:
        raise ValueError('unexpected index release')
    return text.replace(point, Path(__file__).with_name('roles.inc').read_text() + point)


if __name__ == '__main__':
    sys.stdout.write(trace(Path(sys.argv[1]).read_bytes()))
