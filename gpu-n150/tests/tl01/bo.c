#include "bo.h"
#include <assert.h>
#include <stdio.h>
#include "encoders.h"
static struct bo_snapshot image;

int main(void)
{
    for (int n=0;n<27;n++) {
        uint64_t (*table)[512]=image.table;
        struct bo_path p={.domain=77,.epoch=13,.va=0x456789abc000,.root_dma=4096,
            .limit=1ULL<<46,.object=7,.context=42,.seqno=88,.word=55,
            .protected_pa=0x200000,.protected_end=0x2200000,.pat=n%4,.expected=0x1234};
        struct bo_observation o={.domain=77,.epoch=13,.object=7,.context=42,.seqno=88,
            .time_ns=1,.interrupt_counter=999,.completed_irq_seqno=87,.cpu_sync_generation=3};
        struct bo_check c={0};
        for (int i=0;i<1024;i++)o.page[i]=i;
        for (int i=0;i<5;i++) {
            p.pages[i]=(struct proof_page){4096*(i+1),(1ULL<<40)+4096*i,13,77,4096};
            if(i==4)break;
            o.image=&image;
            unsigned idx=(p.va>>(39-9*i))&511;
            table[i][idx]=i==3?gen12_pte_encode(4096*(i+2),p.pat,0):
                gen8_pde_encode(4096*(i+2),I915_CACHE_LLC);
        }
        switch(n) {
        case 1:p.root_dma=12288;break;
        case 2:p.pages[4].domain++;break;
        case 3:p.pages[4].cpu=p.protected_pa;break;
        case 4:p.pages[2].cpu=p.pages[0].cpu;break;
        case 5:p.pages[4].length--;break;
        case 6:p.pages[4].dma=1ULL<<39;break;
        case 7:p.va+=4096;break;
        case 8:p.pat=4;break;
        case 9:table[1][0]=3;break;
        case 10:table[3][(p.va>>12)&511]|=1ULL<<11;break;
        case 11:p.word=1024;break;
        case 12:p.expected=55;break;
        }
        int rc=bo_open(&c,&p,&o,100);
        table[1][0]=0;
        if(n>=1 && n<=12) {assert(rc && !bo_retained(&c));continue;}
        assert(!rc && bo_retained(&c));
        o.cpu_sync_generation++;o.time_ns++;
        if(n==13)o.page[0]++;
        if(n==14)o.interrupt_counter++;
        rc=bo_observe(&c,n==15?RESULT:CONTROL,&o);
        if(n>=13 && n<=15) {assert(rc && bo_observe(&c,CONTROL,&o));continue;}
        assert(!rc);
        o.cpu_sync_generation++;o.time_ns++;
        o.interrupt_counter++;o.completed_irq_seqno=p.seqno;o.fence_status=1;
        o.page[55]=p.expected;
        switch(n) {
        case 16:o.fence_status=-5;break;
        case 17:o.epoch++;break;
        case 18:o.time_ns=101;break;
        case 19:o.page[1023]++;break;
        case 20:o.page[55]--;break;
        case 21:o.interrupt_counter--;break;
        case 22:o.completed_irq_seqno--;break;
        case 23:o.cpu_sync_generation--;break;
        case 24:o.context++;break;
        case 25:o.access_error=1;break;
        case 26:o.object++;break;
        }
        assert((bo_observe(&c,RESULT,&o)==0)==(n==0));
        assert(bo_retained(&c) && bo_observe(&c,RESULT,&o) && bo_open(&c,&p,&o,110));
    }
    puts("PASS 27 one-BO cases, real PDE/PTE encoders, no submission, all 1024 words checked");
}
