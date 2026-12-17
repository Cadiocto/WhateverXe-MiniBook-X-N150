"""Compare native CTF member names and bit offsets. Guest symbols and type IDs are local."""
import re
import sys
from pathlib import Path

TYPES='mutex _kthread proc uio iovec ddi_device_acc_attr ddi_dma_attr cb_ops dev_ops modldrv modlinkage dev_info'.split()


def layout(path):
    structs={}
    current=None
    for line in path.read_text(errors='replace').splitlines():
        if not line.startswith('\t'):
            current=None
        m=re.match(r'^  [<\[]\d+[>\]] struct (\w+) \((\d+) bytes\)',line)
        if m and m[1] in TYPES:
            current=m[1]
            if current in structs:
                raise ValueError('Ambiguous '+current+' in '+str(path))
            structs[current]={'#size':int(m[2])}
        if current and line.startswith('\t'):
            field=re.match(r'^\t([^\t ]+) type=\d+ off=(\d+) bits',line)
            if field:
                key=field[1]
                if key in structs[current]:
                    raise ValueError('Ambiguous member '+key)
                structs[current][key]=int(field[2])
    return structs


def compare(left,right):
    a,b=map(layout,(left,right))
    errors=0
    print('struct\tleft_bytes\tright_bytes\tleft_members\tright_members\tdifferences')
    for name in TYPES:
        x,y=a.get(name,{}),b.get(name,{})
        diff=[f"{key}={x.get(key)}:{y.get(key)}" for key in sorted(x.keys()|y.keys()) if x.get(key)!=y.get(key)]
        if min(len(x),len(y))<2:
            diff.append('incomplete')
        errors+=bool(diff)
        print(name,x.get('#size'),y.get('#size'),max(0,len(x)-1),max(0,len(y)-1),','.join(diff) or 'none',sep='\t')
    return int(errors!=0)


if __name__=='__main__':
    sys.exit(compare(*map(Path,sys.argv[1:])))
