# GPU-RUN012 — Run #37 strict host PASS: FMA review patch application and isolated Bus Master model

**Run:** [51681215008](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51681215008)  
**Source commit:** `6dbab31ffb7f380c6b4417b53022aca77670c4b2`  
**Date:** 2026-12-25  
**Mode:** strict `INPUTS_ONLY`, host runner only, no VM/native build.

## Run #37 results

- Workflow SUCCESS; host job steps 1–7 and post-checkout completed successfully.
- Pinned DRM checkout: exact `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`; pinned Gate mapfile retrieved through Git protocol with commit/tree/blob/file SHA validation.
- LinuxKPI FMA/config review patch: **10/10 static contract tests PASS**.
- Exact apply check: `git apply --check` for `gpu-n150/patches/review/0010-linuxkpi-ddi-fma-checked-pci-config.patch` passed against the pinned full upstream checkout. Patch SHA-256: `6c9afa901b24463aa999b635d28f9290343bf97143eb9216641c6eca75496df9`.
- Bus Master ownership model: **19/19 PASS**, GCC C99, `-Wall -Wextra -Werror -pedantic -fsanitize=undefined`.
- Existing strict host test groups: **61/61 PASS** across nine groups.
- Production mirror guard: exactly the pinned 14 C/H source mirrors; candidate model now sits under `gpu-n150/p0/`, outside production A1 mirror inventory.
- A0 and A1 source trees replayed; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; reverse proof returned to pristine base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.
- A0 manifest: 1,579 / SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- A1 manifest: 1,594 / SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`.
- `PINNED INPUTS_ONLY SOURCE-PAIR RECEIPT PASS`; stage pair SHA-256 `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- Three CTF host smoke targets report `PASS_NON_NATIVE` only. These are host smoke results; not a native OpenIndiana build.

## Artifact integrity

Artifact [17807122359](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51681215008/artifacts/17807122359), 154,592 bytes, 15 files. GitHub digest: `a8b9a1b3dc7f6844dce9812c7e36688f560a2869f4b666e92e443be42d5d530b`. The ZIP was downloaded and its local SHA-256 and exact size were recomputed; both match GitHub. `INPUTS.json` confirms `stage=INPUTS_ONLY` and `native=NOT RUN`.

## Historical Run #35 and #36 failures retained

- Run #35 `51680180794` failed two FMA test selectors because they searched for function labels omitted from diff context. Eight of ten passed; the tests were corrected without changing the source patch.
- Run #36 `51680577609` passed the 10 FMA tests and pinned upstream `git apply --check`, then stopped at `STOP C/H mirrors` because two model files were placed under the canonical `gpu-n150/memory/` mirror directory. They were moved to `gpu-n150/p0/`; the model semantics and source bytes did not change.
- Run #37 confirms both corrections: 10/10 FMA tests, 19/19 Bus Master tests and complete strict source-pair replay pass.

## Qualification boundary / remaining engineering work

This is not native compile or runtime acceptance. The FMA patch is a review-only diff and was only statically checked plus `git apply --check`; it is not included in the production A1 inventory and has not been compiled with the OpenIndiana kernel toolchain. The Bus Master model is target-independent host-tested code and not wired into LinuxKPI/i915.

Still OPEN:
1. per-device Bus Master model integration, mutex serialization and illumos-specific checked claim/release API;
2. FMA integration native compile/ABI review and access-handle fault behavior;
3. i915 all-GT quiesce/retire ordering before release and before GEM/engine/DMA frees;
4. quarantine gating of devres, BAR mappings, DMA, config/FMA teardown, wrapper references and module lifetime for probe/detach errors;
5. full runtime ABI/private layout, module load/unload, PCI attach/detach, DMA/IOMMU/VT-d, GGTT/PPGTT, GEM, submission, IRQ and reset/recovery;
6. KMS, 2D, Mesa/OpenGL 3D, VA-API, compositor, installer and physical CHUWI qualification.

Physical attach/probe remains BLOCKED. No QEMU software result is hardware qualification.
