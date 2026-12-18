/* The extracted functions call only these event recorders. No device I/O. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef int dev_info_t;
typedef int ddi_attach_cmd_t;
enum { DDI_FAILURE = -1, DDI_SUCCESS = 0, DDI_ATTACH = 1, DDI_RESUME = 2 };
static int driver, *i915n_pci_driver = &driver, response;
static char events[32];
static size_t count;
static unsigned checks, refused, legacy_runs;
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"trace:%d %s\n",__LINE__,#x); exit(1); } checks++; } while (0)
static void note(char c) { CHECK(count < sizeof(events)); events[count++] = c; }
#ifdef I915N_DISPLAY
static void i915n_con_attach_early(dev_info_t *d) { (void)d; note('M'); }
static void i915n_con_attach_late(dev_info_t *d) { (void)d; note('L'); }
static void i915n_con_attach_undo(dev_info_t *d) { (void)d; note('U'); }
#endif
static int lkpi_pci_attach(dev_info_t *d, int cmd, int *p)
{
    (void)d; (void)cmd; (void)p;
    /* Sentinels for reachability, not claims about PCI transaction order. */
    note('A'); note('C'); note('F'); note('I');
    return response;
}
#include "functions.inc"
static void blocked(const struct n150_snapshot *s, int cmd)
{
    count = 0;
    CHECK(n150_test_attach(NULL,cmd,s) == DDI_FAILURE);
    CHECK(count == 0);
    refused++;
}
int main(void)
{
    static const unsigned ids[] = {
#include "legacy.inc"
    };
    struct n150_snapshot target = {0x8086,0x46d4,0x1e50,0x8039,0,0x30000,
        0,0,2,0, 1,1,1,1,N150_CONSOLE, 7,7}, t;
    CHECK(n150_decide(&target,1) == N150_DESCRIBE);
    CHECK(n150_decide(NULL,1) == N150_REFUSE);
    blocked(NULL,DDI_ATTACH);
    for (unsigned owner=0; owner<=4; ++owner) {
        for (unsigned rev=0; rev<=255; ++rev) {
            t=target; t.owner=owner; t.revision=rev;
            CHECK(n150_decide(&t,1) == ((owner>=1 && owner<=3 && !rev) ?
                N150_DESCRIBE : N150_REFUSE));
            for (int cmd=0; cmd<=3; ++cmd)
                blocked(&t,cmd);
        }
    }
#define BAD(f,v) do { t=target; t.f=v; CHECK(n150_decide(&t,1)==N150_REFUSE); blocked(&t,DDI_ATTACH); } while (0)
    BAD(vendor,0); BAD(device,0x146d4); BAD(subvendor,0); BAD(subdevice,0);
    BAD(class_code,0); BAD(segment,1); BAD(bus,1); BAD(slot,3); BAD(function,1);
    BAD(version,2); BAD(complete,0); BAD(stable,0); BAD(resources_ok,0);
    BAD(epoch,0); BAD(current_epoch,8);
    CHECK(i915n_attach(NULL,DDI_ATTACH)==DDI_FAILURE && !count);
    t=target; t.owner=N150_RELEASED;
    for (unsigned id=0; id<=0xffff; ++id) {
        unsigned known=0;
        for (unsigned j=0; j<sizeof(ids)/sizeof(ids[0]); ++j)
            known |= id==ids[j];
        t.device=id;
        if (!known) { blocked(&t,DDI_ATTACH); continue; }
        for (int cmd=DDI_ATTACH; cmd<=DDI_RESUME; ++cmd) {
            for (response=-1; response<=0; ++response) {
                char expected[sizeof events];
                count=0;
                int rc=baseline_attach(NULL,cmd);
                size_t n=count;
                CHECK(n>=4);
                memcpy(expected,events,n);
                count=0;
                CHECK(n150_test_attach(NULL,cmd,&t)==rc);
                CHECK(count==n && !memcmp(events,expected,n));
                legacy_runs++;
            }
        }
        t.owner=N150_UNKNOWN; blocked(&t,DDI_ATTACH);
        t.owner=N150_CONSOLE; blocked(&t,DDI_ATTACH);
        t.owner=N150_RELEASED; t.complete=0; blocked(&t,DDI_ATTACH);
        t.complete=1; blocked(&t,77);
        i915n_pci_driver=NULL; blocked(&t,DDI_ATTACH); i915n_pci_driver=&driver;
    }
    CHECK(legacy_runs==183*4);
#ifdef I915N_DISPLAY
    printf("display ");
#else
    printf("headless ");
#endif
    printf("checks=%u denied=%u events_on_denial=0 legacy_trace_equal=%u\n",checks,refused,legacy_runs);
    return 0;
}
