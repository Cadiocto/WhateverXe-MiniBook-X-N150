# GPU-RUN012 — полный технический отчёт Project Owner: RETRY-16, Run #33/#34 и дальнейший статус

**Дата отчёта:** 2026-12-25  
**Repository:** `Cadiocto/WhateverXe-MiniBook-X-N150`  
**Authorized branch:** `agent/oi-intel-n150-gpu`  
**Exact source HEAD baseline:** `e5f3ed3c59a2ee5185f543aadadab2d99973a16c`  
**Scope:** полный результат RETRY-16 и host retry, ограничения, остаточные P0 и план следующего этапа. Это отчёт по принятому baseline; native RETRY-16 повторно не запускается.

## A. Что реально сделано и опубликовано

- Native A0/A1 OpenIndiana compile/link pipeline RETRY-16 / attempt 17 завершился SUCCESS: [Actions 51654331012](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012).
- Независимая host-проверка Run #33 выявила отдельный HTTP 403 при анонимном запросе к GitHub REST blob endpoint; этот отказ не отменяет native Run #16.
- REST blob retrieval заменён на immutable Git protocol v2 fetch с проверкой commit/tree/blob идентичности и content SHA-256. Strict host Run #34 завершился SUCCESS: [Actions 51674321672](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51674321672).
- Обновлены два главных GitHub журнала и добавлены датированные технические отчёты. Исторические FAIL не переписаны.

## B. Native A0/A1 acceptance evidence

Run #16 выполнил строго последовательную процедуру:

`A0 native build → independent in-guest A0 gate → A1 native build → KVM post-check → independent host inspection → final evidence seal`.

Таймлайн guest: A0 complete 20:17:46Z; independent A0 gate PASS 20:17:46Z; A1 start 20:17:48Z; A1 complete 20:20:10Z; headless/display inspection завершилась rc=0; `guest-a01-complete`, exit 0 в 20:20:24Z.

- Workflow #16, run id `51654331012`, attempt 1, job `native-a01`, steps 1–14 SUCCESS; guest exit 0; collection exit 0.
- Независимый A0 receipt: `result=PASS`, failures empty; source export, linker argv/maps, ELF/CTF, object/depfile inventory, Rust source-archive link trace — все PASS.
- Шесть AMD64 KMOD/ELF модулей проверены в A0 и A1: `drm_core`, `linuxkpi`, `drm_helpers`, `drm_kms`, `headless`, `display`. Все 12 module inspection records PASS; unresolved symbols 0 для каждого.
- Проверены KMOD metadata, NEEDED dependencies, ожидаемые module entry symbols, executable/instruction metadata, strong imports и relocations. `.SUNW_ctf` ожидаемо присутствует в `drm_core` A0/A1.
- Object/depfile inventories: A0 536/536 пар; A1 550/550 пар. Пустых, orphan, duplicate, missing, invalid или symlink записей нет.
- Linker maps: 6 A0 + 6 A1, точное object accounting по каждому модулю; missing/extra/untracked/duplicate/unresolved объектов нет.
- A0 headless 158 объектов; display 292. A1 headless 165; display 299.
- A0 source tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 entries, manifest SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- A1 source tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`, 1,594 entries, manifest SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`.
- KVM evidence: `/dev/kvm`, API v12, QEMU 8.2.2, preflight PASS, QMP KVM PASS, VM launch count 1, accelerator KVM ONLY, TCG NOT USED. Это OpenIndiana VM verification, не GPU passthrough.

Module SHA-256 (A0 / A1):

| Module | A0 SHA-256 | A1 SHA-256 |
|---|---|---|
| drm_core | `c5c30163d26c556b265af233fa61395542632c0ba6baa8e69cefa80a327700fc` | `df7a5a9bb298b3802c7d65927f211ad519f2c068d09988ac5aa769e4cee98e36` |
| linuxkpi | `7f5ea4dbd0de8e352b0e9f58bcfea69580b8ee9b081bfcf8e24f71bab63fdddd` | `7f4fbc50dde20f3aac13ff82d367bb16d921692c0ec276224263c4db6e60e2b6` |
| drm_helpers | `b4bcd551aba40270170e4b840ee0d4d09b1b3018ee22ed2ada1dc87a9970911b` | `4d5504f47619938e57864ccb20e74e70e416b37712584b5d52f9734318114df4` |
| drm_kms | `3ca3d5ece63d40714ce9e56d862d54869e5b1700fed29478daae4578e76e8954` | `8269e07dca9393dac2d1b0464acff46358d39d52c36da4d8c96883ecbb4cbbf0` |
| headless | `772e8cb1993be8cc6faa00aa37e90be6c77d875c553195b85e5e1877acd78de4` | `f95b5dadbd09acf344466c37e26ea3e66613496d223bbf5e91f7c48861a83067` |
| display | `d02c7561dfc32cc17579f56bc2ef8bbadd5ba170cbef87e5dd3390aae4839e07` | `7080a90cea3ee3c1b1445de8a1876ac2ac07746d715a021011fda04b2ef05dc8` |

