/*
 * Bounded, serialized BO model. Only fixture tokens enter this program.
 * One file slot, one logical PPGTT range, three prevalidated extents.
 * No DDI calls, actual page mappings, IRQ handling or registration changes.
 */
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>

enum { NSEG=3, PHASES=3, NSTEPS=NSEG*PHASES };
struct staged {
    unsigned used, stack[NSTEPS];
};
struct device {
    unsigned serial, generation, quarantine, reservation;
    unsigned bo, translation, owner, closing, bound, fence;
    struct staged acquired;
};
struct references {
    unsigned previous, last_fence, old_fence;
};

/* Pop the operations in reverse order. Encode the actual order for comparison. */
static unsigned long long
release(struct staged *s)
{
    unsigned long long order=0;
    while (s->used) {
        unsigned phase=s->stack[--s->used];
        assert(phase==s->used+1);
        order=10*order+phase;
    }
    return order;
}

static int
publish(struct device *d, unsigned owner, int fail, unsigned long long *undo)
{
    struct staged local={0};
    if (!d->reservation || d->quarantine || d->bo || fail==0)
        return 0;
    for (int i=1; i<=NSTEPS; ++i) {
        if (i==fail)
            goto rollback;
        local.stack[local.used++]=(unsigned)i;
    }
    if (fail==NSTEPS+1)
        goto rollback;
    d->bo=++d->serial;
    d->translation=d->reservation;
    d->owner=owner;
    d->acquired=local;
    return 1;
rollback:
    *undo=release(&local);
    return 0;
}

static int
authorized(const struct device *d, unsigned actor, unsigned token)
{
    return d->bo && !d->closing && !d->quarantine && d->owner==actor &&
        token==d->bo && d->translation==d->reservation;
}

static int
apply(struct device *d, struct references *r, char op, unsigned long long *undo)
{
    const unsigned owner=1, other=2;
    unsigned who=(op=='W' || op=='J' || op=='L') ? other : owner;
    unsigned token=(op=='b' || op=='j' || op=='l') ? r->previous : d->bo;
    unsigned fence=(op=='f') ? r->old_fence : r->last_fence;
    if (op>='0' && op<='9')
        return publish(d,owner,op-'0',undo);
    switch (op) {
    case 'M': /* Certify the same address range. */
        if (d->quarantine || d->reservation) return 0;
        d->reservation=++d->serial;
        return 1;
    case 'X':
        if (d->quarantine || !d->reservation || d->translation==d->reservation) return 0;
        d->reservation=0;
        return 1;
    case 'U': case 'P': /* USERPTR and unverified PRIME */
        return 0;
    case 'A': return publish(d,owner,10,undo);
    case 'C': return publish(d,owner,-1,undo);
    case 'B': case 'W': case 'b':
        if (!authorized(d,who,token) || d->bound || d->fence) return 0;
        d->bound=1;
        return 1;
    case 'D': /* Explicit unbind after invalidation. */
        if (!authorized(d,who,token) || !d->bound || d->fence) return 0;
        d->bound=0;
        return 1;
    case 'S': case 'J': case 'j': case 'Q':
        if (!authorized(d,who,token) || !d->bound || d->fence || op=='Q') return 0;
        r->old_fence=r->last_fence;
        d->fence=r->last_fence=++d->serial;
        return 1;
    case 'F': case 'E': case 'f':
        if (d->quarantine || !d->fence || d->fence!=fence) return 0;
        d->fence=0;
        if (op=='E') d->quarantine=1;
        return 1;
    case 'H': case 'L': case 'l':
        /* Closing drops access even in quarantine. It cannot free pages. */
        if (!d->bo || d->closing || d->owner!=who || token!=d->bo) return 0;
        d->closing=1;
        r->previous=d->bo;
        return 1;
    case 'I': case 'i':
        if (d->quarantine || op=='i') return 0;
        if (d->closing && !d->fence) {
            d->bound=0;
            if (d->translation==d->reservation) d->reservation=0;
            if (release(&d->acquired)!=987654321ULL) abort();
            d->bo=d->translation=d->owner=d->closing=0;
        }
        return 1;
    case 'T': d->quarantine=1; return 1;
    case 'R': case 'r': case 'v':
        if (!d->quarantine || op!='R') return 0;
        if (d->bo) {
            d->closing=1;
            r->previous=d->bo;
        }
        d->bound=d->fence=d->quarantine=d->reservation=0;
        ++d->generation;
        return 1;
    default: return 0;
    }
}

int main(void)
{
    char line[256];
    while (fgets(line,sizeof line,stdin)) {
        struct device d={.generation=1};
        struct references r={0};
        size_t n=strcspn(line,"\n");
        if (line[n]!='\n') return 2;
        for (size_t i=0;i<n;++i) {
            unsigned long long undo=0;
            int ok=apply(&d,&r,line[i],&undo);
            assert(!d.fence || (d.bound && d.bo));
            assert(!d.bound || d.bo);
            assert(!d.closing || d.bo);
            assert(d.acquired.used==(d.bo ? NSTEPS : 0));
            assert(!d.bo || d.closing || d.reservation==d.translation);
            printf("%d %d %d %u %u %d %u %u %llu\n",ok,!!d.reservation,
                   !!d.bo,d.closing,d.bound,!!d.fence,d.quarantine,d.generation,undo);
        }
    }
    return ferror(stdin) ? 2 : 0;
}
