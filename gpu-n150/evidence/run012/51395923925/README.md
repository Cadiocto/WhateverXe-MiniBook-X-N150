# GPU-RUN012 / Actions Run 51395923925 evidence index

**Branch:** agent/oi-intel-n150-gpu  
**Request commit:** 22e356825f08e8f5a395ed59f68e333ccae14633  
**Request:** RETRY-7, logical attempt 8  
**Workflow run:** https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51395923925  
**Job:** 158802376298

## Preserved Actions artifacts

| Artifact | ID | Size | ZIP SHA-256 |
|---|---:|---:|---|
| gpu-RUN012-A0-A1-evidence | 17690420812 | 36,504 bytes | 82d101059b4d7a223db424e06ca039db462726e9d167597e7738b29ad0da3fa8 |
| gpu-RUN012-A0-A1-outputs | 17690081490 | 1,306 bytes | 48896674c76b9d38c6088f75eef56982fa1e87eb93307624451c7b1ca7006995 |

Evidence artifact ZIP SHA matched GitHub's published digest; all 36 internal SHA256SUMS entries passed. The outputs artifact contains only failure/status metadata and checksums; it contains no native ELF or object output.

## Environment provenance

The runner's downloaded and decompressed OpenIndiana image SHA-256 was:
9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82

Run #7's actual launcher used AnyVM builder 2.1.5 and installed onbld FMRI .23349. Historical successful A0-R06 Run 50152252293 used the same QCOW2 SHA with AnyVM builder 2.1.6 and onbld FMRI .23356. The mismatch is therefore in launcher selection, not the underlying QCOW2 bytes.

## Qualification result

- Host controls and unit suites: PASS.
- Request/pin ancestry validation: PASS.
- QEMU install: PASS.
- Runner KVM preflight: PASS; API 12, QMP enabled and present.
- Guarded guest invocation: accepted with accel=kvm; no TCG invocation.
- Source/SDK preparation: PASS.
- Guest identity: FAIL before compilation because wrong AnyVM builder package snapshot.
- Native A0/A1: NOT RUN.
- ELF/CTF, .o/.d and linker evidence: NOT RUN.
- Runtime, display/2D, 3D, Mesa, video decode and physical hardware: NOT TESTED.

See gpu-n150/docs/GPU-RUN012-RUN7-VM-BUILDER-MISMATCH-RU.md for root cause and fix. See GPU-STATE.md and gpu-n150/docs/GPU-RUN012-CURRENT-STATE.md for the live project state.
