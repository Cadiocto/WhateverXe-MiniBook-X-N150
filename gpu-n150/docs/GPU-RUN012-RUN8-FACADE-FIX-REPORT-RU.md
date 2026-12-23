# GPU-RUN012 — RUN #8: фасадный C fixture не был создан до Rust-проверки

**Дата:** 23 декабря 2026 г., 18:43 UTC  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** agent/oi-intel-n150-gpu  
**Actions Run:** 51399952849  
**Request commit:** d774064393133616e1478f5c00a5c140e91e859f  
**Job:** 158816395671  
**Result:** FAIL_OR_INCOMPLETE на preflight фасада; A0/A1 driver modules ещё не собирались.

## 1. Что подтверждено в реальном OpenIndiana guest

Гость запущен через подготовленный локальный `.gpu-vm` launcher и подтвердил:

- OpenIndiana Hipster 2026.10, amd64;
- runtime kernel `SunOS 5.11 illumos-b566148705`, 4 CPU, 8192 MiB;
- ONBld FMRI `developer/build/onbld@0.5.11-2026.0.0.23356`;
- GCC 14.3.0-oi-4 и GCC 10.5.0-oi-3;
- Solaris Link Editors 5.11-1.1793;
- dmake и требуемые onbld ELF/CTF tool paths.

Target Gate remains separately pinned to `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. Guest runtime kernel identity does not certify target runtime ABI.

## 2. Успешные операции до отказа

| Операция | Exit / результат |
|---|---:|
| Host-control tests | PASS |
| Owner request / immutable ancestry | PASS |
| QEMU install | PASS |
| KVM runner preflight | PASS |
| Pinned source / SDK input preparation | PASS |
| Gate bootstrap | 0 |
| Gate setup | 0 |
| Gate UTS install | 0 |
| DDI C/Rust layout probe | 81 layout items matched |
| UAPI C/Rust comparison | 111 sizes, 497 offsets, 121 ioctl numbers; 729 lines; 0 differences |
| virtgpu-v1, virtgpu-v2 | 0 |
| UAPI Rust check | 0 |
| facade-rust | 1 |

The guest generated real Gate SDK providers and shared SDK manifests. No DRM module compile/link target had started.

## 3. Exact failure and root cause

`guest_a01.sh` executed:

```sh
step facade-rust cargo +1.97.1 run --offline --locked -p xtask -- facade-check target/check/facade-gcc.out
```

The file `target/check/facade-gcc.out` did not exist. xtask reported:

```
xtask: target/check/facade-gcc.out: No such file or directory (os error 2)
```

The pinned upstream `usr/src/tools/build/check.sh` establishes the required order:
1. source `usr/src/uts/common/io/drm/drm_core/ctf/flags.sh`;
2. compile `usr/src/tools/facade/facade_layout.c` using `FACADE_CHECK_FLAGS`;
3. extract the emitted `@@` records to `target/check/facade-gcc.out`;
4. run xtask `facade-check` against that generated fixture.

The custom A0/A1 guest script had copied step 4 but omitted steps 1–3. This is a deterministic orchestration/preflight defect, not an observed C/Rust ABI mismatch. The separate target-SDK facade compile was located after the failing command, so it did not run in this attempt.

## 4. Corrective source changes published

- Commit `41ed5b3cdc15ab63797c1a54bf6970de200a2730`: `gpu-n150/ci/guest_a01.sh` now sources the pinned `FACADE_CHECK_FLAGS`, compiles the native C fixture, extracts `target/check/facade-gcc.out`, requires it to be nonempty, and only then calls Rust `facade-check`. The independent SYSINC-bound facade compile remains separate and follows it.
- Commit `19a0838939bb838fea0dcd36cdb525b466e4f476`: adds a regression test enforcing the C compile → fixture extraction → nonempty check → Rust comparison → target-SDK facade order.

These changes are published as [skip ci] source/test checkpoints. They have not yet been rerun by Actions; a new immutable request is required.

## 5. Artifacts and integrity

- Evidence artifact ID `17695690917`, size 1,204,193 bytes, SHA-256 `1354585c8e98c7c114d40c292de480844891c873e74c9c19ceb88d60953bfe23`. Downloaded ZIP matched GitHub digest; all 95 internal SHA256SUMS entries passed.
- Outputs artifact ID `17695456093`, size 8,280,666 bytes, SHA-256 `7ccf9249fa082560b23fc82e4f97a68298e96e8090cd50d5728039e200852701`. Downloaded ZIP matched GitHub digest; all 31 internal SHA256SUMS entries passed.

The outputs ZIP includes A0/A1 source proof, provider binaries and manifests. Its per-module object and dependency manifests are empty; it contains no driver ELF. Collector exit was 1 because required build outputs did not exist. Independent inspector, seal acceptance and post-VM KVM verification were skipped.

## 6. Next

Advance the one-shot request contract to RETRY-9 / logical attempt 10. Add its template and workflow path, preserve all prior request files, then create exactly one new request file with `approved_head` equal to its exact parent. The request commit must not include a CI-skip marker.

After Run #9 starts, verify the host suites and guest preflight. If facade checks pass, continue to the first actual A0 dmake compile/link operation, collect complete `.o/.d`, linker argv/maps and ELF/CTF, independently accept A0, then proceed to A1.

**Native A0/A1 driver build:** NOT PASS.  
**VM runtime / driver load / attach:** NOT RUN.  
**Display/2D, 3D/Mesa, video decode:** NOT TESTED.  
**Physical CHUWI:** NOT TESTED.
