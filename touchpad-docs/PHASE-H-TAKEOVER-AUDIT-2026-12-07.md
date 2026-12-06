# Phase H takeover checkpoint — 7 December 2026

**Project:** CHUWI MiniBook X N150 native touchpad driver  
**Branch:** `touchpad-standalone`  
**OS target:** OpenIndiana Hipster 2026.10, x86_64  
**Immutable target:** `illumos-gate@c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Expected tree:** `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`

## 1. Handoff package verification

The supplied `CHUWI-TOUCHPAD-PRODUCTION-DRIVER.zip` was accessible and preserved byte-for-byte.

- SHA-256: `85b114ffc566103f05d623f988d4dc89bd01314ea68d89f9363709ce018f2139` — MATCH.
- ZIP integrity: PASS.
- Internal manifest: 524 entries, 524 files present, 0 mismatches.
- Nested `CHUWI-PHASE-H-LIVE-CHECKPOINT-03.zip`: SHA-256 `5b9d664d9ecf1dc6235048b8a64ba3f8f6` — hash shortened in this line? Use the full value below: `5b9d664d9ecf1dc6235048b8a64ba3f8e5d6c03f4c0f68edb785d5cf0e0fc1` — MATCH; ZIP integrity PASS.
- Preserved material includes Phase D/E/F/G, Phase H Checkpoint 03, patches 0001–0013, host tests, logs, reports and engineering journal.

Patch layout in the handoff: 0001–0008 are in `phase-h-work/phase-f-candidate/patches/`; 0009–0013 are in `phase-h-work/patches/`. Their SHA-256 values were independently calculated. The original archive was not modified.

## 2. Remote branch reconciliation

Before this publication, the remote branch was read and its complete tree enumerated.

- Previous remote HEAD: `95b78709ca7378acd40d55f04b6c3538c363d65b`.
- Previous remote tree: `d4ca4f5605345eb6827797b9f996f7f8bb4055aa`.
- Previous HEAD parent: `7f9677e28e0155c5abadfa5e50e9bf6d569a8953`.
- The branch tree contained 512 entries and was not truncated.
- The remote tree still contained the Stage 1 diagnostic driver, host-side touchpad tools, Phase E documentation and journal. It did not contain the Phase H handoff patch series or the Phase H kernel candidate overlay.

No other branch was modified. No force-push was used. This publication is documentation and journal reconciliation only; it does not claim that the local Phase H source handoff has been imported into the remote production tree.

## 3. Exact target acquisition and prior runner evidence

GitHub Actions Run #10 successfully cloned the full `illumos/illumos-gate` repository inside the OpenIndiana runner and checked out the exact requested target:

- Run: [47340897950](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47340897950)
- Run number: 10; workflow ID: 420488612.
- Source commit observed in log: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`.
- Source tree observed in log: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- The job cloned the full tree and verified both immutable identifiers before applying the Stage 1 diagnostic patch.

This is PASS evidence for exact source acquisition inside that runner job. It is not evidence that the full source tree remains materialized in this handoff workspace or that the Phase H patches were applied.

The same run built and verified the older Stage 1 read-only diagnostic module `intel_lpss_i2c.ko`:
- Kernel module verification: PASS.
- Module SHA-256 from the job log: `6e45c43026d834e27135226e22d462321e86f423ec59da02ee9eccf683b6f1a6`.
- Uploaded diagnostic artifact ID: `15855715979`.
- Artifact ZIP SHA-256 digest: `4204e1d734cb6b3b387b6e2e99a3a9bc00a5ca03028c33a1c8222dcf527ef293`.

Important qualification: this was only the Stage 1 diagnostic probe, not the native HID touchpad stack. The nightly command exited 1; the workflow separately validated the target diagnostic module and therefore completed successfully. The log records the global nightly failure separately (Perl 5.22 arch-qualified xsubpp paths). Do not report this run as a full production driver build.

At takeover time, the latest 10 branch runs were all terminal; there were no queued or in-progress runs. No new Actions run was started during this documentation reconciliation.

