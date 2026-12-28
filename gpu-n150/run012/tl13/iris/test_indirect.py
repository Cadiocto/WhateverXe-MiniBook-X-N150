# SPDX-License-Identifier: MIT
"""Fixture for the Gen12 reachability decoder, using the public CPU #5 topology."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import runpy
from struct import pack_into
import sys
inspect = runpy.run_path(str(Path(__file__).with_name("indirect.py")))["inspect"]
frame = Path(sys.argv[1]).read_bytes()
raw, batch = frame[:-768], frame[-768:]
data = bytearray((128+16+16+16+512)*4096)
# Read-only BOs 2,4,5,6,7. Gen12 binding offset bits 18:8.
dynamic = (128+16+16)*4096
surface = 128*4096
pack_into("<Q", data, dynamic+128, 0xfffef000)
pack_into("<I", data, dynamic+144, 0x21)
pack_into("<I", data, 256, 0xff7ef000)
pack_into("<IIII", data, surface, (4 << 29) | (511 << 18), 0, (31 << 16) | 127, 0)
pack_into("<Q", data, surface+32, 0xfffffffeffd98000)
with redirect_stdout(io.StringIO()):
    assert inspect(raw, batch, data) == 0
    for where in (dynamic+130, dynamic+144, 256, surface+3, surface+8, surface+12, surface+32):
        data[where] ^= 1 if where != dynamic+144 else 32
        try:
            inspect(raw, batch, data)
        except ValueError:
            pass
        else:
            raise AssertionError(where)
        data[where] ^= 1 if where != dynamic+144 else 32
print("Indirect fixture only. One reference and seven rejected changes.")
