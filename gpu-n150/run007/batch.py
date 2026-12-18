"""Serialized synthetic multi-BO staging over the existing protected model."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run004'))
from safety import Translation, Refused, Span, need


def prepare(device, actor, rows, *, fault=None):
    """Own only this attempt's handles. Reaping requires separate TLB evidence."""
    need(type(rows) is tuple and 0 < len(rows) <= 16, 'batch length')
    owned = []
    try:
        for i, row in enumerate(rows):
            need(type(row) is tuple and len(row)==3, 'batch row')
            slot, proof, va = row
            need(type(proof) is Translation and type(va) is Span and
                 va.domain=='ppgtt', 'synthetic input')
            injection = fault[1] if fault and fault[0]==i else None
            reservation = device.certify(proof)
            try:
                bo = device.create(actor, slot, reservation, proof.segments, va.length,
                                   zeroed=True, fault=injection)
            except Refused:
                device.cancel_map(reservation)
                raise
            owned.append(bo)
            device.bind(actor, bo, va, synced=proof.in_sync, fault=injection)
    except Refused:
        for bo in reversed(owned):
            device.close(actor, bo)
        raise
    return tuple(owned)
