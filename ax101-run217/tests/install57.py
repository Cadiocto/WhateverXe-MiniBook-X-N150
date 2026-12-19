"""Execute only hash preflight of the real INSTALL.txt inside temporary directories."""
import hashlib,shlex,tempfile,sys,os,pwd,types,zipfile
from pathlib import Path
from unittest.mock import patch
assert os.geteuid()!=0 and __debug__
k=Path(sys.argv[1])
name='AX101-RUN217-RC5-TL66-Installer.zip'
real=(k/name).read_bytes()
old=(k/'Recovery/TL42/AX101-RUN217-Installer.zip').read_bytes()
sha=hashlib.sha256(real).hexdigest()
args=shlex.split((k/'INSTALL.txt').read_text())
assert len(args)==6 and args[:5]==['/usr/bin/python3','-ISB','-X','utf8','-c']
cmd=args[5]
assert cmd.count(name)==3 and cmd.count(sha)==1 and len(real)<=1048576
for case in ('old_same_name','tampered','bad_instruction','duplicate','other_name','matched'):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        home=root/'Downloads'
        home.mkdir()
        (home/('wrong.zip' if case=='other_name' else name)).write_bytes(old if case=='old_same_name'
            else real[:-1]+bytes([real[-1]^1]) if case=='tampered' else real)
        if case=='duplicate':(root/name).write_bytes(real)
        files=lambda:{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in root.rglob('*') if f.is_file()}
        before=files()
        called=[]
        line=cmd.replace(sha,'0'*64) if case=='bad_instruction' else cmd
        exists=os.path.lexists
        def enter(code):
            assert env['verified_zip']==real and env['expected_sha256']==sha
            with zipfile.ZipFile(k/name) as z:assert code==z.read('AX101-RUN217-Installer/start.py')
            called.append(True)
        env={'exec':enter,'__name__':'__main__'}
        with patch.object(pwd,'getpwnam',return_value=types.SimpleNamespace(pw_dir=td)), \
             patch.object(os,'getuid',return_value=0),patch.object(os,'geteuid',return_value=0), \
             patch.object(os.path,'lexists',side_effect=lambda p:not p.startswith('/var/tmp/') and exists(p)):
            try:exec(line,env)
            except SystemExit as exc:
                if case in ('duplicate','other_name'):assert 'expected one' in str(exc)
                else:assert case!='matched' and str(exc)=='STOP SHA256'
        assert called==([True] if case=='matched' else []) and files()==before
        print('PREFLIGHT57',case,'PASS')
