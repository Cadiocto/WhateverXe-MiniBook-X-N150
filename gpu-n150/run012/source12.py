"""Rebind K02 translation units and private dependencies to a clean, pinned port."""
import contextlib, io, json, subprocess as sp, sys, tempfile
from pathlib import Path
import consumer12 as c
from consumer12 import require, read, sha
import probe12, isolate


def check(repo,trial):
    def git(*args):
        return sp.check_output(['git',*args],cwd=repo,text=True).strip()
    require(git('rev-parse','HEAD')==probe12.P['drm'] and
            git('rev-parse','HEAD^{tree}')==probe12.TREE and
            not git('status','--porcelain','--untracked-files=all'),'pinned checkout')
    plan=read(c.UNITS)
    info=read(trial/'consumers.json')
    with tempfile.TemporaryDirectory() as h:
        tmp=Path(h)
        (tmp/'isolated').mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            isolate.prepare(repo,tmp/'isolated/copy')
        def verify(path,expected):
            if path.startswith('isolated/'):p=tmp/path
            else:
                require(path.startswith('drm/'),'unexpected tree')
                rel=path[4:]
                if rel.startswith('usr/src/uts/intel/drm_helpers/obj64/src/linux/'):
                    rel='usr/src/contrib/linux/'+rel.split('/obj64/src/linux/',1)[1]
                p=repo/rel
            require('..' not in p.parts and sha(p)==expected,path)
        count=0
        for path,digest in info['headers'].items():
            if path.startswith('sdk/') or '/sysinc/' in path:continue
            verify(path,digest)
            count+=1
        for row in plan['units']:
            mod,idx,src,obj,dep=row
            key=mod+'/'+Path(src).stem
            u=info['compiled'][key]
            verify(src,u['source'])
            expected=probe12.command(row,plan['flags'])
            prefix=['-aux-info',str(Path(c.BASE+obj).with_suffix('.aux'))]
            if not dep:prefix+=['-MD','-MF',str(Path(c.BASE+obj).with_suffix('.d'))]
            prefix=[expected[0],*prefix,*expected[1:]]
            log=trial/'consumer12'/key
            require(json.loads(log.with_suffix('.log').read_text(errors='replace').splitlines()[0])==prefix,key)
            items=log.with_suffix('.deps').read_text().replace('\\\n',' ').split(':',1)[1].split()
            require([str(Path(p).relative_to(c.BASE)) for p in items if p!=c.BASE+src]==u['headers'],key)
        require('typedef void *i915n_callb_id_t;' in
                (repo/'usr/src/uts/intel/io/i915n/illumos/i915_illumos_con.c').read_text(),'private alias')
        return dict(commit=probe12.P['drm'],tree=probe12.TREE,private_or_generated=count,
                    units_and_flags=len(plan['units']),candidate_objects={k:v['candidate_match'] for k,v
                    in info['compiled'].items() if 'candidate_match' in v})


if __name__=='__main__':print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
