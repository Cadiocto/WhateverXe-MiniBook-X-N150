"""Host-only staging. No credentials enter the guest."""
import concurrent.futures as cf
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tarfile
import tomllib

CI = Path(__file__).resolve().parent
P = json.loads((CI/'pins.json').read_text())
E = Path('evidence').absolute()
B = Path('inputs').absolute()
RAW = 'https://raw.githubusercontent.com/'
DURL = 'https://code.aopc.cloud/illumos/illumos-ddi.git'


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def verify(path, expected):
    require(sha(path) == expected, f'bad SHA256 {path}')
    print(expected, path.name, flush=True)


def get(url, path, digest):
    path.parent.mkdir(parents=True, exist_ok=True)
    sp.run(['curl', '--proto', '=https', '--proto-redir', '=https', '-fsSL',
            '--retry', '3', '--connect-timeout', '25', '--max-time', '500',
            '-o', str(path), url], check=True)
    verify(path, digest)


def checkout(url, path, rev, tree):
    sp.run(['git', 'init', '-q', str(path)], check=True)
    def git(*args):
        return sp.check_output(['git', '-C', str(path), *args], text=True).strip()
    git('fetch', '--depth=1', '--no-tags', url, rev)
    git('checkout', '-q', '--detach', 'FETCH_HEAD')
    require(git('rev-parse', 'HEAD') == rev and git('rev-parse', 'HEAD^{tree}') == tree, url)
    print(rev, tree, path.name)


def configure_launcher(path):
    verify(path/'index.js', '24b08cfb022c500d810c7a778061cac9ab5831961a406deb264ee3276a5bdf63')
    def substitute(file, before, after):
        s = file.read_text()
        require(s.count(before) == 1, str(file))
        file.write_text(s.replace(before, after))
    substitute(path/'conf/202610-build.conf', 'BUILDER_VERSION=2.1.5', 'BUILDER_VERSION='+P['release'])
    substitute(path/'index.js', 'await downloadFile(anyvmUrl, anyvmPath);',
               "fs.copyFileSync(path.join(__dirname, 'verified.py'), anyvmPath);")
    substitute(path/'index.js', 'await exec.exec("sudo", ["chmod", "666", "/dev/kvm"]);',
               'fs.accessSync("/dev/kvm", fs.constants.R_OK | fs.constants.W_OK);')
    sp.run(['node', '--check', str(path/'index.js')], check=True)


def machine(stage):
    action = Path('.gpu-vm')
    checkout('https://github.com/vmactions/openindiana-vm.git', action, P['vma'],
             'fd20ee27ea38554edb81ac6433f2a19e4900595f')
    get('https://github.com/anyvm-org/anyvm/releases/download/v0.7.5/anyvm.py',
        action/'verified.py','c192b299b9bf1b9f07b1d5e5b3977b518f8f24a9af9c20da259cdca22271d9f5')
    configure_launcher(action)
    version = 'v'+P['release']
    base = 'https://github.com/anyvm-org/openindiana-builder/releases/download/'+version+'/'
    folder = Path(os.environ['RUNNER_TEMP'])/'oi-image/openindiana'/version
    files = sorted(P['image'])
    with cf.ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda item: get(base+item[0], folder/item[0], item[1]), files))
    parts = [folder/n for n, _ in files if '.zst' in n]
    qcow = folder/'openindiana-202610-build.qcow2'
    require([x.name for x in parts] == [qcow.name+s for s in ('.zst','.zst.1','.zst.2')], 'parts')
    with sp.Popen(['zstd','-d','-q','-o',str(qcow),'-'], stdin=sp.PIPE) as z:
        for part in parts:
            with part.open('rb') as stream:
                shutil.copyfileobj(stream, z.stdin, 1 << 20)
        z.stdin.close()
        require(z.wait() == 0, 'zstd')
    for part in parts:
        part.unlink()
    with qcow.open('rb') as f:
        require(f.read(4) == b'QFI\xfb', 'invalid QCOW2')
    (E/'vm-image.sha256').write_text(sha(qcow)+'  '+qcow.name+'\n')
    # A missing verified disk must never select a different network image.
    launcher = action/'verified.py'
    s = launcher.read_text()
    if (stage.startswith('R9-') and stage >= 'R9-U03') or stage.startswith(('R10-','R11-','R12-')):
        from launcher9 import patch
        s = patch(s)
    guard = '        elif not os.path.exists(qcow_name):'
    require(s.count(guard) == 1, 'launch guard')
    launcher.write_text(s.replace(guard,guard+'\n            fatal("Missing preverified GPU image")'))
    compile(launcher.read_text(), str(launcher), 'exec')
    (E/'launcher.sha256').write_text(''.join(sha(action/name)+'  '+name+'\n' for name in
        ('index.js','verified.py','conf/202610-build.conf')))


