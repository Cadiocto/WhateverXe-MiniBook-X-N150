"""Re-validate finished parts of U01 while requiring the original failed transfer."""
import json,sys
from pathlib import Path
import inspect9 as i
from contract import require,GPU


def check(ev):
    rows=i.load(ev/'r8-trials.json')
    report=i.audit(ev)
    require(report['failed']==['relocate'] and report==i.load(ev/i.FILE),'U01 result')
    row,log=i.desktop.read(ev,'relocate')
    require(row['rc']==1 and row['commands'][0][0]=='elfedit' and
            'elfedit: invalid option -- e' in log and 'Update the ELF header of ELF files' in log,
            'GNU tool failure')
    errors=(GPU/'evidence/run009/R9-U01-errors.log').read_text().splitlines()
    require(all(line in log+i.desktop.read(ev,'interlock')[1] for line in errors),'diagnostic')
    server=i.glx(ev,rows)
    media=i.media_review.audit(ev)
    require('graph' in media and media['elf']['drm_imports'][-1]=='drmIoctl','providers')
    return dict(status='FAIL',failed=report['failed'],glx=server,media=media,
                compatibility=i.compatibility(ev,rows),loaded='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),indent=2,sort_keys=True))