## C. Artifacts and SHA-256

| Artifact | ID | Size | ZIP SHA-256 | Internal integrity |
|---|---:|---:|---|---:|
| Native evidence | 17798652918 | 7,894,598 B | `bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc` | 327/327 |
| Native outputs | 17797773771 | 210,952,943 B | `918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0` | 2,383/2,383 |
| Run #34 host evidence | 17803872664 | 154,595 B | `55e7fad8ab71666c4d3ba5cc46e90494bf9dfb92e50a7fcd977bddfc92e88a21` | 15 evidence files |

All three outer SHA values matched GitHub artifact digests and the locally materialized ZIP bytes. RETRY-16 evidence and outputs ZIP internal SHA256SUMS were fully verified; Run #34 artifact outer digest and the source manifests inside were independently checked. A0 and A1 manifests in Run #34 again matched their exact counts and digests.

- [Native evidence artifact](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012/artifacts/17798652918)
- [Native outputs artifact](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012/artifacts/17797773771)
- [Run #34 host artifact](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51674321672/artifacts/17803872664)

## D. RETRY-16 limitations — not runtime qualification

The final seal explicitly reports: GPU hardware NOT PASSTHROUGH / NOT TESTED; driver load NOT AUTHORIZED / NOT RUN; probe/attach NOT AUTHORIZED / NOT RUN; runtime ABI UNVERIFIED; display NOT TESTED; Mesa/VA-API NOT TESTED. In addition, no physical DMA/IOMMU/VT-d, GGTT/PPGTT runtime, GEM/BO, submission/fences/retirement, IRQ lifecycle, reset/recovery, compositor, installer or CHUWI physical test occurred in RETRY-16. KVM is not GPU passthrough and software fallback is not hardware acceleration.

## E. Run #33 failure and Run #34 correction

**Run #33:** [51654331001](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331001), FAILURE at host workflow step 4, `Prepare the exact pinned Gate DDI mapfile`. Anonymous `curl -fsSL` to `https://api.github.com/repos/illumos/illumos-gate/git/blobs/532cb24737bdb839db000d7c969592e23f6b52dd` returned HTTP 403; curl exit 22. The preceding commit metadata endpoint worked. No response body or HTTP headers were preserved, therefore primary rate limit, secondary abuse policy and permission denial cannot be distinguished; the exact server reason remains UNKNOWN.

**Run #34:** [51674321672](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51674321672), SUCCESS on code commit `a50f4b7d97a381174587921d5cf46f8a5caad247`. It used Git protocol v2 partial fetch for exact Gate commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`; verified tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, path blob `532cb24737bdb839db000d7c969592e23f6b52dd`, extracted original mapfile and verified SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. This was strict INPUTS_ONLY (no VM/native guest). Host suites: 61/61 PASS across nine test groups; 10 exact tree OIDs, 22 changed paths, reverse proof to pristine base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`; A0/A1 manifests PASS; stage_pair.py SHA-256 `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`. The external REST blob problem is therefore closed by a verified immutable Git object path. This does not change native/hardware status.

## F. Remaining P0 blockers

1. **PCI Bus Master ownership:** the pinned LinuxKPI wrapper has no ownership state. `pci_set_master()` is a void unchecked RMW; `pci_disable_device()` clears MASTER unconditionally for owned wrappers. Must add explicit per-instance state and checked read/write/readback; preserve pre-existing/foreign MASTER; claim only when observed clear; release only driver's claim; serialize PCI_COMMAND access; quarantine unknown state.
2. **DDI FMA ACCCHK/FLAGERR:** owned device currently reaches `pci_config_setup()` without first calling `ddi_fm_init()`. Gate `sunpci.c` selects `DDI_FLAGERR_ACC` only if the device dip reports ACCCHK. Must verify immediate parent ACCCHK, initialize FMA in DDI_ATTACH, confirm returned and actual child capability, then configure FLAGERR and check each access. `ddi_fm_fini()` must be called exactly once in attach/detach context only when our FMA initialization succeeded.
3. **PCI config error paths:** `lkpi_cfg_read/write()` perform raw config get/put with no post-transaction `ddi_check_acc_handle()` and no latched fault. `lkpi_pci_new()` has two direct config reads bypassing these accessors: header type at `PCI_CONF_HEADER`, and extended-config probe at offset `LKPI_PCI_CFG_SIZE`. Convert these to checked accessors and make any access error sticky/fail-closed. Foreign wrappers must not receive new FMA ownership or Bus Master writes.
4. **Teardown / quarantine:** `lkpi_pci_detach()` currently invokes void remove, then releases all devres, then calls `lkpi_pci_release()`; a failed MASTER clear cannot block that path. Probe failure similarly releases devres immediately. Must hold BAR/DMA/devres/config/wrapper/module lifetime when bus-master state is CLAIM_IN_PROGRESS, RELEASE_PENDING or QUARANTINED. Do not tear down the FMA config handle while access is uncertain.
5. **i915 ordering:** `i915_driver_hw_probe()` claims Bus Master after GGTT enable and later error labels free memory regions/GGTT; i915 remove calls `i915_gem_suspend()`, `i915_gem_driver_remove()`, and later GT/GEM cleanup. Required release point is only after all GTs have been wedged/quiesced and `intel_gt_suspend_late()` has completed, but before engine/GEM/DMA backing allocations are freed. Any release failure must stop subsequent frees and mark the LinuxKPI wrapper quarantined. The void Linux PCI API cannot be the only interface; use an illumos-specific checked API.
6. **Runtime ABI/private layouts:** compile/link does not prove all private structure layouts, runtime ABI contracts, module load/unload, symbol binding or runtime call compatibility.
7. **DMA/IOMMU/VT-d, GGTT/PPGTT, GEM/BO, submission/fences/retirement, IRQ, reset/recovery/quarantine:** all require separate source proof, fault injection, native verification and eventual controlled hardware qualification.
8. **Display/KMS, hardware 2D, Mesa/OpenGL 3D, VA-API decode, compositor smoothness, packaging/installer/rollback, CHUWI physical qualification:** not tested.
9. **PA width/provenance and resource mapping contract:** earlier ADL-N memory/resource work still has explicit unresolved provenance and target PA-width proof requirements; do not infer CPU PA width from DMA masks or unverified firmware values.

## G. Exact current HEAD

At the time this full report was prepared, remote branch `agent/oi-intel-n150-gpu` resolves to `e5f3ed3c59a2ee5185f543aadadab2d99973a16c`. This is the report baseline. Subsequent implementation commits will advance the branch and will append new dated journal checkpoints; this report will remain immutable history.

## H. Current project status

**Accepted:** native OpenIndiana A0/A1 compile/link acceptance; independent A0 gate; ELF/KMOD/link-map/object/dependency verification; KVM guest execution; final evidence seal; pinned Gate DDI host retrieval and strict source-pair replay.

**Not accepted:** driver load, PCI match/attach, safe detach, runtime ABI, hardware access, display/KMS, 2D, 3D, video decode, compositor, installer, physical system qualification. The project is still in engineering and P0 safety gates remain open. No driver-ready or hardware-accelerated claim is justified.

## I. Next concrete engineering actions

1. Keep the upstream `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710` source immutable in this project's workflow; stage all candidate changes under the authorized `gpu-n150/**` tree and preserve exact source pins.
2. Implement and fault-inject a small, target-independent Bus Master ownership state machine first: UNCLAIMED, CLAIM_IN_PROGRESS, CLAIMED, RELEASE_PENDING, QUARANTINED; checked callbacks for read/write/access-check; sticky unknown state; pre-existing MASTER is not claimed or cleared.
3. Wire it into LinuxKPI with a serialized checked config path; FMA initialization/verification must precede owned `pci_config_setup()`; FLAGERR checks after each read/write; replace the two direct config reads; prohibit foreign-wrapper ownership.
4. Integrate i915 quiesce/release before memory/engine/GEM frees. Gate `lkpi_devres_release_all()`, BAR unmap, config/FMA teardown and final reference release on verified safe state. Probe and detach error paths must retain module/device lifetime on quarantine.
5. Add fault-injection for read/write/access-check/readback errors, pre-existing MASTER, foreign wrapper, early ID mismatch, partial attach, probe failure, remove failure, repeated detach and FMA init/fini count. Run strict GCC/UBSan host tests, then pinned OpenIndiana native compile/ABI verification on runner.
6. Only after independent acceptance of Bus Master/FMA/lifetime P0 proceed with safe module load/PCI match/attach/detach, then DMA/IOMMU, GGTT/PPGTT, GEM/BO, submission/fences/retirement, IRQ and reset/recovery. Display/KMS, 2D, Mesa/OpenGL 3D, VA-API, compositor, installer/rollback and CHUWI physical qualification follow in that order.

**Safety decision:** physical attach/probe remains CLOSED until the relevant PCI Bus Master, FMA, config-access and teardown quarantine P0s are independently accepted. No QEMU software-emulated result may be labelled hardware acceleration.
