"""Check a paper recovery plan. Contains no system queries or activation capability."""
from pathlib import Path
import json
ROTFB='db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720'
PHASES=['inventory','prove_isolation','prove_independent_reset','baseline','consume_once',
        'trial','reset','default_boot','verify_all_21']
PROOFS=['abi','panel','power_cycle','one_shot_consumed_before_trial','early_console',
        'private_mounts','rollback_test','input_baseline','independent_review','owner_approval']


def review(obj):
    errors=[]
    if type(obj) is not dict or set(obj)!={'baseline','candidate','default','rollback','xorg','rotfb','phases',
              'return_requires','trial_writes','selection','evidence','real_hardware'}:
        raise ValueError('schema')
    a=obj['baseline']
    b=obj['candidate']
    if (a,b)!=('existing-default','separate-disposable') or obj['default']!=a or obj['rollback']!=a:
        errors.append('boot environment identity')
    if obj['rotfb']!=ROTFB or obj['xorg']!='1.19.7':errors.append('fallback')
    if obj['selection']!='once-consumed-before-handoff' or obj['phases']!=PHASES:errors.append('order')
    if obj['return_requires']!=['independent-local-reset','unchanged-default']:errors.append('dependency')
    if obj['trial_writes']!=['private-clone','private-test-home']:errors.append('shared state')
    evidence=obj['evidence']
    if type(evidence) is not dict or set(evidence)!=set(PROOFS) or any(v!='UNVERIFIED' for v in evidence.values()):
        errors.append('unsubstantiated qualification')
    if obj['real_hardware']!='NOT TESTED':errors.append('scope')
    return dict(plan_errors=errors,admission='BLOCKED',missing=PROOFS,published='HOLD')


if __name__=='__main__':
    print(json.dumps(review(json.loads(Path(__file__).with_suffix('.json').read_bytes())),indent=2))