def rust():
    def package(row):
        group, name, url, digest = row
        get(url, B/group/(name+'.tar.xz'), digest)
    with cf.ThreadPoolExecutor(4) as pool:
        list(pool.map(package, P['rust']))
    get('https://static.rust-lang.org/rustup/archive/1.29.4/x86_64-unknown-illumos/rustup-init',
        B/'rustup-init','710eba23b217edf46dd54008fa5c6ea2ba5dcb4d26d96c3230c76795c5d31231')
    with tarfile.open(B/'nightly/rust-src.tar.xz') as t:
        lock = t.extractfile('rust-src-nightly/rust-src/lib/rustlib/src/rust/library/Cargo.lock').read()
    (E/'build-std.lock').write_bytes(lock)
    return tomllib.loads(lock.decode())


def vendor_std(pkg):
    name, v = pkg['name'], pkg['version']
    key = f'{name}-{v}'
    dest = B/'vendor'/key
    if dest.exists():
        require(json.loads((dest/'.cargo-checksum.json').read_text())['package'] == pkg['checksum'], key)
        return
    tar = B/'crates'/(key+'.crate')
    get('https://static.crates.io/crates/'+name+'/'+tar.name, tar, pkg['checksum'])
    with tarfile.open(tar) as archive:
        require(all(m.name.startswith(key+'/') and (m.isfile() or m.isdir()) for m in archive), key)
        archive.extractall(B/'vendor', filter='data')
    checks = {str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()}
    (dest/'.cargo-checksum.json').write_text(json.dumps({'files': checks,'package':pkg['checksum']},sort_keys=True))
    tar.unlink()


