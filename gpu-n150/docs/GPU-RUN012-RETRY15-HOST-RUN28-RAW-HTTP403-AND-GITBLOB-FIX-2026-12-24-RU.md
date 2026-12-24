# RETRY-15 preparation — host Run #28 raw Gate mapfile HTTP 403

**UTC:** 2026-12-24T19:26:01Z  
**Branch HEAD:** `1f4578697d8755b3e4d74ec066d6e5f5e3fabef2`  
**Host run:** [51652390495](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652390495)

## Run #28 failure

The strict host workflow stopped in step 4, `Prepare the exact pinned Gate DDI mapfile`. The exact pinned DRM checkout passed. The step fetched and checked Gate commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` and tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, then raw content URL for `usr/src/uts/common/mapfiles/ddi.mapfile` returned HTTP 403. All later tests and replay were skipped, so this run provides no host qualification result. No artifact was uploaded because the failed step occurred before evidence generation.

## Corrective retrieval

The file's exact Git blob at the pinned Gate commit is `532cb24737bdb839db000d7c969592e23f6b52dd`; pinned SHA-256 is `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. Host workflow now calls GitHub REST `/git/blobs/{blob_sha}`, requires returned `.sha` and `.encoding=base64`, decodes `.content` to the Gate path, and rechecks file SHA-256. It no longer calls `raw.githubusercontent.com`.

## RETRY-14 native prep failure remains distinct

Native Run [51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) passed request authorization, QEMU and KVM preflight. It cloned pinned sources, vendored Rust dependencies, imported stage_pair under `python -I`, and exported A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d` with 1,579 files / manifest `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`. Then `ctf_flags_validation` failed because `prepare_a01.py` did not pass the already verified Gate DDI mapfile to the child process environment. The source fix uses `stage_pair_environment(mapfile)` and passes it via `env=...`; a unit test covers path, environment preservation, no parent mutation and call wiring. The guest was skipped; no native A0/A1 compile was attempted.

RETRY-14 artifact `17794687651`, 15,423 B, SHA-256 `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571`; all 27 internal manifest entries passed.

## Next

Strict host Run #29 verifies the DDI_MAPFILE environment injection and pinned Git Blob API retrieval, then repeats full source pair. Expected suite size is 60 tests, but only actual runner results can qualify it. After strict PASS and artifact integrity check, create immutable RETRY-15 / attempt 16 with exact parent and the three already established Owner authorization identifiers. No native run until strict host PASS.

**Safety:** PCI Bus Master/DDI FMA P0 remain OPEN; no physical attach/probe. Runtime, display, 2D/3D, VA-API and physical CHUWI qualification not tested.
