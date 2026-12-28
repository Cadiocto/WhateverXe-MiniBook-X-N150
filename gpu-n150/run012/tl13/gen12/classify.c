/* SPDX-License-Identifier: MIT
 * Linux CPU test. Compile the actual i915 PCI table, types and predicates.
 * Link the actual intel_device_info.c object. Trap on every MMIO attempt.
 */
#include "i915_pci.c"
#include "guard.inc"
extern void display_case(unsigned, unsigned, unsigned, unsigned, unsigned, unsigned);
#define CHECK(v) do { if (!(v)) __builtin_trap(); } while (0)
static struct drm_i915_private dev;

int inspect(int moved)
{
	unsigned n, target = 0, adln = 0, lp = 0, passed = 0;
	for (n = 0; n < ARRAY_SIZE(pciidlist) - 1; ++n) {
		const struct pci_device_id *ent = &pciidlist[n];
		const struct intel_device_info *info =
		    (const struct intel_device_info *)ent->driver_data;
		u16 id = ent->device;
		struct intel_runtime_info *rt = RUNTIME_INFO(&dev);
		bool low = info->platform == INTEL_VALLEYVIEW ||
		    info->platform == INTEL_CHERRYVIEW ||
		    info->platform == INTEL_BROXTON ||
		    info->platform == INTEL_GEMINILAKE;
		bool nseries = id >= 0x46d0 && id <= 0x46d4;
		bool reject, refused;
		u32 early[2];

		CHECK(ent->vendor == 0x8086 && info);
		memset(rt, 0xff, sizeof(*rt));
		intel_device_info_driver_create(&dev, id, info);
		CHECK(INTEL_INFO(&dev) == info && INTEL_DEVID(&dev) == id);
		CHECK(GRAPHICS_VER(&dev) == info->__runtime.graphics.ip.ver);
		CHECK(IS_ALDERLAKE_P(&dev) ==
		    (moved && info->platform == INTEL_ALDERLAKE_P));
		CHECK(IS_ALDERLAKE_P_N(&dev) == (moved && nseries));
		BUILD_BUG_ON(sizeof(early) != sizeof(rt->platform_mask));
		memcpy(early, rt->platform_mask, sizeof(early));
		CHECK(!!(early[0] | early[1]) == !!moved);
		reject = GRAPHICS_VER(&dev) < 6 || GRAPHICS_VER(&dev) > 9 ||
		    info->is_dgfx || (moved && low);
		refused = generation_refused(&dev);
		CHECK(refused == reject);
		if (low) {
			CHECK(refused == !!moved);
			++lp;
		}
		if (nseries) {
			CHECK(refused && GRAPHICS_VER(&dev) == 12 && info == &adl_p_info);
			++adln;
			if (id == 0x46d4)
				++target;
		}
		if (!reject && !low)
			++passed;
		if (HAS_GMD_ID(&dev))
			continue;
		intel_device_info_runtime_init_early(&dev);
		CHECK(IS_ALDERLAKE_P_N(&dev) == nseries);
		CHECK(!moved || !memcmp(early, rt->platform_mask, sizeof(early)));
		display_case(n, id, rt->platform_mask[0], rt->platform_mask[1],
		    rt->graphics.ip.ver, rt->media.ip.ver);
	}
	CHECK(target == 1 && adln == 5 && lp && passed && !pciidlist[n].vendor);
	display_case(n, target, adln, lp, passed, 0);
	return 0;
}
