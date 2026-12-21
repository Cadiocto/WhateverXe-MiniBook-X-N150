# GGTT mmap / devmap engineering plan

Status: **implementation BLOCKED; no devmap code change is justified by the pinned DDI evidence**.

## Existing reusable generic GEM lifecycle

Pinned `drm-core/src/gem.rs` documents the generic per-piece mapping model:

- `devmap(9E)` resolves the exact GEM fake-offset range, takes an object reference and calls `devmap_umem_setup(9F)`. It parks a pending reference because mmap setup can fail later without another callback.
- `devmap_map(9E)` consumes the pending reference, validates shared mapping and file ownership, then records the mapping piece.
- `devmap_dup(9E)` handles `fork(2)` with a separate mapping-piece reference.
- `devmap_unmap(9E)` handles full unmap, exit and partial `munmap(2)` split. A split piece is unsettled until its next fault; do not remap it before final geometry is known.
- `devmap_access(9E)` settles the piece and loads translations. Each piece carries its own user offset and length for `devmap_unload(9F)`.
- The generic core states that a mapped file remains open in specfs: `close(fd)` is not final `munmap`. Object references remain until all mapping pieces disappear; detach cannot complete while mapped files are open.

Thus the i915 layer must not release GGTT binding, VMA, fence or runtime-PM hold at fd close. It must retain them until the last mapping piece unmaps, or a separately proven revoke path succeeds.

## GGTT binding ownership proposal

Keep two independently ref-counted lifetimes:

1. GEM object reference — reuse generic per-piece callbacks and refs.
2. Hardware binding — a dedicated ref-counted record owns the `i915_vma`, GGTT node, fence pin where needed, cache policy, synchronization reservation and runtime-PM wakeref. It is not evictable while any mapping piece can access it.

Suggested states: `PENDING → ACTIVE → INVALIDATING → REVOKED → DEAD`. Serialize mapping, eviction, CPU access, GPU submission, unmap, suspend and detach. Never reconstruct ownership from a userspace mmap offset alone.

## Required mapping and synchronization work

- Confirm the exact BAR/MMIO-backed DDI primitive and callback ABI. The pinned source only proves `devmap_umem_setup(9F)` for UMEM cookies, not GGTT BAR mapping. The repo tree has only a tiny test stub for `sys/ddidevmap.h`; it does not supply the actual OpenIndiana header/manual contract for `devmap_devmem_setup(9F)`.
- Obtain matching illumos DDI headers and manual revision for `devmap_devmem_setup`, `devmap_load/unload`, `devmap_access/dup/unmap`, callback contexts, access attributes, sleepability and error returns.
- Derive Gen12 cache attributes from real BAR and coherency rules. Existing narrow LLC WC/UC shmem compatibility is not permission to map GGTT BAR.
- Define CPU begin/end access, dma-resv fence waits, GPU write visibility, frontbuffer tracking, write-combining ordering, and barriers.
- Prove GGTT VMA pinning, fence ownership, eviction exclusion, TLB invalidation and revoke semantics.
- Close/unload must reject or revoke only through documented DDI APIs. Reverse-unwind all partial states: access reservation, wakeref, fence pin, VMA pin, GGTT node, devmap piece/handle and GEM ref.
- Regression must separately cover close(fd) with mapping alive, final munmap, fork/exit, partial unmap, failed mmap, concurrent eviction, suspend/resume and detach rollback.

No fake `devmap` adapter, `devmap_umem_setup` misuse for BAR, or speculative implementation is included. No changes were made to `i915_illumos_mmap_offset()`, `lkpi_drm.c`, or generic GEM mapping callbacks.
