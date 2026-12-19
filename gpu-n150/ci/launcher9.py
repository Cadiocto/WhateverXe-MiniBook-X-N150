"""Limit starter transfers only. The VM's own boot/build deadlines are separate."""


def bounded_download(url, dest, debug=False):
    import os
    import subprocess
    import tempfile
    import time
    from pathlib import Path
    if not url.startswith('https://github.com/anyvm-org/openindiana-builder/releases/download/'):
        return original_download(url, dest, debug)
    # The disk was assembled and verified in prepare. Never fetch image pieces here.
    if '.qcow2' in url:
        raise RuntimeError('unexpected image download')
    target = Path(dest)
    for attempt in range(4):
        print('Launcher transfer attempt', attempt+1, flush=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as folder:
            tmp = Path(folder)/'pending'
            try:
                result = subprocess.run(
                    ['curl', '--proto', '=https', '--proto-redir', '=https', '-fsSL',
                     '--connect-timeout', '15', '--max-time', '60', '--output', str(tmp),
                     '--write-out', '%{http_code}', url], timeout=70,
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                if result.returncode == 0 and result.stdout == b'200' and tmp.is_file() and tmp.stat().st_size:
                    tmp.chmod(0o600)
                    os.replace(tmp, target)
                    return True
                if result.stdout == b'404':
                    return False
                print('Launcher incomplete transfer', result.returncode, flush=True)
            except subprocess.TimeoutExpired:
                print('Launcher deadline expired', flush=True)
        if attempt != 3:
            time.sleep(2**(attempt+1))
    return False


def patch(source):
    import inspect
    marker = 'def download_file(url, dest, debug=False):'
    if source.count(marker) != 1 or 'original_download(' in source:
        raise ValueError('unexpected launcher version')
    wrapper = inspect.getsource(bounded_download).replace('def bounded_download(', 'def download_file(')
    return source.replace(marker, wrapper+'\n\n'+marker.replace('download_file', 'original_download'))
