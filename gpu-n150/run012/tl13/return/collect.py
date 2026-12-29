# SPDX-License-Identifier: MIT
"""Recover the exact bound JSON after either a failed or successful rehearsal."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import persistent as p


def collect(repo,folder,head,run,attempt):
    meta,doc=p.receipt.read_archive(repo,folder,head,run,attempt)
    if doc['status']=='incomplete':
        meta['status']='INCOMPLETE'
        meta['boots']=len(doc['runs'])
        meta['failed']=[row['id'] for row in doc['runs'] if row.get('ok') is not True]
    else:
        meta['status']=p.verify_archived(doc,repo,head)
    return dict(receipt=meta,report=doc)


if __name__=='__main__':
    repo,folder,head,run,attempt=sys.argv[1:]
    print(json.dumps(collect(Path(repo),Path(folder),head,int(run),int(attempt)),
                     indent=2,sort_keys=True))
