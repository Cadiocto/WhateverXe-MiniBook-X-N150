# GPU-RUN012 — RETRY-6: normalizer regression passed, stale static test failed

**Дата:** 23 декабря 2026 г., 22:29 UTC+5 (17:29 UTC)  
**Actions:** [Run #6 — 51394843909](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51394843909)  
**Request commit:** 34745d2be5de0dcd3b04d6ea8d5563ee9f70cdc8  
**Job:** 158798662431  
**Result:** FAIL in host-control step; no native guest.

## Exact failure

KVM/QMP protocol tests passed 6/6. A01 contract tests ran 15 tests: 14 passed, one failed. The new stage_pair_manifests_match JSON list normalization and all its malformed-value rejection cases passed.

The failed test was test_stage_pair_runs_after_locked_vendor_and_before_checkout_removal. It still searched for the old source text:
receipt.get("manifests") == STAGE_PAIR_MANIFESTS

Production code now correctly uses:
stage_pair_manifests_match(receipt.get("manifests"))

This is an obsolete test assertion, not a functional failure in the manifest normalizer. The remaining suites and all downstream gates were skipped because the contract suite stopped.

## Artifact

Artifact ID 17687059182; size 8,546 bytes; SHA-256 fa5f4772296a956afe3139570b40f29e561b99eab13a8b024baf1f38edfe756c. The downloaded ZIP matched the digest, and all internal SHA256SUMS.txt entries passed.

## Next action

Change only the stale assertion in test_stage_pair_runs_after_locked_vendor_and_before_checkout_removal to assert that prepare_a01.py invokes stage_pair_manifests_match(receipt.get("manifests")). Preserve the checks for Cargo vendor before stage_pair and stage_pair before checkout removal.

Publish the correction and journals as [skip ci]. Then create RETRY-7 / attempt 8 as a fresh request file, with approved_head equal to its exact parent and a commit subject without CI-skip markers. RETRY-6 and earlier requests remain immutable.

No QEMU install, actual KVM gate, source preparation, guest, native A0/A1, ELF/CTF, driver load/attach, RUN013 or physical CHUWI test occurred in Run #6.
