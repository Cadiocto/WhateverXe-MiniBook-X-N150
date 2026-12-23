# GPU-RUN012 — Run #5 manifest fix and RETRY-6 preparation

**Дата:** 23 декабря 2026 г., 22:26 UTC+5 (17:26 UTC)  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** agent/oi-intel-n150-gpu  
**Run #5 request commit:** c4324f73b2fa80aafbcb598e4981091b2c81afed  
**Run #5:** 51393329976 / job 158793386053 — FAIL_OR_INCOMPLETE in preparation, no VM.

## 1. Run #5 verified evidence

Host suite totals:
- KVM/QMP protocol: 6/6 PASS;
- A01 contracts: 14/14 PASS;
- collector partial failure: 1/1 PASS;
- linker map: 3/3 PASS;
- Rust trace: 2/2 PASS;
- object/dependency: 9/9 PASS;
- independent inspector: 4/4 PASS;
- sealing: 2/2 PASS.

Request validation, Python compilation, target tool checks, and guest Bash syntax passed. QEMU 8.2.2 install passed; real runner KVM API 12 and KVM-only QEMU smoke passed; QMP reported enabled=true/present=true.

Pinned source replay:
- A0: 1579 files, manifest SHA-256 7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893.
- A1: 1594 files, manifest SHA-256 98383e0684c8213a5d175084bca3cc21dece667628683a66fc59fe924679b53d.
- Reverse returned exact pinned base tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.

## 2. Failure and root cause

prepare_a01.py compared JSON-decoded stage_pair receipt lists with expected Python tuple pairs. The counts and SHA values were correct; only list-vs-tuple equality failed.

## 3. Correction

- a01_contracts.py now provides stage_pair_manifests_match(), requiring exact module keys, exactly two values per record, a true integer file count, lowercase 64-hex digest and exact equality to the pinned table.
- prepare_a01.py uses the normalizer.
- test_a01_contracts.py covers valid JSON round-trip and rejection of changed count, changed digest, missing module, unexpected module and boolean count.

No pinned counts or hashes were changed.

## 4. Published files / next attempt

The contract now points at RETRY-6 / attempt 7:
- request path: gpu-n150/ci/requests/run012-a01-retry-6.json;
- request template: gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-6.json;
- dedicated workflow trigger includes retry-6.

The current code and journal commits are published on the authorized branch. The next request-only commit must set approved_head to its exact parent, add only the new request file and contain no CI-skip marker. Its Actions run must be verified by exact head SHA. If preparation passes, start the actual OpenIndiana guest and proceed A0 → independent inspect → A1.

## 5. Artifact

Run #5 artifact ID 17688317958; 15,179 bytes; SHA-256 7e316c5c1deda81b1f7537fb4de5d225169457d456b65ca195b4480deec0087a. Downloaded archive and all internal SHA256SUMS.txt entries verified.

## 6. Status

KVM preflight: PASS. Host tests: PASS. Pinned source export/reverse: PASS. JSON manifest comparison: fixed but not yet retested. OpenIndiana guest: NOT RUN. Native A0/A1: NOT RUN. ELF/CTF and OI dmake dependency outputs: NOT RUN. Driver load/attach: NOT RUN. RUN013 and all physical display/2D/3D/video qualification: NOT TESTED.
