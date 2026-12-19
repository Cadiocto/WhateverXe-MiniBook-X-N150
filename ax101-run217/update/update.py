#!/usr/bin/python3 -I
"""AX101 RUN217. Reuse the RC3 file/uid primitives, never replace the parent transaction."""
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys
import tempfile
import contextlib
import shutil
BASE=Path(__file__).resolve().parent
MOD='kernel/drv/amd64/iwx'
FW='kernel/firmware/iwx/iwx-so-a0-hr-b0-77'
PIN={MOD:'3a210f04859e86986dbdbf70e7d283d513313d8a62ea1a188e1d34619b7da35e',
     FW:'bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8'}
APP='.local/bin/ax101-wifi-tray.py'
AUTO='.config/autostart/ax101-wifi-tray.desktop'
LIB='usr/local/lib/ax101'
DB='var/opt/ax101-run217-rc5-tl62'
RC4DB='var/opt/ax101-run217-rc4-tl42'
RC3DB='var/opt/ax101-run217-rc3'
MANIFEST3='a5a4503e0162a41c0a387d590880a0571038234b0a0d93b6d8c4dae249c631b2'
PINS3={LIB+'/'+k:v for k,v in {
    "axio.py": "17dab95f9c18d5d9e4782cc4b539bbd781ee6000cd84a2eb984edbc43f555c3a",
    "controller.py": "1b4fb00d87983c1661f66f7d9a92552e9013743b27beff0a401e31f413df8400",
    "desktop.py": "b95d4bf78731881e9125c8a076f411f9be134b1dabe075495f4a2cc11427d635",
    "manager.py": "4a640df3ba2a9de2bea48579f501a6968d7116dba345c8fc42fbba68714f02da",
    "priv.py": "0d1e3c818c3ac18fec0896af1a3c179caa68c78ad3c7779840e5f8668885b333",
    "reach.py": "9f2b851184cd15234a97512387a0d6e49b1ad2d8c8bbbc776e1ca9170fcaded5",
    "storage.py": "33ff56e4ab421f113ce15ba4771e7a022a047746894dcd96ad18c287f89f3ec2",
    "survey.py": "c6b5b566ff449e2a4e1bf4dbf54a926f7863c7cae878f8cebc6177785b3d7d7c",
    "telemetry.py": "d7e18007e59fa24924d05dd99429bdec8753cfbc606cb8ba86ed63e4389d6a97",
    "tray": "48162828211ced6ace5e2b7ac7f376cbc098b56d9de8851240fd9ea966e6b795",
    "tray.py": "97875ca8938b421dbb427f932c95fd5dabca16347d1a1c734df0ddb31c17b3ea",
    "widgets.py": "54820f3fc031af6db4f1ae67ccd64413411705d9c5ef8138bc30997895ed4616"
}.items()}
TL14='var/opt/ax101-run217'
MANIFEST14='36e5b294508c135072a1e214741b3a15814f09d16718e7361629a93a0050b30c'
PINS14={LIB+'/'+k:v for k,v in {
    "axio.py": "f4eb5c0d7797d76fd776aacb6848639b2d0135b1c71aace45e46ca4fb13fb7b7",
    "controller.py": "46fd976b2562d95d1fdbda9f48f4cb194fd83b4327fd32fd4197a978aa037bd2",
    "desktop.py": "c0832a80f90195f263be516bdd81a5089785ca6b061ef1f766b8c6c76aaeb116",
    "manager.py": "d7826b8852505908296ddf00b9d39bee1827fd04cde788d3a394c93ea6e80ae9",
    "priv.py": "6b45dd5445bc6b21ed7de5ff2535936417395f528d550809560afc2221c25e82",
    "reach.py": "97c306fd00abde752e7460ca8b8689ef7f806102fdebd7ccfe212f44d10a2d19",
    "survey.py": "6930c1ea56400b7fdecf79e35864196e4d3b6701966a9c195867761f9eafc97b",
    "telemetry.py": "9ddc1c7cce056441202a663d9a1df2b5e96f3d8692b8ff3f6b14b10b9b71b128",
    "tray": "48162828211ced6ace5e2b7ac7f376cbc098b56d9de8851240fd9ea966e6b795",
    "tray.py": "72bb1cefec9ccfc9064a7f0fcfd7f8670b4ff5b6679c2e37b44d3fecb875baca",
    "widgets.py": "a8ea48863636c455c0d7ffbb19255ecd8427ff59c9f32d12ad697f5a47386946"
}.items()}
PINS14[MOD]='9838a29d39f5e06c60ca7dfe59758ca70d9ed8754324469abc76728f19ed8908'
RC2DB='var/opt/ax101-run217-rc2'
MANIFEST2='5d7eadc3432a58f18c9cc72923b66e1ef31865fb91929ca01bf2013e968010f2'
PINS2={LIB+'/'+k:v for k,v in {
    "axio.py": "1d217766fb04690109ca531e79458ab34ce8447db7fcd49dfa6113204e2838f9",
    "controller.py": "b404ff3d81b9c1c713c10c651a684380c20616ba10907678e3617160ca18687d",
    "desktop.py": "abe078f243494d179c7833a9f2f80cb30909af513ddba56cf74d8b6cbe8633e2",
    "manager.py": "dc3c3dbf8e9102580ef8f050d10e62e60088f02081b29e180de0e18522fd8f65",
    "priv.py": "d81d0bffb51fd4a128ae44d4cda5c0999b7cf7c3989d851327396d25550a75b7",
    "reach.py": "bcc76b1a1e796186977d2033138dea490eb31d8a12f5b9d2b39265f8d07de74e",
    "storage.py": "be453c5cb511c876c8e8cdb2289f1e6ce1cb73c894983ff5d7f8b025d342ff3e",
    "survey.py": "5872d4b8220bafa6ba8b896d1d70547879d69a95861bca568bbaf8fec27a7c51",
    "telemetry.py": "60ae34b6630b16bec14c51a0ec0a4fc8f5daf1b262b72f1f9a386576ecd2668f",
    "tray": "48162828211ced6ace5e2b7ac7f376cbc098b56d9de8851240fd9ea966e6b795",
    "tray.py": "9e122e601f79edf645e23413c7c74db61f91f30a6a2b3028e5c617b1946b65bb",
    "widgets.py": "8e8389b13b024511bdaef1be5b15bd227fca6a32666a08ca7f5b072370c4c301"
}.items()}
PINS2[MOD]=PIN[MOD]
TL='var/opt/ax101-tray-143'
TLHASH='4304bf39eba5e248018483be95f45a42cb04befaabae32bc9a50cbeab3bdad9f'
NATIVE_RC4=('e0ea34923388e30d878f81ea5b9d85fd8ee96e3c', '50342435105', '0e1b2377b6f879d9b167319c8378ce6592ece95c999a1285cc2b88946be11c79')
APP_COMMIT=None
NATIVE_RC3=('6359f873338ed8f34dec27e2a610e9058fc02c9a','50302259848',
            '4f22cfd3b1f278b6b7847084ba46e7420720c93956088e280e0f411748cbbc3e')
