#define NULL ((void *)0)

/* Host only. All platform evidence, timer interrupts, receipt transport,
 * GPU and DRM driver callbacks are fixture data. The owner itself, NPE,
 * LinuxKPI and Gate transitions are their staged functions. */
enum {
    GOOD = 1, OPEN_FAIL, FINAL_FAIL, LOST_FD, LATE_BEGIN, LATE_VALID,
    LATE_ARM, LATE_VERIFY, LATE_OBSERVE, LATE_RELEASE, STALE_BEGIN,
    NO_DRIVER, BUSY_ONCE, STOP_FAULT, NO_DRAIN, EARLY_TIMER, NO_TIMER,
    NO_TRANSFER, STALE_EPOCH, NO_STAMP, LOST_QI, OPEN_EXPIRED, PRECHECK,
    POST_CLAIM, DISPLAY_CHANGED, NO_IDLE, BAD_FABRIC,
    STALE_IDLE, STALE_DRAIN, CACHED_IDLE, CACHED_DRAIN, WRONG_IDLE, WRONG_DRAIN,
    SHARED_DOMAIN, COMPETITOR, NOT_UNITY, UNITY_LOST, ALIAS_SOURCES,
    JOIN_CANCEL, JOIN_EXPIRED, JOIN_CLOSE, LAST_OWNER_CASE
};
int owner_case;
static int opened, finalized, clients, seen, stamp;
static void (*callout)(void *);
static struct vgt_check3_result report;
extern void owner_setup(int, const struct i915n_check3_owner *);
extern int owner_visit(struct dma_resv *, uint64_t, size_t);
extern int owner_removed(void);
extern void owner_end(void);
extern int owner_receipt(struct lkpi_npe_stage *, const void *, unsigned,
    uint64_t, void *, size_t);
extern void verify_owner_reply(void *, const void *, int, int);


timeout_id_t timeout(void (*fn)(void *), void *arg, clock_t ticks)
{
    CHECK(!callout && fn && !arg && ticks == 1);
    if (owner_case == NO_TIMER) return 0;
    callout = fn;
    if (owner_case == EARLY_TIMER) callout(NULL);
    return &callout;
}
clock_t untimeout(timeout_id_t id)
{
    npe_retire_t *r = &dev.devi_npe_audit.na_retire;
    CHECK(id == &callout && callout);
    if (owner_case == LATE_RELEASE || owner_case == JOIN_EXPIRED) callout(NULL);
    if (owner_case == STALE_EPOCH) r->nr_token.generation++;
    if (owner_case == NO_STAMP) r->nr_idle_serial = 0;
    if (owner_case == LOST_QI) r->nr_qi_gen++;
    callout = NULL;
    return 0;
}
int mock_vgt_receipt(struct lkpi_npe_stage *stage, const void *s, unsigned op,
    uint64_t serial, void *data, size_t size)
{
    CHECK(stage == report.stage && s == report.console && s == &sc &&
        stage == sc.npe_stage && serial == 112233 && report.generation);
    if (op == 5 || op == 6) {
        CHECK(!data && !size && opened && !finalized);
        if (owner_case >= JOIN_CANCEL)
            return owner_receipt(stage,s,op,serial,data,size);
        return 0;
    }
    if (op == 1) {
        CHECK(!data && !size && !opened++ && !clients && !owner_removed());
        if (owner_case >= JOIN_CANCEL)
            return owner_receipt(stage,s,op,serial,data,size);
        if (owner_case == OPEN_EXPIRED) callout(NULL);
        return (owner_case == OPEN_FAIL ? 1 : 0);
    }
    CHECK(op == 2 && size == sizeof (int) && data && !callout && opened &&
        !finalized++ && owner_removed() && !vgt_owner.live);
    stamp = *(int *)data;
    CHECK(stamp >= 0);
    if (owner_case >= JOIN_CANCEL)
        return owner_receipt(stage,s,op,serial,data,size);
    return (owner_case == FINAL_FAIL ? 1 : 0);
}

