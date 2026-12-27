/* Host only. Included after the real paired sunddi.i declarations and
 * bodies. Exercise the AS gate without creating a real translation. */
static struct as spaces[3];
static struct seg sg[3];
static struct segdev_data sd[3];
static devmap_handle_t handles[3];
struct seg_ops segdev_ops;
static int irq, busy, writer, fail, calls, attempts;
#define VERIFY_TEST(x) do { if (!(x)) __builtin_trap(); } while (0)
int servicing_interrupt(void) { return irq; }
int rw_tryenter(krwlock_t *l, krw_t kind) {
    VERIFY_TEST(!writer && kind == RW_WRITER);
    if (busy) return 0;
    for (int i = 0; i < 3; i++)
        if (l == &spaces[i].a_lock) return (writer = i+1);
    __builtin_trap();
}
void rw_exit(krwlock_t *l) {
    VERIFY_TEST(writer && l == &spaces[writer-1].a_lock);
    writer = 0;
}
static int translated;
void hat_unload(struct hat *hat, caddr_t addr, size_t n, uint_t flags) {
    VERIFY_TEST(writer && hat == spaces[writer-1].a_hat);
    VERIFY_TEST(addr == handles[writer-1].dh_uvaddr &&
        n == handles[writer-1].dh_len && flags == HAT_UNLOAD_OTHER);
    translated++;
}
int devmap_unload(devmap_cookie_t h, offset_t off, size_t len) {
    devmap_handle_t *dh = h;
    VERIFY_TEST(writer && dh == &handles[writer-1] &&
        off == dh->dh_uoff && len == dh->dh_len);
    attempts++;
    if (fail == writer) return 1;
    VERIFY_TEST(c893_unload(h, off, len) == 0 && translated == calls+1);
    calls++;
    return 0;
}
void *fixture_handle(int i, void *owner, offset_t off, size_t len) {
    VERIFY_TEST(!writer && i >= 0 && i < 3);
    spaces[i].a_hat = (void *)&sg[i];
    sg[i] = (struct seg){.s_base=(void *)0x10000, .s_size=0x5000,
        .s_as=&spaces[i], .s_ops=&segdev_ops, .s_data=&sd[i]};
    sd[i] = (struct segdev_data){.devmap_data=&handles[i]};
    handles[i] = (devmap_handle_t){.dh_seg=&sg[i], .dh_uvaddr=(void *)0x11000,
        .dh_cookie=(void *)&sg[i], .dh_pvtp=owner, .dh_len=len, .dh_uoff=off};
    return &handles[i];
}
int fixture_result(int which) {
    VERIFY_TEST(!writer);
    return which ? attempts : calls;
}
void fixture_error(int mode) { fail = mode; }
int fixture_run(void) {
    void *owner = &irq;
    devmap_handle_t *h = fixture_handle(0, owner, 4096, 12288), bad = {0};
    struct as *a = i_ddi_npe_map_as_v1(h);
    VERIFY_TEST(a == spaces && !i_ddi_npe_map_as_v1(&bad));
#define RUN() i_ddi_npe_unload_v1(a, h, owner, 4096, 12288)
    VERIFY_TEST(!RUN() && calls == 1 && !writer);
    for (int i = 0; i < 15; i++) {
        fixture_handle(0, owner, 4096, 12288);
        irq = busy = fail = 0;
        switch (i) {
        case 0: irq = 1; break;
        case 1: busy = 1; break;
        case 2: sg[0].s_as = &spaces[1]; break;
        case 3: sg[0].s_ops = 0; break;
        case 4: h->dh_pvtp = &busy; break;
        case 5: h->dh_cookie = 0; break;
        case 6: h->dh_uoff = 0; break;
        case 7: h->dh_len = 4096; break;
        case 8: h->dh_uvaddr++; break;
        case 9: h->dh_uvaddr = (void *)0x13000; break;
        case 10: sd[0].softlockcnt = 1; break;
        case 11: sd[0].devmap_data = &bad; bad.dh_next = &bad; break;
        case 12: spaces[0].a_hat = 0; break;
        case 13: h->dh_seg = 0; break;
        case 14: fail = 1; break;
        }
        VERIFY_TEST(RUN() == (i == 14 ? 5 : 16) && calls == 1 && !writer);
    }
    VERIFY_TEST(i_ddi_npe_unload_v1(a,h,owner,1,4096) == 22 && attempts == 2);
    fail = 0;
    h->dh_flags |= DEVMAP_FLAG_LARGE;
    VERIFY_TEST(!RUN() && calls == 2 && translated == 2 && !writer);
    translated = calls = attempts = 0;
    return 0;
}
#ifdef STANDALONE_TEST
int main(void) { return fixture_run(); }
#endif
