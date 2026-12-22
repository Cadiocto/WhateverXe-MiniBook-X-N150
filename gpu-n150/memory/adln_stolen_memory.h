#ifndef ADLN_STOLEN_MEMORY_H
#define ADLN_STOLEN_MEMORY_H
#if defined(_KERNEL) && defined(__illumos__)
#include <sys/types.h>
#include <sys/null.h>
#include <sys/stdint.h>
#else
#include <stddef.h>
#include <stdint.h>
#endif
#define ADLN_CFG_GGC       0x50u
#define ADLN_CFG_BSM_DW0  0xc0u
#define ADLN_CFG_BSM_DW1  0xc4u
#define ADLN_BSM_LOW_MASK UINT32_C(0xfff00000)
#define ADLN_BSM_ALIGN    (UINT64_C(1) << 20)
#define ADLN_PAGE_SIZE    UINT64_C(4096)
#define ADLN_MIB           (UINT64_C(1024) * 1024)
enum adln_status {
 ADLN_OK=0, ADLN_EINVAL=-1, ADLN_EREAD=-2, ADLN_EENCODING=-3,
 ADLN_EEMPTY=-4, ADLN_EALIGN=-5, ADLN_EOVERFLOW=-6, ADLN_ERANGE=-7,
 ADLN_EOVERLAP=-8, ADLN_ENOTCONTAINED=-9, ADLN_ESIZE=-10
};
struct adln_pci_cfg_reader {
 void *context;
 int (*read16)(void *context,uint16_t offset,uint16_t *value);
 int (*read32)(void *context,uint16_t offset,uint32_t *value);
};
struct adln_range { uint64_t start,size,end_exclusive; };
int adln_gms_decode_size(uint8_t gms,uint64_t *size_out);
int adln_stolen_decode(const struct adln_pci_cfg_reader *reader,struct adln_range *range_out);
int adln_range_validate(const struct adln_range *range,uint64_t address_limit_exclusive,uint64_t required_alignment);
int adln_framebuffer_guard_validate(const struct adln_range *fb_ggtt,
 const struct adln_range *fb_physical,const struct adln_range *stolen,
 const struct adln_range *ggtt_aperture_bar,const struct adln_range *bars,size_t bar_count);
#endif
