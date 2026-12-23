# GPU-RUN012 — RETRY-3 fixture correction and RETRY-4 preparation

**Дата:** 23 декабря 2026 г., 22:13 UTC+5 (17:13 UTC)  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** agent/oi-intel-n150-gpu  
**Previous verified head:** 61dc1cc935683d65ce582078a63930efd721d569  
**Code/test checkpoint:** a8d718ef3bedf74db856fdd1e58168f8de4cdad9  
**Journal checkpoints:** 9c51f115fb9ed8ed21f02e65398ea0271a66bcf5; 37f841729343e7f4e2a471bd9f3c62c5523ec3da

## 1. Run #4 root cause

Actions Run 51347852305 / job 158635465479 stopped in the host test step. QMP host protocol tests passed 6/6. A01 contract tests ran 11 tests: 10 passed and one failed.

The failing test loaded request-templates/RUN012-A0-A1-RETRY-2.json even though a01_contracts.py and the immutable active request used RETRY-3 / attempt 4. The assertion compared RETRY-2 ID with RETRY-3 ID. The workflow correctly did not proceed to QEMU, KVM, source preparation or VM. This was a stale regression fixture, not a native build or driver failure.

## 2. Code corrections published

1. a01_contracts.py now sets:
   - REQUEST_PATH = gpu-n150/ci/requests/run012-a01-retry-4.json;
   - REQUEST_ID = RUN012-A01-OWNER-GO-RETRY-4;
   - REQUEST_ATTEMPT = 5.
   It also provides is_full_commit_sha() for strict lowercase 40-hex commit validation.

2. prepare_a01.py uses the shared full-SHA validator when checking approved_head. Existing parent/ancestry, one-file addition, new-path and immutable legacy request checks remain in place.

3. test_a01_contracts.py no longer reads RETRY-2. It derives the retry template from REQUEST_ATTEMPT and adds checks for exact path/ID/attempt, template schema/pins/placeholders, full-SHA validation, approved_head parent equality, exactly one request commit parent, exactly one newly added request path, and one-shot path immutability.

4. Added request-templates/RUN012-A0-A1-RETRY-4.json with attempt 5 and pending authorization placeholders. The consumed RETRY-3 request and previous request files were not edited.

5. Added retry-4 path to the dedicated A0/A1 workflow trigger. Source/template changes do not launch the workflow; only the distinct request path does.

6. Added test_seal_a01.py for evidence sealing. It checks that missing inspection acceptance remains FAIL_OR_INCOMPLETE and that a PASS requires all stage outcomes, guest completion, collection success and explicit PASS inspection acceptance. The workflow now executes this suite and compiles the new test file.

## 3. Published commits

- f8daaeb6a9a5e53c07c83d32e3c7b4cd7576f74f — retry contract constants and strict SHA helper.
- 0b048a60941f5ff1030e43deab18d0b40f8ad11a — prepare_a01 shared SHA validation.
- 89c788713acc046607bf25974c4f70b6fb509249 — retry fixture and request contract regressions.
- cc07cb5b5884fbf7dfda3f20e05d0098e2015c71 — RETRY-4 template.
- 447c7d60b1f80229eec4bb1c7fd8a4336057380e — workflow retry-4 trigger.
- dd984333cf02512cf9412257eaa4d75cccc40fde — sealing regression tests.
- a8d718ef3bedf74db856fdd1e58168f8de4cdad9 — workflow runs sealing suite.
- 9c51f115fb9ed8ed21f02e65398ea0271a66bcf5 — root journal WIP checkpoint.
- 37f841729343e7f4e2a471bd9f3c62c5523ec3da — current-state WIP checkpoint.

## 4. Verification status

GitHub fetched all updated files back by exact blob SHA. Host suite for these changes has NOT YET RUN. This interactive environment has no local Git checkout, no GitHub DNS and no /dev/kvm; it is not being used for native qualification. The next Actions request will execute the host suites on GitHub runner.

## 5. Next action

Create one request-only commit adding gpu-n150/ci/requests/run012-a01-retry-4.json. It must use attempt 5, RETRY-4 ID, exact parent HEAD in approved_head, the unchanged reviewed pins, and the Owner-authorized authorization fields. Confirm the request commit adds that one file only. Inspect the resulting Actions run and artifacts. No A0/A1, KVM, OpenIndiana guest or driver qualification PASS is claimed in this report.
