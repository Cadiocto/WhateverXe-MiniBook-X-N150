import tempfile, subprocess, sys
from pathlib import Path
from capture import extract
here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()/'usr/src/uts/intel/tp_iichid'
data=bytes(i%251 for i in range(686))
lines=['DESC %d %s'%(i,data[i:i+16].hex()) for i in range(0,686,16)]
assert extract(lines[::-1])==data
for corrupt in (lines[1:],lines+lines[:1],lines[:-1]+['DESC 672 00']):
    try: extract(corrupt)
    except ValueError:pass
    else:raise SystemExit('bad descriptor accepted')
print('PASS synthetic reassembly, missing, duplicate and short records')
for flags in ([],['fbt']):
    s=subprocess.check_output(['python3',here/'capture.py','script',*flags],text=True)
    assert s.count('printf("DESC ')==43 and 'tick-20s' in s and ('consmslrput' in s)==bool(flags)
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'inventory'
    subprocess.run(['cc','-std=c99','-Wall','-Werror','-I',src,here/'inventory.c',src/'tp_hid_layout.c','-o',exe],check=True)
    file=Path(d)/'synthetic'
    file.write_bytes(bytes.fromhex('050d090ea101850809521500250375089501b102c0'))
    out=subprocess.check_output([exe,file],text=True)
    print(out)
    assert 'type=3 id=8 bits=8 bytes_with_id=2' in out and 'usage=d:52-52' in out
    file.write_bytes(file.read_bytes()[:-1])
    assert subprocess.run([exe,file]).returncode==1
    print('PASS synthetic feature inventory and truncated collection')
