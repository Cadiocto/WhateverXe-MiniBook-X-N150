# GPU-RUN012 — live checkpoint: Run #9 active and RETRY-10 trigger gap

**Timestamp UTC:** 2026-12-23T20:34:16Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Branch HEAD before this checkpoint:** `8793c51495a6caadec48351e5b6064cab5e25f4d`  
**Run #9:** `51420503137`  
**Immutable request SHA:** `867f418083b807c0a9a2126585f8266f990debb1`  
**Job:** `158887571367`

## Verified state

- Job remains `in_progress`; guest step 9 remains `in_progress`.
- Steps 1–8 are successful; steps 10–14 are pending.
- No Actions artifacts are published.
- Retrieved guest log is 33,619,609 characters; last available timestamp is `2026-12-23T20:29:56.5644991Z`.
- The log tail shows native OpenIndiana guest GCC compiling A0 sources under `/var/tmp/oi-gpu-a01/input/pair/A0`, including `i915_driver.c`. This is evidence of compilation activity only, not a successful A0 build or link.
- Run #9 uses its immutable `867f418...` checkout and predates the independent A0-before-A1 gate. The gate is not credited to Run #9.
- Static source review confirmed that `guest_a01.sh` orders A0 build → A0 independent inspector → A1 build, but this code has not yet been executed by Actions.
- Current workflow trigger paths stop at `run012-a01-retry-9.json`; `a01_contracts.py` still selects RETRY-9 / attempt 10. RETRY-10 needs a new path allowlist entry, RETRY-10 contract constants and a matching template before its request is pushed.

## Next action

Continue polling the existing Run #9 without starting another OpenIndiana guest. After completion, download and verify all artifacts and publish the precise result. Then fix the RETRY-10 trigger/contract/template, add or validate regressions, and create one immutable request-only commit whose `approved_head` exactly equals its parent. No RETRY-10 request has been created or launched in this checkpoint.

## Qualification

Native A0/A1: **NOT PASS**. Driver load/attach: **NOT RUN**. Display/KMS/2D, Mesa/3D and VA-API decode: **NOT TESTED**. Physical CHUWI qualification: **NOT TESTED**.
