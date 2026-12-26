/* Host-only fixture. The real private container is supplied by the extractor. */
#include <assert.h>
#include <stddef.h>
#include <string.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <stdbool.h>
#include <pthread.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t resource_size_t;
typedef int dev_info_t, ddi_attach_cmd_t, ddi_detach_cmd_t, kthread_t;
typedef pthread_mutex_t kmutex_t;
typedef struct { int fme_version, fme_status; } ddi_fm_error_t;
typedef void *ddi_acc_handle_t;
static _Thread_local int tid;
#define curthread (&tid)
#define DDI_FME_VERSION 1
#define DDI_FM_UNKNOWN -2
#define DDI_FM_OK 0
#define DDI_SUCCESS 0
#define DDI_FAILURE -1
#define DDI_ATTACH 3
#define DDI_DETACH 4
#define ASSERT assert
#define CE_WARN 1
#define PCI_COMMAND 4
#define PCI_COMMAND_IO 1
#define PCI_COMMAND_MEMORY 2
#define PCI_COMMAND_MASTER 4
#define mutex_enter(x) assert(!pthread_mutex_lock(x))
#define mutex_exit(x) assert(!pthread_mutex_unlock(x))
static void mutex_destroy(kmutex_t *m) { assert(!pthread_mutex_destroy(m)); }
#define container_of(p,t,f) ((t *)((char *)(p)-offsetof(t,f)))
struct list_head { struct list_head *next, *prev; };
#define HEAD(n) static struct list_head n={ &n, &n }
#define list_empty(h) ((h)->next==(h))
#define list_for_each_entry(x,h,f) for (struct list_head *it=(h)->next; \
    it!=(h) && ((x)=container_of(it, __typeof__(*(x)), f)); it=it->next)
static void list_add_tail(struct list_head *l, struct list_head *h) {
    l->next=h; l->prev=h->prev; h->prev->next=l; h->prev=l;
}
static void list_del_init(struct list_head *l) {
    l->prev->next=l->next; l->next->prev=l->prev; l->prev=l->next=l;
}
#define to_pci_dev(d) container_of(d,struct pci_dev,dev)
struct pci_device_id { int dummy; };
struct device { dev_info_t *lkpi_dip; void *driver; unsigned lkpi_refs; void (*release)(struct device *); };
struct pci_dev { struct device dev; bool lkpi_foreign; int cfg_size; void *lkpi_cfg, *lkpi_irq;
    struct pci_driver *driver; };
struct pci_driver { const char *name; struct { const char *name; } driver;
    int id_table; int (*probe)(struct pci_dev *,const struct pci_device_id *);
    void (*remove)(struct pci_dev *); };
HEAD(lkpi_pci_devs);
HEAD(lkpi_pci_pending);
static kmutex_t lkpi_pci_lock=PTHREAD_MUTEX_INITIALIZER;
static struct pci_dev *lkpi_stolen_owner;
static struct { resource_size_t start,end; } intel_graphics_stolen_res;
static void dev_err(dev_info_t *d,int n,const char *s) {}
#define dev_err(...) ((void)0)
#define dev_warn(...) ((void)0)
