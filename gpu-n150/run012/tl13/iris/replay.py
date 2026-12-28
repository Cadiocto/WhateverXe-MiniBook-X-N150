#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reproduce the two private Iris requests. Refuse all but the pinned CPU runs."""
import base64
import hashlib
from pathlib import Path
import re
import runpy
import sys
import zipfile

decode = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tl12/iris/inventory.py"))["decode"]
pairs = (
    ("a4ec4286a3f0caf151ca32b95a39931e21058ec89aefd7e1978b74d14adecc6f",
     "ef6efbf921a82c177595c6003cc9d9cc2f385483cdc225c659b870422fe49057"),
    ("6a5f0271bea9ebf81a85a6a629b701cfc66768ca215fd99ab6e938cf351f2788",
     "18d21866c4d46f737d36005b61dba92768c45ebed5e3745567271bdaa54602fd"),
)
batch = "b084f3193824cbe9c894f10c660c336795b3df3417dbd5d943120a54ea8e978b"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def extract(path, expected):
    require(path.stat().st_size < 200000 and
            hashlib.sha256(path.read_bytes()).hexdigest() == expected[0], "artifact")
    with zipfile.ZipFile(path) as z:
        log = z.read("iris.log").decode()
    rec, = re.findall(r"^TL13_RECORD (\S+)$", log, re.M)
    raw = base64.b64decode(rec, validate=True)
    shape = decode(raw)
    require(shape["sha256"] == expected[1] and shape["pages"] == 725, "metadata")
    blobs = []
    for offset, chunk in re.findall(r"^TL13_BATCH (\d+) ([0-9a-f]+)$", log, re.M):
        if int(offset) == 0:
            blobs.append(bytearray())
        require(blobs and len(blobs[-1]) == int(offset), "continuity")
        blobs[-1].extend(bytes.fromhex(chunk))
    require(len(blobs) == 2 and all(len(b) == shape["batch_bytes"] and
            hashlib.sha256(b).hexdigest() == batch for b in blobs), "command bytes")
    print("NOOP", shape["sha256"], shape["pages"], "pages, writes",
          [o["index"] for o in shape["objects"] if o["writable"]])
    return raw + blobs[0]


if __name__ == "__main__":
    old, new, dest = map(Path, sys.argv[1:])
    a, b = [extract(z, expected) for z, expected in zip((old, new), pairs)]
    require(len(a) == len(b) and [(i, u, v) for i, (u, v) in enumerate(zip(a, b))
            if u != v] == [(164, 0xd8, 0xdc)], "unexpected change")
    (dest / "old").write_bytes(a)
    (dest / "new").write_bytes(b)
    print("NOOP byte 164 d8 -> dc. Four identical batches", batch)
