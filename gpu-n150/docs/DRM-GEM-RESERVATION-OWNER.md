# DRM/GEM — reservation owner validation

**Status:** patch prepared; upstream write not authorized or performed.

## Defect

Pinned source: `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`.

`Reservation<'a, O>` stores both the byte charge and `core: &'a GemCore<O>`.
`GemCore::reserve()` adds the charge to that core's `stats.memory`, and
`Drop for Reservation` refunds that same core.

At the pinned revision, `GemCore::create_reserved()` checked object size and
reservation byte count but did not check that the reservation's `core` was
the target `GemCore` passed in `this`. It then forgot the reservation and
created `GemInner` with `core: KArc::clone(this)`. If a reservation from core A
was passed to core B, A retained its budget charge while B's object destructor
would subtract the bytes from B. This is a real cross-device accounting
ownership defect, not an inferred N150 hardware behaviour.

The parallel API `GemCore::charge_reserved()` had the same missing owner
check. Its production caller is `drm_core/src/ffi/gem.rs::new_backing()`.

## Patch

`0001-gem-reservation-owner-guard.patch` changes exactly these upstream paths:

1. `usr/src/uts/common/io/drm/drm-core/src/gem_reservation_owner.rs` (new)
   - provides a tiny pointer-identity helper shared by host and kernel builds;
   - contains a Rust unit test that checks same-object identity and rejects a
     distinct object with an identical value.
2. `usr/src/uts/common/io/drm/drm-core/src/lib.rs`
   - includes the helper module unconditionally, which keeps its unit test
     reachable when `gem.rs` itself is excluded from host test builds.
3. `usr/src/uts/common/io/drm/drm-core/src/gem.rs`
   - imports the helper;
   - rejects foreign reservations in `GemCore::create_reserved()` before
     the reservation can be forgotten or the target core can be charged;
   - changes `GemCore::charge_reserved()` to return `Result<(), Errno>` and
     reject the same mismatch.
4. `usr/src/uts/common/io/drm/drm_core/src/ffi/gem.rs`
   - propagates `charge_reserved()` failure from `new_backing()`.

On mismatch, returning `Err(EINVAL)` drops the still-owned reservation. Its
`Drop` implementation refunds the issuing core; the recipient's statistics
and segment count remain untouched.

## Regression and validation

- Embedded upstream Rust unit test in the always-compiled helper module.
- Host-only Python tests: patch source-contract checks plus model scenarios
  for cross-core `create_reserved`, cross-core `charge_reserved`, same-core
  charge transfer and exactly-once refund semantics.
- Exact upstream base commit, tree and three original Git blob IDs are
  recorded in `gpu-n150/patches/README.md`.
- `git apply --stat` parses the complete patch (four files, 35 insertions,
  five deletions). `git apply --check` passed against a sparse fixture built
  from exact hunk contexts read from pinned Git blobs and placed at the
  recorded source line positions. This is not a full-repository checkout
  check; run full `git apply --check` in a complete pinned worktree before
  upstream acceptance.
- Python host test suite: 9/9 PASS. `rustc` and `cargo` are absent in this
  execution host, so the embedded Rust unit test has not been compiled/run.
- No kernel/module build was performed.

## Remaining target dependencies

Full compile and integration validation require the pinned toolchain and DDI
workspace from the upstream tree, then the actual OpenIndiana kernel identity
and ABI from the owner machine. This patch does not prove DMA mappings, IOMMU
translation, BAR ownership, stolen-memory topology, GGTT/PPGTT programming,
fence completion, or N150 execution. It does not activate or alter i915 probe,
attach, PCI identity, Gen12 guard, or display initialization.
