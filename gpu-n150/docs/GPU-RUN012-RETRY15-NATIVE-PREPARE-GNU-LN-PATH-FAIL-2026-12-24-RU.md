# RETRY-15 native prepare failure — missing GNU ln compatibility path

**UTC:** 2026-12-24T19:34:32Z  
**Branch HEAD before fix:** `55fa32e3609e420fa513c6f2475f998ea4b84aca`  
**Immutable request:** `55fa32e3609e420fa513c6f2475f998ea4b84aca`  
**Native run:** [51653126549](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549)  
**Evidence artifact:** `17795264303`

## Result

The native workflow passed steps 1–7: exact request ancestry and Owner authorization validation, host controls, QEMU runtime installation and KVM-only preflight. Step 8 failed during source/input preparation. Guest build step 9 and all post-VM steps were skipped. No OpenIndiana guest or A0/A1 native compilation was run.

## Root cause and evidence

The pinned `usr/src/tools/build/gen-flags.sh` invokes GNU `ln` through the illumos path `/usr/gnu/bin/ln`. Strict host Run #30 provisions this runner-local compatibility path before `stage_pair.py`; native workflow step 8 did not. The prepare log shows the Python isolated import and DDI_MAPFILE propagation now work, and both common overlays apply to produce A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`. It then failed closed because `/usr/gnu/bin/ln` was absent.

Artifact `17795264303`, 15,618 B; outer SHA-256 `119231421a4799d710794e5dca57f569e97466a3832601e00a868ef7a62f6f51` matches GitHub. All 27 inner checksum entries were independently checked and passed. Final status `FAIL_OR_INCOMPLETE`, prepare failure, VM skipped, acceptance NOT RUN.

## Correction

The native workflow now performs, immediately before `prepare_a01.py`:

```bash
sudo install -d /usr/gnu/bin
sudo ln -sfn "$(command -v ln)" /usr/gnu/bin/ln
test -x /usr/gnu/bin/ln
```

This is the same runner-only compatibility symlink used by the strict host source-pair workflow. It changes no pinned Gate/DRM source and does not weaken generator or safety checks. Regression `test_native_runner_installs_gnu_ln_before_prepare_a01` requires the link setup to precede the actual `prepare_a01.py` invocation.

## RETRY-16 / attempt 17

The new contract path/id/attempt is `gpu-n150/ci/requests/run012-a01-retry-16.json` / `RUN012-A01-OWNER-GO-RETRY-16` / 17. Source tree, manifest, CTF and stage_pair pins remain unchanged. The immutable request is not created yet; its exact-parent one-path commit must only be made after a strict host PASS.

**Safety:** PCI Bus Master/DDI FMA P0 remain OPEN. No physical attach/probe. DMA/memory safety, runtime ABI, detach, graphics, VA-API and CHUWI physical qualification remain unverified / NOT TESTED.
