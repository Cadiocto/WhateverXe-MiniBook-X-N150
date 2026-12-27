"""Refuse stale kernel exports even when the desktop smoke tests pass."""
import sys
from pathlib import Path

here = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(here))
from stage import measure_export, require

def verify(view):
    rows = [line.split() for line in (here / 'trees.txt').read_text().splitlines()]
    require([r[0] for r in rows] == ['A0','A1','gate','ddi'], 'manifest')
    for name, _, expected in rows:
        if name == 'gate':
            continue  # extra generated pci_strings.h, verified while staging
        root = view / 'work' / name
        actual = measure_export(root)[0]
        require(actual == expected, f'desktop {name} tree {actual}, expected {expected}')
        print('desktop', name, actual, flush=True)

if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve(strict=True))