def inputs(stage):
    if stage == 'R12-REPLAY':
        sp.run(['python3','-Bu',CI/'stage_replay12.py'],check=True)
        return
    if stage == 'R12-REPLAY':
        root = Path(os.environ['GITHUB_WORKSPACE']).resolve()
        baseline_commit = 'a40a4ea9d5807eb0521639d48c67463cc0d875b2'
        baseline_tree = 'd75e05beb88b828e806740dee1b4a3fdd888075b'
        B.mkdir(parents=True, exist_ok=True)
        E.mkdir(parents=True, exist_ok=True)
        # Reconstruct the source-only RUN011 baseline from its exact approved Git commit.
        sp.run(['git','-C',str(root),'fetch','--no-tags','--depth=1','origin',baseline_commit],check=True)
        got_commit = sp.check_output(['git','-C',str(root),'rev-parse','FETCH_HEAD'],text=True).strip()
        got_tree = sp.check_output(['git','-C',str(root),'rev-parse','FETCH_HEAD^{tree}'],text=True).strip()
        require(got_commit == baseline_commit and got_tree == baseline_tree,'RUN011 baseline identity')
        archive = B/'run011-baseline.tar'
        source_paths = [
            'gpu-n150/run004','gpu-n150/run005','gpu-n150/run006',
            'gpu-n150/run007','gpu-n150/run008','gpu-n150/run009',
            'gpu-n150/run010','gpu-n150/run011',
            'gpu-n150/evidence/run010','gpu-n150/evidence/run011'
        ]
        with archive.open('wb') as output:
            sp.run(['git','-C',str(root),'archive','--format=tar',
                    '--prefix=run011-baseline/',baseline_commit,*source_paths],
                   stdout=output,check=True)
        with tarfile.open(archive,'r:') as baseline_tar:
            names = {m.name for m in baseline_tar.getmembers() if m.isfile()}
            required = {
                'run011-baseline/gpu-n150/run011/dsi11.py',
                'run011-baseline/gpu-n150/run011/tl_checks.py',
                'run011-baseline/gpu-n150/run010/timing10.py',
                'run011-baseline/gpu-n150/run010/test_lease10.py',
                'run011-baseline/gpu-n150/run007/test_vbt.py'
            }
            require(required <= names,'RUN011 baseline source members')
            require(not any('..' in Path(n).parts or Path(n).is_absolute() for n in names),
                    'unsafe baseline archive')
        baseline_record = {
            'status':'PASS','commit':baseline_commit,'tree':baseline_tree,
            'archive':'run011-baseline.tar','size':archive.stat().st_size,
            'sha256':sha(archive),'regular_files':len(names),
            'source_paths':source_paths
        }
        (E/'run011-baseline-source.json').write_text(json.dumps(baseline_record,sort_keys=True,indent=2)+'\n')

        # Public Actions artifacts are optional inputs for the exact link12 replay.
        # Their absence must not prevent the independent model/regression suites.
        artifacts = [
            (17350637484,'R12-K02-evidence.zip','3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c'),
            (17354691728,'R12-J02-evidence.zip','4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce')
        ]
        downloaded = []
        for artifact_id,name,digest in artifacts:
            target = B/name
            try:
                url = f'https://api.github.com/repos/Cadiocto/WhateverXe-MiniBook-X-N150/actions/artifacts/{artifact_id}/zip'
                sp.run(['curl','--proto','=https','--proto-redir','=https','-fsSL','--retry','2',
                        '--connect-timeout','20','--max-time','300','-H',
                        'Accept: application/vnd.github+json','-o',str(target),url],check=True)
                verify(target,digest)
                downloaded.append({'id':artifact_id,'name':name,'sha256':digest,'status':'AVAILABLE'})
            except Exception as error:
                target.unlink(missing_ok=True)
                downloaded.append({'id':artifact_id,'name':name,'status':'BLOCKED',
                                    'reason':str(error)[:500]})
        manifest = {
            'stage':'R12-REPLAY','baseline':baseline_record,
            'actions_artifacts':downloaded,
            'scope':'source baseline + frozen evidence only; no component build'
        }
        (E/'replay-inputs.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
        members = ['run011-baseline.tar']+[x['name'] for x in downloaded if x['status']=='AVAILABLE']
        sp.run(['tar','-cf','gpu-inputs.tar','-C',str(B),*members],check=True)
        (E/'transfer.sha256').write_text(sha('gpu-inputs.tar')+'  gpu-inputs.tar\n')
        return
    for v,digest in [('v1','d80818cfe1ee862dfa9fb23d46f37a10ae80a2901037421742c40cff3a889772'),
                     ('v2','e34c2b7d2beba0e7b50b4b8c227fadaf6816a550b0ac1d3aaadccf75fbec68b3')]:
        verify(Path(__file__).parent/v/'virtgpu_drm.h',digest)
    checkout('https://github.com/isoriano1968/illumos-drm.git', B/'drm', P['drm'],
             '5b76c9ffaa7515e765dc6e778c56b5c35d144f21')
    source = B/'drm'
    verify(source/'Cargo.lock','22f1b1cca5e9f88e32009c86f85839ec183387c7d09e26e2b5617db640915b4f')
    verify(source/'usr/src/contrib/linux/SOURCES','e4dac5708cb4997f674630438e5e3e05c6ad18be607b3b11f79b19025b9811da')
    require(P['linux'] in (source/'usr/src/contrib/linux/verify-vendored.sh').read_text(), 'Linux pin')
    for name in ('Cargo.lock','rust-toolchain.toml','usr/src/tools/targets/x86_64-illumos-kmod.json'):
        shutil.copy(source/name, E/Path(name).name)
    for name, digest in [('drm.h','f175c47093d0d35ed7503c8d9fdd18ca50d30adbed5b6b7385f4138a0872fb7b'),
                         ('drm_mode.h','ba4406e21cd3071abc61a17caa8d35705ebffdaa32743d57ee4ece658e8f2f1d')]:
        get(RAW+'OpenIndiana/gfx-drm/'+P['headers']+'/usr/src/uts/common/drm/'+name,
            B/'headers'/name, digest)
    get(RAW+'illumos/illumos-gate/'+P['map']+'/usr/src/uts/common/mapfiles/ddi.mapfile',
        B/'ddi.mapfile','e54803cdfbe4f9e2877594489971e24201cff4f8ba05085f7f55bb3bec8af080')
    if stage.startswith(('A1','N4')):
        checkout('https://github.com/illumos/illumos-gate.git', B/'gate', P['target'],
                 '9d4100ed5e07833d4ccabb21341749c11dbfb6ee')
        verify(B/'gate/usr/src/uts/common/mapfiles/ddi.mapfile',
               '3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b')
    if stage.startswith('R7-R'):
        sp.run(['python3','-Bu',CI.parent/'run007/stage.py',B/'components',
                E/'component-sources.json'],check=True)
    if stage=='R10-K02':
        # Check the same reference on the hosted compiler before paying for the guest.
        sp.run(['python3','-B',CI.parent/'run010/tables10.py','--preflight'],check=True)
    std = rust()
    lock = tomllib.loads((source/'Cargo.lock').read_text())
    gitdeps = {q['source'] for q in lock['package'] if q.get('source','').startswith('git+')}
    require(gitdeps == {'git+'+DURL+'?rev='+P['ddi']+'#'+P['ddi']}, 'illumos-ddi pin')
    env = dict(os.environ, RUSTUP_TOOLCHAIN='stable', CARGO_NET_GIT_FETCH_WITH_CLI='true',
               CARGO_NET_RETRY='3', CARGO_HOME=str(Path(os.environ['RUNNER_TEMP'])/'vendor-cargo'))
    sp.run(['cargo','-V'],env=env,check=True)
    config = sp.check_output(['cargo','vendor','--locked','--versioned-dirs','../vendor'],
                             cwd=source,env=env,text=True)
    require('directory = "../vendor"' in config, 'vendor path '+config)
    (B/'cargo-config').write_text(config)
    with cf.ThreadPoolExecutor(5) as pool:
        list(pool.map(vendor_std, [p for p in std['package'] if 'source' in p]))
    require(not sp.check_output(['git','-C',str(source),'status','--porcelain']), 'dirty upstream')
    # Canonical names and content hashes avoid filesystem enumeration order.
    (E/'vendor-content.json').write_text(json.dumps({
        x.name:json.loads((x/'.cargo-checksum.json').read_text()) for x in
        (B/'vendor').iterdir() if x.is_dir()},sort_keys=True,indent=2))
    (E/'vendor.json').write_text(json.dumps({x.name:sha(x/'.cargo-checksum.json')
        for x in sorted((B/'vendor').iterdir()) if x.is_dir()}, indent=2))
    shutil.rmtree(source/'.git')
    (B/'original.sha256').write_text(''.join(sha(f)+'  '+str(f.relative_to(source))+'\n'
         for f in sorted(source.rglob('*')) if f.is_file()))
    shutil.copy(B/'original.sha256',E)
    sp.run(['tar','-cf','gpu-inputs.tar','-C',str(B),'.'],check=True)
    (E/'transfer.sha256').write_text(sha('gpu-inputs.tar')+'  gpu-inputs.tar\n')


def main():
    E.mkdir(exist_ok=True)
    from request_input import read_request, RequestError
    try:
        request = read_request(CI/'request.json')
    except RequestError as error:
        raise SystemExit('prepare FAIL REQUEST_'+str(error)+' · ci/request.json') from None
    stage = request['stage']
    require(stage in ('R12-D01','R12-K01','R12-K02','R12-J01','R12-J02','R12-REPLAY','R11-N01','R11-N02','R11-P01','R11-P02','R11-P03','R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R10-K01','R10-K02','R10-X01','R10-X02','R10-X03') or stage in ('R7-F02','R7-F03','R8-S01','R8-S02','R8-S03','R8-S04','R8-S05','R8-S06','R8-S07','R8-S08','R8-S09','R8-S10','R9-U01','R9-U02','R9-U03','R9-U04','R9-U05') or re.fullmatch('(?:A[01]|R4|N4|R5|R6|R7)-R[0-9]{2,3}',stage), 'invalid stage')
    require(os.environ['GITHUB_REF']=='refs/heads/agent/oi-intel-n150-gpu','branch')
    for file in ('pins.json','request.json'):
        shutil.copy(CI/file,E/file)
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        print('stage='+stage,file=f)
    with (E/'host.txt').open('w') as f:
        for command in (['uname','-srmo'],['nproc'],['free','-h'],['df','-h','.'],['lscpu']):
            sp.run(command,stdout=f,check=True)
        print('KVM',os.access('/dev/kvm',os.R_OK|os.W_OK),'runner image',os.getenv('ImageVersion'),file=f)
    if Path('/dev/kvm').exists() and not os.access('/dev/kvm',os.R_OK|os.W_OK):
        sp.run(['sudo','setfacl','-m',f'u:{os.getuid()}:rw','/dev/kvm'],check=True)
    require(os.access('/dev/kvm',os.R_OK|os.W_OK),'KVM unavailable')
    require(shutil.disk_usage('.').free > 19*1024**3, 'insufficient image and input space')
    with cf.ThreadPoolExecutor(2) as pool:
        vm = pool.submit(machine, stage)
        if stage in ('R11-P01','R11-P02','R11-P03','R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R12-D01','R12-K01','R12-K02','R12-J01','R12-J02'):
            sp.run(['python3','-Bu',CI.parent/('run012/probe12.py' if stage in ('R12-K01','R12-K02') else 'run012/desktop12.py' if stage.startswith('R12-') else 'run011/desk_trial11.py' if stage in ('R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11','R12-D01','R12-K01','R12-K02','R12-J01','R12-J02') else 'run011/witness11.py' if stage=='R11-P03' else 'run011/ips11.py' if stage=='R11-P02' else 'run011/sources11.py'),'collect',B/'components',E],check=True)
            sp.run(['tar','-cf','gpu-inputs.tar','-C',str(B),'.'],check=True)
            (E/'transfer.sha256').write_text(sha('gpu-inputs.tar')+'  gpu-inputs.tar\n')
        elif stage in ('R11-N01','R11-N02','R10-X01','R10-X02','R10-X03') or stage in ('R7-F02','R7-F03','R8-S01','R8-S02','R8-S03','R8-S04','R8-S05','R8-S06','R8-S07','R8-S08','R8-S09','R8-S10','R9-U01','R9-U02','R9-U03','R9-U04','R9-U05'):
            job='run008/inputs.py' if stage in ('R8-S01','R8-S02','R8-S03','R8-S04','R8-S05','R8-S06','R8-S07','R8-S08','R8-S09','R8-S10','R9-U01','R9-U02','R9-U03','R9-U04','R9-U05') else 'run007/focus_stage.py'
            if stage in ('R10-X01','R10-X02','R10-X03'): job='run010/inputs10.py'
            if stage in ('R11-N01','R11-N02'): job='run011/inputs11.py'
            sp.run(['python3','-Bu',CI.parent/job,B/'components',E],check=True)
            sp.run(['tar','-cf','gpu-inputs.tar','-C',str(B),'.'],check=True)
            (E/'transfer.sha256').write_text(sha('gpu-inputs.tar')+'  gpu-inputs.tar\n')
        else:
            inputs(stage)
        vm.result()


if __name__ == '__main__':
    main()
