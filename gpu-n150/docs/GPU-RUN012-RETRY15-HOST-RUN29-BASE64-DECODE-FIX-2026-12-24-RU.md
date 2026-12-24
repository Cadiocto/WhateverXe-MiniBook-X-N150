# RETRY-15 host Run #29 — Gate blob base64 decode failure

**UTC:** 2026-12-24T19:27:15Z  
**Branch HEAD before fix:** `b8c09236da7608e9f31bdda28e2e602eb3833eb6`  
**Host run:** [51652658416](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652658416)

## Run #29

Run #29 failed in workflow step 4 `Prepare the exact pinned Gate DDI mapfile`. The pinned DRM commit and pristine tree checks passed. Gate API commit metadata matched commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` and tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. Git Blob API retrieval succeeded: blob SHA `532cb24737bdb839db000d7c969592e23f6b52dd` and encoding `base64` both matched. The next command failed with `base64: invalid input`.

## Root cause and correction

The shell pipeline had `tr -d '\\\\n'`. The escaped pattern removed characters from the Base64 alphabet (rather than only newline terminators), corrupting the content. The workflow now writes the Git Blob API content directly through GNU `base64 --decode`, which accepts normal wrapped newlines:

```bash
jq -r .content "$blob_json" | base64 --decode > "$mapfile"
```

The returned Git blob SHA remains checked, as does final DDI mapfile SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. The unit test now explicitly rejects any `tr -d` use in this decoder.

## Related native prepare issue

RETRY-14 native Run [51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) independently found that `prepare_a01.py` verified the DDI mapfile but did not pass `DDI_MAPFILE` into the child `stage_pair.py` environment. That code fix is already committed: `stage_pair_environment(mapfile)` sets the exact resolved path, and a unit test checks propagation/preservation. Run #29 did not reach tests due to the Gate decoder failure, so this new test still awaits its first host execution.

## Next

Strict host Run #30 must pass the Git Blob API decode, DDI_MAPFILE child environment test, 3-target CTF controls, all source-pair pins/manifests and full reverse proof. Only then create RETRY-15 / attempt 16 as an exact-parent single JSON request. No native run before strict host PASS.

**Safety:** PCI Bus Master/DDI FMA remain P0 OPEN. No physical attach/probe or driver runtime/graphics qualification.
