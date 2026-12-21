# Project Owner authorization request — pinned illumos DRM production source

**Project:** OI-Intel-N150 / CHUWI MiniBook X N150 / Intel 8086:46D4  
**Requested action:** permission to create and push a working branch in the
pinned production-source repository. This document is a request only; no
upstream write has been performed.

## Exact target

- Repository: `isoriano1968/illumos-drm`
- Base commit: `f65a9df3079f57a8479cd1d966bcd400e5def710`
- Base tree: `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`
- Proposed branch: `agent/n150-gem-reservation-owner`

## Exact files requested for modification

1. `usr/src/uts/common/io/drm/drm-core/src/gem_reservation_owner.rs` — new file.
2. `usr/src/uts/common/io/drm/drm-core/src/lib.rs` — register the helper module.
3. `usr/src/uts/common/io/drm/drm-core/src/gem.rs` — enforce reservation owner identity in both reserved-charge APIs.
4. `usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs` — propagate the new fallible charge result.

No other upstream path is requested in this first change.

## Scope and reason

The pinned GEM core stores the originating `GemCore` in each memory
`Reservation`, but `create_reserved()` and `charge_reserved()` do not verify
that the reservation is consumed by that same core. This permits a cross-device
reservation to transfer accounting to a different device. The prepared patch
rejects this with `EINVAL`, lets the reservation refund its original budget,
and propagates the error from the single production FFI caller.

The exact unified diff and host regression are staged in this Cadiocto branch
under `gpu-n150/patches/` and `gpu-n150/tests/`. The patch records the original
Git blob IDs for each existing file.

## Requested permission boundaries

- Permit creation of the proposed working branch from the exact pinned commit.
- Permit changes only to the four listed paths on that branch.
- Permit upstream host-only Rust unit tests and source-level patch checks.
- No merge to the upstream default/production branch is requested.
- No kernel/driver target build, module installation/load, VM, firmware, BE,
  or hardware activity is requested by this authorization.
- No changes to PCI aliases, probe/attach, Gen12 guard, KMS/DSI activation,
  panel power, DMA/IOMMU policy, or any unrelated project are included.

The patch remains unapplied to the external repository until explicit owner
approval is received.
