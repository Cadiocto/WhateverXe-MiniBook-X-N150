# GPU-RUN012 — RETRY-6 stale assertion corrected; RETRY-7 prepared

**Дата:** 23 декабря 2026 г., 22:31 UTC+5 (17:31 UTC)  
**Actions Run #6:** 51394843909  
**Request commit:** 34745d2be5de0dcd3b04d6ea8d5563ee9f70cdc8  
**Result:** FAIL in the host A01 contract suite.

## Exact failure

KVM/QMP host tests passed 6/6. The A01 contract suite ran 15 tests, 14 passed and one failed. The new stage_pair_manifests_match test passed. The sole failure was a stale string assertion in test_stage_pair_runs_after_locked_vendor_and_before_checkout_removal; it expected the removed direct expression receipt.get("manifests") == STAGE_PAIR_MANIFESTS. The production preparation path correctly uses stage_pair_manifests_match(receipt.get("manifests")).

Run #6 stopped before owner request validation, QEMU install, KVM, source preparation and guest boot. Artifact 17687059182, ZIP SHA-256 fa5f4772296a956afe3139570b40f29e561b99eab13a8b024baf1f38edfe756c; downloaded ZIP and all internal checksums verified.

## Correction

The stale assertion is replaced with an assertion for the normalizer invocation. The same test still checks:
- Cargo vendor runs before stage_pair;
- stage_pair runs before deleting the pinned DRM checkout;
- pinned tree sequence and manifest table verification remain present.

No expected manifest counts or SHA values were changed.

## New request preparation

The current one-shot contract is RETRY-7 / attempt 8:
- request path: gpu-n150/ci/requests/run012-a01-retry-7.json;
- request ID: RUN012-A01-OWNER-GO-RETRY-7;
- template: gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-7.json;
- workflow path filter updated.

The new request commit must contain only that request file, have approved_head equal to its exact parent, and have a commit message without [skip ci] / [ci skip]. RETRY-6 and earlier requests remain immutable.

## Published journal commits

- 5c21a7287660d969dcc363168e143faae8d77755 — root state.
- 59ca1905069247aa1825a39a8eae6568dedfd4ee — current-state report.

Host tests for the corrected assertion and the new normalizer integration are NOT YET RE-EXECUTED. Native OpenIndiana guest, A0/A1, ELF/CTF, driver load/attach, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI remain NOT RUN / NOT TESTED.
