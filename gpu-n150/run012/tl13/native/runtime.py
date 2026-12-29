#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Inspect i915_driver.o and host partial links. No guest or GPU execution."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import adln as a
from adln import rv, require

RUNTIME='i915n_adln_runtime'
IP='intel_device_info_runtime_init_early'
STEP='intel_step_init'


def points(front,runtime):
    entry=front.direct(RUNTIME)
    front.fixed(entry)
    require(front.direct(a.PREPARE)<a.unique(front.external(a.EPOCH),'epoch')<entry,
            'preflight order')
    def target(symbol):
        ix=a.unique(runtime.external(symbol),symbol)
        return runtime.point(ix)
    ip,step,again=map(target,(IP,STEP,a.EPOCH))
    require(ip<step<again,'runtime order')
    require(sum(op in ('call','callq') for _,op,_ in runtime.rows)==3,
            'unexpected runtime callee')
    return dict(runtime=front.point(entry),ip=ip,step=step,epoch=again)


def trace(path):
    probe=a.probe(path)
    f=a.Code(a.body(path,a.PREFLIGHT),a.PREFLIGHT)
    r=a.Code(a.body(path,RUNTIME),RUNTIME)
    found=points(f,r)
    for symbol in (IP,STEP,a.EPOCH):
        other=a.Code(r.dump.replace(symbol+'-0x4','missing-0x4'),RUNTIME)
        try:
            points(f,other)
        except ValueError:
            continue
        raise ValueError('accepted missing '+symbol)
    return dict(probe=probe,sites=found,sha256=rv.file_digest(path))


def inspect(root):
    result={}
    for profile in rv.PROFILES:
        for label in rv.LABELS:
            base=root/profile/label
            for mode in ('headless','display'):
                obj=base/mode/'contrib/linux/drivers/gpu/drm/i915/i915_driver.o'
                final=base/(mode+'.host.o')
                key='/'.join((profile,label,mode))
                if mode!='headless' or profile!='paired':
                    for path in (obj,final):
                        require(RUNTIME not in a.tool('nm','-S',path),'unexpected runtime')
                    result[key]=dict(sha256=rv.file_digest(final),private_runtime=False)
                    continue
                before,after=trace(obj),trace(final)
                delta=after['sites']['runtime']-before['sites']['runtime']
                a.shift(before['sites'],after['sites'],delta)
                for k in ('identity','prefix'):
                    a.shift(before['probe'][k],after['probe'][k],delta)
                result[key]=dict(input=before,partial=after,offset=delta,private_runtime=True)
    return dict(scope='Linux GCC and partial ld -r only. No native ELF or hardware confirmation.',
                modules=result,hardware='NOT_TESTED',state='HOLD')


if __name__=='__main__':
    print(rv.encode(inspect(Path(sys.argv[1]))).decode(),end='')
