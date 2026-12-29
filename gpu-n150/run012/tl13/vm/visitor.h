/* SPDX-License-Identifier: MIT
 * Host structures provide fields read by the extracted headless code.
 * Test rounds stay synchronous. No simulated handles are dereferenced.
 */
#include <stdbool.h>
struct dma_resv { int id; };
struct driver { int driver; };
struct device { dev_info_t *lkpi_dip; int *driver; void (*release)(void); };
struct pci_dev {
    struct device dev;
    struct driver *driver;
    struct drm_device *data;
    struct lkpi_pdev *p;
    int io_closed;
};
struct drm_device { struct device *dev; int registered, primary, render; };
struct drm_gem_object {
    struct drm_device *dev;
    int *funcs;
    size_t size;
    int handle_count, dma_buf, name, filp, import_attach, refcount;
    struct { struct { unsigned size; } vm_node; } vma_node;
    struct dma_resv _resv, *resv;
};
struct lkpi_npe_stage {
    struct lkpi_pdev *lp;
    struct drm_device *drm;
    struct { dev_info_t *dip; } pending;
    const struct lkpi_pci_grant *owner;
    unsigned state, visited, submit_gate, last, removing;
    uint64_t bus, gen;
    int *ops;
    void *console;
    struct drm_gem_object gem;
};
struct lkpi_pdev {
    struct pci_dev lp_pdev;
    struct lkpi_npe_stage *lp_stage;
    const struct lkpi_pci_grant *lp_grant, *lp_owner;
    uint64_t lp_bar_generation, lp_generation;
    int lp_frozen, *lp_translation;
    unsigned lp_busy_thread, lp_cmd_thread, lp_removed, lp_probe_active,
        lp_maps_closed, lp_master_state, lp_expected_command, lp_driver_held,
        lp_claim_done, lp_probe_started, lp_closed, lp_master_preexisting,
        lp_mutated, lp_fm_initialized, lp_cfg_fma, lp_cfg_fault;
};
enum { LKPI_TAKING = 11, LKPI_MASTER_CLAIMED = 12, PCI_COMMAND_MEMORY = 2,
       PCI_COMMAND_MASTER = 4, curthread = 21 };
static int ops, lkpi_data_funcs;
static int *lkpi_i915_ops = &ops;
static struct driver driver, *lkpi_i915_table = &driver;
static struct lkpi_npe_stage *lkpi_i915_reserved;
static struct drm_device *owner;
static void lkpi_pci_dev_release(void) {}
#define ddi_get_driver_private(dip) ((void *)(dip))
#define lkpi_drm_is_owner(drm) ((drm) == owner)
#define kref_read(p) (*(p))
#define to_pci_dev(dev) ((struct pci_dev *)(dev))
#define lkpi_pdev(d) ((d)->p)
#define pci_get_drvdata(d) ((d)->data)
#define lkpi_pci_io_closed(d) ((d)->io_closed)

struct page { char *kva; uint64_t pa; };
struct scatterlist {
    struct page *page;
    uint64_t bus;
    unsigned length, offset, last, lkpi_buf, chain;
};
struct sg_table { struct scatterlist *sgl; unsigned nents, orig_nents, lkpi_dma; };
struct drm_i915_gem_object {
    struct drm_gem_object base;
    struct { struct sg_table *pages; } mm;
    unsigned pinned;
};
struct mock_context { void *vm, *file_priv; bool closed; };
struct mock_file { void *driver_priv; };
#define READ_ONCE(v) (v)
#define i915_gem_context_is_closed(c) ((c)->closed)
struct i915n_check3 {
    struct { struct drm_device drm; int closed; } *i915;
    struct drm_i915_gem_object *obj, *view;
    struct drm_gem_object *source;
    struct sg_table *pages;
    struct dma_resv *reservation;
    struct {
        unsigned live, failed;
        struct { struct { uint64_t generation; } grant; } last;
    } session;
    struct mock_context *ctx, *bound_ctx;
    struct mock_file *file, *bound_file;
    void *owner, *bound_owner, *grant_client, *grant_vm;
    uint64_t private_epoch, iova;
    unsigned stopping;
};
#define i915n_memory_closed(d) ((d)->closed)
#define i915_gem_object_has_pinned_pages(o) ((o)->pinned)
#define IS_ERR_OR_NULL(t) (!(t))
#define for_each_sg(base,sg,n,i) for ((i)=0, (sg)=(base); (i)<(n); ++(i), ++(sg))
#define sg_is_chain(sg) ((sg)->chain)
#define sg_is_last(sg) ((sg)->last)
#define sg_page(sg) ((sg)->page)
#define sg_dma_len(sg) ((sg)->length)
#define sg_dma_address(sg) ((sg)->bus)
#define page_address(p) ((p)->kva)
#define page_to_phys(p) ((p)->pa)

#include "visitor.inc"

