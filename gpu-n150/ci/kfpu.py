"""Classify every flagged instruction against the pinned, masked WC copy paths.

No blanket x86 SIMD permission. Require original CPUID masking, the only
unaligned caller's guard, a local function span and both KFPU relocations.
"""
from pathlib import Path
import re

PINS={
 'usr/src/uts/common/io/linuxkpi/src/lkpi_cpu.c':'1080ca1a8d3f3432882a6ba26ebda1d14736b113e068e60e4f5d4fb79e3778d7',
 'usr/src/uts/common/io/linuxkpi/include/asm/cpu_device_id.h':'cc60ce905bc1d108d202fec0204c4c1c318768db5b3325d83ba2a3aecb85817a',
 'usr/src/contrib/linux/drivers/gpu/drm/drm_cache.c':'510ffa7f075630669f8c011b486c6a3683881dbd10aa6f0e502de9821681d337',
 'usr/src/contrib/linux/drivers/gpu/drm/i915/i915_memcpy.c':'4c370fc7c0f9270c06b4062e65312dafe402e1bd8d50b81c70b24be3923e0d3a',
 'usr/src/contrib/linux/drivers/gpu/drm/i915/i915_cmd_parser.c':'4b4266d37092edadeeeff8677f28603b56a933801aa85dd635e8ef5752368c06'
}


def classify(e,name,flagged):
    if not flagged:
        return []
    variants={'drm_helpers':'a','headless':'au','display':'au'}.get(name,'')
    if len(flagged)!=10*len(variants):
        return None
    files=dict(line.split('  ',1)[::-1] for line in (e/'original.sha256').read_text().splitlines())
    if not PINS.items()<=files.items():
        return None
    nm=(e/name/'nm.txt').read_text().splitlines()
    rel=(e/name/'elfdump-r.txt').read_text().splitlines()
    intervals=[]
    for suffix in variants:
        sym='__memcpy_ntdq'+suffix
        candidates=[[s.strip() for s in line.split('|')] for line in nm if line.strip().endswith('|'+sym)]
        if len(candidates)!=1:
            return None
        row=candidates[0]
        if row[3:5]!=['FUNC','LOCL']:
            return None
        base,size=int(row[1]),int(row[2])
        marks=[]
        for line in rel:
            cols=line.split()
            if len(cols)==5 and cols[0]=='R_AMD64_PC32' and cols[3]=='.rela.text' and base<=int(cols[1],16)<base+size:
                marks.append((int(cols[1],16),cols[4]))
        marks.sort()
        if [m[1] for m in marks]!=['lkpi_kernel_fpu_begin','lkpi_kernel_fpu_end']:
            return None
        begin,end=marks[0][0],marks[1][0]
        block=[]
        for line in flagged:
            offset,ops=line.split(':',1)
            if begin+4<=int(offset,16)<end-1:
                fields=ops.split()
                if len(fields)!=2 or not re.search(r'%xmm[0-3]\b',fields[1]):
                    return None
                block.append(fields[0])
        store='movaps' if suffix=='a' else 'movups'
        if block!=['movntdqa']*4+[store]*4+['movntdqa',store]:
            return None
        intervals.append(dict(function=sym,start=hex(base),size=size,begin_reloc=hex(begin),
                              end_reloc=hex(end),masked_feature='CPUID.01H:ECX[19]',instructions=block))
    return intervals
