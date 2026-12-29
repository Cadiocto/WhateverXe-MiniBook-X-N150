#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Relink two host translation units, check positions and reject incomplete reports."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import adln as a


def refused(check, *args):
    try:
        check(*args)
    except ValueError:
        return
    raise AssertionError('changed report accepted')


def disassembly(path):
    report = a.probe(path)
    name = report['function']
    inputs = [a.Code(a.body(path,k), k) for k in (name,a.PREFLIGHT,a.PREPARE)]
    cases = 0
    for part in ('prefix','identity'):
        for label,addr in report[part].items():
            code = inputs[0] if part == 'prefix' else inputs[2] if label in ('owner','epoch') else inputs[1]
            i = code.ix[addr]
            row = code.rows[i]
            if label == 'reject':
                continue
            code.rows[i] = (addr,'missing','')
            if part == 'prefix':
                refused(a.prefix, inputs[0])
            else:
                refused(a.identity, *inputs[1:])
            code.rows[i] = row
            cases += 1
    return cases


def anchor(path, name):
    return int(a.unique((x.split()[0] for x in a.tool('nm','-S',path).splitlines()
                         if x.endswith(' T '+name)),name),16)


def relink(driver, eb):
    driver, eb = Path(driver).resolve(), Path(eb).resolve()
    src, sg = a.probe(driver), a.sg(eb)
    cases = disassembly(driver)
    with tempfile.TemporaryDirectory() as work:
        out = Path(work)/'pair.o'
        for pair in ((driver,eb),(eb,driver)):
            sp.run(['ld','-r','-o',out,*pair],check=True)
            result = a.probe(out)
            cases += disassembly(out)
            delta = anchor(out,a.PROBE)-anchor(driver,a.PROBE)
            for k in ('prefix','identity'):
                a.shift(src[k], result[k], delta)
                refused(a.shift,src[k],result[k],delta+1)
            sym = 'i915_gem_execbuffer2_ioctl'
            delta = anchor(out,sym)-anchor(eb,sym)
            a.shift(sg,a.sg(out),delta)
            refused(a.shift, sg, a.sg(out), delta+1)
            cases += 3
    print('Host, both link orders, rejected',cases,'incomplete traces or shifted sites. No hardware.')


if __name__ == '__main__':
    relink(*sys.argv[1:])
