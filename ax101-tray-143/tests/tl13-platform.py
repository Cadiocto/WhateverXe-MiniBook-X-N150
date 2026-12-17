"""Replay profiles(1) from the owner's incident, plus boundary checks on the actual installer."""
import unittest,sys,types,subprocess,importlib.util,contextlib
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('candidate',Path(sys.argv.pop(1)).absolute()/'update.py')
u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
PROFILE='AX101 Wi-Fi Control'
EXEC='AX101 Wi-Fi Control:suser:cmd:::/usr/local/libexec/ax101-wifi-priv:uid=0'
REAL="""admin:
AX101 Wi-Fi Control
Console User
Desktop Removable Media User
Suspend To RAM
Suspend To Disk
Brightness
CPU Power Management
Network Autoconf User
Basic Solaris User
All
"""
def invoke(profiles=REAL,entry=EXEC,kernel='illumos-c893fd03ad',arch='amd64',abi='1-1-6-2437',smf='online',fail=None,realgtk=False):
    commands={('/usr/bin/isainfo','-k'):arch,
        ('/usr/sbin/dladm','show-linkprop','-c','-o','VALUE','-p','_ax216_state','iwx0'):abi,
        ('/usr/bin/profiles','admin'):profiles,
        ('/usr/bin/svcs','-H','-o','state','svc:/site/ax101:default'):smf}
    seen=[]
    def cmd(args,**kw):
        assert kw['cwd']=='/' and kw['env']['LC_ALL']=='C' and 0<kw['timeout']<=30
        seen.append(args[0])
        if args[0]==fail:
            raise subprocess.CalledProcessError(1,args)
        if args[0]=='/usr/bin/python3':
            assert args[1:4]==('-I','-B','-c') and 'Gtk' in args[4] and 'svg' in args[4]
            return real(args,**kw) if realgtk else b''
        return commands[args].encode()
    def read(path,*args,**kwargs):
        assert path==Path('/etc/security/exec_attr')
        return entry
    real=subprocess.check_output
    with patch.object(u.os,'uname',return_value=types.SimpleNamespace(version=kernel)),patch.object(u.subprocess,'check_output',side_effect=cmd),patch.object(Path,'read_text',read):
        u.platform(types.SimpleNamespace(pw_name='admin'))
    assert seen==[k[0] for k in commands]+['/usr/bin/python3']
class Platform(unittest.TestCase):
    def no(self,**kwargs):
        with self.assertRaises((RuntimeError,subprocess.SubprocessError)):
            invoke(**kwargs)
    def test_owner_multiline(self):
        invoke()
    def test_illumos_indented(self):
        invoke(profiles='admin:\n'+''.join('          '+v+'\n' for v in REAL.splitlines()[1:]))
    def test_single_line(self):
        for v in [PROFILE,'admin: '+PROFILE,'admin :'+PROFILE,'admin:\t'+PROFILE+'   \r\n']:
            with self.subTest(v=v):invoke(profiles=v)
    def test_no_profile(self):
        for v in ['', 'admin:',REAL.replace(PROFILE,''),'All','admin: All']:
            self.no(profiles=v)
    def test_similar_names(self):
        for v in (PROFILE+' Extra',PROFILE.lower(),'X'+PROFILE,PROFILE+'s','AX101  Wi-Fi Control','AX101 Wi-Fi Control privs=all',PROFILE+'\x00',PROFILE+',All','foo:'+PROFILE):
            with self.subTest(v=v): self.no(profiles='admin: '+v+'\n')
    def test_wrong_owner(self):
        for v in ['guest: '+PROFILE,'guest:\n'+PROFILE,'admin:\nAll\nother:\n'+PROFILE,'admin: '+PROFILE+'\nother: All']:
            with self.subTest(v=v):self.no(profiles=v)
    def test_endpoint(self):
        for v in ('',EXEC+'0','#'+EXEC,EXEC.replace('uid=0','uid=1'),EXEC.replace('priv:', 'prive:'),EXEC.replace('suser','other')):
            self.no(entry=v)
        invoke(entry='#comment\n'+EXEC+'\n')
    def test_kernel_architecture(self):
        self.no(arch='i386')
        self.no(arch='amd64 i386')
        self.no(kernel='illumos-other')
        invoke(arch='amd64\n')
    def test_abi(self):
        for v in ['0-0-0-0','1-0-0-0','1-1-255-65535','1-1-36-5180\n']:
            invoke(abi=v)
        for v in ('','0-1-6-2437','1-1-256-0','1-1-1-65536','1-1-1-1\n1-1-2-2','1-1-1','1-2-1-1'):
            self.no(abi=v)
    def test_smf(self):
        invoke(smf='online        \n')
        for v in ['online*','maintenance','offline','disabled','online\noffline','']:
            self.no(smf=v)
    def test_failing_commands(self):
        for v in ('/usr/bin/isainfo','/usr/sbin/dladm','/usr/bin/profiles','/usr/bin/svcs','/usr/bin/python3'):
            self.no(fail=v)
    def test_real_gtk_import(self):
        invoke(profiles='admin: '+PROFILE,realgtk=True)
if __name__=='__main__':unittest.main(verbosity=2)
