/* Compile to assembly only against the private proto. No links or execution. */
#include <sys/types.h>
#include <sys/conf.h>
#include <sys/ddi.h>
#include <sys/sunddi.h>
#include <sys/fs/snode.h>

typedef struct vnode *(*spec_call)(dev_t, vtype_t);
_Static_assert(__builtin_types_compatible_p(__typeof__(&makespecvp),spec_call),"makespecvp");
_Static_assert(__builtin_types_compatible_p(__typeof__(&specfind),spec_call),"specfind");
_Static_assert(__builtin_types_compatible_p(dev_t,unsigned long),"dev_t");
_Static_assert(sizeof (dev_t)==8 && sizeof (void *)==8,"LP64");
_Static_assert(sizeof (vtype_t)==4 && VCHR==4,"character device");

struct vnode *probe_make(void)
{
    return makespecvp((dev_t)0x100000001UL, VCHR);
}

struct vnode *probe_find(void)
{
    return specfind((dev_t)0x100000001UL, VCHR);
}
