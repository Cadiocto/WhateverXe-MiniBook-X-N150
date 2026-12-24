# Run #33 host failure — HTTP 403 on anonymous GitHub blob REST request; immutable Git object retrieval fix

**UTC:** 2026-12-24T21:58:36Z  
**Branch parent:** `7d67562ce220f44892cedc8c705021560fa94d2e`  
**Failed host run:** [51654331001](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331001)  
**Independent native result:** [RETRY-16 Run 51654331012 SUCCESS](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012)

## Exact recorded failure

Host Run #33 passed the pinned DRM source checkout and failed in step 4, `Prepare the exact pinned Gate DDI mapfile`. The logged request sequence:

1. `curl -fsSL https://api.github.com/repos/illumos/illumos-gate/git/commits/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` returned a valid commit response; workflow verified commit and tree pins.
2. The subsequent anonymous `curl -fsSL` to `https://api.github.com/repos/illumos/illumos-gate/git/blobs/532cb24737bdb839db000d7c969592e23f6b52dd` failed with `curl: (22) The requested URL returned error: 403`.

The job did not save response headers or body. Consequently the available evidence establishes HTTP 403 and endpoint, but **does not establish the server-side reason**. The workflow declared `permissions: contents: read` for the current repository; the failing curl did not send an Authorization header to the external `illumos/illumos-gate` repo. The run log contains no `X-RateLimit-Remaining`, `Retry-After`, or response-body details. It is not defensible to label this definitively as primary rate limit, secondary abuse limit or permission denial. The previous commit endpoint succeeding while the blob endpoint failed is consistent with a per-route/policy response, but not proof of its cause.

## Corrective retrieval path

The host workflow no longer depends on GitHub's cross-repository REST blob endpoint. It uses Git smart protocol v2 against the public upstream Git repository and fetches the exact immutable commit with shallow partial clone semantics. Before using the file, it checks:

- commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`;
- tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`;
- path `usr/src/uts/common/mapfiles/ddi.mapfile` resolves to blob `532cb24737bdb839db000d7c969592e23f6b52dd`;
- extracted original file SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`.

The intended command path is `git init`, remote add, `git fetch --depth=1 --filter=blob:none`, verify commit/tree/blob OIDs, and `git show <pinned-commit>:<pinned-path>`. It neither creates a stub nor accepts an alternate file. This does not depend on the REST API rate limit or an app token for the external repository.

## Regression test

Added `test_discovery_fetches_exact_gate_ddi_blob_from_pinned_git_object`. It asserts the expected immutable commit/tree/blob IDs, Git partial fetch, tree and path-blob verification, direct object extraction, final SHA-256 and absence of GitHub REST/raw/base64 fallbacks.

The strict host workflow automatically exercises this path. The correction is not called qualified until the new run actually completes the Git fetch, full host suites, strict INPUTS_ONLY source replay, reverse proof and artifact verification.

## RETRY-16 remains valid

Native Run [51654331012](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012) used its own pinned native Gate preparation and completed SUCCESS. Independent A0 acceptance, A1 native link, KVM post-check, independent ELF inspection and final seal passed. Run #33 is a separate host-only failure and does not invalidate the immutable native run or its artifacts.

**Status:** source/test fix committed; strict host proof pending. PCI Bus Master/DDI FMA P0 remain OPEN; no physical attach/probe.
