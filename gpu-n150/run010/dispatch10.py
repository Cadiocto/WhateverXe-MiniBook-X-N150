"""Use exact MPL-2.0 dispatcher excerpts in a temporary Rust harness only."""
from pathlib import Path
import hashlib, subprocess as sp, tempfile,sys
HERE=Path(__file__).resolve().parent
PINS={
    'ioc.rs':('drm-uapi','98e48b96a9423b16666d24883a27abc7d02ba575eabbd3b42b78a7b767a18080'),
    'ioctl.rs':('drm-core','b9732271eabc89f121f981d5641b86d3c45e644a840bbcf9bfd3589a389eac9f'),
    'uaccess.rs':('drm-core','a3876bbc702bc7da0c82ef00ebff711623f648554fad8964b71ab88cb91f497d'),
    'cdriver.rs':('drm_core','3c8fa1e033559071abd7d65409c18a6a61af3db7b9acf043f0bde5f6f9a20394')
}


def prepare(source,d):
    slices={}
    for name,(component,h) in PINS.items():
        raw=(source/component/'src'/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=h:
            raise ValueError(name+' drift')
        slices[name]=raw.decode().splitlines(keepends=True)
    (d/'ioc.rs').write_text(''.join(slices['ioc.rs']))
    l=slices['ioctl.rs']
    (d/'lookup.inc').write_text(''.join(l[:3]+l[207:268]+l[275:352]))
    u=slices['uaccess.rs']
    (d/'arg.inc').write_text(''.join(u[:3]+u[39:172]))
    call=''.join(slices['cdriver.rs'][52:86])
    src=(HERE/'dispatch10.rs').read_text().replace('    // CALL_BODY',call)
    (d/'test.rs').write_text(''.join(slices['cdriver.rs'][:3])+src)


def exercise(root,rust):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        prepare(root,d)
        sp.run([*rust,'--edition=2021','-C','overflow-checks=yes',d/'test.rs','-o',d/'probe'],check=True)
        for word in ('80106446','c0106446'):
            text=sp.check_output([d/'probe',word],text=True,timeout=45)
            if len(text.splitlines())!=65 or not text.endswith('PASS '+word+' 64 cases and 2 lookup rejections, no device\n'):
                raise ValueError('incomplete dispatcher')
            print(text,end='')


if __name__=='__main__':
    exercise(Path(sys.argv[1]),sys.argv[2:])
