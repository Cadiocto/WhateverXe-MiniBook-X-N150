# SPDX-License-Identifier: MIT
"""Optional CPU-side correlation. No device access. Never qualifies hardware."""
import re
import struct

GOOD = b'primary=14 provider=0 cleanup=0 complete=1\n'


def correlate(review, summary, frames, words, status, receipt, current_id, generation):
    """Compare TL11 capture to independent TL12 owner evidence.

    review is the project's check3_result module. current_id (32 lowercase hex
    characters in TL11 summary order) and generation are taken independently
    from the active trusted owner. They must not be inferred from this bundle.
    receipt must be the owner's 240-byte record, not another client export.
    A matched record is still only REVIEW_ONLY. No authority is granted here.
    """
    if not (isinstance(current_id, str) and re.fullmatch('[a-f0-9]{32}', current_id)
            and int(current_id, 16) and type(generation) is int and 0 < generation < 1 << 64):
        return 'NO_ANCHOR'
    if any(type(x) is not bytes for x in (summary, frames, words, status, receipt)):
        return 'INCOMPLETE'
    if len(summary) > 1024 or len(receipt) != 240 or status != GOOD:
        return 'INCOMPLETE'
    result = review.classify(summary, frames, words)
    if result != 'REVIEW_ONLY':
        return 'REFUSED' if result == 'REFUSED' else 'INCOMPLETE'
    # ABI v1. The session retains RETIRED and appends STOP. The client
    # publishes that same record as END. Compare all remaining bytes.
    end = frames[-224:]
    if struct.unpack_from('<I', end, 8)[0] != 5:
        return 'INCOMPLETE'
    if receipt[224:] != bytes(16):
        return 'OWNER_ERROR'
    if receipt[:224] != end[:8] + struct.pack('<I', 4) + end[12:]:
        return 'UNPAIRED'
    ids = ''.join(f'{v:08x}' for v in struct.unpack_from('<4I', receipt, 16))
    if ids != current_id or struct.unpack_from('<Q', receipt, 56)[0] != generation:
        return 'WRONG_SESSION'
    return 'REVIEW_ONLY'
