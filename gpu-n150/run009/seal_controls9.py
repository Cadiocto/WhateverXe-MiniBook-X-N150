"""Re-run the unchanged host seal on disposable copies of a successful VM result."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
from contract import require, GPU


def mutate(folder, case):
    if case == 'original':
        return
    if case == 'wrong-scope':
        (folder/'request.json').write_text('{"stage":"R9-U05","scope":"ABC"}')
    elif case == 'no-request':
        (folder/'request.json').unlink()
    elif case == 'missing-log':
        (folder/'r8-mesa.log').unlink()
    elif case == 'changed-packages':
        with (folder/'packages-after.txt').open('ab') as f:
            f.write(b'changed\n')
    elif case in ('pad', 'keysym'):
        path = folder/'moved9.xkm'
        raw = bytearray(path.read_bytes())
        raw[1149 if case == 'pad' else 1336] ^= 1
        path.write_bytes(raw)
    else:
        path = folder/'r8-trials.json'
        trials = json.loads(path.read_bytes())
        if case == 'wrong-gl':
            trials['final']['pkg']['gl'] = '21.3.9'
        elif case == 'wrong-libdir':
            trials['va_x11']['private_pc']['gl']['lib'] = '/usr/lib/amd64'
        elif case == 'no-media':
            del trials['media']
        elif case == 'false-pass':
            require(trials['interlock']['status'] == 'PASS', 'positive baseline')
            trials['interlock']['rc'] = 1
        else:
            raise ValueError(case)
        path.write_text(json.dumps(trials))


def controls(ev):
    expected = json.loads((ev/'status.json').read_bytes())
    require(expected['execution'] == 'PASS' and expected['stage'] == 'R9-U05', 'U05 only')
    original = (ev/'r9-review.json').read_bytes()
    require(not json.loads(original)['failed'], 'retained positive inspection')
    env = dict(os.environ, **{k+'_OUTCOME':'success' for k in ('PREPARE','HOSTED','VM','INSPECT')})
    results = {}
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        for folder in ('ci','run006','run007','run008','run009','evidence/run007',
                       'evidence/run008','evidence/run009'):
            shutil.copytree(GPU/folder, root/'gpu-n150'/folder)
        ci = root/'gpu-n150/ci'
        shutil.copy(ev/'request.json', ci/'request.json')
        for case in ('original','no-request','wrong-scope','wrong-gl','wrong-libdir','no-media',
                     'missing-log','false-pass','changed-packages','pad','keysym'):
            with tempfile.TemporaryDirectory(dir=root) as sub:
                base = Path(sub)
                e = base/'evidence'
                out = base/'outputs'
                shutil.copytree(ev, e)
                out.mkdir()
                for path in ('status.json','STATUS.txt','manifest.json','SHA256SUMS.txt'):
                    (e/path).unlink()
                (out/'r9-review.json').write_bytes(original)
                mutate(e, case)
                result = sp.run([sys.executable,'-B',ci/'seal.py'], cwd=base, env=env,
                                text=True, capture_output=True, timeout=90)
                good = case == 'original'
                require(result.returncode == (0 if good else 1) and
                        'Traceback' not in result.stdout+result.stderr, case+' seal exit')
                status = json.loads((e/'status.json').read_bytes())
                require((e/'r9-review.json').read_bytes() == (out/'r9-review.json').read_bytes()
                        == original and (out/'manifest.json').exists() == good and
                        (out/'SHA256SUMS.txt').exists() == good, case+' output')
                require(status == expected if good else status['execution'] == 'FAIL', case)
                code = {'no-request':'REQUEST_MISSING','wrong-scope':'REQUEST_INVALID_SCOPE'}.get(case)
                require(status.get('error') == code, case+' diagnostic')
                for target in ([e,out] if good else [e]):
                    sp.run(['sha256sum','-c','--strict','--quiet','SHA256SUMS.txt'],cwd=target,check=True)
                results[case] = [result.returncode, status['execution'], code]
    return results


if __name__ == '__main__':
    print(json.dumps(controls(Path(sys.argv[1])), indent=2))
