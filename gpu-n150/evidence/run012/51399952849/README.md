# GPU-RUN012 · Actions Run #8 evidence index

**Run:** 51399952849  
**Request commit:** d774064393133616e1478f5c00a5c140e91e859f  
**Job:** 158816395671  
**Result:** FAIL_OR_INCOMPLETE at facade preflight; no A0/A1 driver module compilation.

## Artifacts

| Artifact | ID | Size | ZIP SHA-256 |
|---|---:|---:|---|
| Evidence | 17695690917 | 1,204,193 bytes | `1354585c8e98c7c114d40c292de480844891c873e74c9c19ceb88d60953bfe23` |
| Outputs | 17695456093 | 8,280,666 bytes | `7ccf9249fa082560b23fc82e4f97a68298e96e8090cd50d5728039e200852701` |

Both downloaded ZIP hashes matched the GitHub artifact digests. Internal `SHA256SUMS.txt`: evidence 95/95 PASS; outputs 31/31 PASS.

## Verified gate details

- OpenIndiana Hipster 2026.10 x86_64; runtime kernel `illumos-b566148705`, 4 CPU, 8192 MiB.
- ONBld package `developer/build/onbld@0.5.11-2026.0.0.23356`.
- GCC 14.3.0-oi-4; GCC 10.5.0-oi-3; Solaris ld 5.11-1.1793; dmake and onbld ELF/CTF tool paths.
- Gate bootstrap/setup/UTS rc=0.
- DDI C/Rust probe 81 items matched.
- UAPI: 111 sizes, 497 offsets, 121 ioctl numbers; 729 lines; 0 differences.
- Both virtgpu layout variants and UAPI Rust check rc=0.

## Failure

`facade-rust` attempted to read `target/check/facade-gcc.out` before it was generated. The pinned upstream recipe compiles `facade_layout.c` with `FACADE_CHECK_FLAGS` and extracts the `@@` records before xtask comparison. The A0/A1 guest script omitted that fixture-generation step.

The outputs ZIP has empty per-module `.o/.d` inventories and no driver ELF. It includes the source proof and Gate SDK provider evidence only. Collector exit=1. Independent ELF/CTF inspection and post-VM KVM verification were skipped.

## Fix checkpoint

- `41ed5b3cdc15ab63797c1a54bf6970de200a2730`: generate native facade C fixture before Rust comparison and require nonempty output.
- `19a0838939bb838fea0dcd36cdb525b466e4f476`: regression test enforces ordering and output presence.
- Full Russian report: `gpu-n150/docs/GPU-RUN012-RUN8-FACADE-FIX-REPORT-RU.md`.

**Qualification remains:** Native A0/A1 NOT PASS; driver load/attach NOT RUN; display/2D, 3D/Mesa, video decode and physical CHUWI NOT TESTED.
