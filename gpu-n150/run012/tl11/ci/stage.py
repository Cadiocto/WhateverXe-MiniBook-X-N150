"""Reproduce TL11 from the original TL05 pair and clean c893, without user archives."""
from pathlib import Path
import json, shutil, tempfile, subprocess as sp, sys, os, hashlib

HERE = Path(__file__).resolve().parent
V = HERE.parent
CI = V.parents[1] / 'ci'
sys.path.insert(0, str(CI))
from stage_pair import verify_exports, read_receipt, measure_export
from a01_contracts import EXPECTED, STAGE_PAIR_TREES, STAGE_PAIR_A0_TREE, stage_pair_manifests_match
from tl04_ddi import verify, require


def file_hash(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stage(base, gate, output, profile):
    receipt = read_receipt(base/'INPUTS.json')
    verify_exports(base, receipt)
    verify(base)
    require(profile in ('stock', 'paired'), 'profile')
    require(receipt['trees'] == STAGE_PAIR_TREES and receipt['a0_tree'] == STAGE_PAIR_A0_TREE
            and stage_pair_manifests_match(receipt['manifests']), 'TL05 source pins')
    git = ['git','-C',str(gate)]
    require(sp.check_output(git+['rev-parse','HEAD','HEAD^{tree}'], text=True).split()
            == [EXPECTED['gate'],EXPECTED['gate_tree']], 'c893 tree')
    sp.run(git+['diff','--exit-code','HEAD','--'], check=True)
    require(not sp.check_output(git+['ls-files','--others','--exclude-standard']), 'untracked Gate source')
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        tmp = Path(tmp)
        for script, args in [
            ('tl07/stage.py',[base,gate,tmp/'seven']),
            ('tl09/stage.py',[tmp/'seven',tmp/'nine']),
            ('tl10/stage.py',[tmp/'nine',tmp/'ten']),
            ('tl11/native/prepare.py',[tmp/'ten',output,profile,'--c893',gate])]:
            sp.run([sys.executable,'-IB',V.parent/script,*args],check=True)
    data = json.loads((output/'profile.json').read_text())
    require(data['gate_files_checked'] and data['profile']==profile, 'native profile')
    require(data['units']==data['units_checked'], 'TU')
    for label in ('A0','A1'):
        tree = output/label
        require(measure_export(tree)[0] == data['module_trees'][label], 'TL11 '+label)
        (output/(label+'.sha256')).write_text(''.join(
            file_hash(f)+'  '+str(f.relative_to(tree))+'\n'
            for f in sorted(tree.rglob('*')) if f.is_file()))
    # Keep baseline and derived manifests distinct even in the guest collector.
    shutil.copyfile(base/'INPUTS.json',output/'INPUTS.json')
    for a in ('A0','A1'):
        shutil.copyfile(base/(a+'.sha256'),output/('baseline-'+a+'.sha256'))
    print('TL11 verified',profile,data['module_trees'],flush=True)


if __name__ == '__main__':
    stage(*(Path(x).absolute() for x in sys.argv[1:4]),sys.argv[4])
