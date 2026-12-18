"""Pure control-flow counterexample. No PCI handles or actual config access."""
from pathlib import Path
import re
import sys
import source_check


def preflight(vendor, device, revision, owner, mode, resources_ok):
    # Only evaluates the N150 port proposal. Existing supported driver unaffected.
    if any(type(x) is not int for x in (vendor, device, revision)):
        return 'DENY'
    if (vendor,device,revision)!=(0x8086,0x46d4,0) or resources_ok is not True:
        return 'DENY'
    if mode=='describe':
        return 'DESCRIBE_ONLY'
    if owner!='released' or mode!='display':
        return 'DENY'
    return 'DENY'  # no authorized device transition in RUN004


def command_after_disable(command, foreign, readable):
    if type(command) is not int or not 0<=command<=0xffff:
        raise ValueError('not u16')
    if foreign or not readable:
        return command,0
    new=command & ~4
    return new,int(new!=command)


def verify_source(tree):
    source_check.audit(tree)
    k=tree/'usr/src/uts/common/io/linuxkpi'
    driver=(tree/'usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c').read_text()
    pci=(k/'src/lkpi_pci.c').read_text()
    regs=(k/'include/linux/pci_regs.h').read_text()
    tests=[(driver,r'GRAPHICS_VER\(i915\) > 9[^{}]+\{[^{}]*pci_disable_device\(pdev\);\s*return -ENODEV;'),
           (pci,r'pci_disable_device\(struct pci_dev \*dev\)[^{]*\{[^}]*pci_clear_master\(dev\);'),
           (pci,r'pci_clear_master\(struct pci_dev \*dev\)[^{]*\{\s*lkpi_pci_command\(dev, PCI_COMMAND_MASTER, 0\);'),
           (regs,r'#define\s+PCI_COMMAND_MASTER\s+0x4\b'),
           (pci,r'ncmd = \(cmd & ~clear\) \| set;\s*if \(ncmd != cmd\)\s*\(void\) pci_write_config_word\(dev, PCI_COMMAND, ncmd\);'),
           (pci,r'pci_write_config_word\(const struct pci_dev \*dev, int where, u16 val\)\s*\{\s*return \(lkpi_cfg_write\(dev, where, 2, val\)\);'),
           (pci,r'case 2:\s*pci_config_put16\(dev->lkpi_cfg, where, \(uint16_t\)val\);'),
           (pci,r'lp = lkpi_pci_new\(dip, false\);')]
    for buf,pattern in tests:
        source_check.require(re.search(pattern,buf),pattern)
    print('source sequence and disable path anchors',len(tests))


if __name__=='__main__':
    verify_source(Path(sys.argv[1]))
    writes=0
    for cmd in range(65536):
        new,changed=command_after_disable(cmd,False,True)
        source_check.require(new%8 < 4 and cmd-new in (0,4),'only master bit')
        source_check.require(command_after_disable(cmd,True,True)==(cmd,0),'foreign')
        source_check.require(command_after_disable(cmd,False,False)==(cmd,0),'read failure')
        writes+=changed
    source_check.require(writes==32768 and command_after_disable(7,False,True)==(3,1),'witness')
    print('model 65536 command words, 32768 would change, example 0x0007 -> 0x0003')
    for owner in ('unknown','released','vgatext','ROTFB',None):
        for mode in ('display','headless','attach','probe',None):
            source_check.require(preflight(0x8086,0x46d4,0,owner,mode,True)=='DENY','unsafe transition')
    source_check.require(preflight(0x8086,0x46d4,0,'vgatext','describe',True)=='DESCRIBE_ONLY','inventory')
    source_check.require(preflight(0x8086,0x46d4,1,'vgatext','describe',True)=='DENY','revision')
    print('25 device transition refusals, inventory controls passed, hardware untouched')