## 4. Local Phase H regression evidence

The command `phase-h-work/tests/run-phase-h-intermediate-regressions.sh` was run sequentially and exited 0:

- Native I²C-HID adapter: 9 cases; one end-to-end wire-core path.
- DDI host syntax: 3 objects, mock target headers only.
- I²C V1 raw contract: 24 checks.
- Runtime HID config / DSM contract: 16 checks.
- `tp_iichid` DDI source contract: 19 checks.
- GPIO-less polling contract: 6 checks.
- Phase G regression: 17 passed, 0 failed.
- Timing, retarget, cleanup and lifecycle model tests: PASS.

The suite explicitly reports patch parsing as `git apply --stat only`. Therefore it does not prove `git apply --check`, actual application to the exact target tree, target kernel compilation, CTF/link correctness, or hardware operation.

## 5. Actual implementation boundary

Present in the handoff as implementation candidates:
- Intel LPSS I²C3 / DesignWare PIO provider and timing/retarget helpers;
- ACPICA resource adapter and i2cnex firmware-child bridge;
- I²C V1 raw-transfer contract and provider callbacks;
- `tp_iichid` attach/setup candidate;
- portable HID layout/wire adapter, HMT, pointer and VUID mapping components;
- regression suite and hardware evidence.

Still missing or not completed in the kernel path:
- exact-tree application and integration of patches 0001–0013;
- fully integrated native I²C provider/framework and verified runtime ACPI child lifecycle;
- taskq/callout Input Report polling and report dispatch in `tp_iichid`;
- BSD-derived HID Core compiled and called from the kernel transport;
- kernel HMT and pointer/button event path connected to live reports;
- native STREAMS/VUID publisher and device endpoint;
- complete production driver build, ELF/CTF/dependency and alias verification;
- IPS/install package, functional installer, uninstaller and rollback.

The host-side HID/HMT/pointer/VUID components are not equivalent to their production kernel counterparts. No Input Reports were fabricated or claimed as received.

## 6. Acceptance status

| Criterion | Status | Evidence / qualification |
|---|---|---|
| Handoff archive SHA and integrity | PASS | Exact supplied SHA; ZIP and internal manifest verified |
| Exact target source acquisition | PASS | Prior runner Run #10 verified exact commit and tree |
| Exact target source integration | NOT DONE | No Phase H patch application to a complete target tree |
| Patches 0001–0013 applied | NOT DONE | Only patch-stat parsing in current regression suite |
| Native I²C framework / LPSS provider | CANDIDATE | Source and host regressions exist; exact-target build not done |
| ACPI child discovery | CANDIDATE | Framework/source path exists; OpenIndiana runtime attach not proven |
| HID-over-I²C transport | PARTIAL CANDIDATE | Descriptor/setup path; live Input Report loop is absent |
| BSD-derived kernel HID Core | NOT DONE | No production kernel parser integration found |
| Kernel HMT / pointer | NOT DONE | Existing components are host-side, not connected kernel pipeline |
| Native STREAMS/VUID publisher | NOT DONE | No production publisher/device endpoint found |
| Full production target build | NOT DONE | Only older Stage 1 diagnostic module was built |
| ELF/CTF/dependency verification | NOT DONE for production | Diagnostic module verification is not production evidence |
| Installer / uninstaller / rollback | NOT READY | No genuine production package |
| Physical hardware test | NOT RUN | No physical MMIO, I²C, GPIO, IRQ, module load or installation |

## 7. Safety and next execution gate

No laptop installation, module load, physical I²C transaction, MMIO write, GPIO write, controller reset, firmware modification or BIOS change was performed.

The next valid engineering gate is to import the preserved Phase H sources and patches into a reconciled implementation commit, obtain the exact source in the runner, apply patches 0001–0013 sequentially with `git apply --check` and actual apply, then compile and fix the real target errors. Only after the kernel HID parser, report polling/dispatch, kernel HMT and native STREAMS/VUID path are implemented and built can a production package be assembled. No candidate archive should be labelled installable before those gates pass.
