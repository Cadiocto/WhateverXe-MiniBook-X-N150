/* TL10 has no such owner. Build the actual three-page translation using
 * c893's arena, cache and encoders. Even an unlinked leaf leaves PDEs. */
int main(void)
{
    for (int clear=0;clear<=1;clear++) {
        setup();
        ddi_dma_attr_t attr={.dma_attr_align=0x200000,.dma_attr_addr_hi=0xffffffff};
        uint64_t base=dvma_alloc(&dom,&attr,3,1);
        CHECK(base!=0);
        pgtable_t *p=&asr;
        for (unsigned l=3;l;l--) {
            unsigned off=(base>>(12+9*l))&511;
            pgtable_t *child=pgtable_alloc(&unit,IMMU_FLAGS_NOSLEEP);
            pgtable_zero(child);
            p->swpg_next_array[off]=child;
            PDE_set_one(&unit,(hw_pdte_t*)p->hwpg_vaddr+off,child,(void*)&dev,IMMU_FLAGS_READ|IMMU_FLAGS_WRITE);
            p=child;
        }
        for (unsigned i=0;i<3;i++) {
            pgtable_t *data=pgtable_alloc(&unit,IMMU_FLAGS_NOSLEEP);
            pgtable_zero(data);
            __builtin_memcpy(data->hwpg_vaddr,words+1024*i,4096);
            PTE_set_one(&unit,(hw_pdte_t*)p->hwpg_vaddr+i,data->hwpg_paddr,(void*)&dev,IMMU_FLAGS_READ|IMMU_FLAGS_WRITE);
        }
        if(clear) pgtable_zero(p); /* Even stronger than non-DEBUG unbind */
        CHECK(advance(1,rec->nr_gen)==-5 && !reads && !posts && !freed && !returned);
        outprint("TL10 arena+3 PDEs+3 data pages, leaves cleared=%d: SEAL refused before IDLE\n",clear);
    }
    return 0;
}
