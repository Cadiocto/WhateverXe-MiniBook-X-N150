#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Delete one callback relocation at a time from the readelf text of each console."""
from pathlib import Path
import re
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import entry as e


def regress(review,digest):
    e.rv.verify(review,digest)
    with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(review) as z:
        path=Path(work)/'sample.elf'
        for profile in e.rv.PROFILES:
            path.write_bytes(e.rv.read(z,'profiles/'+profile+'/providers/vgatext.elf'))
            symbols=e.tool('nm','-Sa',path)
            relocs=e.tool('readelf','-rW',path)
            result=e.tables(symbols,relocs)
            rows=relocs.splitlines(True)
            refused=0
            active=False
            for i,line in enumerate(rows):
                if line.startswith("Relocation section "):
                    active=line.startswith("Relocation section '.rela.data'")
                if not active or not re.match(r'^\s*[0-9a-f]{16}\s',line):
                    continue
                try:
                    e.tables(symbols,''.join(rows[:i]+rows[i+1:]))
                except ValueError:
                    refused+=1
            e.require(refused==sum(map(len,result.values()))==21,'did not account for each callback')
            print(profile,refused,'callback omissions refused')


if __name__=='__main__':
    regress(Path(sys.argv[1]),sys.argv[2])
