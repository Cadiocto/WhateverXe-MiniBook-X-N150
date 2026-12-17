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
for file,expected in {'BUILD-IDENTITY.txt':['source_commit='+sha,'run_id='+run,'source_branch=agent/ax101-run216-stability'],
 'target-kernel-identity.txt':['KERNEL_MATCH=PASS','illumos-c893fd03ad'],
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
assert digest(module)=='c9b93146bcd2bfc5810ad66b55a0bc6d8cd87cddfcc63ce4c1e271fb08c14909'
assert "V = '1.4.2'" in (X/'app/axio.py').read_text().splitlines()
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
def sums(d):
    return ''.join(digest(d[n])+'  '+n+'\n' for n in sorted(d)).encode()
def pack(name,d):
    d=dict(d)
    d['SHA256SUMS']=sums(d)
    dest=out/(name+'.zip')
    with zipfile.ZipFile(dest,'w') as z:
        for path,data in sorted(d.items()):
            i=zipfile.ZipInfo(name+'/'+path)
            i.create_system=3
            i.external_attr=(stat.S_IFREG|0o644)<<16
            z.writestr(i,data,zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert all(z.read(name+'/'+n)==v for n,v in d.items())
    print(digest(dest.read_bytes()),dest.name)
    return dest
app={'app/'+f.name:f.read_bytes() for f in (X/'app').iterdir() if f.is_file()}
ident=('RUN216-RC3\ntray=1.4.2\ncommit='+sha+'\nrun='+run+'\ntarget=illumos-c893fd03ad\nmodule='+digest(module)+'\n').encode()
data={'iwx':module,'iwx-so-a0-hr-b0-77':get('iwx-so-a0-hr-b0-77'),'LICENSE.iwlwifi_firmware':get('iwx-license'),
       'setup.py':(X/'install/setup.py').read_bytes(),'INSTALL-RU.md':(X/'INSTALL-RU.md').read_bytes(),
       'BUILD.txt':ident,**app}
dest=pack('AX101-RUN216-RC3-Installer',data)
with tempfile.TemporaryDirectory() as d:
    with zipfile.ZipFile(dest) as z:
        z.extractall(d)
    subprocess.run([sys.executable,'-B',str(X/'tests/install.py'),str(base),str(Path(d)/dest.stem)],check=True)
diag={n[4:]:v for n,v in app.items() if n[4:] in ('telemetry.py','storage.py','axio.py','ax101.xml','monitor','ax101-report')}
diag['README-RU.txt']=('После установки RUN216-RC3 от обычного пользователя выполните ax101-report.\n'
    'Архив содержит копию исходников наблюдателя и службы. Устанавливать их повторно не нужно.\n'
    'Для автономного чтения без установки выполните python3 -B ./telemetry.py из этого каталога.\n'
    'Без службы и Tray история отсутствует. Опциональный --probe обращается к шлюзу, DNS и example.com.\n'
    'Перед передачей проверьте содержимое отчёта. Никаких автоматических отправок.\n').encode()
diag['BUILD.txt']=ident
pack('AX101-RUN216-RC3-Diagnostics',diag)
(out/'SHA256SUMS.txt').write_bytes(sums({p.name:p.read_bytes() for p in out.glob('AX101-RUN216-RC3-*.zip')}))
