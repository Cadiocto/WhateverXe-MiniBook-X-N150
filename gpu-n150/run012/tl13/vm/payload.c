/* SPDX-License-Identifier: MIT
 * CPU-only Gate regression. No DDI operations or physical addresses.
 * gate.inc is extracted by account.py from the measured Gate export.
 */
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef int boolean_t;
typedef unsigned int uint_t;
typedef char *caddr_t;
typedef uint64_t paddr_t, hw_pdte_t;
typedef void *ddi_dma_handle_t, *ddi_acc_handle_t;
typedef struct dev_info dev_info_t;
typedef unsigned vmem_t;
typedef struct pgtable {
    paddr_t hwpg_paddr;
    caddr_t hwpg_vaddr;
    struct pgtable **swpg_next_array;
    unsigned swpg_rwlock;
} pgtable_t;
typedef struct {
    dev_info_t *dom_dip;
    vmem_t *dom_dvma_arena;
} domain_t;
typedef struct {
    uint64_t immu_regs_cap, immu_regs_excap, immu_ptemask;
    int immu_dvma_nlevels, immu_dvma_agaw;
} immu_t;
typedef struct {
    immu_t *unit;
    domain_t domain;
    int stranded, ready, activated, levels;
} immu_isolation_t;
struct lkpi_pci_grant { dev_info_t *dip; uint16_t command; uint64_t generation; };
typedef struct npe_retire {
    uint64_t nr_screen, nr_gen, nr_buffer_gen, nr_idle_gen, nr_qi_gen, nr_drain_gen;
    uint_t nr_did, nr_stage;
    struct lkpi_pci_grant nr_token;
    const void *nr_grant;
    void *nr_thread;
    domain_t *nr_domain;
    immu_t *nr_unit;
    struct immu_payload *nr_buffer;
} npe_retire_t;
typedef struct {
    immu_isolation_t *na_isolation;
    npe_retire_t na_retire;
} npe_audit_t;
struct dev_info {
    dev_info_t *parent;
    npe_audit_t devi_npe_audit;
};
#define DEVI(dip) (dip)
#define B_FALSE 0
#define B_TRUE 1
#define RW_WRITER 1
#define CHECK(ok) do { if (!(ok)) { fprintf(stderr, "line %d %s\n", __LINE__, #ok); exit(1); } } while (0)
#define membar_producer() ((void)0)

static int rw_tryenter(unsigned *lock, int writer)
{
    CHECK(writer == RW_WRITER);
    if (*lock) return 0;
    *lock = 1;
    return 1;
}

static void rw_exit(unsigned *lock)
{
    CHECK(*lock == 1);
    *lock = 0;
}

/* Model only alignment and the dedicated fixture pool here.
 * No claim about requesters, peer mappings, stolen or real lock state. */
static int immu_private_page(const immu_isolation_t *x, uint64_t pa)
{
    return x && !(pa & 4095) && pa >= 4096 && pa <= 7 * 4096;
}

static int immu_offer_empty(pgtable_t *root)
{
    (void)root;
    return 0; /* This fixture exercises only an issued payload. */
}

static int servicing_interrupt(void) { return 0; }
static dev_info_t *ddi_get_parent(dev_info_t *d) { return d->parent; }
static unsigned held;
static int immu_retire_enter(dev_info_t *d, dev_info_t *p)
{
    CHECK(d->parent == p && !held);
    return held = 1;
}

static void immu_retire_exit(dev_info_t *d, dev_info_t *p)
{
    CHECK(d->parent == p && held == 1);
    held = 0;
}

static int immu_retire_owner(dev_info_t *d, dev_info_t *p, const void *g, uint64_t gen)
{
    const npe_retire_t *r = &d->devi_npe_audit.na_retire;
    return held && d->parent == p && r->nr_grant == g && r->nr_gen == gen;
}

static int immu_retire_pinned(dev_info_t *d, dev_info_t *p)
{
    return held && d->parent == p;
}

static int immu_retire_current(dev_info_t *, const npe_retire_t *, boolean_t);

#include "gate.inc"

static int immu_retire_current(dev_info_t *d, const npe_retire_t *r, boolean_t terminal)
{
    return held && !terminal && r->nr_buffer &&
        immu_payload_tree(d, r->nr_buffer->root, r, NULL, B_FALSE);
}

#include "visitor.h"

