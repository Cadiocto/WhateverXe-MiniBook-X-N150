"""Supply the real 4K leaf and directory encoders for the host fixture."""
import re,sys
from pathlib import Path
src=Path(sys.argv[1])/'usr/src/contrib/linux/drivers/gpu/drm/i915/gt'
h=(src/'intel_gtt.h').read_text()
c=(src/'gen8_ppgtt.c').read_text()
print("""typedef uint64_t dma_addr_t, u64, gen8_pte_t;
typedef uint32_t u32;
enum i915_cache_level { I915_CACHE_NONE, I915_CACHE_LLC };
#define BIT(x) (1u<<(x))
#define BIT_ULL(x) (1ull<<(x))
#define unlikely(x) (x)
#define PTE_READ_ONLY 1
#define PTE_LM 2
#define _PAGE_PWT 8
#define _PAGE_PCD 16""")
for k in 'GEN8_PAGE_PRESENT GEN8_PAGE_RW PPAT_UNCACHED PPAT_CACHED_PDE GEN12_PPGTT_PTE_LM GEN12_PPGTT_PTE_PAT0 GEN12_PPGTT_PTE_PAT1 GEN12_PPGTT_PTE_PAT2 MTL_PPGTT_PTE_PAT3'.split():
    print(re.search(r'^#define '+k+r'\s+.*$',h,re.M).group())
for k in ('gen8_pde_encode','gen12_pte_encode'):
    print(re.search(r'^static u64 '+k+r'\([^{};]*\)\n\{.*?^\}',c,re.M|re.S).group())
