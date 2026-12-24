# GPU-RUN012 — RETRY-12 common CTF overlay qualified by host-only source replay

**Timestamp UTC:** 2026-12-24T12:31:03Z
**Authorized branch:** agent/oi-intel-n150-gpu
**Branch HEAD before this report:** 28d33a82b6f00b6c9a5bcebae7909b13ef4a83df

## 1. State recovery and current native result

- Remote branch before this report: 28d33a82b6f00b6c9a5bcebae7909b13ef4a83df; no local Git checkout or .git directory exists in this execution runtime. No local changes were discarded.
- Last native attempt remains RETRY-11 / attempt 12, [Run 51451803844](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51451803844), request 1af7fce33abed75dec3c77097d703f55cc31e894, approved parent d00aa65bdb032510c7a954e5385b6b81a4fe97d6, job 158994864997. FAILURE at A0 drm_core-all; A1 did not start; independent in-guest A0 acceptance and post-VM inspection were not run.
- Latest host-only qualification [Run 51566961025](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51566961025) / job 159375878387, source commit 633a027ee6c268eacbedbe1600d99a337caf62cf: SUCCESS. No OpenIndiana guest or VM started.

## 2. Host qualification and evidence integrity

All suites passed: KVM controls 6/6; A01 contracts 24/24; partial collector 1/1; linker capture 3/3; Rust trace 2/2; object/dep pair tests 9/9; independent object/dep inspector 4/4; seal 2/2. Total 51/51. Workflow YAML parsing, pinned source checkout, py_compile, bash -n, readelf and objdump preflights also passed.

Actions artifact ID 17760118722; file oi-n150-stage-pair-discovery-633a027ee6c268eacbedbe1600d99a337caf62cf-51566961025.zip; 149,721 bytes; outer SHA-256 7e8b23d516867b49d17f4fd64a84381f9a83c1fa5ac81ce67aad9aa91c027928. Downloaded ZIP SHA-256 matched GitHub metadata. ZIP CRC/inventory and all 13 files were inspected. The machine-readable receipt is committed at gpu-n150/evidence/run012/host-only/51566961025.json.

Inner evidence SHA-256:
- INPUTS.json: 6aec8e423e52f4004f3942b706832e9a11167914ae66520aa7371361b330417d
- A0.sha256: 46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1
- A1.sha256: 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b
- ctf-flags-validation.json: 6e394ae4c60d6c307df09d475c797f92d97282b817b0ebe1b8dbca10906fad66
- stage-pair-discovery.log: 7f6026a0ee1b78962695905305a86fd994e4d31e7239d4d5859b77c9697a6e78

## 3. CTF / A0 / A1 result

Run #11 root cause is confirmed: patch 0008 was applied after A0 export, so A0 generated flags lacked BASENAME_CPPFLAG and DEPFLAGS and GCC received a naked quoted drm_facade_ctf input.

Corrected source order applies patch 0008 as a common overlay before A0 export. The pinned gen-flags.sh and Makefile.uts were run from the exact clean source export; GNU make expanded the pinned COMPILE.tu line and an argv recorder captured exact arguments.

- Positive generated flags: BASENAME_CPPFLAG=-DKBUILD_BASENAME=; DEPFLAGS=-MD -MF.
- Positive argv carries exactly one -DKBUILD_BASENAME="drm_facade_ctf", no naked basename, exactly one -MD/-MF pair and the exact .d target.
- Host GCC smoke produced a nonempty 1,480-byte object and 137-byte dependency file. This is PASS_NON_NATIVE only.
- Negative baseline argv retained naked "drm_facade_ctf" and the same -MD -MF .d contract. After a host-only -fno-pie compatibility shim, GCC reproduced `linker input file not found: No such file or directory`. Negative control PASS.

Source pair:
- Pristine pinned DRM tree: 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.
- Common patch 0008 SHA-256: de7eeded01e0c03599ecc626b8bd714ee17ef9a52bff167804872a1340440c48.
- A0 tree: 572a49a1f6603b0f3b3d0505800638da48401ef6; 1,579 files; manifest SHA-256 46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1.
- A1 tree: 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7; 1,594 files; manifest SHA-256 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b.
- All 8 intermediate legacy transition roots PASS; full reverse proof returned A1 → A0 common overlay → pristine base.
- stage_pair.py SHA-256: b79c412397a27ad6335b4cf6295b54cdae981d7a63fe49dda462662be48ac262.

This qualifies host-generated flags, source staging and replay only. It does not qualify native OpenIndiana compilation, ctfconvert, .SUNW_ctf in the native object/KMOD, ELF/KMOD acceptance or runtime behavior.

## 4. Owner-journal correction and default-branch incident

GPU-STATE.md and GPU-RUN012-CURRENT-STATE.md were updated at the top; all historical snapshots below their archive boundary were preserved. Current report and evidence writes target only agent/oi-intel-n150-gpu.

One evidence create-file call accidentally omitted the branch parameter and briefly added gpu-n150/evidence/run012/host-only/51566961025.json to default branch main. This was detected immediately. The exact file was deleted in corrective commit cc9dd3626183d224340ecbc145b69960128dc40c. Current main tree compares with pre-incident parent cf51935accf6576b15aa3c0e993a838f1ab969b4 with no file differences. Two add/delete commits remain in main history; no source or workflow file remains changed there. The same evidence has since been correctly committed on the authorized branch.

## 5. RETRY-12 request gate

RETRY-12 / attempt 13 template and contract agree on request ID RUN012-A01-OWNER-GO-RETRY-12, request path gpu-n150/ci/requests/run012-a01-retry-12.json, source pin set and stage_pair digest. Prior active Owner authorization values are GO-A0-A1-CI-ONE-SHOT, GO-PRIVATE-GATE-UTS-PROTO-INSTALL and GO-PUBLIC-ACTIONS-ARTIFACTS; current Owner Order directs this continuation after the host PASS.

The immutable request has not yet been committed. It must be one request-only commit: approved_head equal to its exact parent; only the RETRY-12 request path added; no CI-skip marker; exact remote branch HEAD verified before and after commit; exactly one corresponding native Actions run.

Native order remains A0 build → independent in-guest A0 acceptance receipt PASS → only then A1 build → independent host inspection → KVM verification → evidence seal/checksums. Do not weaken CTF or acceptance gates.

## 6. P0 and remaining delivery blockers

PCI Bus Master ownership/teardown remains OPEN. Pinned LinuxKPI pci_dev has no ownership flag; pci_disable_device() unconditionally calls pci_clear_master(); i915 early Gen12 rejection can reach disable before the sole pci_set_master() call. The successful remove path has no visible symmetric release. This is a source-control-flow finding, not a CHUWI register observation. Physical attach/probe remains prohibited.

Gen12 early PCI write/console attach hazard remains source-only; framebuffer preservation helper is inactive and its six-hold API does not cover the pinned dma_resv/pages/VMA/fence/read-PM lifecycle. Runtime ABI/private layouts remain UNVERIFIED, including the recorded Rust drm_core callsite coverage gap. DMA/IOMMU, GGTT/PPGTT, IRQ, reset/recovery/quarantine, detach and rollback are not hardware qualified. Display/KMS, 2D, Mesa/OpenGL 3D, VA-API and physical CHUWI are NOT TESTED.

**Current disposition:** host source-pair/CTF contract PASS; native A0/A1 NOT YET PASS; no driver delivery claim. Next action: one exact-parent immutable RETRY-12 request and one sequential native qualification.
