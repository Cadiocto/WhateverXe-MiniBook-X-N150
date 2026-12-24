# GPU-RUN012 — RETRY-12 source-pair staging correction: common CTF flags before A0

Timestamp UTC: 2026-12-24T10:23:53Z
Branch: agent/oi-intel-n150-gpu
Branch HEAD before this report: 836c625e80bd6bac616eb1260f0c337cb710493b
Run #11 reference: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51451803844
Host-only Run #11: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51451803898

## Run #11 preserved result

Native Run #11 failed at A0 drm_core CTF compile. A1 was not started; independent A0 acceptance, post-VM KVM verification and final host inspector did not run. The separate host-only Run #11 passed 51/51 tests and source-pair replay/reverse. Both Run #11 native artifacts and all their inner checksums were verified in the prior report.

The actual root cause is stage ordering: patch 0008 fixes the common CTF flags.sh, but previous stage_pair.py exported A0 before applying it. A0 generated drm_core.flags.mk therefore had empty BASENAME_CPPFLAG and DEPFLAGS, and the exact GCC argv contained a naked literal quoted drm_facade_ctf.

## Implemented stage ordering

Current stage_pair.py blob: fb94d716f98103ab0db9d25dd6debd5155e61194
Current stage_pair SHA-256: 8a2a1569c71c8ae36585ef1169fbbb434f64e4fa8ef0aa026841dbbe4ed1c053

1. Start the disposable Git index at pristine DRM base 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.
2. Apply patch 0008 as a common overlay before exporting A0. Require exact A0 Git tree 572a49a1f6603b0f3b3d0505800638da48401ef6.
3. Export A0 (1579 source files; exact manifest SHA-256 46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1). Old/new A0 manifest comparison confirms identical path set and one changed file only: usr/src/uts/common/io/drm/drm_core/ctf/flags.sh.
4. Run CTF flag generator validation on the actual A0 export before any A1-specific patch: invoke pinned usr/src/tools/build/gen-flags.sh drm_core; read pinned COMPILE.c and COMPILE.tu from usr/src/uts/Makefile.uts; use GNU make to execute the exact recipe variable expression against an argv recorder; require one -DKBUILD_BASENAME="drm_facade_ctf", exact -MD -MF <target>.d, exact source/object positions and no bare quoted basename token; compile a tiny no-include probe with host GCC, require nonempty object and .d; run the same pinned generator on the pristine baseline as a negative control and require the old missing-input diagnostic. The probe is only a host argument/depfile smoke and is labelled PASS_NON_NATIVE; it is not a native CTF object or KMOD.
5. Apply A1-specific patches 0001–0007 plus the A1 inventory delta, without reapplying patch 0008. At every transition, temporarily reverse the common overlay to compare with the original independently pinned legacy root, then restore it. Require the pre-existing final A1 tree 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7 and 1594-file manifest 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b.
6. Reverse all A1-specific changes, prove each legacy root under temporary overlay removal, return to A0 common tree, reverse patch 0008, and require pristine base.

The stage receipt now includes a0_tree and full ctf_flags_validation. prepare_a01.py fails closed unless both the exact A0 tree and a PASS host CTF receipt are present.

## Contract, tests and request path

- a01_contracts.py pins the stage_pair SHA, A0 tree and A0 manifest; request ID/path is RETRY-12 / attempt 13.
- test_a01_contracts.py requires common CTF overlay before A0 export, generator/Makefile argv validation before A1, A0 new tree/manifest and exact script hash.
- New template gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-12.json is present with exact current pins and pending approval placeholders. It is not an immutable request.
- Native workflow has an explicit retry-12 request path; no request commit was created or native run launched.
- Host-only workflow asserts the new A0 tree/manifest, unchanged A1 tree/manifest and host CTF receipt; it archives ctf-flags-validation.json.

## Qualification status

The changes above are published, but not yet qualified by a new host Actions run. The next action is exactly one host-only no-VM discovery run. Native RETRY-12 must wait for host PASS and exact-parent validation.

PCI Bus Master ownership/teardown remains a P0 safety blocker. No physical load/attach/probe or GPU operation has been run. KMS/display, 2D, Mesa/3D, VA-API and CHUWI remain NOT TESTED.
