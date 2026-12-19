"""Supplemental local line sample. Run unprivileged with Python 3.13 -IB."""
import sys, os, runpy, json
from pathlib import Path
assert sys.platform=='linux' and os.getuid() and __debug__
root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
path=(root/sys.argv[3]).resolve()
assert path.parent.name in {'tests','diagnostics'} and path.parent.parent==root
sys.path.insert(0,str(path.parent))
sys.argv=[str(path),*sys.argv[4:]]
seen={}
prefix=str(root)+'/'
def observe(code,line):
    name=code.co_filename
    if name.startswith(prefix):
        seen.setdefault('ax101-run217/'+name[len(prefix):],set()).add(line)
    return sys.monitoring.DISABLE
m=sys.monitoring
m.use_tool_id(4,'sample')
m.register_callback(4,m.events.LINE,observe)
m.set_events(4,m.events.LINE)
try:
    runpy.run_path(str(path),run_name='__main__')
finally:
    m.set_events(4,0)
    out.write_text(json.dumps({k:sorted(v) for k,v in seen.items()},sort_keys=True)+'\n')
