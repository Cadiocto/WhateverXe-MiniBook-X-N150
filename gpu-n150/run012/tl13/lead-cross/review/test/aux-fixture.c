/* Compile the diagnostic in the actual auxiliary list function with local doubles. */
#include <stdbool.h>
#include <stdint.h>
#include <inttypes.h>
#include <assert.h>
#include <stdio.h>
enum {IRIS_BATCH_COMPUTE=1, INTEL_KMD_TYPE_I915=2};
struct iris_bo { uint32_t gem_handle; uint64_t address, size; const char *name; };
struct ice { struct {bool active;} check3; };
struct dev {int kmd_type;};
struct screen {void *bufmgr; struct dev *devinfo;};
struct iris_batch {struct screen *screen; struct ice *ice; int name;
    struct {uint32_t ctx_id;} i915; struct iris_bo *exec_bos[2]; unsigned exec_count;};
static unsigned additions;
static void *iris_bufmgr_get_aux_map_context(void *p){return p;}
static unsigned intel_aux_map_get_num_buffers(void *p){assert(p);return 1;}
static void ensure_exec_obj_space(struct iris_batch *b,unsigned n){assert(b->exec_count+n<=2);}
static void intel_aux_map_fill_bos(void *p,void **a,unsigned n){assert(n==1);a[0]=p;}
static struct iris_bo *iris_get_backing_bo(struct iris_bo *b){return b;}
static void add_bo_to_batch(struct iris_batch *b,struct iris_bo *o,bool wr){
    assert(!wr && b->screen->bufmgr==o); ++b->exec_count; ++additions;
}
#include "real.inc"
int main(void){
    struct iris_bo aux={1,UINT64_C(0xfffffffeffe00000),2097152,"aux-map"};
    struct dev dev={INTEL_KMD_TYPE_I915};
    struct screen screen={&aux,&dev};
    struct ice ice={{true}};
    struct iris_batch b={&screen,&ice,IRIS_BATCH_COMPUTE,{1},{0},0};
    add_aux_map_bos_to_batch(&b);
    ice.check3.active=false;
    add_aux_map_bos_to_batch(&b);
    assert(additions==2 && b.exec_count==2);
}
