# GPU-RUN012 — pinned framebuffer API contract audit

**Status:** source-level analysis only · helper inactive · no caller authorized  
**Pinned source:** `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`  
**Pinned source tree:** `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`

## Object reference and dma_resv lock

Pinned `gem/i915_gem_object.h`: `i915_gem_object_lock()` calls `dma_resv_lock[_interruptible]()`, normalizes `-EALREADY`, and tracks an object reference in the ww context (lines 190–220). `i915_gem_object_unlock()` calls `dma_resv_unlock()` (238–244). `i915_gem_object_pin_pages()` asserts `assert_object_held(obj)` before pinning/obtaining pages (672–681). `i915_gem_ww_ctx_fini()` unlocks tracked objects and drops ww references (pinned `i915_gem_ww.c`, lines 17–25 and 35–40).

A real preparation path must hold the object reservation while pinning pages. A plain framebuffer object reference does not imply the `dma_resv` lock.

## Pages, VMA, fence and power lifetimes

Pinned `i915_fb_pin.c:intel_fb_pin_to_ggtt()` lines 107–212:

1. runtime-PM get (133);
2. object ww/`dma_resv` lock (144);
3. page pin (150);
4. display-plane GGTT VMA bind/pin (154);
5. optional fence pin (184);
6. VMA reference get (195);
7. temporary page pin released (198);
8. ww context finalization unlocks object (205);
9. runtime-PM put and return (210–212).

The successful VMA pin and reference survive return; page pin and object lock do not. The fence pin survives only when requested/acquired. `intel_fb_unpin_vma()` later unpins optional fence, VMA, then drops reference (214–220).

`i915_gem_object_pin_to_display_plane()` in `gem/i915_gem_domain.c` (432–493) changes cache level, pins into GGTT with map/fenceable attempt/fallback and marks scanout.

Separately, `i915_vma_pin_iomap()` requires a GGTT VMA already bound with `I915_VMA_GLOBAL_BIND` (`i915_vma.c`, 583–594), then pins VMA and fence (634–638). Paired `i915_vma_unpin_iomap()` flushes and releases fence before VMA pin (657–666). The header documents this as an extra pin that must be released when the iomap is no longer needed (`i915_vma.h`, 343–365). Do not conflate this temporary iomap pin with the longer-lived scanout VMA pin.

The framebuffer pin routine's runtime-PM reference is held only over pin/bind/fence setup; its own comment says the routine wraps pin/unpin/fence, not subsequent work (126–134, 205–211). The separate `i915_vma_pin_iomap()` comment states GTT access requires the device awake (`i915_vma.c`, line 642). The PM lease used during setup is already gone after return. A later PTE scan must obtain its own reader-specific power lease if required.

## STOLEN_RESERVATION and GGTT_RESERVATION

Pinned `gem/i915_gem_stolen.c` takes `stolen_lock` only around short `drm_mm` insert/reserve/remove operations (e.g. lines 59–63, 95–97, 797–799). It is allocator metadata protection, not an ownership lease for a long PTE scan.

GGTT mapping stability comes from bound VMA state and VMA pin/reference, not from holding an arbitrary GGTT mutex during scanning. The current `STOLEN_RESERVATION` and `GGTT_RESERVATION` names do not specify which resource is owned; they must not be implemented as long-lived locks across scan.

## PTE reader, address domain and memory type

Pinned `gt/intel_gtt.h` declares:

```c
dma_addr_t intel_ggtt_read_entry(struct i915_address_space *vm,
    u64 offset, bool *is_present, bool *is_local);
```

Pinned `gt/intel_ggtt.c` dispatches this to `vm->read_entry` (807–813). Gen8 reader reads a PTE then calls the configured decoder (467–475). Gen8 decoder exports present, local and the address masked by `GEN12_GGTT_PTE_ADDR_MASK` (293–299); `intel_gtt.h` defines address bits 45:12 and the LM flag (97–101).

