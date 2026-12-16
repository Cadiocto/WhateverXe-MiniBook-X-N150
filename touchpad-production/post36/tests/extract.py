"""Build a test TU with verbatim candidate + pinned stream helpers."""
from pathlib import Path
import sys
driver=Path(sys.argv[1])
common=driver.parents[1]/'common'
def func(path, name):
    s=path.read_text()
    i=s.index('\n'+(' ' if '\n '+name+'(' in s else '')+name+'(')
    print(s[s.rindex('\n',0,i)+1:s.index('\n}',i)+2])
print(Path('tests/streams.h').read_text())
header=(common/'sys/stream.h').read_text()
for decl in ['struct iocblk {','struct copyreq {','struct copyresp {']:
    i=header.index(decl)
    print(header[i:header.index('\n};',i)+3])
if len(sys.argv)>2:
    for name in ['miocack','miocnak']:
        func(common/'io/strsun.c',name)
    func(common/'io/consms.c','consms_mux_ack')
    func(common/'io/consms.c','consmslrput')
    func(driver/'tp_iichid.c','tp_iichid_stream_wput')
    print(Path('tests/streams.c').read_text().split('static void check(')[0])
    print(Path('tests/negative.c').read_text())
    sys.exit(0)
for name in ['miocack','miocnak','mcopyin','mcopyout']:
    func(common/'io/strsun.c',name)
func(common/'io/consms.c','consms_mux_ack')
for name in ['emit_event','flow_event','publish_events','ioctl','stream_wput','stream_open','stream_close']:
    func(driver/'tp_iichid.c','tp_iichid_'+name)
print(Path('tests/streams.c').read_text())
