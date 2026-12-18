"""Static checks and inventory solely for the R7-F02 userland VM."""
from pathlib import Path
import json
from focus_stage import EXTRA
from review_components import trials, load, check


def inspect(ev, output):
    result = trials(ev,True)
    check(result['gmmlib']['status']=='PASS' and
          result['gmmlib']['objects']['libigdgmm.so.12']['symbol']=='InitializeGmm','GMM')
    check((ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes(),'IPS')
    text = (ev/'gmm-edits.txt').read_bytes()
    check(text==(Path(__file__).resolve().parents[1]/'evidence/run007/gmm-edits.txt').read_bytes(),
          'edits')
    check({n:v['sha256'] for n,v in load(ev/'userland-deps.json').items()}==EXTRA,'F inputs')
    doc = dict(scope='USERLAND ONLY',components=result,installed_system_packages=False,
               kernel='NOT REBUILT',runtime='NOT TESTED')
    if output is not None:
        output.mkdir(exist_ok=True)
        for folder in (ev,output):
            (folder/'userland.json').write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n')
    return doc


if __name__=='__main__':
    print(inspect(Path('evidence'),Path('outputs'))['scope'])
