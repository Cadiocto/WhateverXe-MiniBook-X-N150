"""Build the c893 devmap_unload body from a verified input. Only HAT,
rwlocks, optional failures and instrumentation are supplied by the test."""
from pathlib import Path
import subprocess as sp,sys
v=Path(__file__).resolve().parent
gate=Path(sys.argv[1])
headers=Path(sys.argv[2])/'usr/src/uts/common'
sha,name=(v/'../platform/sources.sha1').read_text().splitlines()[0].split()
p=gate/name
assert sp.check_output(['git','hash-object',str(p)],text=True).strip()==sha
print('Gate devmap_unload',name,sha)
s=p.read_text()
a=s.index('\nint\ndevmap_unload(')
f=s[a:s.index('\n}',a)+2].replace('devmap_unload(', 'c893_unload(')
def definitions(path, *names):
    lines=path.read_text().splitlines()
    out=[]
    for n in names:
        line,=[l for l in lines if l.startswith('#define') and len(l.split())>1 and l.split()[1].split('(')[0]==n]
        out.append(line)
    return '\n'.join(out)+'\n'
code=definitions(p,'round_down_p2','round_up_p2')
code+=definitions(headers/'sys/ddidevmap.h','DEVMAP_FLAG_LARGE')
code+=definitions(headers/'vm/hat.h','HAT_UNLOAD','HAT_UNLOAD_OTHER')
code+=definitions(headers/'vm/faultcode.h','FC_MAKE_ERR','FC_OBJERR')
code+='#define EINVAL 22\n#define PAGESIZE 4096\n#define TRACE_3(...)\n#define DEBUGF(...)\n'
code+=f+'\n'
Path('c893-body.c').write_text(code)