static void visitor(dev_info_t *d, struct lkpi_npe_stage *s, immu_payload_t *b)
{
    struct i915n_check3 c = {0};
    __typeof__(*c.i915) i915 = {0};
    struct lkpi_pdev lp = {
        .lp_stage = s, .lp_grant = b->grant, .lp_owner = b->grant,
        .lp_bar_generation = b->gen, .lp_generation = b->gen,
        .lp_busy_thread = curthread, .lp_cmd_thread = curthread,
        .lp_master_state = LKPI_MASTER_CLAIMED, .lp_expected_command = 6,
        .lp_driver_held = 1, .lp_claim_done = 1, .lp_probe_started = 1,
        .lp_mutated = 1, .lp_fm_initialized = 1, .lp_cfg_fma = 1
    };
    lp.lp_translation = &lp.lp_frozen;
    lp.lp_pdev = (struct pci_dev) {
        .dev = {d, &driver.driver, lkpi_pci_dev_release},
        .driver = &driver, .data = &i915.drm, .p = &lp
    };
    i915.drm.dev = &lp.lp_pdev.dev;
    i915.drm.registered = 1;
    owner = &i915.drm;
    lkpi_i915_reserved = s;
    *s = (struct lkpi_npe_stage) {
        .lp = &lp, .drm = owner, .pending = {d}, .owner = b->grant,
        .state = LKPI_TAKING, .visited = 1, .submit_gate = 1, .bus = b->base,
        .gen = b->gen, .ops = &ops, .console = d
    };
    s->gem = (struct drm_gem_object) {
        .dev = owner, .funcs = &lkpi_data_funcs, .size = b->bytes,
        .refcount = 1, .resv = &s->gem._resv
    };
    struct page pages[3];
    struct scatterlist sg[3];
    for (unsigned i = 0; i < 3; i++) {
        pages[i] = (struct page){b->va[i+3], b->pa[i+3]};
        sg[i] = (struct scatterlist){.page=&pages[i], .bus=b->base + 4096*i,
                                     .length=4096, .last=(i==2)};
    }
    struct sg_table st = {sg, 3, 3, 0};
    struct drm_i915_gem_object obj = {.base=s->gem, .mm={&st}, .pinned=1};
    c.i915 = &i915;
    struct mock_context ctx={&c, &st, false}, other_ctx=ctx;
    struct mock_file file={&st}, other_file=file;
    c.ctx = &ctx;
    c.file = &file;
    c.grant_client = &st;
    c.grant_vm = &c;
    c.owner = s;
    c.obj = &obj;
    c.private_epoch = c.session.last.grant.generation = s->gen;
    c.session.live = 1;
    CHECK(i915n_check3_backing(&c, true));
    CHECK(!i915n_check3_backing(&c, true));
    unsigned rejected = 0;
#define REFUSE(field, value) do { \
    __typeof__(field) saved = (field); \
    (field) = (value); \
    CHECK(!i915n_check3_backing(&c, false) && !held); \
    (field) = saved; \
    CHECK(i915n_check3_backing(&c, false)); \
    rejected++; \
} while (0)
    REFUSE(c.ctx, &other_ctx);
    REFUSE(c.file, &other_file);
    REFUSE(ctx.vm, &obj);
    REFUSE(ctx.file_priv, &obj);
    REFUSE(ctx.closed, true);
    REFUSE(file.driver_priv, &obj);
    REFUSE(c.grant_vm, &obj);
    REFUSE(c.grant_client, &obj);
    REFUSE(c.owner, &obj);
    REFUSE(obj.base.resv, &obj.base._resv);
    REFUSE(s->gem.handle_count, 1);
    REFUSE(s->gem.refcount, 2);
    REFUSE(s->gen, s->gen + 1);
    REFUSE(s->submit_gate, 3);
    REFUSE(s->console, &obj);
    REFUSE(lp.lp_busy_thread, curthread + 1);
    REFUSE(lp.lp_cmd_thread, curthread + 1);
    REFUSE(lp.lp_bar_generation, lp.lp_bar_generation + 1);
    REFUSE(i915.drm.render, 1);
    REFUSE(st.nents, 1);
    REFUSE(b->lease, &obj);
    REFUSE(b->bytes, 4 * IMMU_PAGESIZE);
    REFUSE(b->edge[4], b->edge[4] ^ PDTE_MASK_W);
    REFUSE(b->root->swpg_next_array[0], NULL);
    for (unsigned i = 0; i < 3; i++) {
        REFUSE(sg[i].bus, sg[i].bus + 4096);
        REFUSE(pages[i].pa, 8 * 4096);
        REFUSE(pages[i].kva, pages[i].kva + 1);
    }
#undef REFUSE
    CHECK(rejected == 33);
    printf("levels=%d target_revalidation=%u second_bind=1\n", b->levels, rejected);
    *s = (struct lkpi_npe_stage){0};
    lkpi_i915_reserved = NULL;
    owner = NULL;
}
