"""Cross-check every accepted and rejected transition against the RUN005 model."""
from itertools import permutations, product
from pathlib import Path
import hashlib
import subprocess as sp
import sys
import tempfile

from qualify import compile_c, require, HERE
sys.path.insert(0,str(HERE.parent/'run004'))
from safety import Device, Refused, PAGE, Cookie, Span
from test_safety import user, certify, screen, regions

STAGES = [(phase,i) for i in range(3) for phase in ('pin','map','sync')]
FAULTS = dict(zip('0123456789A',['allocation',*STAGES,'publish']))
VA = Span('ppgtt',1<<44,3*PAGE)


def reference(trace):
    d = Device(1,screen,regions,'verified')
    p, q = user(d,11), user(d,22)
    bo = old = m = fence = prev = None
    seg = ()
    for op in trace:
        actor = q if op in 'WJL' else p
        handle = old if op in 'bjl' else bo
        before = len(d.audit)
        ok = 1
        try:
            if op == 'M':
                items = tuple(Cookie(1,d.generation,Span('iova',(1<<34)+i*2*PAGE,PAGE),
                                     Span('pa',(1<<35)+i*3*PAGE,PAGE)) for i in range(3))
                m = certify(d,*items)
                seg = items
            elif op == 'X':
                d.cancel_map(m)
            elif op in 'CUP' or op in FAULTS:
                bo = d.create(p,1,m,seg,3*PAGE,zeroed=True,fault=FAULTS.get(op),
                              source={'U':'userptr','P':'prime'}.get(op,'gem'))
            elif op in 'BWb':
                d.bind(actor,handle,VA,synced=True)
            elif op == 'D':
                d.unbind(p,bo,VA,invalidate=True)
            elif op in 'SJjQ':
                prev, fence = fence, d.submit(actor,handle,VA,fault='queue' if op=='Q' else None)
            elif op in 'FEf':
                d.complete(prev if op=='f' else fence,error=op=='E')
            elif op in 'HLl':
                d.close(actor,handle)
                old = bo
            elif op in 'Ii':
                d.reap(invalidated=op=='I')
            elif op == 'T':
                d.timeout()
            elif op in 'Rrv':
                d.recover(op!='r',op!='v')
                old = bo
            else:
                raise ValueError(op)
        except Refused:
            ok = 0
        order = 0
        if len(d.audit)!=before:
            kind, rolled = d.audit[-1]
            require(kind=='rollback','unexpected audit')
            for item in rolled:
                order = 10*order + STAGES.index(item)+1
        closing = int(bool(d.objects) and d.objects[bo]['closing'])
        require(len(d.slots)==len(d.objects) and len(d.rights)==len(d.objects)-closing,
                'slot lifetime')
        yield (ok,len(d.maps),len(d.objects),closing,len(d.vmas),len(d.fences),
               int(d.quarantined),d.generation,order)


def traces():
    # Delayed completion, duplicate close, new reservation before old tombstone
    # is collected, repeated slot/address, stale owner and completion tokens.
    yield 'MUP0123456789AXMCWJLBQSHIiFFIMCbjlBSfFHII'
    yield 'MCBSFrvHSIRHIMCBSDHFEI'
    yield 'MCBSETirvRMIXMCBSfFHIMX'
    yield 'MCBSTHFMrvRMIXMCBSFHI'
    for suffix in permutations('SHFI'):
        yield 'MCB'+''.join(suffix)+'FIHIMCBSfFHI'
    for start in ('','M','MC','MCB','MCBS','MCBSH','MCBSE','MCBSHI','MCBSTRM'):
        for op in 'MXUPCABWbDSJjQFEfHLlIiTRrv':
            yield start+op+'FHIMCBSfFHI'
    for a,b in product('MXCBDSFHEITR',repeat=2):
        yield 'MCBS'+a+b+'HFrvRIMCbBSljFHI'
    ops = 'MCBSFHIMCBTIRXbjlWJLfiDrQvEUP0123456789A'
    for i in range(200):
        # A fixed byte stream gives identical input on all guest Python versions.
        yield 'MCB'+''.join(ops[b%len(ops)] for b in hashlib.shake_256(str(i).encode()).digest(64))


def check(sanitize):
    series = list(traces())
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work)/'lifetime'
        compile_c('lifetime.c',exe,sanitize)
        data = sp.check_output([exe],input=('\n'.join(series)+'\n').encode())
    rows = iter(data.splitlines())
    accepted = denied = 0
    faults = set()
    for trace in series:
        for i,expected in enumerate(reference(trace)):
            actual = tuple(map(int,next(rows).split()))
            require(actual==expected, (trace[:i+1],actual,expected))
            if actual[0]:
                accepted += 1
            else:
                denied += 1
            if actual[-1]:
                faults.add(actual[-1])
    require(next(rows,None) is None and len(faults)==9, 'row count or rollback')
    print('lifetime traces=%d steps=%d accepted=%d denied=%d undo_orders=%d sha256=%s' %
          (len(series),accepted+denied,accepted,denied,len(faults),hashlib.sha256(data).hexdigest()))


if __name__ == '__main__':
    check('--sanitize' in sys.argv)
