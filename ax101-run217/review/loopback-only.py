"""Additional in-process network guard for the synthetic Python replays."""
import sys, os, runpy, ipaddress
from pathlib import Path
assert os.geteuid()!=0 and __debug__
def local(event,args):
    if event=='socket.getaddrinfo':
        host=args[0]
    elif event in ('socket.connect','socket.sendto','socket.bind'):
        addr=args[1]
        if not isinstance(addr,tuple):
            return
        host=addr[0]
    else:
        return
    if host in ('localhost','::1','127.0.0.1'):
        return
    raise AssertionError('only loopback permitted')
sys.addaudithook(local)
sys.argv.pop(0)
sys.path.insert(0,str(Path(sys.argv[0]).resolve().parent))
runpy.run_path(sys.argv[0],run_name='__main__')
