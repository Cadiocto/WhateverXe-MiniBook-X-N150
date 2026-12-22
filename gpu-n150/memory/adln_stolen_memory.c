#include "adln_stolen_memory.h"
static int range_well_formed(const struct adln_range *r) {
 if (r==NULL || r->start==0 || r->size==0) return ADLN_EINVAL;
 if (r->size>UINT64_MAX-r->start) return ADLN_EOVERFLOW;
 if (r->end_exclusive!=r->start+r->size) return ADLN_EINVAL;
 return ADLN_OK;
}
static int range_make(uint64_t start,uint64_t size,struct adln_range *out) {
 if (out==NULL || size==0) return ADLN_EEMPTY;
 if (size>UINT64_MAX-start) return ADLN_EOVERFLOW;
 out->start=start; out->size=size; out->end_exclusive=start+size; return ADLN_OK;
}
static int range_contains(const struct adln_range *outer,const struct adln_range *inner) {
 int r=range_well_formed(outer); if(r!=ADLN_OK)return r;
 r=range_well_formed(inner); if(r!=ADLN_OK)return r;
 if(inner->start<outer->start || inner->end_exclusive>outer->end_exclusive)return ADLN_ENOTCONTAINED;
 return ADLN_OK;
}
static int range_overlaps(const struct adln_range *a,const struct adln_range *b,int *out) {
 int r; if(out==NULL)return ADLN_EINVAL;
 r=range_well_formed(a); if(r!=ADLN_OK)return r;
 r=range_well_formed(b); if(r!=ADLN_OK)return r;
 *out=(a->start<b->end_exclusive && b->start<a->end_exclusive); return ADLN_OK;
}
int adln_gms_decode_size(uint8_t gms,uint64_t *out) {
 uint64_t mib;
 if(out==NULL)return ADLN_EINVAL;
 *out=0;
 if(gms<=0xef)mib=(uint64_t)gms*32;
 else mib=((uint64_t)gms-0xf0+1)*4;
 if(mib==0)return ADLN_EEMPTY;
 if(mib>UINT64_MAX/ADLN_MIB)return ADLN_EOVERFLOW;
 *out=mib*ADLN_MIB; return ADLN_OK;
}
int adln_stolen_decode(const struct adln_pci_cfg_reader *reader,struct adln_range *out) {
 uint16_t ggc; uint32_t lo,hi; uint8_t gms; uint64_t size,base; int r;
 if(out==NULL)return ADLN_EINVAL;
 out->start=out->size=out->end_exclusive=0;
 if(reader==NULL || reader->read16==NULL || reader->read32==NULL)return ADLN_EINVAL;
 if(reader->read16(reader->context,ADLN_CFG_GGC,&ggc)!=0 || ggc==UINT16_MAX)return ADLN_EREAD;
 gms=(uint8_t)((ggc>>8)&0xff);
 r=adln_gms_decode_size(gms,&size); if(r!=ADLN_OK)return r;
 if(reader->read32(reader->context,ADLN_CFG_BSM_DW0,&lo)!=0 || lo==UINT32_MAX)return ADLN_EREAD;
 if(reader->read32(reader->context,ADLN_CFG_BSM_DW1,&hi)!=0 || hi==UINT32_MAX)return ADLN_EREAD;
 base=(uint64_t)(lo&ADLN_BSM_LOW_MASK)|((uint64_t)hi<<32);
 if(base==0)return ADLN_EEMPTY;
 if((base&(ADLN_BSM_ALIGN-1))!=0)return ADLN_EALIGN;
 r=range_make(base,size,out);
 if(r!=ADLN_OK){out->start=out->size=out->end_exclusive=0;return r;}
 return ADLN_OK;
}
int adln_range_validate(const struct adln_range *r,uint64_t limit,uint64_t align) {
 int e=range_well_formed(r); if(e!=ADLN_OK)return e;
 if(align==0 || (align&(align-1))!=0)return ADLN_EINVAL;
 if((r->start&(align-1))!=0 || (r->size&(align-1))!=0)return ADLN_EALIGN;
 if(limit==0 || r->end_exclusive>limit)return ADLN_ERANGE;
 return ADLN_OK;
}
int adln_framebuffer_guard_validate(const struct adln_range *fb_ggtt,const struct adln_range *fb_phys,
 const struct adln_range *stolen,const struct adln_range *ggtt_bar,const struct adln_range *bars,size_t count) {
 size_t i; int r,overlap,ggtt_bar_matches=0;
 if(fb_ggtt==NULL || fb_phys==NULL || stolen==NULL || ggtt_bar==NULL || count==0 || bars==NULL)return ADLN_EINVAL;
 r=range_well_formed(fb_ggtt); if(r!=ADLN_OK)return r;
 r=range_well_formed(fb_phys); if(r!=ADLN_OK)return r;
 r=range_well_formed(stolen); if(r!=ADLN_OK)return r;
 r=range_well_formed(ggtt_bar); if(r!=ADLN_OK)return r;
 if(fb_ggtt->size!=fb_phys->size)return ADLN_ESIZE;
 if(((fb_ggtt->start|fb_ggtt->size|fb_phys->start|fb_phys->size)&(ADLN_PAGE_SIZE-1))!=0)return ADLN_EALIGN;
 r=range_contains(ggtt_bar,fb_ggtt); if(r!=ADLN_OK)return r;
 r=range_contains(stolen,fb_phys); if(r!=ADLN_OK)return r;
 for(i=0;i<count;i++){
  r=range_well_formed(&bars[i]); if(r!=ADLN_OK)return r;
  if(bars[i].start==ggtt_bar->start && bars[i].size==ggtt_bar->size &&
      bars[i].end_exclusive==ggtt_bar->end_exclusive)ggtt_bar_matches++;
  r=range_overlaps(stolen,&bars[i],&overlap); if(r!=ADLN_OK)return r;
  if(overlap)return ADLN_EOVERLAP;
 }
 if(ggtt_bar_matches!=1)return ADLN_EINVAL;
 return ADLN_OK;
}
