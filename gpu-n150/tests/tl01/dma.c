int main(void) {
    const uint64_t top=(1ULL<<39)-1;
    ddi_dma_attr_t a={4096,top};
    for(int i=0;i<13;i++) {
        fixture_pfn=4; count=actual=2; freed=unbound=0;
        cookies[0]=(ddi_dma_cookie_t){top-4095,4096};
        cookies[1]=(ddi_dma_cookie_t){0x7000,4096};
        uintptr_t va=0xb000;
        switch(i) {
        case 0: break;
        case 1: cookies[0].dmac_laddress++;break;
        case 2: cookies[1].dmac_size--;break;
        case 3: cookies[1].dmac_size++;break;
        case 4: cookies[0].dmac_size=0;break;
        case 5: cookies[0].dmac_laddress=0;break;
        case 6: actual=3;break;
        case 7: actual=1;break;
        case 8: count=0;break;
        case 9: va=UINTPTR_MAX-1024;break;
        case 10: fixture_pfn=(1ULL<<52)+4;break;
        case 11: fixture_pfn=PFN_INVALID;break;
        case 12: fixture_pfn=top>>12;break; /* conservative rootnex upper bound */
        }
        ddi_dma_handle_t h=NULL;
        uint_t n=0;
        int ret=lkpi_dma_bind(NULL,&a,(char *)va,8192,0,&h,&n);
        if(i==0 || (!CHECKED && i<=10))assert(!ret && h==cookies);
        else assert(ret==-EIO && h==NULL);
        assert(freed==unbound && freed==(CHECKED && i>0 && i<9));
        printf("%s case=%d rc=%d unbound=%d\n",CHECKED?"candidate":"TL01",i,ret,unbound);
    }
}