static int sample_begin(struct drm_file *f, struct i915_gem_context *ctx,
    const uint32_t *id, struct n150_c3_grant *g)
{
    CHECK(!seen++);
    g->generation = report.generation + (owner_case == STALE_BEGIN);
    g->flags = 15;
    if (owner_case == LATE_BEGIN) callout(NULL);
    return 0;
}
static _Bool sample_valid(struct drm_file *f, const struct n150_c3_grant *g)
{
    CHECK(seen++ == 1 && g->generation == report.generation);
    if (owner_case == LATE_VALID) callout(NULL);
    return 1;
}
static int sample_arm(struct drm_i915_gem_object *o, struct n150_c3_binding *b)
{
    CHECK(seen++ == 2);
    if (owner_case == LATE_ARM) callout(NULL);
    return 0;
}
static int sample_verify(struct i915_request *rq, struct i915_vma *batch,
    uint32_t start, uint64_t size, struct i915_vma *dst,
    const struct i915n_check3_span *spans, uint32_t count,
    struct i915n_check3_proof *proof)
{
    CHECK(seen++ == 3 && start == 123 && size == 4096 && count == 2);
    if (owner_case == LATE_VERIFY) callout(NULL);
    return 0;
}
static int sample_observe(struct i915_request *rq, struct drm_i915_gem_object *obj,
    struct n150_c3_engine *engine)
{
    CHECK(seen++ == 4);
    if (owner_case == LATE_OBSERVE) callout(NULL);
    return 0;
}

static int client(void *arg, struct dma_resv *r, uint64_t bus, size_t count)
{
    const struct i915n_check3_owner *ops = &vgt_callbacks;
    struct n150_c3_grant g = {0};
    CHECK(arg && !clients++ && opened && !finalized && callout);
    CHECK(!owner_visit(r, bus, count));
    if (owner_case >= JOIN_CANCEL) {
        owner_end();
        if (owner_case == JOIN_CLOSE)
            CHECK(!owner_receipt(report.stage,report.console,4,112233,NULL,0));
        return 0;
    }
    /* Mutate the caller's table after the pinned copy was taken. */
    __builtin_memset(arg, 0, sizeof (*ops));
    if (owner_case == LOST_FD) return 1;
    CHECK(!ops->begin(NULL, NULL, NULL, &g));
    if (owner_case == LATE_BEGIN || owner_case == STALE_BEGIN) {
        CHECK(!g.flags && !ops->valid(NULL, &g) && seen == 1);
        return 1;
    }
    CHECK(g.flags && g.generation == report.generation);
    g.generation++;
    CHECK(!ops->valid(NULL, &g) && seen == 1);
    g.generation--;
    if (!ops->valid(NULL, &g)) { CHECK(owner_case == LATE_VALID); return 1; }
    if (ops->arm(NULL, NULL)) { CHECK(owner_case == LATE_ARM); return 1; }
    if (ops->verify(NULL, NULL, 123, 4096, NULL, NULL, 2, NULL)) {
        CHECK(owner_case == LATE_VERIFY);
        return 1;
    }
    if (ops->observe(NULL, NULL, NULL)) { CHECK(owner_case == LATE_OBSERVE); return 1; }
    CHECK(seen == 5);
    if (owner_case == DISPLAY_CHANGED)
        ggtt[sc.npe_panel->display.aperture_offset/4096 + 2249] ^= 4096;
    return 0;
}

