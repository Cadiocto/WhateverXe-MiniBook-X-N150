# GPU-RUN012 — Independent source review addendum: candidate 0011
## Проверка на 26 декабря 2026, без сборок и аппаратных операций

**Captured:** 2026-12-26T01:45:00+05:00 (2026-12-25T20:45:00Z)  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** agent/oi-intel-n150-gpu  
**Remote documentation HEAD before this update:** 344918629f290d34568e307bdfcf3e35cdeb0990  
**Last code commit:** b659cf561f85ed407162fbe4592a029c61b8e30c  
**Code tree:** a57c1cdb0c3e11840825c2e28ea566301bcbc531  
**Candidate:** `gpu-n150/patches/0011-linuxkpi-pci-busmaster-owner-teardown.patch`  
**Candidate SHA-256:** `fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133`

## 1. Scope and evidence levels

This addendum independently inspected exact files included in the owner-supplied checksummed archive:

- post-patch `proof/host-45/patched/i915_driver.c`, SHA-256 `a4a4d94ee541ae587f2ed688b527fd6e10dab821f13a553046609a30ccf54e74`;
- post-patch `proof/host-45/patched/lkpi_pci.c`, SHA-256 `0da992c31c8b06d8cabae80b1cec5867c4abe6fdbe9d412b0e1d15e72d0745a7`;
- patch 0011, SHA-256 above;
- pinned upstream LinuxKPI/i915 sources under `reference/illumos-drm`;
- Run #45 host logs, `INPUTS.json`, A0/A1 manifests, integration-test source and extracted-function test output.

The archive's `SHA256SUMS.txt` was verified: 93 entries, zero mismatches; ZIP CRC passed. The 64 selected Git manifest entries were also independently checked for byte count, SHA-256 and Git blob SHA-1. The source set is a bounded reference sample, not a complete checkout.

Classification:
- Findings below are **static source/control-flow findings** unless explicitly stated otherwise.
- Run #45 is **host-only DISCOVERY_ONLY** evidence.
- No DDI native build, module load, runtime attach, PCI transaction, DMA, GPU submission or physical device test was run in this review.
- No code, patch, test, workflow, request, alias or control pin was edited.

## 2. P0-A — primary probe error is overwritten by successful cleanup

**Verdict: CONFIRMED STATIC DEFECT.**

### 2.1 `i915_driver_hw_probe()`

In the exact patched file, the failure paths from `i915_pcode_init()` and `intel_dram_detect()` assign the original error to `ret` and branch to `err_opregion` (around lines 629–639).

The `err_opregion` block then does:

```c
ret = i915n_release_busmaster(dev_priv);
if (ret != 0)
    return (ret);
```

If release succeeds and returns zero, or returns zero because the device is already unclaimed, the original negative error is lost. Cleanup continues through memory-region/GGTT/perf release and the function returns zero. Thus a failed hardware-probe substep can be reported as success.

If release itself fails, its cleanup error replaces the original initialization error. The two causes are not preserved separately.

### 2.2 `i915_driver_probe()`

The `out_cleanup_gem` path assigns:

```c
ret = i915n_release_busmaster(i915);
```

A successful release overwrites a preceding failure from `intel_display_driver_probe()` or `i915_driver_register()`. Then `out_cleanup_hw` assigns `ret = i915_driver_hw_remove(i915)`; successful hardware cleanup can overwrite the original error again. The common return at `out_pci_disable` can therefore return zero after an earlier failed initialization.

The `do_release = false` guard on an unsafe release is useful for retaining final DRM-owned state, but it does not repair the lost-primary-errno cases when cleanup succeeds. Cleanup status and primary failure need independent variables.

### 2.3 Result propagation through PCI probe and LKPI attach

Pinned upstream `i915_pci_probe()` returns any non-zero result from `i915_driver_probe()` (around lines 998–1000). A positive return is not normalized there.

In patched `lkpi_pci_attach()` (around lines 1709–1725):
- negative probe return: failure path;
- zero: success;
- positive probe return: warning only, followed by `DDI_SUCCESS`.

That is an unsafe contract mismatch. A Linux PCI probe succeeds only with zero; a positive result must not be accepted as successful attach. It should be rejected as a protocol/error result, while preserving any quarantine decision.

### 2.4 Required correction and pinpoint regression

