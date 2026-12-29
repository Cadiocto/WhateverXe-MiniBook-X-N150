# SPDX-License-Identifier: MIT
"""Read only the fixed illumos loader on a FAT16/32 ESP, without mounting it."""
from functools import lru_cache
import hashlib
import struct


def require(ok):
    if not ok:
        raise ValueError('unsupported loader volume')


def u16(b, offset):
    return struct.unpack_from('<H', b, offset)[0]


def u32(b, offset):
    return struct.unpack_from('<I', b, offset)[0]


def long_name(entries, short):
    # Reject ambiguous VFAT aliases, including an alternate long name
    # shadowing a different short name. The expected path is all ASCII.
    require(1 <= len(entries) <= 20)
    total = 0
    for byte in short:
        total = (((total >> 1) | ((total & 1) << 7)) + byte) & 255
    name = bytearray()
    for i, row in enumerate(reversed(entries), 1):
        require(row[0] == (i | (64 if i == len(entries) else 0)) and
                row[12] == 0 and row[13] == total and u16(row, 26) == 0)
        name.extend(row[1:11] + row[14:26] + row[28:32])
    text = name.decode('utf-16le')
    head, _, tail = text.partition('\0')
    require(0 < len(head) <= 255 and '\uffff' not in head and not tail.strip('\uffff'))
    return head.casefold()


def find_entry(data, short, directory, fat32):
    found = None
    long = []
    target = short[:8].rstrip()
    if short[8:].strip():
        target += b'.' + short[8:].rstrip()
    for offset in range(0, len(data), 32):
        row = data[offset:offset+32]
        if row[0] == 0:
            break
        if row[0] == 0xe5:
            require(not long)
            continue
        if row[11] == 15:
            require(len(long) < 20)
            long.append(row)
            continue
        selected = row[:11].upper() == short
        if long:
            name = long_name(long, row[:11])
            require(selected == (name == target.decode('ascii').lower()))
            long.clear()
        if selected:
            require(found is None and not row[11] & 0xc8 and
                    bool(row[11] & 16) == directory)
            hi = u16(row, 20)
            require((fat32 and hi < 4096) or hi == 0)
            found = (hi << 16 | u16(row, 26), u32(row, 28))
            require(not directory or not found[1])
    require(found is not None and not long)
    return found


def loader_digest(read, sector, start, length):
    """read(offset, count) takes disk-relative bytes. Reads are sector aligned."""
    require(sector in (512,4096) and start > 0 and length > 0)

    def get(lba, count=1):
        require(0 <= lba < lba+count <= length and count*sector <= 2**20)
        block = read((start+lba)*sector,count*sector)
        require(len(block) == count*sector)
        return block

    boot = get(0)
    require(boot[510:512] == b'\x55\xaa' and u16(boot,11) == sector)
    unit = boot[13]
    reserved = u16(boot,14)
    require(unit and not unit & (unit-1) and unit*sector <= 65536)
    require(reserved and boot[16] == 2)
    root_entries = u16(boot,17)
    small, large = u16(boot,19), u32(boot,32)
    require(bool(small) != bool(large) and (small or large) <= length)
    total = small or large
    table = u16(boot,22)
    fat32 = not table
    if fat32:
        require(not root_entries and not small and u32(boot,40) == 0)
        table = u32(boot,36)
    else:
        require(root_entries and root_entries*32 % sector == 0)
    root = reserved+2*table
    data = root+root_entries*32//sector
    clusters = (total-data)//unit
    width = 4 if fat32 else 2
    require(table and table*sector >= (clusters+2)*width)
    require((65525 <= clusters < 0x0ffffff0-1) if fat32 else (4085 <= clusters < 65525))
    used = set()
    limit = 0x0ffffff0 if fat32 else 0xfff0
    mask = 0x0fffffff if fat32 else 0xffff
    chunk = unit*sector

    @lru_cache(maxsize=32)
    def mirrored(entry):
        first = get(reserved+entry)
        require(first == get(reserved+table+entry))
        return first

    def chain(index, size=None):
        blocks = []
        # Directory contents are capped separately from the loader payload.
        expected = (size+chunk-1)//chunk if size is not None else None
        maximum = expected if size is not None else (1024*1024)//chunk
        while True:
            require(2 <= index < min(clusters+2,limit) and index not in used
                    and len(blocks) < maximum)
            used.add(index)
            entry, off = divmod(index*width,sector)
            first = mirrored(entry)
            blocks.append(get(data+(index-2)*unit,unit))
            index = int.from_bytes(first[off:off+width],'little') & mask
            if index >= limit+8:
                break
        require(expected is None or len(blocks) == expected)
        return b''.join(blocks)[:size]

    directory = chain(u32(boot,44)) if fat32 else get(root,data-root)
    for short in (b'EFI        ', b'ILLUMOS    '):
        entry, _ = find_entry(directory,short,True,fat32)
        directory = chain(entry)
    entry, size = find_entry(directory,b'LOADER64EFI',False,fat32)
    require(0 < size <= 16*1024*1024)
    return hashlib.sha256(chain(entry,size)).hexdigest()
