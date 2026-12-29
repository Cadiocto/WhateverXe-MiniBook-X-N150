#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only accounting of one Iris shim capture and a paired Gate export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import struct
import subprocess as sp
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
I915 = Path('usr/src/contrib/linux/drivers/gpu/drm/i915')
PCI = Path('usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c')
GATE = Path('usr/src/uts/i86pc')
PAGE = 4096
MASK = (1 << 48) - 1


def require(ok, message):
    if not ok:
        raise ValueError(message)


def measure(pair):
    tree = runpy.run_path(str(ROOT.parent/'ci/stage_pair.py'))['measure_export']
    pins = {k: v for k, _, v in (line.split() for line in
            (ROOT/'tl11/trees.txt').read_text().splitlines())}
    result = {}
    for label in ('A0', 'A1', 'gate'):
        path = pair/label
        if label == 'gate':
            header = Path('usr/src/common/pci/pci_strings.h')
            require(not any(p.is_symlink() for p in path.rglob('*')), 'link')
            require(sha256((path/header).read_bytes()).hexdigest() ==
                    '71887bf369eb7e25cc7630eaf7392da54e1a328cab7390753dbccdea6ba91a8b',
                    'Gate PCI strings')
            with tempfile.TemporaryDirectory() as work:
                tmp = Path(work)/'gate'
                shutil.copytree(path, tmp)
                (tmp/header).unlink()
                (tmp/header).parent.rmdir()
                (tmp/header).parent.parent.rmdir()
                result[label] = tree(tmp)[0]
        else:
            result[label] = tree(path)[0]
        require(result[label] == pins[label], 'different export '+label)
    return result


