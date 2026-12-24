# RETRY-16 preparation — strict host Run #32 PASS and RETRY-15 native prepare failure

**UTC:** 2026-12-24T19:36:55Z  
**Branch HEAD:** `17615674091de7aa4678f36ac7e296b9d8fcb3da`  
**Strict host run:** [51653890422](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653890422)  
**Artifact:** `17795626786`

## Run #32 strict result

Run #32 completed SUCCESS in strict `INPUTS_ONLY` mode. It validated pinned Gate DDI blob retrieval, exact Git blob identity, base64 decode and DDI mapfile SHA-256; it also ran the new native workflow GNU `ln` ordering regression.

All **61/61 unit tests** passed:

| Suite | Tests |
|---|---:|
| Host control | 6 |
| A01 contracts | 29 |
| CTF flags/argv tests | 5 |
| Partial collection | 1 |
| Linker map | 3 |
| Rust trace | 2 |
| Object/dependency pairs | 9 |
| Independent inspector | 4 |
| Seal | 2 |

Source-pair evidence: 10 exact tree OIDs, 22 changed paths, full reverse to pristine base. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`. A0 export 1,579 files / SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`. A1 export 1,594 files / SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`. `stage_pair.py` SHA-256 `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.

Three CTF host targets PASS_NON_NATIVE: drm_core 2,928 B object/151 B depfile, linuxkpi 1,000/327, drm_helpers 1,000/328. These are host smoke artifacts only.

Artifact size 154,584 B; outer SHA-256 `cc24838378ce7391e3999697e3951b5330bab76591928f74661a7fa65f2df019` matches GitHub and local copy. Extracted 15-file archive; A0/A1 manifest lengths and hashes independently recomputed and match receipt.

## RETRY-15 native Run #15 failure

Immutable request commit `55fa32e3609e420fa513c6f2475f998ea4b84aca`; native Run [51653126549](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549) passed request authorization, host control tests, QEMU and KVM-only preflight. During step 8 it verified inputs and reached A0 common overlay tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, then failed closed because the Ubuntu native runner lacked `/usr/gnu/bin/ln`. Pinned gen-flags.sh requires this path. Guest step 9 and all A0/A1 native build, post-VM KVM, independent inspection and final seal steps were skipped.

Native artifact `17795264303`, 15,618 B; outer SHA-256 `119231421a4799d710794e5dca57f569e97466a3832601e00a868ef7a62f6f51` matched GitHub; all 27 internal entries passed.

## Correction and RETRY-16

The native workflow now installs a runner-local compatibility symlink `/usr/gnu/bin/ln` before `prepare_a01.py`, targets the runner's resolved `ln`, and verifies it executable. It mirrors the already validated strict host workflow; no source overlays or pinned upstream source are altered. Regression `test_native_runner_installs_gnu_ln_before_prepare_a01` asserts it precedes the prepare invocation.

Contract/template is RETRY-16 / attempt 17 at `gpu-n150/ci/requests/run012-a01-retry-16.json`, ID `RUN012-A01-OWNER-GO-RETRY-16`. Immutable request is not created yet; it must be a one-file exact-parent commit and trigger exactly one native A0/A1 run.

**Safety:** PCI Bus Master/DDI FMA P0 remain OPEN. No physical attach/probe. Native A0/A1 acceptance, runtime ABI, DMA/GGTT/PPGTT, IRQ, reset/recovery, detach/rollback, display/KMS, 2D, 3D, VA-API, installer and CHUWI physical qualification remain NOT TESTED.
