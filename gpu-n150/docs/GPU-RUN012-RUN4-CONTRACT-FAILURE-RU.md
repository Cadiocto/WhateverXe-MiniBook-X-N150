# GPU-RUN012 — RUN #4: contract fixture mismatch

**Дата:** 23 декабря 2026 г., 21:05 UTC+5 (16:05 UTC)  
**Repository:** `Cadiocto/WhateverXe-MiniBook-X-N150`  
**Branch:** `agent/oi-intel-n150-gpu`  
**Source/request commit:** `9f02c7bae0116d35b829ed41f7c5e9e6673a8723`  
**Parent:** `8d92ed0b9550fb88356a16a64718f6506f0623de`  
**Actions:** [Run #4 — 51347852305](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51347852305)  
**Job:** `158635465479`  
**Result:** `FAIL_OR_INCOMPLETE`; no native guest started.

## 1. Recovery and branch verification

GitHub compare confirmed the remote authorized branch was exactly `9f02c7bae0116d35b829ed41f7c5e9e6673a8723` at recovery start: zero commits ahead and zero behind. The commit added only the one-shot request `gpu-n150/ci/requests/run012-a01-retry-3.json`; no source changes or destructive history operations were present.

## 2. Run #4

The job completed checkout and evidence initialization. The QEMU/KVM host-control protocol suite passed 6/6. The A0/A1 contract suite ran 11 tests: 10 passed and one failed.

Failing test:

```text
test_retry_uses_a_fresh_one_shot_path_and_monotonic_attempt
```

The test at `gpu-n150/ci/test_a01_contracts.py:78` read the stale fixture:

```text
gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-2.json
```

That fixture declares `RUN012-A01-OWNER-GO-RETRY-2`, while the active contract constants in `gpu-n150/ci/a01_contracts.py` require:
- `REQUEST_PATH = gpu-n150/ci/requests/run012-a01-retry-3.json`;
- `REQUEST_ID = RUN012-A01-OWNER-GO-RETRY-3`;
- `REQUEST_ATTEMPT = 4`.

The immutable request at source commit `9f02c7b…` matches RETRY-3 / attempt 4. Therefore the mismatch is in the regression fixture selection. Do not roll back the constants and do not edit the consumed request.

## 3. Downstream gates

Because the host-control step failed, the workflow correctly skipped:
- owner-request validation;
- QEMU runtime installation;
- actual KVM preflight and QMP check against QEMU;
- pinned source/SDK preparation;
- OpenIndiana guest boot;
- native A0 and A1 builds;
- ELF/CTF/link-map and independent object/dependency inspection.

No native build failure occurred; no native build was attempted.

## 4. Evidence integrity

Artifact ID: `17668347917`  
Artifact name: `gpu-RUN012-A0-A1-evidence-9f02c7bae0116d35b829ed41f7c5e9e6673a8723-51347852305-1`  
Size: 2,935 bytes  
SHA-256: `b65f216f062b599f97f535757723256268b8277e00ea8690a96f1d62808aeb1b`  
Expiry: 2027-03-23 13:48 UTC  
[Artifact download](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51347852305)

The artifact ZIP was downloaded independently. The ZIP SHA-256 matched GitHub's artifact digest, and every entry listed in its internal `SHA256SUMS.txt` verified. `status.json` recorded `FAIL_OR_INCOMPLETE`; KVM, preparation, VM and acceptance were skipped.

## 5. Required next executor actions

1. Correct `test_retry_uses_a_fresh_one_shot_path_and_monotonic_attempt` to validate the current request contract. Do not hard-code RETRY-2.
2. Add explicit regression checks for `REQUEST_PATH`, `REQUEST_ID`, `REQUEST_ATTEMPT`, template pins/placeholders, full-SHA `approved_head`, exact parent ancestry and one-shot immutability.
3. Preserve all consumed request files. Do not re-run or modify RETRY-3.
4. Execute the complete host suite: QEMU/KVM unit tests, contract tests, collector tests, linker-map tests, Rust trace tests, object/dependency tests, inspector tests, sealing tests, Python compile, both guest shell syntax checks and workflow validation. Record actual test counts and exit codes.
5. Publish the source/test correction and journals as a non-triggering `[skip ci]` commit.
6. Prepare RETRY-4 / logical attempt 5 as a new immutable request path. Add the new path to the dedicated workflow trigger and update the contract constants/test fixtures first. The request-only commit must contain exactly the new request file; `approved_head` must equal its exact parent.
7. Inspect the resulting Actions run before progressing. If runner KVM is unavailable, TCG remains an explicitly labelled CPU-emulation alternative only if the workflow is deliberately amended and reviewed; never claim KVM when TCG was used.

## 6. Current acceptance status

| Gate | Status |
|---|---|
| Source/workflow publication | Published |
| Host KVM/QMP protocol tests | PASS 6/6 (protocol tests, not real KVM) |
| Contract tests | FAIL 10/11 |
| Full remaining host suites | NOT RUN in Run #4 |
| Actual runner QEMU/KVM | NOT RUN |
| OpenIndiana guest | NOT RUN |
| Native A0 | NOT RUN |
| Native A1 | NOT RUN |
| Driver install/load/attach | NOT RUN |
| RUN013 | NOT RUN |
| Display / 2D | NOT TESTED |
| 3D / Mesa / OpenGL | NOT TESTED |
| Hardware video decode | NOT TESTED |
| Physical CHUWI qualification | NOT TESTED |

The Project Owner's master authorization is accepted. All platform safety invariants remain mandatory. A successful host suite, workflow run, native module build or module load must not be used as a substitute for the higher qualification gates.
