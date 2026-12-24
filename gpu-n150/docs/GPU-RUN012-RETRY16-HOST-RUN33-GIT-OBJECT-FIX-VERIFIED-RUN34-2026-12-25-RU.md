# Run #34 — strict host qualification proves pinned Git-object Gate retrieval

**UTC:** 2026-12-24T22:00:30Z  
**Branch HEAD tested:** `a50f4b7d97a381174587921d5cf46f8a5caad247`  
**Run:** [51674321672](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51674321672) — SUCCESS  
**Artifact:** `17803872664`

## Run #33 resolution

Host Run #33 (`51654331001`) failed at step 4, where an unauthenticated `curl -fsSL` request to the external GitHub REST blob endpoint returned HTTP 403. The earlier commit metadata API call succeeded. Because the failed log did not preserve response headers or body, the precise reason (rate limit, abuse policy or permission policy) remains unknown. The curl had no Authorization header; workflow `permissions: contents: read` applies to the calling repository, not a proven grant over the external illumos repository.

The corrective commit `a50f4b7d97a381174587921d5cf46f8a5caad247` replaced the REST/blob/base64 path with pinned Git protocol v2 partial fetch. Run #34 exercised this exact code on GitHub Actions and passed.

## Gate DDI identity checks in Run #34

- Pinned commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`.
- Pinned tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- Path: `usr/src/uts/common/mapfiles/ddi.mapfile`.
- Git blob OID `532cb24737bdb839db000d7c969592e23f6b52dd`.
- Extracted file SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`.

The runner fetched the immutable commit with shallow partial Git protocol v2, checked the exact commit, tree and path blob identities, extracted the file from that commit with `git show`, and verified its content digest. No stub or replacement file is used. This confirms the retrieval path in the actual workflow environment.

## Host qualification result

- Run #34 conclusion SUCCESS; strict `INPUTS_ONLY`; no VM/native guest.
- 61/61 host unit tests passed (9 groups): host controls 6, A01 contracts 29, CTF validator 5, partial collection 1, linker-map 3, Rust trace 2, object/dep pairs 9, independent inspector 4, seal 2.
- Source replay: 10 exact tree OIDs, 22 paths, A0/A1 manifests match pins, reverse proof to pristine base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.
- A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 entries / `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`, 1,594 entries / `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`.
- CTF target smoke: three targets PASS_NON_NATIVE only.
- Artifact `17803872664`, 154,595 bytes; outer SHA-256 `55e7fad8ab71666c4d3ba5cc46e90494bf9dfb92e50a7fcd977bddfc92e88a21` matches GitHub and local ZIP. Fifteen evidence files; source manifests independently recomputed and match.

## Current meaning

Run #34 closes the host Gate mapfile retrieval issue. It does not create native acceptance; that separate gate already passed in RETRY-16 Run #16. Driver load/probe, runtime ABI, physical GPU, display/KMS, 2D/3D, Mesa, VA-API and CHUWI physical qualification remain NOT TESTED / UNVERIFIED.

Next step is implementation of the PCI Bus Master and DDI FMA P0 ownership/lifetime state machine with fault injection, direct PCI config access audit and native ABI/build verification. Physical attach remains blocked until that work is independently accepted.
