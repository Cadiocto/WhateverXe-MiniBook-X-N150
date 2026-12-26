#!/usr/bin/env python3
"""Pure constants and validation helpers shared by RUN012 A0/A1 preparation/tests."""

import re

REQUEST_PATH = "gpu-n150/ci/requests/run012-a01-retry-21.json"
REQUEST_ID = "RUN012-A01-OWNER-GO-RETRY-21"
REQUEST_ATTEMPT = 22
EXPECTED = {
    "drm": "f65a9df3079f57a8479cd1d966bcd400e5def710",
    "gate": "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67",
    "gate_tree": "9d4100ed5e07833d4ccabb21341749c11dbfb6ee",
    "linux": "8d3ae59288f1e7d58d76558a6ee96d533bc5019f",
    "ddi": "e82e75d406275cb4a0bf5c23e294d87c37a9a96c",
    "ddi_map_sha256": "3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b",
    "drm_tree": "5b76c9ffaa7515e765dc6e778c56b5c35d144f21",
    "headers": "d109414c4f014aa86b6b6c5d15f5d53aa24c3edb",
}
STAGE_PAIR_SHA256 = "053a6232aa1dcfad43e04f4ac70f4f224886af0411bc4da6efd4de1ee5f0a2e7"
HISTORICAL_RETRY16_STAGE_PAIR_SHA256 = "77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca"
OWNER_AUTHORIZATION = "GO-A0-A1-CI-ONE-SHOT"
PRIVATE_GATE_PROTO_AUTHORIZATION = "GO-PRIVATE-GATE-UTS-PROTO-INSTALL"
ARTIFACT_ACCESS_AUTHORIZATION = "GO-PUBLIC-ACTIONS-ARTIFACTS"
GUEST_ONBLD_FMRI_PREFIX = "developer/build/onbld@0.5.11-2026.0.0.23356:"
LEGACY_ROOTS = [
    "5b76c9ffaa7515e765dc6e778c56b5c35d144f21",
    "0a64577e4177858d390e2d61b11ef7bd40f58322",
    "465eb316a8847892cc1f0c3ce44438408d2b0600",
    "c3b4fe26e2ce95b94808282b280cd7cc0891171e",
    "4d7297a233e6c37b858c21b43e6f19cc5ca35bd4",
    "bb240cae31e91f04d8466b520394fd85aa716b9b",
    "05de4d77dd428793c7afe9a1b7f758fd90e852db",
    "616990e90b3dba97f582dc8a593c1400e183b276",
    "ee8cd81a8dc79747a0c4893eb556ff1a697ce125",
    "b5ce05e211a853d3014d652edd9ea3c824abfb47",
    "affe0c97ada4c14fbf7772c9752f7d5495a3603d",
    "1ccc05bcd0364a47797103d414b5f3a0a1dfc248",
]
# Frozen after complete local discovery and independent export comparison.
SHARED_TREE = "5ea54096a9e56f7e96f7152dda31df0e73fa1faf"
STAGE_PAIR_A0_TREE = "2d58822c3dd5d1eeb0098988ea56d4e0cf2455c7"
STAGE_PAIR_FINAL_TREE = "4e5712ab1ef05081b571e06b5b77eb79de073f6f"
STAGE_PAIR_TREES = LEGACY_ROOTS + [STAGE_PAIR_FINAL_TREE]
STAGE_PAIR_MANIFESTS = {
    "A0": (1579, "f01e8ce14b45c81340f71afcdc264881834fbba9b3bf1d0c1da7159171ef315d"),
    "A1": (1594, "f68e9cebc5ef35d74cf33ad9ee360cebb5a793f57e1ece4811147bac2a1daff0"),
}
COMMON_PATCHES = {
    "0008-drm-core-ctf-basename-depfile-flags.patch":
        "de7eeded01e0c03599ecc626b8bd714ee17ef9a52bff167804872a1340440c48",
    "0009-linuxkpi-drm-helpers-ctf-basename-depfile-flags.patch":
        "e57fc83de5e94094757c26d8ab5c312e8833ae46604c6471ad671e5612a33d3a",
    "0010-linuxkpi-ddi-fma-checked-pci-config.patch":
        "6c9afa901b24463aa999b635d28f9290343bf97143eb9216641c6eca75496df9",
    "0011-linuxkpi-pci-busmaster-owner-teardown.patch":
        "fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133",
    "0012-i915-lkpi-pci-lifecycle.patch":
        "3a046e599c1872bc76dc1d19d3c0d3975ac9775e71dbdd74f410a3e5344b6eb9",
    "0013-lkpi-pci-dma-irq-abi.patch":
        "511f9c514c01d0d27834a1af451ac2cc0a79ec3a4eacb8b247758e270f74a01a",
    "0015-i915-bar-ggtt-lifecycle.patch":
        "c90bcca8ec605b083664b807ca5fe8b6a1bba70c579f4ba6e951c821fa05203f",
    "0017-i915-dma-quarantine-irq-ggtt.patch":
        "33a04488610d5c7158efcab6ad0c9dd7582af787dcbbe4f814230be769c380de",
}
A0_FINAL_PATCHES = {
    "0018-a0-drm-private-bo-stop.patch":
        "5a43e6b9ff2e58fd6014c778feec35becad569a721aea86d78fbb87b4adf7d18",
}
A1_PATCHES = {
    "0001-gem-reservation-owner-guard.patch":
        "3b2107e1add7a7970f8c1f4ea7f5c01b597c545dc714d1b23f6b8131dd527874",
    "0002-adln-offline-stolen-memory-framebuffer-guard.patch":
        "33a32a789b6ab6ba5cbe91159f9d693adc1d38296e72c3fae30de148b1d6b70f",
    "0003-adln-lkpi-pci-config-adapter.patch":
        "da924cfca89824ef3c863d8d9c408ad6d73088b8a37179db17378c2fd18eec74",
    "0004-adln-amd64-pa-inventory.patch":
        "18d5982d25298da33d9b1570014e55063b6469f0b2d8bdef97ca80be072779e1",
    "0005-adln-pci-resources-ranges-framebuffer-preserve.patch":
        "67a4ab6eb0a275fc570c355d5971a8b4ed7171710c6213cfeb2429019dfd7dfa",
    "0006-adln-oi-npe-properties.patch":
        "152d508865af09d455a1f626a4bf0cbe5ee4318b845565bbc6691eb92340727d",
    "0007-adln-bridge-provenance.patch":
        "7b8538aaeed9a118a860b3d466a217ae7008bad88037ccb3ae571e284ec26de5",
    "A1-inventory.diff":
        "09794f976af0874694b0b19578a8aa37ac44582a99dac5c6aa0c5204c6ba7383",
    "0014-gem-reservation-commit.patch":
        "19c399724a42a950298be148c8f57177fa9660b4ec266e1364571d2a055c0a7b",
    "0016-drm-sysmem-owned-ddi.patch":
        "80bcf37d3343132940882f9b5d53964ab6b36f963491f4c437183eb4f5b5cb0d",
    "0019-a1-drm-private-bo-stop.patch":
        "211ff30cca66890523122385223da923d75544810655597499886e854f2e9efd",
}
PATCHES = {**COMMON_PATCHES, **A0_FINAL_PATCHES, **A1_PATCHES}
INVENTORY = "evidence/run012/adln-plan/A1-inventory.diff"
CTF_FLAGS = "usr/src/uts/common/io/drm/drm_core/ctf/flags.sh"
LKPI = "usr/src/uts/common/io/linuxkpi/"
LKPI_FLAGS = LKPI + "flags.sh"
HELPERS_FLAGS = "usr/src/uts/common/io/drm_helpers/flags.sh"
PORT = "usr/src/uts/intel/io/i915n/"
TUS = PORT + "tus.txt"
I915 = "usr/src/contrib/linux/drivers/gpu/drm/i915/"
DRIVER = I915 + "i915_driver.c"
PCI = LKPI + "src/lkpi_pci.c"
ILLUMOS = PORT + "illumos/i915_illumos.c"
PATCH_0012_PATHS = (
    I915 + "display/intel_vga.c", I915 + "gt/intel_engine_cs.c",
    I915 + "gt/intel_ggtt.c", I915 + "gt/intel_gt.c", I915 + "gt/intel_gt_pm.c",
    I915 + "gt/intel_gt_requests.c", I915 + "gt/intel_ring_submission.c", DRIVER,
    I915 + "i915_drv.h", I915 + "i915_gem.c", I915 + "i915_gmch.c",
    I915 + "i915_irq.c", I915 + "i915_pci.c", I915 + "i915_request.c",
    I915 + "intel_memory_region.c", LKPI + "include/linux/pci.h",
    LKPI + "private.d/pci.txt", LKPI + "src/lkpi_dma.c", LKPI + "src/lkpi_drm.c",
    PCI, ILLUMOS,
)
PATCH_0013_PATHS = (
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_phys.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_gt.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_reset.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_drv.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_irq.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_irq.h",
    "usr/src/uts/common/io/drm_helpers/drm_helpers/drm_helpers_mod.c",
    "usr/src/uts/common/io/drm_helpers/test/drm_helpers_test.c",
    "usr/src/uts/common/io/linuxkpi/include/linux/rbtree.h",
    "usr/src/uts/common/io/linuxkpi/include/lkpi/version.h",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_dma.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_internal.h",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_io.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_mem.h",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_module.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_page.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c",
)
PATCH_0014_PATHS = (
    "usr/src/uts/common/io/drm/drm-core/src/gem.rs",
    "usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs",
    "usr/src/uts/common/io/drm/drm_core/src/ffi/illumos.rs",
)
PATCH_0015_PATHS = (
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_clflush.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_create.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_dmabuf.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_execbuffer.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_internal.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_phys.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_region.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_shmem.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_stolen.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_userptr.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_ggtt.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_gtt.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/uc/intel_guc_submission.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_request.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_vma.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/intel_uncore.c",
    "usr/src/uts/common/io/linuxkpi/include/linux/io.h",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_device.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_drm.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_fence.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_internal.h",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_io.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_module.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c",
)
PATCH_0016_PATHS = (
    ".cargo/config.toml",
    "Cargo.lock",
    "usr/src/uts/common/io/drm/drm-core/src/device.rs",
    "usr/src/uts/common/io/drm/drm-core/src/gem.rs",
    "usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs",
    "usr/src/uts/common/io/drm/drm_core/src/fobj.rs",
    "usr/src/uts/common/io/drm/drm_core/src/lib.rs",
)
PATCH_0017_PATHS = (
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_dmabuf.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_domain.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_internal.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_object.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_object.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_object_types.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_pages.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_phys.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_shmem.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_stolen.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_userptr.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/gen8_ppgtt.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_execlists_submission.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_ggtt.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_gtt.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_gtt.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_ring_submission.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_tlb.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/intel_tlb.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/uc/intel_guc.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/uc/intel_guc_submission.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/gt/uc/intel_uc.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_drv.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_gem.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_gem_gtt.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_gem_gtt.h",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_irq.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_request.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_vma.c",
    "usr/src/contrib/linux/drivers/gpu/drm/i915/i915_vma.h",
    "usr/src/uts/common/drm/drm_facade.mapfile",
    "usr/src/uts/common/drm/drm_facade_version.h",
    "usr/src/uts/common/drm/drm_gem.h",
    "usr/src/uts/common/io/drm/drm-facade-sys/src/bindings.rs",
    "usr/src/uts/common/io/drm/drm_core/drm_core.mapfile",
    "usr/src/uts/common/io/linuxkpi/include/drm/drm_gem.h",
    "usr/src/uts/common/io/linuxkpi/include/linux/dma-mapping.h",
    "usr/src/uts/common/io/linuxkpi/include/linux/pci.h",
    "usr/src/uts/common/io/linuxkpi/include/linux/rbtree.h",
    "usr/src/uts/common/io/linuxkpi/include/lkpi/version.h",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_dma.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_drm.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_internal.h",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_io.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_irq.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_mem.h",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c",
    "usr/src/uts/common/io/linuxkpi/src/lkpi_scatterlist.c",
    "usr/src/uts/intel/io/i915n/illumos/i915_illumos.c",
)
A0_FINAL_PATHS = (
    "usr/src/uts/common/io/drm/drm-core/src/gem.rs",
    "usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs",
    "usr/src/uts/common/io/drm/drm_core/src/fobj.rs",
)
COMMON_CHANGES = sorted({
    CTF_FLAGS, LKPI_FLAGS, HELPERS_FLAGS, PCI, LKPI + "include/linux/pci.h",
    LKPI + "private.d/pci.txt", DRIVER, I915 + "display/intel_vga.c",
    *PATCH_0012_PATHS, *PATCH_0013_PATHS, *PATCH_0015_PATHS, *PATCH_0017_PATHS,
})
MIRRORS = sorted("adln_" + unit + suffix for unit in (
    "amd64_pa", "bar_inventory", "framebuffer_preserve", "illumos_pci_config_adapter",
    "pci_ranges", "pci_resources", "stolen_memory",
) for suffix in (".c", ".h"))
DRM = "usr/src/uts/common/io/drm/"
A1_ONLY = sorted({
    *PATCH_0016_PATHS,
    DRM + "drm-core/src/gem.rs", DRM + "drm-core/src/gem_reservation_owner.rs",
    DRM + "drm-core/src/lib.rs", DRM + "drm_core/src/ffi/gem.rs",
    DRM + "drm_core/src/ffi/illumos.rs", TUS,
    *(PORT + "illumos/" + name for name in MIRRORS),
})
A1_CHANGES = sorted(COMMON_CHANGES + A1_ONLY)


