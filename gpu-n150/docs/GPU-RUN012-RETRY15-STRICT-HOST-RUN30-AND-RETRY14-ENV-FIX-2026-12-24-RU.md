# RETRY-15 — strict host Run #30 SUCCESS and RETRY-14 DDI environment correction

**UTC:** 2026-12-24T19:29:01Z  
**Branch HEAD:** `5a8249650367001addd2ce0f42adf1609d2cf714`  
**Host run:** [51652824234](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652824234)  
**Artifact:** `17795436729`

## Run #30 strict result

Run #30 completed SUCCESS in strict `INPUTS_ONLY` mode. Gate DDI mapfile step fetched the exact Git blob `532cb24737bdb839db000d7c969592e23f6b52dd` through GitHub REST, verified returned blob SHA and base64 encoding, decoded content and confirmed file SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`.

- 59/59 host unit tests passed (9 groups: 6+28+5+1+3+2+9+4+2).
- A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`.
- A0 manifest 1,579 entries / `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- A1 manifest 1,594 entries / `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`.
- 10 tree OIDs, 22 changed paths, exact reverse to pristine base PASS.
- `stage_pair.py` SHA-256 `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- Three CTF host targets PASS_NON_NATIVE: drm_core 2,928/151 B, linuxkpi 1,000/327 B, drm_helpers 1,000/328 B (object/depfile).

Artifact size 154,558 B; outer SHA-256 `43d06096a11812ef8a7bb661a7de970adf558dc21fb243e4dbb2f42958057243` matches GitHub. Downloaded 15-file archive. A0/A1 SHA manifest counts and hashes independently recomputed and match receipt. Host GCC evidence remains non-native, not an OpenIndiana compile or KMOD acceptance.

## Run #28 / #29 host infra failures

Run #28 [51652390495](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652390495) failed in Gate DDI mapfile step: raw.githubusercontent.com returned HTTP 403. Run #29 [51652658416](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652658416) fetched the pinned Git Blob JSON successfully, but the workflow's over-escaped `tr -d '\\\\n'` removed base64 alphabet characters, causing `base64: invalid input`. Run #30 removed `tr` completely and used GNU base64's newline-tolerant decoder. The blob SHA and final SHA256 checks remain fail-closed.

## Native RETRY-14 failure and code fix

Immutable RETRY-14 request `33d9cfad4f16d8405dfc6009752f3946df303dfb`; native Run [51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) passed request authorization, QEMU and KVM gates, and reached A0 export. It then failed because `prepare_a01.py` did not pass the pinned Gate `ddi.mapfile` path to child `stage_pair.py`. The current `stage_pair_environment(mapfile)` helper sets that variable in a child-only environment. Unit test covers exact path propagation, preservation of other env variables, no parent mutation and that the actual subprocess uses the helper. Run #30 passed this test and the full host suite.

Run14 artifact `17794687651`, 15,423 B; outer SHA `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571`; all 27 inner entries checked. Native status was `FAIL_OR_INCOMPLETE`, prepare failure, VM skipped, acceptance NOT RUN.

## Next: RETRY-15 / attempt 16

The contract and template are ready at request path `gpu-n150/ci/requests/run012-a01-retry-15.json`, ID `RUN012-A01-OWNER-GO-RETRY-15`, attempt 16. The immutable request will be added alone with approved_head equal to the exact post-journal HEAD, and retain the established authorization IDs. It must create exactly one native A0/A1 run. No native run before this strict host pass.

**Safety:** PCI Bus Master/DDI FMA P0 remain OPEN. No physical attach/probe. Native A0/A1 builds are still not run; runtime ABI, DMA/GGTT/PPGTT, IRQ, recovery, detach, graphics, VA-API, installer and physical CHUWI remain unqualified/NOT TESTED.
