# SPDX-License-Identifier: MIT
"""TL13. One persistent OVMF store and two independent stock disk copies."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess as sp
import sys
import uuid

RUN = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RUN/'tl12'/'return'), str(RUN/'tl11'/'package')]
import check_control as old
import return_review as receipt

require = old.require
STORE = uuid.UUID('aaf32c78-947b-439a-a180-2e144ec37792').bytes_le
GLOBAL = uuid.UUID('8be4df61-93ca-11d2-aa0d-00e098032b8c').bytes_le
STATUS = 'OVMF_PERSISTENT_EFI_FROZEN_STOCK'
CODE = '/usr/share/OVMF/OVMF_CODE_4M.fd'


def boot_route(flash):
    """Decode only active EFI_GLOBAL_VARIABLE BootOrder/Boot####/BootNext."""
    require(flash[40:44] == b'_FVH', 'firmware volume')
    pos = struct.unpack_from('<H', flash, 48)[0]
    guid, size, fmt, health = struct.unpack_from('<16sIBB', flash, pos)
    end = pos+size
    require(guid == STORE and fmt == 90 and health == 254 and 28 <= size
            and end <= len(flash), 'OVMF authenticated variable store')
    pos += 28
    active = {}
    while pos < end:
        if flash[pos:pos+2] == b'\xff\xff':
            require(flash[pos:end] == b'\xff'*(end-pos), 'unexpected EFI data')
            break
        require(pos+60 <= end and flash[pos:pos+2] == b'\xaa\x55', 'EFI header')
        state = flash[pos+2]
        n, m, vendor = struct.unpack_from('<II16s', flash, pos+36)
        pos += 60
        require(n >= 4 and n%2 == 0 and pos+n+m <= end and
                flash[pos+n-2:pos+n] == b'\0\0', 'EFI bounds')
        if vendor == GLOBAL:
            name = flash[pos:pos+n-2].decode('utf-16le')
            if re.fullmatch('Boot(Order|Next|[0-9A-Fa-f]{4})', name):
                require(state in (0x3f, 0x3d, 0x3c), 'uncertain EFI boot record')
                if state == 0x3f:
                    require(name not in active, 'duplicate EFI variable')
                    active[name] = flash[pos+n:pos+n+m]
        pos = (pos+n+m+3) & ~3
    require('BootNext' not in active, 'pending BootNext')
    order = active.get('BootOrder', b'')
    require(0 < len(order) <= 1024 and len(order)%2 == 0, 'BootOrder')
    sequence = struct.unpack('<%dH' % (len(order)//2), order)
    require(len(sequence) == len(set(sequence)), 'duplicate boot entry')
    digest = hashlib.sha256(order)
    for num in sequence:
        payload = active.get('Boot%04X' % num)
        require(payload and len(payload) >= 8, 'missing EFI option')
        digest.update(struct.pack('<I', len(payload)))
        digest.update(payload)
    return digest.hexdigest()


class Media:
    def __init__(self, root, vm):
        self.vm = vm
        self.base = root/vm.IMAGE
        self.other = root/'trial-base.qcow2'
        self.vars = root/'persistent.fd'
        self.stock = root/'stock.qcow2'
        self.trial = root/'trial.qcow2'
        self.vm.check(not any(p.exists() for p in (self.other, self.vars,
                      self.stock, self.trial)), 'require fresh lab')
        shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', self.vars)
        # Sparse copy on the disposable runner, never a link into stock.
        sp.run(['cp', '--sparse=always', '--reflink=auto', self.base, self.other], check=True)
        self.other.chmod(0o444)
        require(not self.other.samefile(self.base) and vm.sha(self.other) == vm.HASH,
                'independent trial backing')
        self.overlay(self.base, self.stock)
        self.stock.chmod(0o444)
        self.transient = root/'cold.qcow2'
        require(not self.transient.exists(), 'previous cold state')

    @staticmethod
    def overlay(base, dest):
        sp.run(['qemu-img','create','-q','-f','qcow2','-F','qcow2',
                '-b',base,dest],check=True)

    def attach(self, d, mode):
        cold = mode == 'cold'
        disk = self.transient if cold else self.trial
        require(not self.trial.exists(), 'trial disk not excluded')
        # Repeat the same immutable root on each cold return. Keep VARS
        # across all boots, discard scratch writes including first-boot state.
        require(not self.transient.exists(), 'cold overlay still present')
        self.overlay(self.stock if cold else self.other, disk)
        os.link(disk, d/'copy.qcow2')
        os.link(self.vars, d/'vars.fd')
        info = json.loads(sp.check_output(['qemu-img','info','--output=json',disk]))
        require(info['format']=='qcow2' and info['backing-filename']==str(
                self.stock if cold else self.other), 'backing chain')

    def confirm(self, d, mode, blocks, data):
        cold = mode == 'cold'
        # Check the files actually opened by the running, still paused, VM.
        attached = [b['inserted'] for b in blocks if 'inserted' in b]
        disk = d/'copy.qcow2'
        nvram = d/'vars.fd'
        require(len(attached)==3 and {b['file'] for b in attached} ==
                {str(disk), str(nvram), CODE}, 'unexpected attachment')
        for b in attached:
            require(b['ro'] is (b['file']==CODE), 'pflash or disk mode')
        require(disk.samefile(self.transient if cold else self.trial) and
                not disk.samefile(self.stock) and nvram.samefile(self.vars),
                'disk or flash identity')
        entry=next(b for b in attached if b['file']==str(disk))
        expected=str(self.stock if cold else self.other)
        require(entry['image']['backing-filename']==expected and
                entry['image']['backing-image']['filename']==expected,
                'wrong QMP backing')
        data.update(protected_cold=True, disk='stock' if cold else 'trial', shared_flash=True)

    def release(self, d, mode):
        (d/'vars.fd').unlink()
        (d/'copy.qcow2').unlink()
        if mode == 'cold':
            self.transient.unlink()
        else:
            # A future cold start cannot reuse even a healthy trial overlay.
            self.trial.unlink()
        require(self.vars.stat().st_nlink==self.stock.stat().st_nlink==1 and
                not self.trial.exists(), 'trial exclusion')


def check_sampling(row):
    # TL13 persistent boots run watch_kernel() before any prompt captures.
    # A stopped guest or a single prompt on a trial cannot be evidence of
    # a return. Keep the TL12 verifier independent of these TL13 counters.
    require('inactive_frames' not in row and row['seconds'] > 0, 'inactive VM or duration')
    if row['mode'] != 'cold':
        require(not {'session_frames', 'live_first_frames', 'banner_probes',
                     'banner_repeats', 'exact_release'}.intersection(row),
                'trial contains cold-boot samples')
        if row['mode'] == 'early':
            require(row['seconds'] >= .04, 'early observation interval')
        return
    probes, repeats = row.get('banner_probes'), row.get('banner_repeats')
    require(old.number(probes, 1, 300) and old.number(repeats, 0, 300) and
            probes + repeats <= 300, 'missing or excessive banner samples')
    if 'exact_release' in row:
        require(old.number(row['exact_release'], 1, probes), 'release count')
    # Non-overlapping delays only. The first banner probe needs no prior
    # wait. Each *completed* pair has a 450 ms floor. Allow 5 ms rounding
    # of total time and 0.5 ms rounding of the final pair.
    minimum_ms = (160 * (probes + repeats - 1) +
                  450 * (row['pre_ocr_pairs'] - 1) + row['last_pair_ms'])
    require(row['seconds'] * 1000 + 5.5 >= minimum_ms, 'impossible sample duration')


def verify(doc):
    require(doc['status']==STATUS and doc['trial_base_unchanged'] is True and
            doc['guest_dataset']=='UNVERIFIED' and doc['physical_return']=='UNVERIFIED',
            'scope')
    # Reuse the stock eight-phase validator, with explicit TL13 status.
    receipt.check_phases(doc, STATUS)
    previous = None
    for row in doc['runs']:
        old.check(row)
        old.live_session(row)
        check_sampling(row)
        cold = row['mode']=='cold'
        require(row['disk']==('stock' if cold else 'trial') and row['shared_flash'] is True
                and row['excluded'] is True and row['boot_next_absent'] is True, 'media')
        for key in ('flash_before','flash_after','stock_before','stock_after','boot_route'):
            require(re.fullmatch('[a-f0-9]{64}',row[key]), key)
        if previous:
            require(previous['flash_after']==row['flash_before'] and
                    previous['stock_after']==row['stock_before'] and
                    previous['boot_route']==row['boot_route'], 'state continuity')
        else:
            require(row['flash_before']!=row['flash_after'], 'no OVMF initialization')
        require(row['protected_cold'] is True and row['stock_before']==row['stock_after'],
                'unprotected stock overlay')
        previous = row
    return STATUS


def rehearse(root, vm):
    require(os.environ.get('GITHUB_ACTIONS')=='true' and root.is_absolute() and
            root.name=='tl11-disk-test', 'CI only')
    disk = root/vm.IMAGE
    require(disk.is_file() and not disk.is_symlink() and vm.sha(disk)==vm.HASH,
            'base image')
    info=json.loads(sp.check_output(['qemu-img','info','--output=json',disk]))
    require(info['format']=='qcow2' and 'backing-filename' not in info,'standalone base')
    sp.run(['qemu-img','dd','-f','qcow2','-O','raw','bs=512','count=2048',
            'if='+str(disk),'of='+str(root/'header')],check=True)
    require(vm.has_esp((root/'header').read_bytes()), 'missing ESP')
    vm.record(image=vm.HASH, status='persistent rehearsal running', efi_partition=True,
              guest_dataset='UNVERIFIED', physical_return='UNVERIFIED')
    media = Media(root, vm)
    try:
        for tag, mode in receipt.ORDER:
            before = vm.sha(media.vars), vm.sha(media.stock)
            ok = vm.run_vm(root, tag, mode, True, media=media)
            row = vm.STATE['runs'][-1]
            media.release(root/tag, mode)
            row.update(flash_before=before[0],stock_before=before[1],
                       flash_after=vm.sha(media.vars),stock_after=vm.sha(media.stock),
                       excluded=True)
            vm.record()
            row.update(boot_route=boot_route(media.vars.read_bytes()),boot_next_absent=True)
            vm.record()
            require(before[1]==row['stock_after'], 'stock modified')
            require(ok or mode!='cold', 'cold boot failed')
    finally:
        vm.record(base_unchanged=vm.sha(disk)==vm.HASH,
                  trial_base_unchanged=vm.sha(media.other)==vm.HASH)
    result = dict(vm.STATE, status=STATUS, uefi_path=True)
    verify(result)
    vm.record(**result)
    print(STATUS)


if __name__=='__main__':
    if len(sys.argv)==2:
        print(verify(json.loads(Path(sys.argv[1]).read_bytes(),object_pairs_hook=old.unique)))
    else:
        repo, folder, head, run, attempt = sys.argv[1:]
        meta,doc=receipt.read_archive(Path(repo),Path(folder),head,int(run),int(attempt))
        meta['status']=verify(doc)
        print(json.dumps(meta,sort_keys=True))
