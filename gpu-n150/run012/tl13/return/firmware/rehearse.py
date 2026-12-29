# SPDX-License-Identifier: MIT
"""Fresh QEMU TCG processes, no OS, network, GPU or physical media."""
import json
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import persistent as p

sys.path.insert(0,str(p.RUN/'tl11'/'recovery'/'lab'))
import return_vm as vm


def check_marker(program,kind):
    # With gnu-efi 3.0.18 on Debian trixie, the linker puts wide
    # constants in .rodata separately from .data. Reject a lost variable
    # name or marker before installing the PE on the disposable FAT.
    p.require(kind in ('stock','trial'), 'unknown EFI marker')
    for constant in ('BootCurrent','BootNext','BootOrder','TL13-'+kind.upper()+'-%04x-END\r\n'):
        p.require((constant+'\0').encode('utf-16le') in program, 'missing EFI constant '+constant)


def build(prefix, root, kind):
    lib = prefix/'lib'
    inc = prefix/'include'/'efi'
    disk = root/(kind+'.img')
    disk.touch(exist_ok=False)
    with disk.open('wb') as f:
        f.truncate(16<<20)
    sp.run(['mformat','-i',disk,'::'], check=True)
    sp.run(['mmd','-i',disk,'::/EFI','::/EFI/BOOT'], check=True)
    if kind=='empty':
        return disk
    def run(*cmd):
        sp.run(cmd, check=True, cwd=root)
    run('gcc','-fpic','-fshort-wchar','-ffreestanding','-fno-stack-protector',
        '-mno-red-zone','-DEFI_FUNCTION_WRAPPER','-Wall','-Wextra','-Werror',
        '-D'+kind.upper(),'-I',inc,'-I',inc/'x86_64','-c',HERE/'marker.c','-o','marker.o')
    run('ld','-nostdlib','-znocombreloc','-T',lib/'elf_x86_64_efi.lds',
        '-shared','-Bsymbolic',lib/'crt0-efi-x86_64.o','marker.o','-L',lib,
        '-lefi','-lgnuefi','-o','marker.so')
    run('objcopy','-j','.text','-j','.sdata','-j','.rodata','-j','.data','-j','.dynamic','-j','.dynsym',
        '-j','.rel','-j','.rela','-j','.reloc','--target=efi-app-x86_64','marker.so','boot.efi')
    check_marker((root/'boot.efi').read_bytes(),kind)
    run('mcopy','-i',disk,'boot.efi','::/EFI/BOOT/BOOTX64.EFI')
    return disk


def boot(share, root, disk, fw, mode, *, stock=None, observation=None):
    trace = root/'serial.txt'
    trace.unlink(missing_ok=True)
    code = share/'OVMF'/'OVMF_CODE_4M.fd'
    argv=['qemu-system-x86_64','-S','-no-user-config','-no-reboot',
          '-L',share/'qemu','-L',share/'seabios','-machine','pc,accel=tcg,hpet=off,smm=off',
          '-smp','1','-m','256','-nic','none','-display','none','-vga','none',
          '-monitor','none','-serial','file:'+str(trace),'-qmp','stdio',
          '-device','ich9-ahci,id=ahci0',
          '-drive',f'if=pflash,format=raw,unit=0,readonly=on,file={code}',
          '-drive',f'if=pflash,format=raw,unit=1,file={fw}']
    expected = {code,fw}
    if disk is not None:
        expected.add(disk)
        argv.extend(['-drive',f'file={disk},format=raw,if=none,id=disk0',
                     '-device','ide-hd,bus=ahci0.0,drive=disk0'])
    else:
        p.require(stock is not None and mode=='stock', 'absent trial slot')
    if stock is not None:
        p.require(stock != disk and mode in ('stock','trial','early'), 'dual disk request')
        expected.add(stock)
        argv.extend(['-drive',f'file={stock},format=raw,if=none,id=fixed',
                     '-device','ide-hd,bus=ahci0.1,drive=fixed'])
    with sp.Popen(argv,stdin=sp.PIPE,stdout=sp.PIPE,bufsize=0) as proc:
        try:
            vm.qmp(proc)
            vm.qmp(proc,'qmp_capabilities')
            blocks=[b for b in vm.qmp(proc,'query-block') if 'inserted' in b]
            devices=[b['inserted'] for b in blocks]
            p.require(len(devices)==len(expected) and {b['file'] for b in devices}==
                      set(map(str,expected)), 'wrong cold media')
            if stock is not None:
                for image in ((stock,disk) if disk is not None else (stock,)):
                    info, = [b for b in devices if b['file']==str(image)]
                    p.require(info['drv']=='raw' and info['image']['format']=='raw'
                              and info['image']['filename']==str(image)
                              and not info.get('backing_file'), 'disk layer')
            if observation is not None:
                p.require(stock is not None and not observation, 'pre-existing QMP snapshot')
                drives = {}
                for b in blocks:
                    node=b['inserted']
                    path=Path(node['file'])
                    p.require(node['ro'] is (path==code), 'unexpected QMP access mode')
                    if path in (stock,disk):
                        role='fixed' if path==stock else 'disk0'
                        p.require(b['device']==role and role not in drives, 'wrong QMP drive ID')
                        drives[role]=vm.sha(path)
                observation.update(drives=drives,blocks=len(devices))
            vm.qmp(proc,'cont')
            start=time.monotonic()
            while time.monotonic()-start<30:
                time.sleep(.04)
                p.require(vm.live_guest(proc),'lost guest')
                data=trace.read_bytes()
                if mode=='early':
                    p.require(b'TL13-' not in data, 'late interruption')
                    return None
                if mode=='empty':
                    p.require(b'TL13-' not in data,'unexpected fallback')
                    if b'failed to load' in data or b'No bootable option' in data:
                        return None
                marker=re.search(rb'TL13-(STOCK|TRIAL)-([A-Fa-f0-9]{4})-END',data)
                if marker:
                    p.require(marker[1].decode()==mode.upper(), 'wrong boot volume')
                    return int(marker[2],16)
            raise ValueError('no expected EFI observation for '+mode)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)


def run(prefix, root):
    share=prefix/'share'
    fw=root/'vars.fd'
    shutil.copyfile(share/'OVMF'/'OVMF_VARS_4M.fd', fw)
    stock=build(prefix,root,'stock')
    sha=vm.sha(stock)
    route=current=None
    for mode in ('stock','early','stock','trial','stock','empty','stock','stock'):
        disk=stock if mode=='stock' else build(prefix,root,'trial' if mode=='early' else mode)
        before=vm.sha(fw)
        got=boot(share,root,disk,fw,mode)
        if mode!='stock':
            disk.unlink()
        p.require(vm.sha(stock)==sha,'stock changed')
        actual=p.boot_route(fw.read_bytes())
        if route is None:
            current,route=got,actual
            p.require(current is not None and before!=vm.sha(fw),'missing first boot')
        p.require(actual==route and (got is None or got==current),'EFI route changed')
        print(json.dumps(dict(stage=mode, boot_current=got, route=actual,
                              vars_before=before,vars_after=vm.sha(fw),
                              unchanged_stock=True,trial_excluded=True)),flush=True)
    print('PASS 8 OVMF TCG pre-kernel starts only. No OS, candidate, Chuwi or GPU.')


if __name__=='__main__':
    prefix = Path(sys.argv[1] if len(sys.argv)>1 else '/usr').resolve(strict=True)
    with tempfile.TemporaryDirectory() as d:
        run(prefix,Path(d))
