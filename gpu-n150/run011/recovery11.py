"""Produce a trace, including cancellations, for the two legal orientations."""
from test_replies import drained,steps
import json


def trace(owner):
    l=drained(owner)
    events=[]
    for i,(k,e) in enumerate(steps(l),1):
        before=l._snapshot()
        old=l.claim(k)
        l.cancel_request()
        try:l.release(old,e)
        except ValueError:pass
        else:raise ValueError('cancelled response accepted')
        if before!=l._snapshot() or not l.hand.journal.held:raise ValueError('mutation')
        q=l.claim(k)
        if q is None or q is old:raise ValueError('missing request')
        l.release(q,e)
        events.append(dict(step=i,ack=k,owner=l.owner,generation=q.generation,sequence=q.sequence,
                           cancelled_rejected=True,held=l.hand.journal.held))
    if len(events)!=15 or l.owner!='restored in memory' or events[-1]['held']:
        raise ValueError('recovery')
    return events


if __name__=='__main__':print(json.dumps({k:trace(k) for k in ('plane','composition')},indent=2))
