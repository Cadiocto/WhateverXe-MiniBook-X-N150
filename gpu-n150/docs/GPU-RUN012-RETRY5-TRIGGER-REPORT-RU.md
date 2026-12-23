# GPU-RUN012 — RETRY-5 armed after RETRY-4 did not trigger Actions

**Дата:** 23 декабря 2026 г., 22:16 UTC+5 (17:16 UTC)  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** agent/oi-intel-n150-gpu  
**Verified source head before new journals:** 8e6ed66493d0e4294d799fd670fde4ccf2f6256e

## RETRY-4 was published but not triggered

Request commit c05ea0961da13052d8a7239cbd576b630bebcd63 added only gpu-n150/ci/requests/run012-a01-retry-4.json. Its approved_head was the exact parent 2b9eb4bab6c715549b75998c36b2a1c11855bb3a. However, the commit message included [skip ci]. GitHub commit-run lookup for this exact SHA and push event returned no workflow runs. The request remains immutable and is recorded as NOT TRIGGERED.

## RETRY-5 source preparation

The code contract now expects:
- path: gpu-n150/ci/requests/run012-a01-retry-5.json;
- ID: RUN012-A01-OWNER-GO-RETRY-5;
- logical attempt: 6;
- template: gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-5.json.

The new retry template is pending approval by design. The A0/A1 workflow path filter includes retry-5. Root and current-state journals record that the next request commit must contain no [skip ci] / [ci skip] marker. A fresh exact HEAD check will be performed immediately before creating it.

## Host validation remains pending

The corrected test now uses the current retry template derived from REQUEST_ATTEMPT instead of stale RETRY-2, and covers request path/ID/attempt, pins, template placeholders, strict full-SHA approved_head, exact parent, one-file addition, and immutable request path. The sealing regression checks that missing inspection acceptance cannot be PASS.

No Actions run has yet executed these corrections. Native A0/A1, KVM, OpenIndiana guest, driver runtime, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI remain NOT RUN.

## Journal commits

- 2b62410ac0c33e96e7fcc224fc39185936621e58 — root GPU-STATE.md checkpoint.
- 1801b2c8a54bc3ce168504181012b5561dfdf138 — current-state checkpoint.

Next: create a single-file RETRY-5 request commit with approved_head equal to its exact parent, and a commit subject without CI-skip directives. Verify the associated Actions run by exact head SHA and record logs/artifact digests.
