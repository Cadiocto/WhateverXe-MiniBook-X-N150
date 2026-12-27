"""Reproduce the exact TL11 tree from the pinned public sources on a clean runner."""
from pathlib import Path
import os
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'ci'))
from host import (B, CI, EXPECTED, STAGE_PAIR_SHA256, common, require,
                  sha, stage, stage_pair_environment, tl04_ddi)


def main():
    require(sha(CI / 'stage_pair.py') == STAGE_PAIR_SHA256, 'pair generator changed')
    B.mkdir()
    drm, gate, baseline = B / 'drm', B / 'gate', B / 'baseline'
    common.checkout('https://github.com/isoriano1968/illumos-drm.git', drm,
                    EXPECTED['drm'], EXPECTED['drm_tree'])
    common.checkout('https://github.com/illumos/illumos-gate.git', gate,
                    EXPECTED['gate'], EXPECTED['gate_tree'])
    mapfile = gate / 'usr/src/uts/common/mapfiles/ddi.mapfile'
    common.verify(mapfile, EXPECTED['ddi_map_sha256'])
    common.verify(drm / 'Cargo.lock', '22f1b1cca5e9f88e32009c86f85839ec183387c7d09e26e2b5617db640915b4f')
    cargo = B / 'cargo'
    env = dict(os.environ, RUSTUP_TOOLCHAIN='stable', CARGO_NET_GIT_FETCH_WITH_CLI='true',
               CARGO_NET_RETRY='3', CARGO_HOME=str(cargo))
    sp.run(['cargo', 'vendor', '--locked', '--versioned-dirs', '../vendor'],
           cwd=drm, env=env, check=True)
    sp.run([sys.executable, '-IB', CI / 'stage_pair.py', CI.parent, drm, baseline],
           env=stage_pair_environment(mapfile), check=True)
    tl04_ddi.prepare(cargo, baseline)
    stage(baseline, gate, B / 'pair', 'stock')


if __name__ == '__main__':
    main()
