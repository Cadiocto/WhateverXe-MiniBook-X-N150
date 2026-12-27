extern const void *setup_bar(dev_info_t *, int, const void **, size_t *);
extern int run_bar(void);
void alter_route(int i) {
    if(i==19) hd.dr_include_all=1;
    if(i==20) {raw[70]=3;raw[9]--;}
    if(i==11) entries[255][255]=(hw_rce_t){0x6001,0x712};
    if(i==12) dev.devi_npe_audit.na_retire.nr_gen++;
    if(i==13) dev.devi_ref=0x7fffffff;
    if(i==16) dev.devi_npe_audit.na_revoked=1;
}
int main(void) {
    for(int i=0;i<(OLD_BUILD?19:21);++i){
        __builtin_memset(raw,0,sizeof(raw));init(); route();
        npe_audit_t *a=&dev.devi_npe_audit;
        a->na_dma_blocked=1;
        npe_retire_t *r=&a->na_retire;
        *r=(npe_retire_t){.nr_endpoint=&id,.nr_handle=(void*)&unit,
            .nr_unit=&unit,.nr_domain=&dom,.nr_gen=23,
            .nr_did=7,.nr_root=0x3000,.nr_asr=0x4000};
        const void *token=setup_bar((void*)&dev,i,&r->nr_bar_image,&r->nr_bar_bytes);
        if(i!=1)r->nr_offer=token;
        if(i==2)dom.dom_maptype=IMMU_MAPTYPE_UNITY;
        if(i==17)r->nr_bar_bytes--;
        if(i==18)r->nr_offer=&parent;
        CHECK(!r->nr_grant && co.devo_refcnt==1 && po.devo_refcnt==1);
        int rc=run_bar();
        CHECK(!posts && !locks && !rw && !depth && !refs);
#ifdef OLD
        CHECK(rc==(i!=8 && i!=14));
#else
        CHECK(rc==(i==0));
#endif
        CHECK(r->nr_grant==(rc && !OLD_BUILD ? token:0));
        CHECK(co.devo_refcnt==1+(rc && !OLD_BUILD) && po.devo_refcnt==co.devo_refcnt);
        CHECK(parent.devi_ref==co.devo_refcnt && dev.devi_ref==(i==13?0x7fffffff:co.devo_refcnt));
    }
    outprint("%s\n",OLD_BUILD?"TL07 accepted 16 unsuitable BAR inputs with injected grant":"TL09 no direct grant injection: 20 refusals including DMAR changes without partial publication, one frozen owner, second entry refused, four pins once. RAM only");
    return 0;
}
