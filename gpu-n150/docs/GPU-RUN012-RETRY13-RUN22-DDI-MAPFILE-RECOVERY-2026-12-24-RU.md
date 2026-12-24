# RETRY-13 host Run #22 — DDI_MAPFILE input recovery

**UTC:** 2026-12-24T17:08:09Z  
**Run:** [51630960445](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51630960445)  
**Commit:** `047cb7b36ed9489428af4cc75f9e4206a6ab7109`  
**Result:** FAILURE before drm_helpers generator/argv validation; native guest not run.

## Evidence

- A0 common-overlay tree: `0cefb013b91cc703946deb72f2cb728a4b12ad0d`.
- A0 export: 1,579 files; manifest SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- `drm_core`: `PASS_NON_NATIVE`, object 2,928 B, depfile 151 B, negative GCC rc=1.
- `linuxkpi`: `PASS_NON_NATIVE`, object 1,000 B, depfile 332 B, negative GCC rc=1.
- `drm_helpers`: generator failed before emitting flags because `DDI_MAPFILE` is mandatory in its pinned `flags.sh` LDFLAGS; error was `DDI_MAPFILE: parameter not set`.
- Artifact `17784759870`, size 74,667 B; outer SHA-256 `21ced50271e77619bda73a0e9bd1f5128483146210382a4abd97062e0cf9d514` verified against GitHub.

## Correct input

The pinned Gate commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` has exact tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. Its `usr/src/uts/common/mapfiles/ddi.mapfile` is required. The validation workflow now fetches that one file at the immutable commit URL, verifies commit metadata and tree through GitHub API, then validates file SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. The stage-pair process receives that exact file through `DDI_MAPFILE`; no placeholder or synthetic mapfile is used.

## Qualification boundary

The updated host workflow must still pass all three generator/argv positive and negative controls, A1 export, 10-input source-pair replay, per-transition common-overlay removal/reapplication restoration, full reverse to pristine base, and clean manifests. The A0 tree/manifest above are intermediate evidence only and remain unpinned pending a complete pass. No RETRY-13 request/native run is authorized by this change.