The MTL encoder writes PAT index bits 52–53, but the common decoder does not return PAT/memory type (encoder lines 261–279; decoder 293–299; generation selection 1333–1338). The `intel_ggtt_read_entry()` API therefore cannot validate the caller-supplied `memory_type` field. A generation-specific raw PTE decoder would be a different API and has not been implemented.

The exported address type is `dma_addr_t`, not CPU physical address. Do not compare it to an expected CPU PA range unless a separately proven DMA-to-CPU-PA translation with provenance is supplied. The current independently supplied `physical_start` does not prove that translation.

No PTE/MMIO reads or hardware reader implementation were performed.

## Why the existing six holds are insufficient

The present helper has `FRAMEBUFFER_REF`, `RUNTIME_PM`, `STOLEN_RESERVATION`, `GGTT_RESERVATION`, `VMA_PIN`, and `FENCE_PIN`. This model omits explicit `dma_resv` lock and temporary pages pin stages; it doesn't separate setup resources released before return from VMA/object/fence ownership that persists. It doesn't define the meaning of stolen/GGTT "reservation"; it doesn't give a bounded scan power lease; and callback rules are incomplete:

- acquire failure is required to mean no ownership, so partial acquisition cannot be represented;
- release returns void, so release/rollback failures cannot be propagated or safely retried;
- a raw acquired bitmask cannot authenticate uninitialized caller memory or a token from another operation.

**Decision: the existing six-hold API cannot accurately model the pinned operation.** Keep it as a synthetic host-only rollback model if useful, but do not connect it to active driver code.

## Minimal two-phase proposal (design only)

### Phase 1 — mapping preparation

An illustrative `mapping_prepare(object, params, &token)` should:
1. hold the framebuffer object reference;
2. acquire the object's ww/`dma_resv` lock;
3. pin pages temporarily;
4. bind and pin GGTT VMA and retain its reference;
5. pin fence only when required;
6. release the temporary pages pin;
7. release ww/`dma_resv` lock;
8. transfer a validated opaque token containing only long-lived object/VMA/fence ownership.

Record each successful acquisition immediately. If rollback fails, return a live partial-state token; do not assume callbacks are atomic.

### Phase 2 — bounded read lease and disposition

`scan_begin(mapping_token, &read_token)` acquires only resources required for the actual reader, including a short runtime-PM lease if the PTE access path needs it. Never hold `stolen_lock`, allocator mutex or generic address-space mutex across scanning.

`scan(mapping_token, read_token, plan, reader, result)` accepts validated tokens and explicit address-domain provenance. DMA address must either be translated by a separately validated translation step or rejected where CPU PA is required. Memory type must be decoded by an independently audited raw-PTE implementation, or reported UNKNOWN and rejected when policy needs known type.

`scan_end(read_token)` releases the temporary access/PM lease and returns errors; failed release leaves a retryable live token.

On complete valid scan, `mapping_commit(mapping_token, &preserved_token)` transfers long-lived ownership. On failure, `mapping_abort(mapping_token)` unwinds it. Both expose rollback errors and retain state until release is confirmed.

These names describe a proposed contract, not production implementation.

## Required host-only tests for the proposed API

- failure injected at every prepare step; reverse-order rollback and no leaked token;
- partial acquire error returns explicit partial-state token;
- `dma_resv` and page pin are released before PTE scan;
- object ref and bound VMA pin stay live through scan and until commit/abort;
- optional fence pin and every corresponding failure/release order;
- PM read lease surrounds every read window and is released on success and all reader error paths;
- no allocator/address-space mutex is held while a PTE callback runs;
- release failure keeps the resource token live and allows retry without double release;
- duplicate scan begin/end, duplicate commit/abort, stale and uninitialized tokens fail closed;
- DMA-to-CPU-PA conversion requires explicit translator and provenance;
- unknown PAT/memory type is never silently treated as WB/UC;
- PTE absent/local/invalid/contiguity/bounds errors clear output and unwind;
- output retains address-domain and source provenance.

No API implementation or active caller is authorized by this order.
