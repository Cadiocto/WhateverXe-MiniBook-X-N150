"""Inspect the two private KMOD copies with the normal static checks."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import inspect_elf

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run005'))
from compare import compare


def main():
    e = Path('evidence')
    dst = e/'isolated'
    original = Path('static-inputs')
    required = [dst/'links.json',original/'isolated/headless',original/'isolated/display']
    if not all(p.is_file() for p in required):
        raise ValueError('incomplete isolated link, inspect guest.exit and guest.log')
    shutil.copyfile(e/'original.sha256', dst/'original.sha256')
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        modules = tmp/'modules'
        modules.mkdir()
        # The same providers are visible to both sets of consumers.
        for p in (original/'modules').iterdir():
            src = original/'isolated'/p.name if p.name in ('headless','display') else p
            (modules/p.name).symlink_to(src.resolve())
        (tmp/'providers').symlink_to((original/'providers').resolve(),target_is_directory=True)
        inspect_elf.E, inspect_elf.S, inspect_elf.O = dst,tmp,tmp/'out'
        inspect_elf.NEED = {k:inspect_elf.NEED[k] for k in ('display','headless')}
        if inspect_elf.main():
            raise ValueError('isolated inspection')
    summary = compare(e)
    (dst/'comparison.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
    print(summary)


if __name__ == '__main__':
    main()