def gate_test(pair):
    gate = pair/'gate'
    bridge = []
    for label in ('A0', 'A1'):
        lk = (pair/label/PCI).read_text()
        sections = []
        for name in ('lkpi_npe_same_owner', 'lkpi_data_ready', 'lkpi_npe_bound',
                     'lkpi_npe_gem_current'):
            key = ('int' if name == 'lkpi_npe_gem_current' else 'static bool')+'\n'+name+'('
            require(lk.count(key) == 1, name)
            start = lk.index(key)
            sections.append(lk[start:lk.index('\n}', start)+2])
        sections.append((pair/label/I915/'i915n_binding.inc').read_text())
        bridge.append('\n'.join(sections))
    require(bridge[0] == bridge[1], 'A0/A1 changed visitor bodies')
    source = (gate/GATE/'io/immu_dvma.c').read_text()
    header = (gate/GATE/'sys/immu.h').read_text()
    attrs = ('IMMU_PAGESIZE', 'IMMU_CAP_MGAW', 'IMMU_CAP_SAGAW', 'IMMU_ECAP_GET_C',
             'PDTE_PADDR', 'PDTE_MASK_R', 'PDTE_MASK_W', 'PDTE_MASK_P')
    copied = []
    for name in attrs:
        line, = re.findall(r'^#define\s+' + name + r'\b.*$', header, re.M)
        copied.append(line)
    a = source.index('typedef struct immu_payload {')
    b = source.index('} immu_payload_t;', a) + len('} immu_payload_t;')
    copied.append(source[a:b])
    for name in ('immu_activated', 'immu_private_width', 'immu_payload_tree', 'i_ddi_npe_view_v1'):
        marker = ('int' if name == 'i_ddi_npe_view_v1' else 'static boolean_t')+'\n'+name+'('
        require(source.count(marker) == 1, name)
        begin = source.index(marker)
        copied.append(source[begin:source.index('\n}', begin)+2])
    require('d->dom_maptype = IMMU_MAPTYPE_XLATE;' in source and
            'vmem_create("npe-private",\n\t    (void *)(uintptr_t)0x200000, '
            '3 * IMMU_PAGESIZE, IMMU_PAGESIZE,' in source and
            'b->base = dvma_alloc(b->domain, &attr, 3, VM_NOSLEEP);' in source,
            'review changed private arena')
    rows = {}
    with tempfile.TemporaryDirectory() as work:
        out = Path(work)
        (out/'gate.inc').write_text('\n'.join(copied)+'\n')
        (out/'visitor.inc').write_text(bridge[0])
        for file in ('payload.c', 'visitor.h'):
            shutil.copyfile(HERE/file, out/file)
        for mode, flags in [('normal', []), ('debug', ['-DDEBUG'])]:
            sp.run(['gcc', '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                    '-no-pie', *flags, 'payload.c', '-o', 'test'], cwd=out, check=True)
            lines = sp.check_output(['./test'], cwd=out, text=True, timeout=30,
                                    env=dict(os.environ, ASAN_OPTIONS='detect_leaks=0')).splitlines()
            expected = []
            for i in (3, 4):
                expected.append(f'levels={i} target_revalidation=33 second_bind=1')
                expected.append(f'levels={i} leaves=3 slot_changes={i*1024} '
                                'pa_changes=3 stale=1 extent=1 detached=1')
            require(lines == expected, 'Gate CPU regression')
            rows[mode] = lines
    return rows


def sources(pair, reference):
    # Source landmarks are audited for BOTH paired inputs. No inference of
    # actual allocation or use from presence in these translation units.
    resources = {
        'PPGTT tables': ('gt/gen8_ppgtt.c', 'pd->pt.base = vm->alloc_pt_dma('),
        'PPGTT scratch': ('gt/gen8_ppgtt.c', 'err = gen8_init_scratch('),
        'GGTT scratch': ('gt/intel_ggtt.c', 'ggtt->vm.pte_encode(px_dma(ggtt->vm.scratch[0])'),
        'GT scratch': ('gt/intel_gt.c', 'err = intel_gt_init_scratch(gt,'),
        'context image': ('gt/intel_lrc.c', 'vma = __lrc_alloc_state(ce, engine);'),
        'Gen12 context WA, in image': ('gt/intel_lrc.c', 'ce->wa_bb_page = context_size / PAGE_SIZE;'),
        'ring': ('gt/intel_lrc.c', 'ring = intel_engine_create_ring('),
        'engine HWSP': ('gt/intel_engine_cs.c', 'err = init_status_page(engine);'),
        'timeline, may share HWSP': ('gt/intel_timeline.c', 'hwsp = hwsp_alloc(gt);'),
        'GuC CT, conditional only': ('gt/uc/intel_guc_ct.c', 'blob_size = 2 * CTB_DESC_SIZE +'),
    }
    out = {}
    for label in ('A0', 'A1'):
        drv = pair/label/I915
        require((drv/'i915n_iris_ref.inc').read_text() == reference, 'reference '+label)
        bind = (drv/'i915n_binding.inc').read_text()
        lk = (pair/label/PCI).read_text()
        require(all(s in bind for s in (
            'sg_dma_address(sg) != 0x200000ULL + 4096 * i',
            'dma != 0x200000 || bytes != 12288',
            'lkpi_npe_gem_current(', 'c->bound_ctx == c->ctx',
            'c->bound_file == c->file', 'c->bound_owner == c->owner')),
            'target binding '+label)
        require('i_ddi_npe_view_v1(s->pending.dip, s->owner, s->gen, s, s->bus,' in lk and
                'lp->lp_busy_thread != curthread || lp->lp_cmd_thread != curthread' in lk,
                'current visitor '+label)
        for name, (path, text) in resources.items():
            lines = (drv/path).read_text().splitlines()
            number, = [i for i, line in enumerate(lines, 1) if text in line]
            row = dict(source=path, line=number, live_pages=None)
            require(out.setdefault(name, row) == row, 'A0/A1 mismatch '+name)
    return out


def account(raw, blocks, log):
    meta = runpy.run_path(str(ROOT/'tl12/iris/inventory.py'))
    packet = meta['decode'](raw)
    header = meta['HEADER']
    obj = meta['OBJ']
    target, _, count, _, used, _, _, _, _, _, ctx, _, signal, _ = header.unpack_from(raw)
    require(packet['pages'] == 725 and count == 9 and used == 768, 'run 6 layout')
    pages = set()
    rows = []
    for row in packet['objects']:
        i = row['index']
        handle, _, _, _, va, flags, _, _ = obj.unpack_from(raw, header.size + i*obj.size)
        start = va & MASK
        end = start + PAGE * row['pages']
        pages.update(range(start, end, PAGE))
        rows.append(dict(index=i, shim_handle=handle, flags=hex(flags),
                         gva48=hex(start), exclusive_end=hex(end), pages=row['pages'],
                         write_flag=row['writable'], role=[], windows=[],
                         gate_contract_pages=0, live_dma_evidence_pages=0))
    require(len(pages) == packet['pages'], 'overlapping GVA')
    target_row, = [r for r in rows if r['shim_handle'] == target]
    require(target_row['pages'] == 3 and target_row['write_flag'], 'SSBO target shape')
    target_row['gate_contract_pages'] = 3

    def window(name, address, size, write, captured=None):
        hit, = [r for r in rows if int(r['gva48'], 16) <= address and
                address + size <= int(r['exclusive_end'], 16)]
        offset = address - int(hit['gva48'], 16)
        require(write == hit['write_flag'] and size > 0, 'direction '+name)
        if captured is not None:
            require((hit['index'], offset) == captured[:2] and
                    size <= len(captured[2]), 'capture mismatch '+name)
        if name not in hit['role']:
            hit['role'].append(name)
        hit['windows'].append(dict(offset=offset, bytes=size))
        return hit

    batch, curbe, desc, eu, table, surface = blocks
    b = batch[2]

    def word(data, i):
        return struct.unpack_from('<I', data, i)[0]

    def addr(data, i):
        return struct.unpack_from('<Q', data, i)[0] & MASK

    window('batch', int(rows[0]['gva48'], 16), used, False, batch)
    dynamic = addr(b, 112) & -PAGE
    window('CURBE', dynamic + word(b, 576), word(b, 572), False, curbe)
    window('descriptor', dynamic + word(b, 592), word(b, 588), False, desc)
    window('SIMD8', (addr(b, 128) & -PAGE) + addr(desc[2], 0), 112, False, eu)
    window('bindings', (addr(b, 340) & -PAGE) + ((word(desc[2], 16) & 0xffe0) << 3),
           32, False, table)
    window('surface', (addr(b, 104) & -PAGE) + word(table[2], 0), 64, False, surface)
    base = addr(surface[2], 32)
    store = base + word(eu[2], 12)
    require(base == int(target_row['gva48'], 16) + PAGE and
            store == base + 2044 and window('SSBO XOR', store, 4, True) is target_row,
            'target word')
    for n in (72, 208, 412, 460, 744):
        fine = n == 744
        row = window('fine fence' if fine else 'WA', addr(b, n), 8, True)
        require(row['pages'] == 1 and row['windows'][-1]['offset'] == (0 if fine else 128),
                'service writes')
    ro = re.findall(r'^TL13_RO (\d+) (\d+) ([0-9a-f]{64})$', log, re.M)
    require([(int(i), int(size)) for i, size, _ in ro] ==
            [(r['index'], r['pages']*PAGE) for r in rows[1:] if not r['write_flag']],
            'read-only extents')
    for i, _, digest in ro:
        row = rows[int(i)]
        row['shim_sha256'] = digest
        if not row['role']:
            require(row['pages'] == 512 and digest == sha256(bytes(512*PAGE)).hexdigest(),
                    'unattributed resource')
            row['role'].append('zero digest, use unknown')
    require(all(r['role'] for r in rows), 'missing role')
    prefixes = [len({p >> n for p in pages}) for n in (21, 30, 39, 48)]
    require(prefixes == [6, 5, 2, 1], '4 KiB projection')
    writable = sum(r['pages'] for r in rows if r['write_flag'])
    contracted = sum(r['gate_contract_pages'] for r in rows)
    require((writable, contracted) == (5, 3), 'totals')
    return dict(raw_sha256=packet['sha256'], shim_context=ctx, shim_signal=signal,
                gva_pages=len(pages), write_flag_pages=writable, objects=rows,
                projected_4KiB_four_level_tables=dict(zip(('PT','PD','PDPT','PML4'), prefixes)),
                contract_iova='[0x200000,0x203000)', contract_pages=contracted,
                uncovered_gva_pages=len(pages)-contracted,
                live_dma_evidence_pages=sum(r['live_dma_evidence_pages'] for r in rows))


def generate(pair, artifact, roles=None):
    ids = measure(pair)
    ref = runpy.run_path(str(ROOT/'tl13/iris/reference.py'))
    raw, blocks, _ = ref['read'](artifact)
    with zipfile.ZipFile(artifact) as z:
        log = z.read('iris.log').decode()
    result = dict(state='HOLD', hardware='UNOBSERVED', paired=ids, iris_run=52354138282,
                  artifact_sha256=sha256(artifact.read_bytes()).hexdigest(),
                  scope='CPU shim virtual ranges and static paired contracts only. '
                        'No proof of domain attachment, actual GEM identities or hardware mappings.',
                  iris=account(raw, blocks, log),
                  external=sources(pair, ref['generate'](blocks)),
                  synthetic_gate_tests=gate_test(pair))
    if roles is not None:
        verify = runpy.run_path(str(ROOT/'tl13/iris/compare7.py'))['verify']
        proof = verify(artifact, roles)
        entry, = proof['objects']
        iris = result['iris']
        row = iris['objects'][entry['index']]
        require(proof['record'] == iris['raw_sha256'] and
                proof['context'] == iris['shim_context'] and
                proof['dispatch_pages'] == iris['gva_pages'] and
                row['role'] == ['zero digest, use unknown'] and
                row['shim_handle'] == entry['handle'] and not row['write_flag'] and
                all(row[k] == entry[k] for k in ('index','flags','gva48','pages')),
                'aux-map attribution mismatch')
        row['role'] = ['Iris aux-map (CPU shim only)']
        result['attribution'] = dict(proof, run=52460657649,
                                      sha256=sha256(roles.read_bytes()).hexdigest())
    return (json.dumps(result, indent=2, sort_keys=True)+'\n').encode()


if __name__ == '__main__':
    sys.stdout.buffer.write(generate(*map(Path, sys.argv[1:])))
