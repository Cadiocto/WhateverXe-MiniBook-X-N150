"""Preserve the complete native logs, summarize the first failed command for Actions."""
from collections import deque
from pathlib import Path
import re
import sys

ERROR = re.compile(r'\b(?:error\b|fatal\b|failed\b|undefined reference|'
                   r'unresolved symbol|cannot find|traceback\b|panic(?:ked)?\b)', re.I)


def brief(path):
    printed = 0
    tail = deque(maxlen=6)
    with path.open('rb') as f:
        for i,raw in enumerate(f,1):
            line = raw[:1000].decode('utf-8','replace').strip().replace('\0','')
            if not line or line.startswith('+ /') or line.endswith('--> Job errors') or (line.startswith('/var/tmp/') and '/onbld/bin/' in line):
                continue
            row = f'{path.name}:{i}  {line[:440]}'
            tail.append(row)
            if printed<32 and ERROR.search(line):
                print(row)
                printed+=1
    if not printed:
        for row in tail:
            print(row)


if __name__ == '__main__':
    base=Path(sys.argv[1])
    for suffix in ('.stderr','.stdout'):
        brief(Path(str(base)+suffix))
