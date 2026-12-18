"""Finite SeqCst model. Actors use generation labels, not addresses or pointers."""
from collections import Counter, deque
from hashlib import sha256
from pathlib import Path
import sys

PINS = {
    'drm-core/src/published.rs':'e6fba40d9ef4ca2734993a0a17bb6745037faba499dd1eecfccbf0d940e23fe7',
    'drm_core/src/ffi/device.rs':'601ec3a37c3c2183e6821a6456c2056f0827d6a10328440efbfb2910d5f9becf',
    'drm_core/src/devcore.rs':'f24a4bd95e5ec35a50d3ae8f76a384330b93d176b4fae0f54d7d457e4496613b',
    'drm_core/src/table.rs':'7c71dd288f9e5147f3171b0f8156fd97d2068cb6ba0d276a02699dc7bcee97fa'
}


def sources(port):
    for name,pin in PINS.items():
        raw = (port/'usr/src/uts/common/io/drm'/name).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError('source drift '+name)
        print(name,pin)


def explore(mode='checked'):
    # epoch, stage, winning remover, reader phases. Two callers race to
    # start each removal. A losing writer has no effect and returns busy.
    # Reader tuples are (phase, generation sampled by that transition).
    state = (1,'live',0,('new',0),('new',0))
    todo = deque([state])
    seen = {state:()}
    stats = Counter()
    failures = {}
    while todo:
        s = todo.popleft()
        epoch,stage,owner,*readers = s
        current = epoch if stage == 'live' else 0
        count = sum(x[0] in ('counted','held','miss') for x in readers)
        if any(p == 'held' and (g != epoch or stage == 'retired') for p,g in readers):
            failures.setdefault('retired_guard',seen[s])
            continue

        def step(action, dest):
            stats[action] += 1
            if dest not in seen:
                seen[dest] = seen[s]+(action,)
                todo.append(dest)

        if stage == 'live':
            for n in (1,2):
                step('clear'+str(n),(epoch,'drain',n,*readers))
        if stage == 'drain':
            # A second remover cannot claim the same epoch.
            stats['busy'+str(3-owner)] += 1
            # A reduced 1-bit counter makes wrapping reachable with two
            # users. The checked variant instead rejects the second user.
            if count == 0 or (mode == 'wrap' and count % 2 == 0):
                step('finish'+str(owner),(epoch,'retired',owner,*readers))
        if stage == 'retired' and epoch == 1:
            step('republish',(2,'live',0,*readers))

        for i,(phase,sampled) in enumerate(readers):
            if phase == 'done':
                continue
            if phase == 'new':
                new = ('pre',current) if current else ('done',0)
            elif phase == 'pre':
                if mode == 'saturate' and count == 1:
                    stats['overflow_refused'] += 1
                    new = ('done',0)
                else:
                    new = ('counted',sampled)
            elif phase == 'counted':
                selected = sampled if mode == 'lost_recheck' else current
                if selected and selected != sampled:
                    stats['cross_epoch'] += 1
                    if mode == 'epoch_bound':
                        selected = 0
                        stats['old_request_refused'] += 1
                new = ('held',selected) if selected else ('miss',0)
            else:
                new = ('done',0)
            changed = list(readers)
            changed[i] = new
            step('r'+str(i)+'.'+new[0],(epoch,stage,owner,*changed))
    return dict(states=len(seen),transitions=sum(v for k,v in stats.items()
                if k.startswith(('clear','finish','republish','r0.','r1.'))),
                cross_epoch=stats['cross_epoch'],old_request_refused=stats['old_request_refused'],
                overflow_refused=stats['overflow_refused'],busy=(stats['busy1'],stats['busy2']),
                failures=failures)


def competing_writers():
    """Each remover starts with authority for epoch 1 only. A stale
    request must never consume the next publication, even after a drain."""
    from itertools import permutations
    totals = Counter()
    for order in permutations(('remove1','remove2','finish','republish')):
        if order.index('finish') < min(order.index('remove1'),order.index('remove2')):
            continue
        if order.index('republish') < order.index('finish'):
            continue
        for checked in [False,True]:
            generation,owner = 1,None
            retired = []
            for op in order:
                if op.startswith('remove'):
                    if checked and (generation != 1 or owner):
                        totals['busy' if owner else 'stale'] += 1
                        continue
                    if generation:
                        owner = op
                        retired.append(generation)
                        generation = 0
                elif op == 'finish':
                    owner = None
                else:
                    generation = 2
            if checked:
                if retired != [1] or generation != 2:
                    raise ValueError('writer serialization')
                totals['guarded'] += 1
            elif 2 in retired:
                totals['stale_removal_without_epoch'] += 1
    if not all(totals[k] for k in ('busy','stale','stale_removal_without_epoch')):
        raise ValueError('writer schedules')
    return dict(totals)


def writer_allowed(irq, holds_guard, exclusive):
    return irq is False and holds_guard is False and exclusive is True


def verify():
    for mode in ('checked','epoch_bound','lost_recheck','wrap','saturate'):
        result = explore(mode)
        bad = mode in ('lost_recheck','wrap')
        if bad != bool(result['failures']) or not all(result['busy']):
            raise ValueError((mode,result))
        if mode == 'checked' and not result['cross_epoch']:
            raise ValueError('missing republish case')
        if mode == 'epoch_bound' and not 0 < result['old_request_refused'] == result['cross_epoch']:
            raise ValueError('old request')
        if mode == 'saturate' and not result['overflow_refused']:
            raise ValueError('missing saturation')
        print(mode,result)
    print('competing writers',competing_writers())
    for irq in (True,False,None):
        for guard in (True,False,None):
            for exclusive in (True,False,None):
                if writer_allowed(irq,guard,exclusive) != ((irq,guard,exclusive)==(False,False,True)):
                    raise ValueError('writer context')
    print('writer policy: 1 admitted, 26 refused, offline contract only')


if __name__ == '__main__':
    if len(sys.argv)>1:
        sources(Path(sys.argv[1]))
    verify()