PINS3[MOD]=NATIVE_RC3[2]
MANIFEST4='6a4a04c55412a8400aedc1f576d5510180ec7839e4a16af41ed58a48b72a005a'
PINS4={LIB+'/'+k:v for k,v in {
    "axio.py": "6151c4f212f56ba55ec4130909e103c5e11a1b60c335f38a3541b307f4a3be70",
    "controller.py": "c4f25e1413d6d29c9c34a052d45709291ea201b342e5a5c6696fbaa2da330503",
    "desktop.py": "0f4fd284db285b2036283032185b0a23a66ec79c186b1e4e6e6a121f132fad12",
    "manager.py": "820499f09d54af1502665f26885b5cf4d3f1788bd521ba41caab34ab260c23eb",
    "priv.py": "e8b99ddf9b0cd232d07808178bfb98afe56864994055084bc12cfcb6663e6045",
    "reach.py": "708a12a4b5ed6a9c61b53f5399c297a73541f1d126fc4e8ea40121f7b0de3f50",
    "storage.py": "4a744b312446779752abecde7aad29c7fb6e3521c7c86acf621d780e909119a4",
    "survey.py": "2f168ee041b71b24993290efe47987d141f8d7667ac27a0983ac104e14aee6bf",
    "telemetry.py": "f98736a2184812f659eadbffa361c3f2ccfc53db13722d2ebc13d3406b198fb6",
    "tray": "48162828211ced6ace5e2b7ac7f376cbc098b56d9de8851240fd9ea966e6b795",
    "tray.py": "23b44a62cd891c2c38661a03aea02ec0a0b5088c63c4dc8e507e48b671542433",
    "widgets.py": "991eaa145cc22ac69b1d806403c7daf418dfc6bb6c031702c5f1c0544d3ba633"
}.items()}
PINS4[MOD]=NATIVE_RC4[2]
PIN[MOD]=PINS4[MOD]
RC3='var/opt/ax101-run216'
PARENT='cf759961bb20cb722f2f0336d360e7cb7593be1748687487400e5e82f1cecaea'
FILES='desktop.py manager.py widgets.py axio.py controller.py priv.py telemetry.py tray.py tray survey.py reach.py storage.py'.split()
SCOPE=[LIB+'/'+f for f in FILES]+[MOD]
ENV=dict(LC_ALL='C',PATH='/usr/sbin:/usr/bin:/sbin:/bin',HOME='/')
def check(ok,why):
    if not ok:
        raise RuntimeError(why)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def secure(path):
    if path.resolve()!=path.absolute():
        raise ValueError('link in system path')
    for p in (path,)+tuple(path.parents):
        if p.exists():
            st=p.lstat()
            check(st.st_uid==0 and not st.st_mode&0o022 and stat.S_ISDIR(st.st_mode),'unsafe system directory '+str(p))

