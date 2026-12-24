# RETRY-14 native prepare failure — missing DDI_MAPFILE child environment

**UTC:** 2026-12-24T19:24:21Z  
**Branch HEAD before fix:** `33d9cfad4f16d8405dfc6009752f3946df303dfb`  
**Request:** `33d9cfad4f16d8405dfc6009752f3946df303dfb`  
**Native run:** [51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740)

## Result

The run failed during step 8 `Verify request, pinned sources, full A0/A1 trees and VM inputs`. Steps 1–7 passed, including Owner authorization, QEMU runtime 8.2.2, KVM API and QEMU KVM-only smoke. Step 9 (guest) and every post-VM step were skipped. This is a preparation environment failure, not a native compiler result.

## Confirmed execution details

- Exact immutable RETRY-14 request and parent validation succeeded.
- Pinned Gate checkout was verified; `ddi.mapfile` SHA-256 is `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`.
- Cargo vendoring completed.
- The isolated child `python3 -I -B stage_pair.py` import fix worked.
- Source replay applied both common CTF overlays and exported A0: tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 entries, SHA-256 manifest `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- CTF validator then failed closed with `STOP pinned Gate DDI_MAPFILE environment variable missing`; the child process environment had not received the Gate mapfile path.

## Artifact integrity

Artifact `17794687651`, 15,423 bytes, outer ZIP SHA-256 `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571`, matching GitHub. All 27 internal manifest entries passed `sha256sum -c SHA256SUMS.txt`. Final status: `FAIL_OR_INCOMPLETE`; KVM preflight success; prepare failure; VM skipped; acceptance NOT RUN; runtime ABI UNVERIFIED; physical load/attach NOT RUN.

## Corrective implementation

`prepare_a01.py` now has `stage_pair_environment(mapfile, base_env=None)`, which requires a regular non-symlink mapfile and creates an isolated child environment with `DDI_MAPFILE` set to `mapfile.resolve(strict=True)`. The existing pinned-content verification `common.verify(mapfile, EXPECTED["ddi_map_sha256"])` remains before this helper. The isolated `stage_pair.py` subprocess is invoked with that environment, while the parent process environment remains unchanged.

A unit test checks the path passed, preserves other variables, confirms the parent process environment is not mutated, and statically verifies that the actual `sp.run` call uses the helper result.

## Next

Strict host Run #28 must pass 59/59 tests and full exact INPUTS_ONLY replay. If successful, create immutable RETRY-15 / attempt 16 as a single-path exact-parent request using the same Owner approvals. Native guest only after strict host PASS.

**Safety:** PCI Bus Master/DDI FMA P0 remain OPEN. No physical attach/probe. No native A0/A1 build, KMOD, KMS/2D/3D/VA-API, installer or CHUWI claim.
