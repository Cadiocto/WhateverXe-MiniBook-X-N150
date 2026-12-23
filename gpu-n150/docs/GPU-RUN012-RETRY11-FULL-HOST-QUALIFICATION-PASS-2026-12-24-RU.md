# GPU-RUN012 — Full host qualification PASS before RETRY-11

**Timestamp UTC:** 2026-12-23T22:18:11Z  
**Branch:** `agent/oi-intel-n150-gpu`  
**Branch HEAD before this report:** `2b01c54e94663fba4dcc75b2fe12be27ef111705`  
**Host-only Actions Run:** `51451262366`  
**Workflow URL:** https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51451262366  
**Workflow commit:** `2b01c54e94663fba4dcc75b2fe12be27ef111705`  
**Job:** `158993026314`  
**Conclusion:** **SUCCESS**

## Host regression results

| Suite | Tests | Result |
|---|---:|---|
| KVM/QMP fail-closed controls | 6 | PASS |
| A0/A1 request, staging and guest contracts | 24 | PASS |
| Partial evidence collection | 1 | PASS |
| Native linker argv/map capture | 3 | PASS |
| Rust archive/link trace | 2 | PASS |
| Object/depfile inventory | 9 | PASS |
| Independent object/depfile inspection | 4 | PASS |
| A0/A1 evidence seal | 2 | PASS |
| **Total** | **51** | **51/51 PASS** |

The 24 A0/A1 contract tests include the new CTF flags patch/argv regression, exact final source tree and stage_pair SHA-256, RETRY-11 path/ID/attempt, request-template pins and exact A0-before-A1 gate order.

Additional command gates in the same job succeeded:
- Python `py_compile` for stage_pair, request/prepare/collect/inspect/seal/CTF/link-map/object-dependency tools and their relevant test modules.
- `bash -n` for `gate_sdk_a01.sh` and `guest_a01.sh`.
- `readelf` and `objdump` availability.
- Complete pinned source-pair replay: apply all overlays, export full A0 and A1 trees, verify manifests and changed-path count, reverse every overlay to the pristine pinned base.

## Exact source-pair receipt

Pinned DRM: `f65a9df3079f57a8479cd1d966bcd400e5def710`; base tree `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.

- A0: 1,579 files; manifest SHA-256 `7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893`.
- A1: 1,594 files; manifest SHA-256 `9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b`.
- 20 changed source paths; source guards and the inactive Gen12/no-alias policy remain untouched.
- Patch order: 0001–0007 → A1 inventory delta → 0008 CTF flags.
- Final tree: `292fe8aa08455f31e5641fce7ca18dc7aed7b0b7`.
- Reverse proof: `Reverse OK 5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.

## Artifact integrity

Artifact ID `17713360321`; size 146,935 bytes; GitHub digest and re-downloaded ZIP SHA-256:
`a1187eabec254c23319fdffa46b18883a13fff1e12193517fa9713671909249c`.

Downloaded archive contains all host-suite logs, full A0/A1 manifests, INPUTS.json and source-pair replay log. Individual test logs confirm the test counts above and `OK`.

## Immutable qualification pins now synchronized

- `gpu-n150/ci/stage_pair.py` final Git blob: `9812f87e3174dda7eb70094c46a9d10a297d1612`; SHA-256: `b01c5704119f674200f8987433ec9da4aa14c22b1561d50c4612bcead5989c04`.
- `FINAL_ROOT`: `292fe8aa08455f31e5641fce7ca18dc7aed7b0b7`.
- `STAGE_PAIR_TREES`: exact 10-element sequence ending at FINAL_ROOT.
- A1 manifest: 1,594 / `9deffd...`.
- Contract path/ID: RETRY-11 / `RUN012-A01-OWNER-GO-RETRY-11`, attempt 12.
- RETRY-11 template exists and uses the same pins; main A0/A1 workflow trigger includes its unique request JSON path.
- Both the standard ONE-SHOT template and RETRY-11 template carry the updated `stage_pair_sha256`.

## Next immutable request

After this report and journal update, capture the new remote parent SHA and create exactly one JSON-only RETRY-11 request commit:
- `approved_head` must equal that request commit's exact parent.
- Request file must not exist in parent.
- Commit must have a single parent and exactly one changed path (the new RETRY-11 JSON).
- Include the three already-authorized owner tokens.
- Verify exactly one Actions run for that request SHA.
- Do not launch any guest in parallel; the host-only discovery workflow has completed.

## Non-claims and safety

This run is host-only. It did not build a native OpenIndiana KMOD, run an OpenIndiana guest or perform physical GPU operations. Native A0 CTF/KMOD acceptance remains pending. A0 guest independent acceptance must PASS before any A1 build command.

PCI Bus Master ownership/teardown P0 remains unresolved; physical attach/probe remains prohibited. Runtime module load/attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.
