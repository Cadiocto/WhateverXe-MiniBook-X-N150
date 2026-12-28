#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Observe the relationship between the writable BOs in the no-op shim test."""
from pathlib import Path
import hashlib
import sys


def trace(src):
    if hashlib.sha256(src).hexdigest() != '4f25600b38dd375cff9a7833a4efaec1d53911757df336f8f3589733a2d58e15':
        raise ValueError('unexpected Iris backend')
    text = src.decode().replace('#include "iris/iris_context.h"',
        '#include "iris/iris_context.h"\n#include "iris/iris_resource.h"')
    point = '   free(index_for_handle);'
    if text.count(point)!=1:
        raise ValueError('unexpected index release')
    return text.replace(point, Path(__file__).with_name('roles.inc').read_text() + point)


if __name__ == '__main__':
    sys.stdout.write(trace(Path(sys.argv[1]).read_bytes()))
