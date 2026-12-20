"""Final checks for private inventory runs. Keep failed observations in evidence."""
import hashlib
import json
from pathlib import Path

PROTO = b'7b69254252380b5c5aad2513575f5d56aaa52f9534d8bfd443b7c405c9df6bc6  proto/.gitignore\n'


def source_only(ev):
    # collect.py walks *all* regular files. This is the entire proto inventory
    # at f65a9df3, not an exclusion rule for dotfiles or a filename filter.
    return ((ev/'collect.exit').read_text().strip() == '0'
            and (ev/'sdk.sha256').stat().st_size > 0
            and (ev/'proto.sha256').read_bytes() == PROTO
            and (ev/'objects.sha256').read_bytes() == b'')


def inspect_copy(ev, out, validate):
    from request_input import unique, invalid_number
    status = {}
    try:
        # Preserve the actual inspector output even on a failed job, before
        # any other check can short circuit. Do not repair or regenerate it.
        raw = (out/'inventory.json').read_bytes()
        (ev/'inspected12.json').write_bytes(raw)
        status['sha256'] = hashlib.sha256(raw).hexdigest()
        observed = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_number)
        expected = validate(ev)
        status['equal'] = (json.dumps(observed,sort_keys=True,allow_nan=False)
                           == json.dumps(expected,sort_keys=True,allow_nan=False))
    except Exception as exc:
        status['equal'] = False
        status['error'] = str(exc)
    return status


def gate(stage,ev,out,validate):
    report = inspect_copy(ev,out,validate)
    try:
        if stage.startswith('R12-K'):
            report['source_only'] = source_only(ev)
            if stage != 'R12-K01':
                r = json.loads((ev/'inspected12.json').read_bytes())
                report['functional'] = (r['compiled']==101 and r['failed']==[] and
                    r['declarations']==219 and r['portable']['native_projection']=='PASS'
                    and json.loads((ev/'host-c12.json').read_bytes()) ==
                        json.loads((ev/'portable12.json').read_bytes()))
        else:
            report['no_collection'] = not (ev/'collect.exit').exists()
            if stage.startswith('R12-J'):
                from jointgate12 import verdict
                report.update(verdict(json.loads((ev/'inspected12.json').read_bytes())))
    except Exception as exc:
        report['error'] = str(exc)
    (ev/'gate12.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Final inventory checks',report)
    return all(v is True for k,v in report.items() if k != 'sha256')