static void check_layout(int levels)
{
    dev_info_t parent = {0}, d = {.parent = &parent};
    vmem_t arena = 0;
    immu_t u = {
        .immu_regs_cap = (47ULL << 16) | (1ULL << (levels + 6)),
        .immu_regs_excap = 1,
        .immu_dvma_nlevels = levels,
        .immu_dvma_agaw = levels == 3 ? 39 : 48
    };
    immu_isolation_t x = {.domain = {&d, &arena}, .unit = &u,
                          .levels = levels, .ready = 1, .activated = 1};
    npe_retire_t *r = &d.devi_npe_audit.na_retire;
    d.devi_npe_audit.na_isolation = &x;
    r->nr_token.dip = &d;
    r->nr_token.command = 2;
    r->nr_grant = &r->nr_token;
    r->nr_gen = r->nr_token.generation = 17;
    r->nr_screen = 19;
    r->nr_domain = &x.domain;
    r->nr_did = 3;
    r->nr_unit = &u;

    const int first = 4 - levels;
    pgtable_t table[4] = {0}, *links[4][512] = {0};
    hw_pdte_t words[4][512] = {0};
    _Alignas(4096) char data[3 * IMMU_PAGESIZE];
    struct lkpi_npe_stage lease = {0};
    immu_payload_t b = {
        .owner = r, .grant = r->nr_grant, .domain = &x.domain, .unit = &u,
        .arena = &arena, .root = &table[first], .gen = r->nr_gen,
        .base = 0x200000, .screen = r->nr_screen, .did = r->nr_did,
        .levels = levels, .lease = &lease, .mem = data, .storage = data,
        .bytes = sizeof(data)
    };
    for (int i = first; i < 4; i++) {
        table[i].hwpg_paddr = (i + 1) * IMMU_PAGESIZE;
        table[i].hwpg_vaddr = (char *)words[i];
        table[i].swpg_next_array = links[i];
    }
    for (int i = first; i < 6; i++) {
        b.pa[i] = (i + 2) * IMMU_PAGESIZE;
        b.edge[i] = b.pa[i] | PDTE_MASK_R | PDTE_MASK_W;
        if (i < 3) {
            b.edge[i] |= PDTE_MASK_P;
            b.page[i] = &table[i + 1];
            b.link[i] = links[i + 1];
            b.va[i] = table[i + 1].hwpg_vaddr;
            if (i != first) {
                unsigned slot = i == 2 ? 1 : 0;
                words[i][slot] = b.edge[i];
                links[i][slot] = b.page[i];
            }
        } else {
#ifdef DEBUG
            b.edge[i] |= PDTE_MASK_P;
#endif
            b.va[i] = data + (i - 3) * IMMU_PAGESIZE;
            words[3][i - 3] = b.edge[i];
        }
    }
    CHECK(immu_payload_tree(&d, b.root, r, &b, B_FALSE));
    CHECK(words[first][0] == b.edge[first] && links[first][0] == b.page[first]);
    r->nr_buffer = &b;
    r->nr_buffer_gen = r->nr_gen;
#define VIEW() i_ddi_npe_view_v1(&d, r->nr_grant, r->nr_gen, &lease, 0x200000, (uintptr_t)data, pa)
    uint64_t pa[3] = {b.pa[3], b.pa[4], b.pa[5]};
    CHECK(VIEW() == 0);
    visitor(&d, &lease, &b);
    unsigned rejects = 0;
    for (int i = first; i < 4; i++) {
        for (int j = 0; j < 512; j++) {
            /* Delete an occupied slot, or add an otherwise correct leaf
             * in a free slot including the first beyond the three pages. */
            hw_pdte_t w = words[i][j];
            words[i][j] = w ? 0 : b.edge[3];
            CHECK(VIEW() != 0 && !held && !b.root->swpg_rwlock);
            words[i][j] = w;
            pgtable_t *p = links[i][j];
            links[i][j] = p ? NULL : b.root;
            CHECK(VIEW() != 0 && !held && !b.root->swpg_rwlock);
            links[i][j] = p;
            rejects += 2;
        }
    }
    for (int i = 0; i < 3; i++) {
        pa[i] = b.pa[3 + ((i + 1) % 3)];
        CHECK(VIEW() != 0);
        pa[i] = b.pa[i + 3];
    }
    r->nr_buffer_gen++;
    CHECK(VIEW() != 0);
    r->nr_buffer_gen--;
    b.bytes += IMMU_PAGESIZE;
    CHECK(VIEW() != 0);
    b.bytes -= IMMU_PAGESIZE;
    CHECK(VIEW() == 0);
    CHECK(immu_payload_tree(&d, b.root, r, NULL, B_TRUE));
    CHECK(!words[first][0] && !links[first][0]);
    CHECK(VIEW() != 0 && !held && !b.root->swpg_rwlock);
    printf("levels=%d leaves=3 slot_changes=%u pa_changes=3 stale=1 extent=1 detached=1\n",
           levels, rejects);
#undef VIEW
}

int main(void)
{
    check_layout(3);
    check_layout(4);
    return 0;
}
