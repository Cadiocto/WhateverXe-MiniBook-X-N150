"""Reproduce SID or DMAR drift before acquisition and after DRAIN.
Reuse the compiled real Gate routines. Hardware and events exist only in RAM."""
import subprocess as sp,sys,os
from pathlib import Path
assert __debug__
path=Path(sys.argv[1]).resolve()/'retire'
phase={'before':1,'after':0}[sys.argv[2]]
scope=sys.argv[3:]==['dmar']
body=(path/'ram.c').read_text().split('extern const void *host_setup(')[0]
body+=r"""
extern const void *host_setup(dev_info_t *, uint64_t);
extern int host_path(unsigned, uint64_t, uint64_t *);
static void drift(int i) {
  switch (i) {
#if SCOPE
    case 0: hd.dr_include_all=1;break;
    case 1: hd.dr_regs+=4096;break;
    case 2: raw[70]=3;raw[9]--;break; /* valid checksum, wrong endpoint */
    case 3: tbl.tbl_rawlen=47;break;
#else
    case 0: entries[255][255]=(hw_rce_t){0x6001,0x712};break;
    case 1: entries[254][1]=(hw_rce_t){0x4001,0x812};break;
    case 2: roots[255].lo=roots[0].lo; break;
    case 3: tables[180].hwpg_vaddr=tables[0].hwpg_vaddr;break;
#endif
  }
}
int main(void) {
  for(int late=0;late<=1;late++) for(int i=0;i<4;i++) {
    __builtin_memset(raw,0,sizeof(raw));init();route();
    npe_audit_t *a=&dev.devi_npe_audit;
    a->na_dma_blocked=1;
    npe_retire_t *r=&a->na_retire;
    *r=(npe_retire_t){.nr_endpoint=&id,.nr_handle=(void*)&unit,
          .nr_unit=&unit,.nr_domain=&dom,.nr_gen=23,
          .nr_did=7,.nr_root=0x3000,.nr_asr=0x4000,.nr_grant=host_setup((void*)&dev,23)};
    uint64_t receipt=0;
    if(late) {
      for(unsigned j=0;j<=4;j++) {
        if(j==2)r->nr_idle_gen=23;
        if(j==4)r->nr_drain_gen=23;
        CHECK(host_path(j,23,&receipt)==0);
      }
    }
    drift(i);
    int rc=host_path(late?5:0,23,&receipt);
    CHECK((rc==0)==OLD && receipt==(OLD&&late?23:0));
    CHECK(!rw&&!depth&&!locks&&!refs && posts==late);
    CHECK(co.devo_refcnt==1+(OLD||late) && po.devo_refcnt==co.devo_refcnt);
    CHECK(a->na_quarantine==(late&&!OLD));
  }
  outprint("%s 4 admission + 4 late %s changes; RAM only\n",OLD?"REPRODUCED accepted":"FIXED refused",SCOPE?"DMAR":"alias / root");
  return 0;
}
"""
(path/'sid.c').write_text(body)
for a in ('A0','A1'):
    print(a,sys.argv[2],flush=True)
    sp.run(['gcc','-O2','-fno-strict-aliasing','-fno-pie','-no-pie','-fno-builtin','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-fsanitize=undefined,address','-fno-sanitize-recover=all',f'-DOLD={phase}',f'-DSCOPE={int(scope)}','sid.c','bridge-'+a+'.o','-o','sid'],cwd=path,check=True)
    sp.run([path/'sid'],cwd=path,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),check=True)
