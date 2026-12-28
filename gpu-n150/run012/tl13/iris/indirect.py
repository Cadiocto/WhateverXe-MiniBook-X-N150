#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fixed Gen12 reference from the private CPU shim. No addresses from a real GPU."""
import json
from hashlib import sha256
from pathlib import Path
import re
import runpy
from struct import unpack_from
import sys

mod = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tl12/iris/inventory.py"))


def require(test, label):
    if not test:
        raise ValueError(label)


def digest(blob):
    return sha256(blob).hexdigest()


def inspect(raw, batch, state):
    # The offsets below are from exactly this Gen12 command stream, not a
    # general command parser. Mesa b69adc2a src/intel/genxml/gen{80,110,120}.xml.
    require(digest(batch) == "b084f3193824cbe9c894f10c660c336795b3df3417dbd5d943120a54ea8e978b",
            "different batch")
    inv = mod["decode"](raw)
    require(inv["batch_bytes"] == len(batch), "extent")
    start = mod["HEADER"].size
    obj = mod["OBJ"]
    pos, source, target = 0, [], None
    for o in inv["objects"]:
        i = o["index"]
        base = obj.unpack_from(raw, start + i * obj.size)[4] & ((1 << 48)-1)
        if o["role"] == "target":
            target = base
        if not i or o["writable"]:
            continue
        size = o["pages"] * 4096
        block = state[pos:pos+size]
        require(len(block) == size, "short resource")
        source.append((i, base, block))
        print("TL13_RO", i, size, digest(block))
        pos += size
    require(target is not None and pos == len(state) <= 8 << 20, "state extent")

    def get(label, addr, n):
        found = [(i, addr-b, data[addr-b:addr-b+n]) for i, b, data in source
                 if b <= addr and addr+n <= b+len(data)]
        require(len(found) == 1, label + " not in one read-only object")
        i, off, data = found[0]
        print("TL13_STATE", label, i, off, n, digest(data), data.hex())
        return data

    def base(at):
        return unpack_from("<Q", batch, at)[0] & ~4095

    dynamic = base(88 + 6*4)
    instruction = base(88 + 10*4)
    surface = base(88 + 4*4)
    pool = base(336 + 4)
    curbe_len, curbe_off = unpack_from("<II", batch, 572)
    desc_len, desc_off = unpack_from("<II", batch, 588)
    require(curbe_len == 64 and desc_len == 32, "descriptor format")
    get("curbe", dynamic + curbe_off, curbe_len)
    desc = get("descriptor", dynamic + desc_off, desc_len)
    ksp = unpack_from("<Q", desc)[0] & ((1 << 48)-64)
    binding = unpack_from("<I", desc, 16)[0]
    get("program-window", instruction + ksp, 512)
    # A zero prefetch count does not imply an empty table.
    table = get("bindings", pool + ((binding & 0xffe0) << 3), 32)
    result = []
    for slot, pointer in enumerate(unpack_from("<8I", table)):
        if not pointer:
            continue
        require(not pointer % 64, "surface alignment")
        data = get("surface-" + str(slot), surface + pointer, 64)
        dw = unpack_from("<16I", data)
        address = unpack_from("<Q", data, 32)[0] & ((1 << 48)-1)
        if address == target + 4096:
            # Gen12 SURFTYPE_BUFFER, raw byte addressing. 7+14+10 size bits.
            require(dw[0] >> 29 == 4 and (dw[0] >> 18) & 1023 == 511, "raw surface")
            require((dw[3] & 0x3ffff) == 0, "byte pitch")
            extent = (dw[2] & 127) | ((dw[2] >> 16 & 16383) << 7) | ((dw[3] >> 21) << 21)
            require(extent + 1 == 4096, "range")
            result.append(slot)
    print("TL13_TARGET_SLOTS", json.dumps(result))
    require(len(result) == 1, "unique target slot")
    return result[0]


if __name__ == "__main__":
    raw, log, state = map(Path, sys.argv[1:])
    chunks = re.findall(r"^TL13_BATCH (\d+) ([0-9a-f]+)$", log.read_text(), re.M)
    batch = bytearray()
    for off, data in chunks:
        require(int(off) == len(batch), "batch continuity")
        batch.extend(bytes.fromhex(data))
    inspect(raw.read_bytes(), batch, state.read_bytes())