def capture(p):
    try:
        fd=os.open(str(p),os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(fd)
        check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<4194304,'unsafe input')
        data=f.read(4194304)
        return [sha(data),stat.S_IMODE(st.st_mode),st.st_uid,st.st_gid,base64.b64encode(data).decode()]

def item(data,mode,uid,gid):
    return [sha(data),mode,uid,gid,base64.b64encode(data).decode()]
def raw(entry):
    b=base64.b64decode(entry[4],validate=True)
    check(sha(b)==entry[0],'backup checksum')
    return b
def syncdir(path):
    fd=os.open(str(path),os.O_RDONLY)
    try:
        try:
            os.fsync(fd)
        except OSError as e:
            if e.errno!=22:
                raise
    finally:
        os.close(fd)
def replace(p,entry):
    if entry is None:
        p.unlink()
    else:
        fd,tmp=tempfile.mkstemp(dir=str(p.parent),prefix='.ax-')
        try:
            with os.fdopen(fd,'wb') as f:
                f.write(raw(entry))
                f.flush()
                if os.getuid()==0:
                    os.fchown(fd,entry[2],entry[3])
                os.fchmod(fd,entry[1])
                os.fsync(fd)
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    syncdir(p.parent)

class LauncherConflict(RuntimeError):
    def __init__(self):
        super().__init__('AX101: unknown desktop Exec or duplicate autostart. Check .desktop files. No launcher replaced.')

