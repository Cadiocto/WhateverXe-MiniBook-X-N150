"""Use the exact profiles(1) formatting code. Supply the NSS records locally."""
import hashlib,os,sys,runpy,subprocess,tempfile
from pathlib import Path
src=Path(sys.argv.pop(2))
assert len(sys.argv)==2
prog=runpy.run_path(str(Path(__file__).with_name('tl13-platform.py')))
b=src.read_bytes()
assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()=='265fd0c22ebea4c9ea670ce5efa2391a8fcf0d49'
lines=b.decode().splitlines(True)
extract=lambda first,last:''.join(lines[first-1:last])
# Supply only the external NSS dependency, errors and unused privilege lookup.
code='''#include <stdio.h>
#include <unistd.h>
#include <locale.h>
#include <libintl.h>
typedef void kva_t;
#define PROFATTR_PRIVS_KW "privs"
static char *kva_match(kva_t *a, const char *k) { (void)a; (void)k; return NULL; }
static void usage(void) {}
static int show_profs(char *, int);
static void print_profile_privs(kva_t *);
'''+extract(39,51)+extract(60,123)+extract(263,273)+'''
static int show_profs(char *user, int flags) {
    (void)user;
    int count=0;
    char *items[]={"AX101 Wi-Fi Control", "Console User", "Desktop Removable Media User",
        "Suspend To RAM","Suspend To Disk","Brightness","CPU Power Management",
        "Network Autoconf User","Basic Solaris User","All",NULL};
    for (int i=0;items[i];i++) show_profs_callback(items[i],NULL,&flags,&count);
    return count==10 ? 0 : 1;
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'profiles'
    subprocess.run(['cc','-Wall','-Werror','-x','c','-o',p,'-'],input=code.encode(),check=True)
    for extra in (['admin'],[]):
        out=subprocess.check_output([p]+extra,env={'LC_ALL':'C'}).decode()
        print('profiles',extra,repr(out))
        expected=prog['REAL'].strip().splitlines()[0 if extra else 1:]
        assert [x.strip() for x in out.splitlines()]==expected
        prog['invoke'](profiles=out)
    print('PASS target profiles.c formatting (NSS rows supplied), SHA-1 verified, both outputs accepted')
