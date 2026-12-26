/*
 * Host-only event source. The linker wraps the LinuxKPI call solely to
 * observe the exact order and model missing or late external events.
 * Only the Gate under test may return a receipt.
 */
#include "cases.h"
extern const void *setup_pci(dev_info_t *, int);
extern void exercise_pci(void);
extern void check_frozen(void);
extern int __real_i_ddi_npe_retire_v2(dev_info_t *, const void *, uint64_t,
    uint_t, uint64_t *);
static int current_case;
static unsigned calls;
static const unsigned order[] = {0, 0, 1, 2, 3, 4, 5};

int __wrap_i_ddi_npe_retire_v2(dev_info_t *dip, const void *grant,
    uint64_t gen, uint_t op, uint64_t *receipt)
{
    npe_retire_t *r = &dev.devi_npe_audit.na_retire;
    CHECK(current_case != NO_NEXUS && calls < 7 && order[calls] == op);
    CHECK(dip == (void *)&dev && r->nr_grant == grant && gen == 23);
    CHECK(locks == (op == 0 || op == 5));
    calls++;
    if (op) check_frozen();
    if (op == 2 && current_case != NO_IDLE)
        r->nr_idle_gen = current_case == OLD_IDLE ? 22 : gen;
    if (op == 3 && current_case == WAIT_TIMEOUT) mode = 1;
    if (op == 4 && current_case != NO_DRAIN)
        r->nr_drain_gen = current_case == OLD_DRAIN ? 22 : gen;
    if (op == 5 && current_case == LOST_WAIT) status[0] = 1;
    if (op == 5 && current_case == BAD_CONTEXT) ce.lo |= 1;
    int err = __real_i_ddi_npe_retire_v2(dip, grant, gen, op, receipt);
    CHECK(*receipt == (err || !op ? 0 : gen));
    CHECK(locks == (op == 0 || op == 5) && !rw && !depth && !refs);
    return err;
}

int main(void)
{
    for (int i = 0; i < SCENARIOS; i++) {
#ifndef WITH_NEXUS
        if (i != NO_NEXUS) continue;
#else
        if (i == NO_NEXUS) continue;
#endif
        init();
        route();
        current_case = i;
        calls = 0;
        npe_audit_t *a = &dev.devi_npe_audit;
        const void *grant = setup_pci((void *)&dev, i);
        a->na_dma_blocked = 1;
        a->na_retire = (npe_retire_t){.nr_endpoint=&id, .nr_handle=(void*)&unit,
            .nr_unit=&unit, .nr_domain=&dom, .nr_gen=23,
            .nr_did=7, .nr_root=0x3000, .nr_asr=0x4000, .nr_grant=grant};
        if (i == UNITY) dom.dom_maptype = IMMU_MAPTYPE_UNITY;
        exercise_pci();
        CHECK(!locks && !rw && !depth && !refs);
        int pinned = i != UNITY && i != NO_GRANT && i != NO_NEXUS;
        CHECK(co.devo_refcnt == 1+pinned && po.devo_refcnt == 1+pinned);
        CHECK(dev.devi_ref == 1+pinned && parent.devi_ref == 1+pinned);
        switch (i) {
        case NO_NEXUS: case NO_GRANT: CHECK(!calls && !posts); break;
        case UNITY: CHECK(calls == 1 && !posts); break;
        case ACTIVE: case LIVE: case HELD: case STALLED_BIND: CHECK(calls == 2 && !posts); break;
        case NO_IDLE: case OLD_IDLE: CHECK(calls == 4 && !posts); break;
        case WAIT_TIMEOUT: CHECK(calls == 5 && posts == 1); break;
        case NO_DRAIN: case OLD_DRAIN: CHECK(calls == 6 && posts == 1); break;
        default: CHECK(calls == 7 && posts == 1); break;
        }
        if (i >= NO_IDLE && i <= BAD_CONTEXT)
            CHECK(a->na_quarantine && a->na_retire.nr_stage == 7);
        if (i == CLEAN || i == FMA || i == STALE_LEASE || i == FOREIGN_LEASE)
            CHECK(!a->na_quarantine && a->na_retire.nr_stage == 5);
    }
#ifdef WITH_NEXUS
    outprint("RAM only: PCI + DMA + Gate + submission, %d scenarios passed\n", SCENARIOS-1);
#else
    outprint("No private nexus: refusal before config, hold or Gate passed\n");
#endif
    return 0;
}