Do not change code as part of this snapshot. The minimum design is:
- capture `primary_error` once, when the first probe stage fails;
- use distinct `release_error` and `cleanup_error`;
- successful cleanup must never overwrite `primary_error`;
- a failed checked release or uncertain MASTER state must stop resource teardown and enforce quarantine;
- normalize/reject positive probe returns in LKPI attach.

Required tests against the actual production control flow:
1. Inject failure from `i915_pcode_init()` after successful claim; let checked Bus Master release succeed; assert `i915_driver_hw_probe()` and outer `i915_pci_probe()` preserve the original negative error.
2. Inject failure from `intel_dram_detect()) with the same successful cleanup and assert the same.
3. Inject `intel_irq_install()` or `intel_display_driver_probe()` failure after GEM initialization; allow release/GEM/hardware cleanup to succeed; assert the original negative error is returned.
4. Force release/FMA/readback failure; assert no unsafe cleanup occurs and state/resources stay quarantined.
5. Inject a positive `drv->probe()` result; assert LKPI attach fails rather than returning `DDI_SUCCESS`.
6. Trigger duplicate claim after MASTER is already owned; assert no memory-region/GGTT resource is freed before quarantine is established.

The existing Run #45 harness does not execute these full call chains; its test coverage boundary is described in section 5.

## 3. P0-B — GT/GEM/GSC quiesce is not proven sufficient before MASTER clear

**Verdict: OPEN SAFETY QUESTION. The prior acceptance criterion has not been superseded.**

The candidate helper `i915n_quiesce_gt_for_busmaster()` calls, per enumerated GT:
1. `intel_gsc_uc_flush_work()` — a void work flush;
2. `intel_gt_set_wedged()` — a void transition intended to stop new submissions/drive wedged behavior;
3. `intel_gt_wait_for_idle()` — returns an error/timeout which the helper propagates.

The sequence has a useful idle/error check, but no source proof that it is equivalent to the full pinned i915 late-suspend contract.

Relevant pinned call graph:
- `i915_gem_suspend()` performs RCU barrier, workqueue flush, `intel_gt_suspend_prepare()` for each GT, and drain of freed objects.
- `i915_gem_driver_remove()` calls `i915_gem_suspend_late()`, then `intel_gt_driver_remove()`, resets engine tree and drains workqueue.
- `i915_gem_suspend_late()` performs an RCU barrier, calls `intel_gt_suspend_late()` on each GT, then handles GEM object cache/domain state and CPU cache flush.
- `intel_gt_suspend_late()` calls `wait_for_suspend()`, then `intel_uc_suspend()`; depending on suspend target it may also disable RPS/RC6/LLC and sanitize GT state.
- `wait_for_suspend()` performs an idle wait; on timeout it wedges and retires requests and then waits for GT PM idle.

Candidate normal-remove order calls `i915_gem_suspend()`, removes GVT/display/IRQ/HPD state, then releases Bus Master, and only afterwards calls `i915_gem_driver_remove()` (which invokes the late suspend described above). Therefore the previous requirement — prove late GT/GEM/UC quiescence before disabling MASTER but before freeing DMA-capable backing — is not established by the current order.

The `out_cleanup_gem` error path is more concerning: it tries to release Bus Master before `i915_gem_suspend()` and `i915_gem_driver_remove()`.

Do not solve this with a blind reorder. The boundary must be demonstrated function by function: all GT requests, UC/GSC work, engine activity and DMA-capable accesses are stopped; MASTER is checked-cleared/read back; only then may DMA-capable backing and engine/GEM state be freed.

Path distinctions:
- **GT partially initialized before Bus Master claim:** `intel_gt_probe_all()` precedes `i915_driver_hw_probe()` and the claim. Failures before claim differ from post-claim errors, but GT/UC partial-lifetime behavior is not covered by the current harness.
- **Failure after claim during hardware probe:** the current error path releases before memory-region/GGTT frees, but the release helper's sufficiency and errno preservation are not proven.
- **Failure after GEM init:** release is attempted before `i915_gem_suspend()`; this is the clearest ordering gap.
- **Normal remove:** early `i915_gem_suspend()` occurs before release, but `i915_gem_suspend_late()`/UC suspend is after release.
- **Idle timeout:** helper passes `quiesced=false` to the release API, which intends to quarantine instead of clearing MASTER. This was exercised only through extracted-function host stubs, not a real GT.
- **FMA/readback failure:** the ownership state machine routes error to quarantine in source; native DDI fault behavior and full retained-resource/module lifetime remain unqualified.

There is no verified Project Owner decision in the inspected branch history replacing the older RETRY-16 acceptance criterion.

## 4. Additional 0011 defects and lifetime risks found independently

### 4.1 Duplicate destruction of the command mutex

**Verdict: CONFIRMED STATIC DEFECT.**

Patched `lkpi_pci_free()` calls `(mutex_destroy)(&lp->lp_cmd_lock)` twice consecutively, then destroys `lp_lock`. The pinned upstream baseline destroys only `lp_lock`; patch 0011 introduces the command mutex and its destruction, but duplicates the new destroy call. The mutex is initialized once in `lkpi_pci_new()`.

This must be corrected before accepting 0011. Double-destroying a mutex is not a valid lifecycle operation and can trigger kernel synchronization-object assertions or undefined behavior. Run #45's six-method harness did not include/extract `lkpi_pci_free()`, so its PASS does not cover this defect.

### 4.2 Duplicate claim does not quarantine immediately

**Verdict: CONFIRMED STATIC CONTROL-FLOW GAP.**

When `lp_master_state == LKPI_MASTER_CLAIMED`, `lkpi_pci_busmaster_claim()` returns `-EALREADY` without changing the state to QUARANTINED. The i915 caller then checks `lkpi_pci_busmaster_quarantined()`; because state is not quarantined and there may be no FMA fault, the caller goes to `err_mem_regions` and releases memory-region/GGTT resources. The later generic attach-failure quarantine gate sees retained MASTER ownership only after that early resource cleanup.

This violates the requirement that uncertain/duplicate ownership fail closed before DMA-capable resource release. The duplicate-claim test in the harness only verifies that no second command write occurs; it does not drive the i915 unwind path.

### 4.3 Module text hold failure during quarantine

**Verdict: FAIL-CLOSED RESOURCE INTENT EXISTS; MODULE LIFETIME NOT PROVEN.**

`lkpi_pci_busmaster_quarantine_if_active()` and `lkpi_pci_busmaster_quarantined()` log an error if `lkpi_pci_master_hold_locked()` fails, but still set QUARANTINED and return a retain/quarantine result. This blocks the normal devres/BAR/config/wrapper cleanup path at the examined call sites. However, the flag/state does not itself pin driver text. In a path where no prior successful claim acquired `lp_driver_held`, a failed module hold leaves actual text lifetime unproven. Native DDI/module behavior is NOT RUN. Treat as a P0 lifetime risk until a fail-closed, verifiable module-lifetime policy is established.

For a normal successful Bus Master claim, the module hold is acquired before config access; that does not prove all fault-before-claim or wrapper setup paths are safe.

### 4.4 Positive probe return accepted as attach success

See P0-A §2.3. The generic LKPI attach accepts `ret > 0` as `DDI_SUCCESS`, which is independent of the i915 cleanup-overwrite bug and must be fixed/tested separately.

## 5. What Run #45 did and did not test

Run #45:
- 6 Python unittest methods passed;
- those methods compiled/executed selected production functions extracted unchanged from the patched `lkpi_pci.c` with deterministic host C stubs;
- the compiled fixture contained 21 nested C scenarios and 97 assertions; these counts are nested and must not be added to the 6 unittest count;
- the extracted function list includes helper/state functions such as claim, release, command update and quarantine checks;
- it does **not** execute the full `lkpi_pci_attach()` or `lkpi_pci_free()` functions as part of the compiled C harness;
- i915-specific coverage is primarily source-order/string assertions; it does not run full `i915_driver_hw_probe()`, `i915_driver_probe()`, `i915_pci_probe()` or the native unwind through their mocked error/cleanup return values;
- it is not native compiler, real DDI FMA, module-load, attach/remove or target-hardware qualification.

The six unittest names and their checks can be inspected in `gpu-n150/tests/test_lkpi_busmaster_integration_patch.py`, especially `FUNCTIONS` at lines 18–28 and the test methods around lines 535–635. This is an evidence limitation, not a claim that the tests did not pass.

## 6. Strict source-pair mode is not restored

At code HEAD b659, the following are still pinned to the Run #43 values:
- `gpu-n150/ci/stage_pair.py`: `A0_TREE=16ccd96d...`, `FINAL_ROOT=bf86a620...`, A0/A1 manifest pins 1579/1594 with #43 hashes.
- `gpu-n150/ci/a01_contracts.py`: A0 tree and A0/A1 manifests still the #43 constants.
- `gpu-n150/ci/test_a01_contracts.py`: exact assertions at lines 482–491 still expect those #43 values.
- The stage-pair script SHA is `a16a387dfbb44c9bc78215d563f73147b6bfb82c80626d9f0fa4c21982a637ea`.

The #45 workflow step itself invokes `stage_pair.py --discover-final-tree` and asserts `INPUTS.json["stage"] == "DISCOVERY_ONLY"` and `native == "NOT RUN"`. Therefore Run #45 intentionally avoids strict tree assertions while discovering new hashes. It is not a strict INPUTS_ONLY pass.

Run #45 outputs to use for future pinning *only after the source inputs are proven unchanged*:
- A0: 1579 files, tree `d82c70b5ba53dfaba70f5d5c983448a154b3a554`, manifest SHA-256 `6d12b5d31f35332bfad4064905117c5ec7ceea6085182fe94bbda2432d561fe6`.
- A1: 1594 files, tree `aa97d4fe63b8226402c1a35d44535b156e5b3ab4`, manifest SHA-256 `eec0e0a403ceb19eb11c6ad7cdac1afc5286d9f84291a357100b6c2e54760e26`.

Do not edit source pins or request hashes in this snapshot. The first authorized engineering correction to source 0011 changes its SHA, so the #45 trees/manifests will no longer describe the changed bytes. After a later source fix, a fresh discovery is required, then strict INPUTS_ONLY must run against the exact same bytes. This snapshot does not authorize either run.

## 7. Other source-control and qualification gaps

- `gpu-n150/ci/stage_pair.py` current order is A1-specific patches 0001–0007 plus A1-inventory input, then common overlays 0008–0011 for A0; actual A1 export uses the corresponding inventory/replay path. The exact executable order and host log take precedence over prose shorthand. More explicitly, common overlay application occurs before A0; A1-specific patches are subsequently replayed with legacy-root checks that temporarily reverse/reapply common overlays; the final A1 tree retains common overlays. See source function `inputs()`, `apply_common_overlay()`, `apply_index()` and Run #45 log.
- The workflow's discovery mode is hard-coded into the current step, rather than a strict qualification after tree rediscovery.
- The accepted Run #43 strict host pass only qualifies 0010 and the #43 source pair. It does not qualify 0011.
- RETRY-16 native A0/A1 compiled an older source input with 0008/0009, before 0010/0011. It cannot prove current 0011 compile, symbol, ABI or DDI behavior.
- Run #44 remains an un-erased historical FAIL. Its patch-apply failure was fixed by b659, but #45 is a discovery run rather than a strict replacement pass.

## 8. Required next engineering sequence after a separate Owner authorization

1. Preserve exact candidate and establish a reproducible failing control-flow test for primary errno loss, positive probe return and duplicate-claim unwind.
2. Fix primary errno / cleanup errno separation, positive probe rejection, duplicate claim quarantine-before-cleanup, the duplicate mutex destroy, and verified module text lifetime on every quarantine entry path.
3. Add source-faithful tests that execute `i915_driver_hw_probe()`, `i915_driver_probe()`, `i915_pci_probe()`, `lkpi_pci_attach()`, `lkpi_pci_free()`, and the error/detach paths with fault injection. Existing helper harness remains useful but insufficient.
4. Define and prove the exact GT/GEM/UC/GSC shutdown contract for partially initialized GT, post-GEM error, normal remove, timeout and FMA failure. Keep the MASTER clear between confirmed engine/DMA quiescence and freeing DMA-capable backing.
5. Only after the owner authorizes code changes: revise patch 0011 and relevant tests; derive new patch/tree/manifest hashes; correct source-pair pins; strict host qualification on unchanged inputs; independent review.
6. Obtain separate authorization for a native OpenIndiana build of the exact fixed source pair. Runtime/module/hardware stages remain separately gated and require later explicit approval.

## 9. Stop conditions and current authority

- Current task authorization was read-only source/Git/Actions/evidence review plus documentation/journal publication with `[skip ci]`.
- No Actions, rerun, REPLAY, native build, VM, module load/install, PCI/MMIO, DMA, GPU submission or CHUWI operation was launched in this task.
- No source, patch, test, workflow, request file, control value, alias or Gen12 guard was changed.
- Published remains HOLD. Runtime ABI, module load, hardware attach/probe and physical GPU/display acceleration remain NOT QUALIFIED.
- Agent-local worktree, unpublished changes and active external process status remain UNKNOWN; this environment has no access to the agent's private worktree/processes.
