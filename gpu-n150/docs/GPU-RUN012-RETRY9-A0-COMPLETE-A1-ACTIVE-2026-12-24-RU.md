# GPU-RUN012 — live checkpoint: A0 build complete, A1 compiling

**Timestamp UTC:** 2026-12-23T20:36:49Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Branch parent before journal update:** `46d4c4f05a1582b1efafc3a3613f60f4672d4cad`  
**Run #9:** `51420503137`  
**Immutable request:** `867f418083b807c0a9a2126585f8266f990debb1`  
**Job:** `158887571367`

## Current Actions status

Run #9 remains in progress in step 9 (one disposable OpenIndiana guest). Steps 1–8 are successful. Post-VM KVM check, final inspection, seal and artifacts remain pending. No artifacts are published.

## Native guest evidence

Latest retrieved job log: 35,721,872 characters / 52,996 lines; last timestamp `2026-12-23T20:33:43.7162693Z`.

- A0 started at 20:26:10Z.
- The A0 source-export manifest check passed at 20:29:57Z.
- The A0 Rust source → Cargo archive → drm_core link trace passed at 20:29:57Z.
- A0 emitted `A0-build-complete` at 20:29:57Z.
- A1 started at 20:29:57Z.
- A1 build phases for drm_core, linuxkpi, drm_helpers, drm_kms and i915n headless reached their native `dmake all` actions. i915n display GCC compilation continued at the final log timestamp. No A1 completion marker is present yet.

The toolchain setup emitted a Rust installer HOME/euid diagnostic at 19:45:42Z. The same guest later reported successful Rust archive/link trace and A0 completion. This note preserves the diagnostic; it is not marked fatal without a failing command result.

## Important protocol limitation

Run #9 predates the independent A0-before-A1 gate. It started A1 after the A0 build-complete marker, without the RETRY-10 independent in-guest A0 acceptance. The next fresh immutable RETRY-10 must prove that gate.

## Next

Continue polling Run #9 only. After completion, capture final logs/artifacts and verify outer digest plus all inner checksums. Then update branch contracts/template/workflow trigger for RETRY-10, run host controls, and create one request-only commit with exact-parent `approved_head`. No second guest is launched before Run #9 completes.

**Qualification:** Native A0/A1 NOT PASS; load/attach NOT RUN; display/2D, Mesa/3D, video decode and physical CHUWI NOT TESTED.
