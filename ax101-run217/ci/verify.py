"""Reproducible small ZIPs directly from the validated guest harvest."""
from pathlib import Path
import hashlib,sys,subprocess,zipfile,os,re,stat,json,tempfile,shutil
X=Path(__file__).resolve().parents[1]
g,base,out=map(lambda p:Path(p).resolve(),sys.argv[1:4])
sha,run=sys.argv[4:6]
assert re.fullmatch('[a-f0-9]{40}',sha) and run.isdigit()
out.mkdir(parents=True,exist_ok=True)
def digest(b):
    return hashlib.sha256(b).hexdigest()
def get(n):
    v=(g/n).read_bytes()
    assert v,n
    return v
for file,expected in {'BUILD-IDENTITY.txt':['source_commit='+sha,'run_id='+run,'source_branch=agent/ax101-run217-full-wifi'],
 'target-kernel-identity.txt':['KERNEL_MATCH=PASS','illumos-c893fd03ad'],
 'run217-native-python.log':['OI_TL31_RC4=PASS','OI_DHCPINFO_FIELDS=PASS','OI_RUN217_RESUME=PASS','OI_UDP_TCP_BOUND_IF_LOOPBACK=PASS','OI_RUN217_PYTHON=PASS','OI_217_JOURNAL=PASS'],
 'run217-replay.log':['RUN217_TWO_GENERATIONS=PASS','TL14_LIFECYCLE=PASS','RC2_RADIO=PASS','RC3_JOIN=PASS','RC4_STA=PASS','TL23_SAFETY=PASS','TL23_BMISS=PASS','TL23_BOUNDED=PASS'],
 'run217-transaction.log':['OI_RUN217_TRANSACTION=PASS'],
 'run216-replay.log':['RUN216_TWO_GENERATIONS=PASS'],
 'run216-native-python.log':['GUEST_INSTALL_PATHS=PASS','GUEST_FILE_RESTORE=PASS','NATIVE_SYNTAX_SMFFILE_LIBDLADM=PASS','GUEST_REPORT_OFFLINE=PASS','GUEST_CURSOR_REOPEN=PASS','GUEST_RC2_CONTRACTS=PASS','GUEST_RC3_CONTRACTS=PASS','GUEST_LIBDLADM_OPEN_CLOSE=PASS'],
 'native-compile-exit.txt':['gmake_exit=0'],'iwx-modunload-status.txt':['modunload_exit=0'],
 'iwx-krtld-modload-status.txt':['modload_exit=0'],'elf-symbol-reconciliation.txt':['ELF_SYMBOL_INVENTORY=PASS'],
 'STATUS.txt':['NATIVE_OPENINDIANA_BUILD=PASS'],'iwx.dynamic-acceptance.txt':['misc/mac'],
 'run106-rx-ownership-contract.log':['RX_OWNERSHIP_MUTATION_CONTROLS=PASS (10/10)'],
 'run106-scan-contract-tests.log':['RUN106_SCAN_CONTRACT=PASS']}.items():
    for value in expected:
        assert value in get(file).decode(),(file,value)
module=get('iwx')
assert b'_ax218_health' in module and b'RC4.148 ax216' in module
assert digest(module)!='c9b93146bcd2bfc5810ad66b55a0bc6d8cd87cddfcc63ce4c1e271fb08c14909'
assert all(tag in module for tag in [b'_ax217_action',b'_ax217_scan',b'_ax217_ap47',b'ax217_request'])
assert module[:6]==b'\x7fELF\x02\x01' and module[16:20]==b'\x01\0\x3e\0'
assert b'_ax216_control' in module and b'ax216 alive' in module
assert digest(module)!='d0477e0f8f7781ed5f5e6aa341d43b2c188cea5f688128d7eefbfb0a2dc47933'
assert digest(module)!='d665dd3b79c56c8c9dd45455090436410aa6cf1701ca9b5717cc3fe21b1d1998'
assert set(re.findall('(?m)^\\s*(R_[^ ]+)',get('iwx.relocations.txt').decode()))=={'R_AMD64_32S','R_AMD64_64','R_AMD64_PC32'}
assert digest(get('iwx-so-a0-hr-b0-77'))=='bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8'
assert digest(get('iwx-license'))=='16d5040c7cf851fc693b7542e20870935b99802533ea1bfd231c377a2305e5c5'
assert digest(get('baseline-215.c'))=='5bce689400fe8ffe52e2ef97f2554254169e623674c6020ed8e01c0eb4467641'
for k,h in json.loads((X/'driver/source.json').read_text())['after'].items():
    name={'if_iwx_illumos.c':'run106-generated-iwx-source.c','if_iwxvar.h':'run106-generated-iwxvar.h'}.get(Path(k).name,Path(k).name)
    assert digest(get(name))==h,name

for file in ('iwx','run217-transaction.log','run217-native-python.log','BUILD-IDENTITY.txt','target-kernel-identity.txt','iwx-krtld-modload-status.txt','iwx-modunload-status.txt','native-compile-exit.txt','run217-replay.log','compiler-output.log','iwx.dynamic-acceptance.txt','iwx.relocations.txt','run216-native-python.log','elf-symbol-reconciliation.txt','STATUS.txt'):
    (out/file).write_bytes(get(file))
(out/'SHA256SUMS').write_text(''.join(digest(p.read_bytes())+'  '+p.name+'\n' for p in sorted(out.iterdir()) if p.name!='SHA256SUMS'))
print('NATIVE_RUN217=PASS',sha,run,digest(module))