def strict_pins_ready() -> bool:
    return (is_full_commit_sha(SHARED_TREE) and is_full_commit_sha(STAGE_PAIR_A0_TREE) and
            is_full_commit_sha(STAGE_PAIR_FINAL_TREE) and
            STAGE_PAIR_TREES == LEGACY_ROOTS + [STAGE_PAIR_FINAL_TREE] and
            set(STAGE_PAIR_MANIFESTS) == {"A0", "A1"} and
            stage_pair_manifests_match(STAGE_PAIR_MANIFESTS))


def regular_request_blob(tree_entry: str) -> bool:
    """Accept only the exact path as a regular, non-executable Git blob."""
    try:
        metadata, path = tree_entry.split("\t", 1)
        mode, kind, oid = metadata.split()
    except ValueError:
        return False
    return (mode == "100644" and kind == "blob" and path == REQUEST_PATH
            and re.fullmatch(r"[0-9a-f]{40}", oid) is not None)


def is_full_commit_sha(value: object) -> bool:
    """Accept only a lowercase, full 40-hex Git commit identifier."""
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def stage_pair_manifests_match(observed: object) -> bool:
    """Compare JSON list pairs with pinned tuple pairs without relaxing any value."""
    if not isinstance(observed, dict) or set(observed) != set(STAGE_PAIR_MANIFESTS):
        return False
    normalized = {}
    for name, pair in observed.items():
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            return False
        count, digest = pair
        if type(count) is not int or count < 0:
            return False
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            return False
        normalized[name] = (count, digest)
    return normalized == STAGE_PAIR_MANIFESTS
