"""SeqCst state graph. One publication, no republish, no counter overflow."""
from collections import deque


def explore(mode):
    # W=0 published, 1 cleared and waiting, 2 returned. 'count' precedes
    # the authoritative pointer check. 'held' represents a live guard.
    initial=(0,'start','start')
    q=deque([initial])
    seen={initial}
    edges={}
    while q:
        state=q.popleft()
        w,*readers=state
        counted=sum(r in ('count','miss','held') for r in readers)
        if w==2 and 'held' in readers:
            return 'unsafe',state
        actions=[]
        if w<2:
            actions.append(('writer',(1 if w==0 or counted else 2,*readers)))
        for i,r in enumerate(readers):
            if r=='done':
                continue
            if r=='start':
                nxt='count' if mode=='upstream' else ('done' if w else 'prechecked')
            elif r=='prechecked':
                nxt='count'
            elif r=='count':
                nxt='held' if not w or mode=='missing_recheck' else 'miss'
            else:
                nxt='done' if r=='held' else 'start'
            updated=readers.copy()
            updated[i]=nxt
            actions.append((i,(w,*updated)))
        edges[state]=actions
        for _,n in actions:
            if n not in seen:
                q.append(n)
                seen.add(n)
    if mode=='upstream':
        # Repeated fair schedule: each reader and writer advances, neither
        # reader acquires a guard. Writer observes a transient count forever.
        start=s=(1,'start','start')
        for action in (0,'writer',0,1,0,1,'writer',1):
            s=dict(edges[s])[action]
        if s!=start:
            raise RuntimeError('cycle')
        return 'starvation possible',len(seen)
    # After the clear, every reader transition strictly decreases a rank.
    # A fair scheduler eventually lets the writer sample zero. This argument
    # covers only the modeled states, not CPU scheduling or kernel progress.
    rank={'prechecked':4,'count':3,'miss':2,'held':1,'start':1,'done':0}
    for state,transitions in edges.items():
        if state[0]==1:
            for actor,n in transitions:
                if actor!='writer' and rank[n[actor+1]]>=rank[state[actor+1]]:
                    raise RuntimeError('post-clear rank')
    return 'drains under fairness',len(seen)


if __name__=='__main__':
    for mode,expected in [('upstream','starvation possible'),
                          ('candidate','drains under fairness'),
                          ('missing_recheck','unsafe')]:
        result=explore(mode)
        if result[0]!=expected:
            raise RuntimeError((mode,result))
        print(mode,*result)
