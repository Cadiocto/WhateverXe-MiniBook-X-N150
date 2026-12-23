# GPU-RUN012 — Actions Run #5: KVM passed, source preparation found a JSON manifest type mismatch

**Дата:** 23 декабря 2026 г., 22:23 UTC+5 (17:23 UTC)  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** agent/oi-intel-n150-gpu  
**Request commit:** c4324f73b2fa80aafbcb598e4981091b2c81afed  
**Actions:** [Run #5 — 51393329976](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51393329976)  
**Job:** 158793386053  
**Final status:** FAIL_OR_INCOMPLETE; no guest VM and no native build.

## 1. Host qualification and KVM

All host suites passed:
- QEMU/KVM protocol controls: 6/6;
- A01 contract regressions: 14/14;
- fail-closed collector: 1/1;
- linker map capture: 3/3;
- Rust trace: 2/2;
- object/dependency pairing: 9/9;
- independent inspector: 4/4;
- evidence sealing: 2/2.

Python compile, command availability, guest shell syntax, and request validation all passed.

QEMU installation succeeded after apt metadata refresh:
- QEMU 8.2.2, package version 1:8.2.2+ds-0ubuntu1.20;
- QEMU binary SHA-256 774bfda7b6e41beece5b3abff3568b08b268e0df126eb3b301c1d533a25f2510.

Actual runner KVM preflight passed:
- /dev/kvm accessible;
- KVM API 12;
- QEMU KVM-only smoke launch passed;
- QMP query-kvm returned enabled=true and present=true;
- TCG fallback remained forbidden.

This proves runner KVM readiness, not a booted OpenIndiana guest.

## 2. Pinned source and stage_pair evidence

The source staging step downloaded/verified the pinned inputs and applied/reversed the seven production patches plus isolated A1 inventory. Actual results printed by stage_pair.py:

- A0: 1579 files; source tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21; manifest SHA-256 7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893.
- A1: 1594 files; tree ee8cd81a8dc79747a0c4893eb556ff1a697ce125; manifest SHA-256 98383e0684c8213a5d175084bca3cc21dece667628683a66fc59fe924679b53d.
- Reverse replay: PASS; exact base tree restored to 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.

All three values match the pinned constants in a01_contracts.py.

## 3. Exact preparation defect

prepare_a01.py failed at the manifest equality check. The stage_pair receipt is read from JSON, so each two-field manifest pair is a Python list. STAGE_PAIR_MANIFESTS stores the same pairs as Python tuples. Python considers [1579, "digest"] different from (1579, "digest"), even though both values are identical.

Failure location:
- gpu-n150/ci/prepare_a01.py, line 204;
- message: "stage_pair full-export file counts or manifest hashes differ from expert proof".

This is a type-normalization defect in preparation, not a source-tree mismatch. Do not alter expected counts or hashes. The correction will normalize the JSON pairs to tuples (or compare canonical JSON structures) and test exact match, bad digest/count, missing key and extra key.

## 4. Artifact

Artifact ID: 17688317958  
Name: gpu-RUN012-A0-A1-evidence-c4324f73b2fa80aafbcb598e4981091b2c81afed-51393329976-1.zip  
Size: 15,179 bytes  
SHA-256: 7e316c5c1deda81b1f7537fb4de5d225169457d456b65ca195b4480deec0087a  
[Artifact download](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51393329976/artifacts/17688317958)

The archive was independently downloaded and hashed. Every entry in SHA256SUMS.txt passed verification.

## 5. Next action

Publish a strict JSON manifest normalizer in a01_contracts.py, call it from prepare_a01.py, and add tests for JSON lists and malformed/missing/extra values. Re-run local/static checks through the next immutable request, RETRY-6 / attempt 7, with approved_head equal to the exact request commit parent and no CI-skip marker.

Only after stage_pair acceptance can the workflow boot the OpenIndiana guest and attempt the real native A0 build. A1 must wait for independent A0 acceptance.

## 6. Status separation

| Gate | Result |
|---|---|
| Host controls and unit suites | PASS |
| Runner QEMU/KVM | PASS |
| Request validation | PASS |
| Pinned source stage_pair replay | PASS |
| Manifest receipt acceptance | FAIL (JSON list vs Python tuple) |
| OpenIndiana guest boot | NOT RUN |
| Native A0 | NOT RUN |
| Native A1 | NOT RUN |
| ELF / CTF / .o/.d / linker inspection | NOT RUN |
| Module install/load/attach | NOT RUN |
| RUN013 / display / 2D / 3D / Mesa / video decode | NOT RUN |
| Physical CHUWI qualification | NOT TESTED |

No driver or platform safety invariant was weakened.