int ram_route(void)
{
    if (owner_case == NO_TRANSFER) return 5;
    if (owner_case == NO_DRAIN) return 68;
    if (owner_case == SHARED_DOMAIN) return 18;
    if (owner_case == COMPETITOR) return 30;
    if (owner_case == NOT_UNITY) return 31;
    if (owner_case == UNITY_LOST) return 37;
    if (owner_case == ALIAS_SOURCES) return 24;
    return owner_case & 1 ? 83 : 0;
}
static int owner_run(npe_panel_t *p, struct lkpi_npe_stage *stage)
{
    static uint32_t words[3072];
    struct i915n_check3_owner ops = {
        sample_begin, sample_valid, sample_arm, sample_verify, sample_observe
    };
    int id = owner_case;
    int proof_fault = id >= NO_IDLE && id <= WRONG_DRAIN;
    int which = id == NO_DRIVER ? 6 : id == BUSY_ONCE ? 40 :
        id == STOP_FAULT ? 41 : id == POST_CLAIM ? 74 :
        (id == NO_DRAIN || proof_fault || id == DISPLAY_CHANGED) ? 20 : 18;
    /* Separate simulated boots. Static kernel state is never reset by
     * production code. */
    __builtin_memset(&vgt_owner, 0, sizeof (vgt_owner));
    opened = finalized = clients = seen = stamp = 0;
    for (unsigned i=0; i<3072; ++i) words[i] = i*131U ^ 173U;
    if (id >= JOIN_CANCEL) which = 81;
    owner_setup(which, &vgt_callbacks);
    hrtime_t deadline = gethrtime()+1000000000;
    if (id == PRECHECK) {
        CHECK(vgatext_npe_check3(DIP,p,3,&ops,client,&ops,words,3072,0,deadline,&report));
        CHECK(vgatext_npe_check3(DIP,p,3,&ops,client,&ops,words,3071,1,deadline,&report));
        CHECK(vgatext_npe_check3(DIP,p,3,&ops,client,&ops,words,3072,1,0,&report));
        ops.observe = 0;
    }
    int e = vgatext_npe_check3(DIP,p,3,&ops,client,&ops,words,3072,112233,deadline,&report);
    CHECK(!callout && !vgt_owner.live && !vgt_valid(NULL, NULL));
    CHECK((!e) == (id == GOOD || id == BUSY_ONCE));
    if (id >= JOIN_CANCEL) {
        CHECK(clients == 1 && opened == 1 && finalized == 1 && owner_removed() == 1);
        CHECK(report.stage == stage && report.console == &sc && report.operation);
        CHECK(!report.cleanup && (!!report.expired == (id == JOIN_EXPIRED)));
        CHECK(!!report.receipt == (id == JOIN_CLOSE));
        CHECK(!!stamp == (id == JOIN_EXPIRED));
        verify_owner_reply(stage,report.console,stamp,id == JOIN_CLOSE);
        for (unsigned i=0;i<3072;i++) CHECK(words[i] == (i*131U ^ 173U));
        return e;
    }
    CHECK((!vgt_owner.taken) == (id == PRECHECK));
    if (id == EARLY_TIMER || id == NO_TIMER || id == PRECHECK || id == NO_TRANSFER || id >= SHARED_DOMAIN ||
        id == NO_DRIVER || id == POST_CLAIM) {
        CHECK(!opened && !clients && !finalized && !owner_removed());
        if (id == NO_DRIVER) CHECK(!report.cleanup);
        if (id == POST_CLAIM) CHECK(report.cleanup);
        return e;
    }
    CHECK(opened == 1 && owner_removed() == 1+(id == BUSY_ONCE));
    CHECK(report.stage == stage && report.console == &sc);
    if (id == OPEN_FAIL) {
        CHECK(!clients && !finalized && !report.cleanup && report.receipt);
        return e;
    }
    CHECK(clients == (id != OPEN_EXPIRED) && finalized == 1);
    CHECK((!report.receipt) == (id != FINAL_FAIL));
    CHECK((!report.expired) == !((id >= LATE_BEGIN && id <= LATE_RELEASE) || id == OPEN_EXPIRED));
    if (proof_fault || id == NO_DRAIN || id == DISPLAY_CHANGED || id == STOP_FAULT ||
        id == STALE_EPOCH || id == NO_STAMP || id == LOST_QI)
        CHECK(report.cleanup && stamp);
    else {
        CHECK(!report.cleanup && (!!stamp == !!report.expired));
        for (unsigned i=0; i<3072; ++i) CHECK(words[i] == (i*131U ^ 173U));
    }
    if (id == GOOD || id == BUSY_ONCE) {
        struct i915n_check3_owner retry = vgt_owner.provider;
        CHECK(vgatext_npe_check3(DIP,p,3,&retry,client,&retry,words,3072,112234,deadline,&report));
        CHECK(!report.generation && !report.console && !report.stage && opened == 1 &&
            finalized == 1 && seen == 5 && clients == 1);
    }
    return e;
}
int ram_count(void) { return LAST_OWNER_CASE - 1; }

/* These legacy cases enter check3 synchronously. A queue request here
 * would be a change of test coverage. Test it separately in TL13. */
int ddi_taskq_dispatch(ddi_taskq_t *q, void (*fn)(void *), void *arg, uint_t f)
{
    (void)q;
    (void)fn;
    (void)arg;
    (void)f;
    __builtin_trap();
}