def as_user(user,fn):
    # No root writes through a user-owned path, including during rollback.
    if not user:
        return fn()
    with tempfile.TemporaryFile() as f:
        pid=os.fork()
        if not pid:
            try:
                os.setgroups([])
                os.setgid(user.pw_gid)
                os.setuid(user.pw_uid)
                os.chdir('/')
                f.write(json.dumps(fn()).encode())
                f.flush()
                os._exit(0)
            except LauncherConflict:
                # Pass a fixed code only. Never echo user-controlled Exec to root.
                os._exit(42)
            except Exception:
                os._exit(1)
        status=os.waitpid(pid,0)[1]
        if os.WIFEXITED(status) and os.WEXITSTATUS(status)==42:
            raise LauncherConflict()
        check(status==0,'user desktop or permissions')
        f.seek(0)
        return json.load(f)

class Upgrade:
    def __init__(self,root,home,base,user=None,live=False):
        self.root,self.home,self.base,self.user,self.live=root,home,base,user,live
        self.db=root/DB
        self.snapshot=self.db/'transaction.json'
        self.marker=self.db/'status'
        self.uid=os.getuid()
        self.gid=os.getgid()
    def mark(self,value):
        replace(self.marker,item(value.encode(),0o600,self.uid,self.gid))

    def status(self):
        return self.marker.read_text() if self.marker.exists() else 'empty'

    def file(self,key,entry=False,expected=False):
        def access():
            p=(self.home/key[1:] if key.startswith('@') else self.root/key)
            if key.startswith('@'):
                check(p.parent.resolve()==p.parent.absolute(), 'unsafe home')
            elif self.live:
                secure(p.parent)
            before=capture(p)
            if entry is not False:
                check(before==expected,'subsequent change '+key)
                if before!=entry:
                    replace(p,entry)
                check(capture(p)==entry,'write verification '+key)
            return before
        return as_user(self.user,access) if key.startswith('@') else access()

    def parent(self,install):
        parent=self.root/RC3
        if self.live:
            secure(parent)
        check((parent/'status').read_text()=='installed','RC3 not active')
        p=parent/'transaction.json'
        st=p.lstat()
        check(stat.S_ISREG(st.st_mode) and st.st_uid==self.uid and not st.st_mode&0o077
              and st.st_nlink==1 and st.st_size<16*1024**2,'unsafe RC3 transaction')
        data=p.read_bytes()
        original=json.loads(data)
        check(original['package']==PARENT and original['home']==str(self.home),'wrong RC3 or user')
        tl=self.root/TL
        if self.live:
            secure(tl)
        check((tl/'status').read_text()=='installed','TL13 not active')
        tr=capture(tl/'transaction.json')
        check(tr and tr[2]==self.uid and tr[1]==0o600,'unsafe TL13 transaction')
        parent=json.loads(raw(tr))
        check(parent['package']==TLHASH and parent['parent']==sha(data)
              and parent['home']==str(self.home),'wrong TL13 identity')
        after=dict(original['after'])
        check(after[MOD][0]=='c9b93146bcd2bfc5810ad66b55a0bc6d8cd87cddfcc63ce4c1e271fb08c14909' and after[FW][0]==PIN[FW],'RC3 identity')
        after.update(parent['after'])
        check(b"V = '1.4.3 RC2'" in raw(after[LIB+'/axio.py']),'wrong tray')
        previous=self.root/TL14
        if self.live:
            secure(previous)
        status=capture(previous/'status')
        check(status and status[2]==self.uid and raw(status)==b'installed','TL14 not active')
        saved=capture(previous/'transaction.json')
        check(saved and saved[2]==self.uid and saved[1]==0o600,'unsafe TL14 transaction')
        old=json.loads(raw(saved))
        check(old['home']==str(self.home) and old['package']==MANIFEST14 and
              old['parent']==sha(data+raw(tr)),'wrong TL14 transaction')
        check(set(old['after'])==set(old['before'])==set(PINS14),'wrong TL14 scope')
        for k,h in PINS14.items():
            entry=old['after'][k]
            check(old['before'][k]==after.get(k) and sha(raw(entry))==h and
                  entry[2]==self.uid and not entry[1]&0o022,'unexpected TL14 '+k)
        after.update(old['after'])
        db2=self.root/RC2DB
        if self.live:
            secure(db2)
        status2=capture(db2/'status')
        check(status2 and status2[2]==self.uid and raw(status2)==b'installed','RC2 not active')
        tr2=capture(db2/'transaction.json')
        check(tr2 and tr2[2]==self.uid and tr2[1]==0o600,'unsafe RC2 transaction')
        rc2=json.loads(raw(tr2))
        check(rc2['home']==str(self.home) and rc2['package']==MANIFEST2 and
              rc2['parent']==sha(data+raw(tr)+raw(saved)),'wrong RC2 transaction')
        check(set(rc2['after'])==set(rc2['before'])==set(PINS2)==set(SCOPE),'wrong RC2 scope')
        for k,h in PINS2.items():
            entry=rc2['after'][k]
            check(rc2['before'][k]==after.get(k) and sha(raw(entry))==h and
                  entry[1:4]==after[k][1:4] and entry[2]==self.uid and
                  not entry[1]&0o022,'unexpected RC2 '+k)
        after.update(rc2['after'])
        db3=self.root/RC3DB
        if self.live:
            secure(db3)
        status3=capture(db3/'status')
        check(status3 and status3[2]==self.uid and raw(status3)==b'installed','RC3-TL31 not active')
        tr3=capture(db3/'transaction.json')
        check(tr3 and tr3[2]==self.uid and tr3[1]==0o600,'unsafe RC3-TL31 transaction')
        rc3=json.loads(raw(tr3))
        check(rc3['home']==str(self.home) and rc3['package']==MANIFEST3 and
              rc3['parent']==sha(data+raw(tr)+raw(saved)+raw(tr2)),'wrong RC3-TL31 transaction')
        check(set(rc3['after'])==set(rc3['before'])==set(PINS3)==set(SCOPE),'wrong RC3-TL31 scope')
        for k,h in PINS3.items():
            entry=rc3['after'][k]
            check(rc3['before'][k]==after.get(k) and sha(raw(entry))==h and
                  entry[1:4]==after[k][1:4] and entry[2]==self.uid and
                  not entry[1]&0o022,'unexpected RC3-TL31 '+k)
        after.update(rc3['after'])
        db4=self.root/RC4DB
        if self.live:
            secure(db4)
        status4=capture(db4/'status')
        check(status4 and status4[2]==self.uid and raw(status4)==b'installed','RC4-TL42 not active')
        tr4=capture(db4/'transaction.json')
        check(tr4 and tr4[2]==self.uid and tr4[1]==0o600,'unsafe RC4-TL42 transaction')
        rc4=json.loads(raw(tr4))
        check(rc4['home']==str(self.home) and rc4['package']==MANIFEST4 and
              rc4['parent']==sha(data+raw(tr)+raw(saved)+raw(tr2)+raw(tr3)),'wrong RC4-TL42 transaction')
        check(set(rc4['after'])==set(rc4['before'])==set(PINS4)==set(SCOPE),'wrong RC4-TL42 scope')
        for k,h in PINS4.items():
            entry=rc4['after'][k]
            check(rc4['before'][k]==after.get(k) and sha(raw(entry))==h and
                  entry[1:4]==after[k][1:4] and entry[2]==self.uid and
                  not entry[1]&0o022,'unexpected RC4-TL42 '+k)
        after.update(rc4['after'])
        for k,entry in after.items():
            check('..' not in Path(k.lstrip('@')).parts and not k.lstrip('@').startswith('/'),'bad path')
            if k.startswith('@') or (not install and k in SCOPE):
                continue
            check(self.file(k)==entry,'baseline drift '+k)
        return sha(data+raw(tr)+raw(saved)+raw(tr2)+raw(tr3)+raw(tr4)),after

    def check_package(self):
        base=self.base
        if self.live:
            secure(base)
            secure(base/'app')
        paths={'update.py','start.py','BUILD.txt','UPDATE-RU.md','iwx'}
        paths.update('app/'+f for f in FILES)
        expected={}
        for p in base.rglob('*'):
            check(not p.is_symlink(),'symlink in package')
            if p==base/'app' and p.is_dir():
                continue
            st=p.lstat()
            check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==self.uid
                  and not st.st_mode&0o022 and st.st_size<1024**2,'unsafe file '+p.name)
            if p.name!='SHA256SUMS' or p.parent!=base:
                expected[p.relative_to(base).as_posix()]=sha(p.read_bytes())
        check(set(expected)==paths,'wrong package file set')
        exact=''.join(expected[k]+'  '+k+'\n' for k in sorted(paths)).encode()
        check(exact==(base/'SHA256SUMS').read_bytes(),'damaged manifest or payload')
        check(b"V = '1.4.15 RUN217-RC5-TL62'" in (base/'app/axio.py').read_bytes(),'wrong release')
        info=(base/'BUILD.txt').read_text().splitlines()
        module=(base/'iwx').read_bytes()
        fields=dict(line.split('=',1) for line in info[1:])
        commit=fields.get('commit','')
        check(NATIVE_RC4==(fields.get('driver'),fields.get('run'),sha(module))
              and info[0]=='AX101 RUN217-RC5-TL62' and len(fields)==len(info)-1
              and fields.get('parent')=='bb4d5345aa027d2e3df2e86754df5f09aec0dbbe'
              and re.fullmatch('[a-f0-9]{40}',commit) and commit==APP_COMMIT and fields.get('driver')!=commit
              and re.fullmatch('[1-9][0-9]{0,18}',fields.get('run',''))
              and fields.get('target')=='illumos-c893fd03ad'
              and 'revision=TL61-TL62' in info and sha(module)!=NATIVE_RC3[2],
              'wrong RC5 provenance')
        check('installer=RUN217-RC5-TL62' in info and 'requires=RUN217-RC4-TL42' in info
              and 'expected-installed-iwx='+PIN[MOD] in info
              and 'expected-installed-firmware='+PIN[FW] in info
              and b'_ax219_join' in module and b'_ax218_health' in module and b'_ax220_fault' in module and b'RC4.148 ax216' in module and 'release=AX101-RUN217-Installer' in info and
              'new-iwx='+sha(module) in info and 'tray=1.4.15' in info and
              module[:6]==b'\x7fELF\x02\x01' and module[16:20]==b'\x01\0\x3e\0'
              and b'_ax217_action' in module and b'_ax217_scan' in module,
              'wrong driver or installer')
        return sha(exact)

    def verify_tx(self):
        snap=capture(self.snapshot)
        check(snap and snap[1]==0o600 and snap[2]==self.uid,'backup access')
        tx=json.loads(raw(snap))
        check(tx['home']==str(self.home) and tx['parent']==self.parent(False)[0],'parent chain changed')
        paths=set(SCOPE)
        for stage in ('before','after'):
            check(set(tx[stage])==paths,'bad transaction scope')
            for entry in tx[stage].values():
                if entry is not None:
                    raw(entry)
        return tx

    def observe(self,tx,partial):
        result={}
        for key,entry in tx['after'].items():
            now=self.file(key)
            check(now==entry or
                  partial and now==tx['before'][key],'subsequent change '+key)
            result[key]=now
        return result

    def rollback(self):
        if self.status()=='restored':
            self.parent(True)
            print('ALREADY_RESTORED')
            return
        check(self.status() in ('installed','installing','rolling_back'),'no active tray backup')
        tx=self.verify_tx()
        current=self.observe(tx,self.status()!='installed')
        self.mark('rolling_back')
        for k in reversed(list(current)):
            old=tx['before'][k]
            if current[k]!=old:
                self.file(k,old,current[k])
        for k in current:
            check(self.file(k)==tx['before'][k],'restore check '+k)
        self.parent(True)
        self.mark('restored')
        print('ROLLBACK=PASS RUN217-RC4 + TL42 / Tray 1.4.9. Перезагрузите систему вручную.')

    def install(self):
        package=self.check_package()
        if self.live:
            platform(self.user)
        if self.status()=='installed':
            tx=self.verify_tx()
            check(tx['package']==package,'different release, rollback first')
            self.observe(tx,False)
            print('ALREADY_INSTALLED')
            return
        check(self.status() in ('empty','restored'),'unfinished update, rollback first')
        parent,rc=self.parent(True)
        before={k:self.file(k) for k in SCOPE}
        after={}
        for key,prior in before.items():
            check(prior==rc.get(key),'pre-existing file '+key)
            attrs=prior[1:4] if prior else (0o444,self.uid,self.gid)
            path=self.base/'iwx' if key==MOD else self.base/'app'/Path(key).name
            after[key]=item(path.read_bytes(),*attrs)
        if self.live:
            secure(self.db)
        self.db.mkdir(mode=0o700,parents=True,exist_ok=True)
        for folder in (self.db,self.root/LIB,(self.root/MOD).parent):
            check(shutil.disk_usage(folder).free>=8*1024**2,'need 8 MiB free')
        tx=dict(home=str(self.home),parent=parent,package=package,
                before=before,after=after)
        if self.live:
            tx['backup_be']=backup_be()
        replace(self.snapshot,item(json.dumps(tx).encode(),0o600,self.uid,self.gid))
        check(self.verify_tx()==tx,'backup readback')
        if self.live:
            print('BACKUP_VERIFIED='+str(self.snapshot),flush=True)
        self.mark('installing')
        try:
            for k,entry in after.items():
                self.file(k,entry,before[k])
            self.observe(tx,False)
            self.mark('installed')
        except BaseException:
            self.rollback()
            raise
        print('BACKUP='+str(self.snapshot))
        print('INSTALL=PASS RUN217-RC5-TL62 Tray 1.4.15. Перезагрузите систему вручную.')

