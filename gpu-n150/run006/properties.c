/* Reuse the exact RUN005 recorders and its extracted, pinned functions. */
#define main run005_main
#include "trace.c"
#undef main
#include "properties.h"
#include "synthetic.inc"

static unsigned denials, positive, raw, mutations;
static struct receipt valid = {
    37, 19, {0x8086,0x46d4,0x1e50,0x8039,0,0x30000,0,0,2,0,N150_RELEASED,1}, 1
};
static struct batch
make(const struct receipt *r)
{
    struct batch b = {1,NFIELDS,r->node,r->generation,r->generation,{{0}}};
    for (unsigned i=0; i<NFIELDS; ++i)
        b.fields[i]=(struct property){i,source_for(i),4,1,r->expected[i],r->generation,r->node};
    return b;
}

static void
deny(const struct batch *b, const struct receipt *r)
{
    for (int cmd=0; cmd<=3; ++cmd) {
        count=0;
        CHECK(synthetic_attach(NULL,cmd,b,r)==DDI_FAILURE);
        CHECK(!count);
        ++denials;
    }
}

static void
invalid(const struct batch *b, const struct receipt *r)
{
    struct n150_snapshot s;
    memset(&s,0xff,sizeof s);
    CHECK(!decode(b,r,&s));
    CHECK(n150_decide(&s,0)==N150_REFUSE && n150_decide(&s,1)==N150_REFUSE);
    deny(b,r);
    ++mutations;
}

static void
oracle(const struct batch *b, const struct receipt *r)
{
    for (int cmd=DDI_ATTACH; cmd<=DDI_RESUME; ++cmd) {
        for (response=-1; response<=0; ++response) {
            char trace[sizeof events];
            count=0;
            int rc=baseline_attach(NULL,cmd);
            size_t n=count;
            CHECK(n>=4);
            memcpy(trace,events,n);
            count=0;
            CHECK(synthetic_attach(NULL,cmd,b,r)==rc);
            CHECK(n==count && memcmp(trace,events,n)==0);
            ++positive;
            count=0;
            CHECK(i915n_attach(NULL,cmd)==DDI_FAILURE && !count);
            ++raw;
        }
    }
}

static void
exercise(struct receipt r)
{
    struct batch b=make(&r), u;
    struct receipt alt;
    struct n150_snapshot s;
    CHECK(decode(&b,&r,&s));
    CHECK(!decode(&b,&r,NULL));
    if (r.expected[DEVICE]==0x46d4) {
        CHECK(n150_decide(&s,1)==N150_DESCRIBE);
        deny(&b,&r);
    } else {
        oracle(&b,&r);
        u=b;
        for (unsigned i=0; i<NFIELDS; ++i)
            u.fields[i]=b.fields[NFIELDS-1-i];
        oracle(&u,&r);
        count=0;
        CHECK(synthetic_attach(NULL,0,&b,&r)==DDI_FAILURE && !count);
        CHECK(synthetic_attach(NULL,77,&b,&r)==DDI_FAILURE && !count);
        i915n_pci_driver=NULL;
        deny(&b,&r);
        i915n_pci_driver=&driver;
    }
    invalid(NULL,&r);
    invalid(&b,NULL);
#define BAD_BATCH(x) do { u=b; alt=r; x; invalid(&u,&alt); } while (0)
    BAD_BATCH(u.version=2);
    BAD_BATCH(u.count--);
    BAD_BATCH(u.count++);
    BAD_BATCH(u.begin--);
    BAD_BATCH(u.end++);
    BAD_BATCH(alt.generation++);
    BAD_BATCH(alt.held=0);
    BAD_BATCH(alt.held=2);
    BAD_BATCH(alt.node++);
    BAD_BATCH(u.node=alt.node=0);
    BAD_BATCH(u.begin=u.end=alt.generation=0);
    BAD_BATCH(u.begin=u.end=alt.generation=UINT64_MAX);
    BAD_BATCH(u.fields[OWNER].value=alt.expected[OWNER]=N150_UNKNOWN);
    BAD_BATCH(u.fields[RESOURCES].value=alt.expected[RESOURCES]=0);
    for (unsigned j=0; j<NFIELDS; ++j) {
        BAD_BATCH(u.fields[j].id=NFIELDS);
        BAD_BATCH(u.fields[j]=b.fields[(j+1)%NFIELDS]);
        BAD_BATCH(u.fields[j].id=(j+1)%NFIELDS);
        BAD_BATCH(u.fields[j].bytes=8);
        BAD_BATCH(u.fields[j].bytes=0);
        BAD_BATCH(u.fields[j].present=0);
        BAD_BATCH(u.fields[j].present=2);
        BAD_BATCH(u.fields[j].origin=0);
        BAD_BATCH(u.fields[j].origin=1+u.fields[j].origin%3);
        BAD_BATCH(u.fields[j].node++);
        BAD_BATCH(u.fields[j].generation--);
        BAD_BATCH(u.fields[j].value^=1);
        BAD_BATCH(alt.expected[j]^=1);
        BAD_BATCH(u.fields[j].value+=(UINT64_C(1)<<32));
        BAD_BATCH(u.fields[j].value=alt.expected[j]=0xffffffffu);
    }
#undef BAD_BATCH
    for (unsigned i=N150_FIRMWARE; i<=N150_CONSOLE; ++i) {
        r.expected[OWNER]=i;
        b=make(&r);
        deny(&b,&r);
    }
}

int main(void)
{
    static const unsigned ids[] = {
#include "legacy.inc"
    };
    exercise(valid);
    for (unsigned i=0; i<sizeof(ids)/sizeof(ids[0]); ++i) {
        struct receipt r=valid;
        r.expected[DEVICE]=ids[i];
        exercise(r);
    }
    CHECK(positive==183*8 && raw==positive && mutations==184*(16+NFIELDS*15));
#ifdef I915N_DISPLAY
    printf("display ");
#else
    printf("headless ");
#endif
    printf("properties invalid=%u denied=%u events=0 control_equal=%u raw_null=%u\n",
           mutations,denials,positive,raw);
    return 0;
}
