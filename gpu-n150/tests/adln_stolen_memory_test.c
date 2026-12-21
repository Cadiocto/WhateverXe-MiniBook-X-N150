#include "adln_stolen_memory.h"
#include <stdio.h>
#include <string.h>
struct fake_cfg { uint16_t ggc; uint32_t lo,hi; int fail_offset; unsigned int read_count; uint16_t read_offsets[3]; };
static int fake_read16(void *p,uint16_t off,uint16_t *v) {
 struct fake_cfg *c=p;
 if(off!=ADLN_CFG_GGC || c->fail_offset==(int)off)return -1;
 if(c->read_count<3)c->read_offsets[c->read_count]=off;
 c->read_count++;*v=c->ggc;return 0;
}
static int fake_read32(void *p,uint16_t off,uint32_t *v) {
 struct fake_cfg *c=p;
 if(c->fail_offset==(int)off)return -1;
 if(off==ADLN_CFG_BSM_DW0)*v=c->lo;else if(off==ADLN_CFG_BSM_DW1)*v=c->hi;else return -1;
 if(c->read_count<3)c->read_offsets[c->read_count]=off;
 c->read_count++;return 0;
}
static int failures,checks;
#define CHECK_EQ(label,got,want) do { int g=(got),w=(want);checks++;if(g!=w){printf("FAIL %s got=%d want=%d\\n",label,g,w);failures++;}else printf("PASS %s\\n",label); } while(0)
#define CHECK_U64(label,got,want) do { uint64_t g=(got),w=(want);checks++;if(g!=w){printf("FAIL %s got=0x%016llx want=0x%016llx\\n",label,(unsigned long long)g,(unsigned long long)w);failures++;}else printf("PASS %s\\n",label); } while(0)
static struct adln_pci_cfg_reader make_reader(struct fake_cfg *c) {
 struct adln_pci_cfg_reader r={c,fake_read16,fake_read32};return r;
}
static void test_gms(void) {
 static const struct {uint8_t g;uint64_t size;int result;const char *name;} cases[]={
 {0,0,ADLN_EEMPTY,"GMS zero rejected"},{1,32*ADLN_MIB,ADLN_OK,"GMS 0x01 = 32 MiB"},
 {4,128*ADLN_MIB,ADLN_OK,"GMS 0x04 = 128 MiB"},{0xef,239*32*ADLN_MIB,ADLN_OK,"GMS 0xef = 239 x 32 MiB"},
 {0xf0,4*ADLN_MIB,ADLN_OK,"GMS 0xf0 = 4 MiB"},{0xf1,8*ADLN_MIB,ADLN_OK,"GMS 0xf1 = 8 MiB"},
 {0xfe,60*ADLN_MIB,ADLN_OK,"GMS 0xfe = 60 MiB"},{0xff,64*ADLN_MIB,ADLN_OK,"GMS 0xff = 64 MiB (pinned Linux else formula)"}};
 size_t i;uint64_t size;int r;
 for(i=0;i<sizeof(cases)/sizeof(cases[0]);i++){size=UINT64_MAX;r=adln_gms_decode_size(cases[i].g,&size);CHECK_EQ(cases[i].name,r,cases[i].result);if(r==ADLN_OK)CHECK_U64("GMS decoded size exact",size,cases[i].size);else CHECK_U64("GMS failure clears size",size,0);}
}
static void test_decoder(void) {
 struct fake_cfg c;struct adln_pci_cfg_reader rd;struct adln_range range;
 memset(&c,0,sizeof(c));c.ggc=(uint16_t)(1u<<8);c.lo=UINT32_C(0x12345abc);c.hi=1;rd=make_reader(&c);
 CHECK_EQ("paired BSM base above 4 GiB",adln_stolen_decode(&rd,&range),ADLN_OK);
 CHECK_U64("base low DWORD masks below 1 MiB",range.start,UINT64_C(0x112300000));
 CHECK_U64("decoded range size",range.size,32*ADLN_MIB);
 CHECK_U64("decoded end exclusive",range.end_exclusive,UINT64_C(0x114300000));
 CHECK_EQ("base above caller address limit",adln_range_validate(&range,UINT64_C(0x100000000),ADLN_BSM_ALIGN),ADLN_ERANGE);
 CHECK_EQ("unknown address ceiling fails closed",adln_range_validate(&range,0,ADLN_BSM_ALIGN),ADLN_ERANGE);
 CHECK_EQ("register read order count",c.read_count,3);
 CHECK_EQ("GGC read occurs first",c.read_offsets[0],ADLN_CFG_GGC);
 CHECK_EQ("BSM low DWORD read second",c.read_offsets[1],ADLN_CFG_BSM_DW0);
 CHECK_EQ("BSM high DWORD read third",c.read_offsets[2],ADLN_CFG_BSM_DW1);
 c.read_count=0;c.ggc=(uint16_t)((1u<<8)|0x00);CHECK_EQ("GGMS=00 does not alter GMS decoder",adln_stolen_decode(&rd,&range),ADLN_OK);
 c.ggc=(uint16_t)((1u<<8)|0x40);CHECK_EQ("GGMS=01 does not alter GMS decoder",adln_stolen_decode(&rd,&range),ADLN_OK);
 c.ggc=(uint16_t)((1u<<8)|0x80);CHECK_EQ("GGMS=10 does not alter GMS decoder",adln_stolen_decode(&rd,&range),ADLN_OK);
 c.ggc=(uint16_t)((1u<<8)|0xc0);CHECK_EQ("GGMS=11 does not alter GMS decoder",adln_stolen_decode(&rd,&range),ADLN_OK);
 c.ggc=UINT16_MAX;CHECK_EQ("all-ones GGC read sentinel",adln_stolen_decode(&rd,&range),ADLN_EREAD);
 c.ggc=(uint16_t)(1u<<8);c.fail_offset=ADLN_CFG_GGC;CHECK_EQ("GGC DDI read failure",adln_stolen_decode(&rd,&range),ADLN_EREAD);
 c.fail_offset=ADLN_CFG_BSM_DW0;CHECK_EQ("BSM DW0 DDI read failure",adln_stolen_decode(&rd,&range),ADLN_EREAD);
 c.fail_offset=ADLN_CFG_BSM_DW1;CHECK_EQ("BSM DW1 DDI read failure",adln_stolen_decode(&rd,&range),ADLN_EREAD);
 c.fail_offset=0;c.lo=UINT32_MAX;CHECK_EQ("all-ones BSM DW0 sentinel",adln_stolen_decode(&rd,&range),ADLN_EREAD);
 c.lo=UINT32_C(0x12300000);c.hi=UINT32_MAX;CHECK_EQ("all-ones BSM DW1 sentinel",adln_stolen_decode(&rd,&range),ADLN_EREAD);
 c.ggc=0;c.hi=1;c.lo=UINT32_C(0x12300000);CHECK_EQ("zero GMS with nonzero BSM rejected",adln_stolen_decode(&rd,&range),ADLN_EEMPTY);
 c.ggc=(uint16_t)(1u<<8);c.hi=0;c.lo=UINT32_C(0x000fffff);CHECK_EQ("zero assembled base rejected",adln_stolen_decode(&rd,&range),ADLN_EEMPTY);
 c.hi=UINT32_C(0xfffffffe);c.lo=UINT32_C(0xfffabcde);c.ggc=(uint16_t)(0xefu<<8);CHECK_EQ("base plus size overflow rejected",adln_stolen_decode(&rd,&range),ADLN_EOVERFLOW);
 c.hi=0;c.lo=UINT32_C(0x12300000);c.ggc=(uint16_t)(0xf0u<<8);CHECK_EQ("valid compact GMS with base",adln_stolen_decode(&rd,&range),ADLN_OK);
}
static struct adln_range mk(uint64_t s,uint64_t z) { struct adln_range r={s,z,s+z};return r; }
static void test_ranges(void) {
 struct adln_range fbgg=mk(UINT64_C(0x80000000),UINT64_C(0x200000));
 struct adln_range fbph=mk(UINT64_C(0x40000000),UINT64_C(0x200000));
 struct adln_range stolen=mk(UINT64_C(0x40000000),UINT64_C(0x04000000));
 struct adln_range aperture=mk(UINT64_C(0x80000000),UINT64_C(0x10000000));
 struct adln_range bars[2]={mk(UINT64_C(0x80000000),UINT64_C(0x10000000)),mk(UINT64_C(0x90000000),UINT64_C(0x01000000))};
 struct adln_range saved, outside_bar;
 CHECK_EQ("valid equal-size page-aligned FB layout",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_OK);
 saved=fbph;fbph.size-=ADLN_PAGE_SIZE;fbph.end_exclusive-=ADLN_PAGE_SIZE;
 CHECK_EQ("physical framebuffer smaller than GGTT mapping rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_ESIZE);
 fbph=saved;fbph.size+=ADLN_PAGE_SIZE;fbph.end_exclusive+=ADLN_PAGE_SIZE;
 CHECK_EQ("physical framebuffer larger than GGTT mapping rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_ESIZE);
 fbph=saved;fbph.start+=1;fbph.end_exclusive+=1;
 CHECK_EQ("misaligned physical framebuffer rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EALIGN);
 fbph=saved;fbgg.size-=1;fbgg.end_exclusive-=1;fbph.size-=1;fbph.end_exclusive-=1;
 CHECK_EQ("misaligned equal-size framebuffer ranges rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EALIGN);
 fbgg=mk(UINT64_C(0x80000000),UINT64_C(0x200000));
 fbph=saved;fbph.end_exclusive++;
 CHECK_EQ("inconsistent physical end rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EINVAL);
 fbph=saved;
 fbgg=mk(UINT64_MAX-UINT64_C(0xfff),UINT64_C(0x2000));
 CHECK_EQ("overflowing GGTT framebuffer bound rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EOVERFLOW);
 fbgg=mk(UINT64_C(0x80000000),UINT64_C(0x200000));
 fbgg.end_exclusive++;
 CHECK_EQ("inconsistent GGTT end rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EINVAL);
 fbgg=mk(UINT64_C(0x80000000),UINT64_C(0x200000));
 outside_bar=mk(UINT64_C(0x8ff00000),UINT64_C(0x200000));
 CHECK_EQ("framebuffer outside GGTT BAR",adln_framebuffer_guard_validate(&outside_bar,&fbph,&stolen,&aperture,bars,2),ADLN_ENOTCONTAINED);
 fbph=mk(UINT64_C(0x43f00000),UINT64_C(0x200000));
 CHECK_EQ("framebuffer physical range exceeds stolen",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_ENOTCONTAINED);
 fbph=saved;
 bars[1]=mk(UINT64_C(0x43000000),UINT64_C(0x01000000));
 CHECK_EQ("stolen overlaps PCI BAR",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EOVERLAP);
 bars[1]=(struct adln_range){0,0,0};
 CHECK_EQ("unknown BAR range fails closed",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EINVAL);
 CHECK_EQ("missing BAR inventory fails closed",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,NULL,0),ADLN_EINVAL);
 bars[1]=mk(UINT64_C(0x91000000),UINT64_C(0x01000000));
 CHECK_EQ("BAR adjacent above stolen does not overlap",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_OK);
 bars[1]=mk(UINT64_C(0x3f000000),UINT64_C(0x01000000));
 CHECK_EQ("BAR adjacent below stolen does not overlap",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_OK);
 bars[1]=mk(UINT64_C(0x43000000),UINT64_C(0x01000000));
 CHECK_EQ("BAR ending exactly at stolen end overlaps",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EOVERLAP);
 bars[1].end_exclusive++;
 CHECK_EQ("inconsistent BAR arithmetic rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,bars,2),ADLN_EINVAL);
 bars[1]=mk(UINT64_C(0x90000000),UINT64_C(0x01000000));
 CHECK_EQ("inventory missing exact GGTT BAR identity rejected",adln_framebuffer_guard_validate(&fbgg,&fbph,&stolen,&aperture,&bars[1],1),ADLN_EINVAL);
}
int main(void) {
 test_gms();test_decoder();test_ranges();
 printf("\\nADLN offline decoder regression: %d checks, %d failures\\n",checks,failures);
 return failures!=0;
}