PROFILE='AX101 Wi-Fi Control'
ENDPOINT=PROFILE+':suser:cmd:::/usr/local/libexec/ax101-wifi-priv:uid=0'

def has_profile(output,username):
    # profiles(1) with a username prints a header, then one profile per
    # indented line. Also accept the exact inline form for the requested user.
    found=False
    for line in output.split('\n'):
        value=line.strip(' \t\r')
        if ':' in value:
            owner,value=value.split(':',1)
            if owner.strip(' \t')!=username:
                return False
            value=value.strip(' \t')
        if value==PROFILE:
            found=True
    return found

def platform(user):
    def run(*argv):
        try:
            return subprocess.check_output(argv,cwd='/',env=ENV,timeout=10,
                    stderr=subprocess.DEVNULL).decode().strip(' \r\n\t')
        except (OSError,subprocess.SubprocessError,UnicodeError) as exc:
            raise RuntimeError('platform check failed: '+argv[0]+' ('+type(exc).__name__+')') from None
    check(os.uname().version=='illumos-c893fd03ad','kernel mismatch')
    check(run('/usr/bin/isainfo','-k')=='amd64','kernel architecture')
    value=run('/usr/sbin/dladm','show-linkprop','-c','-o','VALUE','-p','_ax216_state','iwx0')
    m=re.fullmatch(r'([01])-([01])-([0-9]{1,3})-([0-9]{1,5})',value)
    check(m and int(m[2])<=int(m[1]) and int(m[3])<=255 and int(m[4])<=65535,'iwx0 ABI')
    profiles=run('/usr/bin/profiles',user.pw_name)
    check(has_profile(profiles,user.pw_name),'RBAC: missing AX101 Wi-Fi Control for '+user.pw_name)
    check(ENDPOINT in Path('/etc/security/exec_attr').read_text().split('\n'),'RBAC endpoint')
    check(run('/usr/bin/svcs','-H','-o','state','svc:/site/ax101:default')=='online','SMF offline or transitioning')
    run('/usr/bin/python3','-I','-B','-c',
        'import ssl,socket,gi;ssl.create_default_context();assert callable(socket.if_nametoindex);gi.require_version("Gtk","3.0");'
        'from gi.repository import Gtk,GLib,Gdk,GdkPixbuf,Pango,Gio;'
        'p=GdkPixbuf.PixbufLoader.new_with_type("svg");'
        'p.write(b\'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4"/></svg>\');'
        'p.close();raise SystemExit(0 if p.get_pixbuf() is not None and '
        'any(f.get_name()=="svg" for f in GdkPixbuf.Pixbuf.get_formats()) else 1)')

def backup_be():
    # Keep the existing BE, never activate, destroy or overwrite one.
    name='ax101-pre-217rc5-'+os.urandom(6).hex()
    print('BE_REQUEST='+name,flush=True)
    subprocess.run(['/usr/sbin/beadm','create',name],cwd='/',env=ENV,check=True)
    listing=subprocess.check_output(['/usr/sbin/beadm','list','-H',name],
                                   cwd='/',env=ENV,timeout=30).decode()
    rows=[line.split(';') for line in listing.splitlines() if line.strip()]
    check(len(rows)==1 and len(rows[0])>=7 and rows[0][0]==name and rows[0][2] in ('','-'),
          'cannot confirm inactive BE '+name)
    print('BACKUP_BE='+name,flush=True)
    return name


@contextlib.contextmanager
def hold(user,home):
    # The unprivileged child holds the same POSIX lock as either Tray
    # until commit / recovery or EOF on parent death.
    r,w=os.pipe()
    ack,send=os.pipe()
    pid=os.fork()
    if not pid:
        try:
            os.close(w)
            os.close(ack)
            if user:
                os.setgroups([])
                os.setgid(user.pw_gid)
                os.setuid(user.pw_uid)
                os.chdir('/')
            directory=home/'.local/share/ax101-216'
            check(directory.resolve()==directory,'unsafe tray directory')
            directory.mkdir(mode=0o700,parents=True,exist_ok=True)
            st=directory.stat()
            check(st.st_uid==os.getuid() and not st.st_mode&0o077,'unsafe tray directory')
            fd=os.open(str(directory/'tray.lock'),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
            st=os.fstat(fd)
            check(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and not st.st_mode&0o077
                  and st.st_nlink==1,'unsafe lock')
            fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            os.write(send,b'1')
            os.close(send)
            os.read(r,1)
            os._exit(0)
        except BaseException:
            os._exit(1)
    os.close(r)
    os.close(send)
    try:
        check(os.read(ack,1)==b'1','exit Tray first or check permissions')
        yield
    finally:
        os.close(ack)
        os.close(w)
        os.waitpid(pid,0)

def main():
    os.umask(0o077)
    check(os.getuid()==os.geteuid()==0 and len(sys.argv)==3 and sys.argv[1] in ('install','rollback')
          and sys.argv[2]=='admin','update.py install|rollback admin')
    user=pwd.getpwnam('admin')
    home=Path(user.pw_dir)
    check(user.pw_uid!=0 and home.is_absolute(),'desktop user')
    root=Path('/')
    if sys.argv[1]=='install':
        for tool in ('/sbin/dhcpinfo','/usr/sbin/route'):
            check(os.access(tool,os.X_OK),'missing '+tool)
    secure(root/DB)
    fd=os.open('/var/run/ax101-update.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    tx=Upgrade(root,home,BASE,user,True)
    with hold(user,home):
        op=sys.argv[1]
        helper=os.open('/var/run/ax101-control.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        fcntl.lockf(helper,fcntl.LOCK_EX|fcntl.LOCK_NB,2)
        getattr(tx,op)()

if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print('STOP',str(exc),file=sys.stderr)
        sys.exit(1)
