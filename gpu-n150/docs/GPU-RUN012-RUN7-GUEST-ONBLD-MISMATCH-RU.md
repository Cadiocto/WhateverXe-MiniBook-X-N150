# GPU-RUN012 — Run #7: OpenIndiana guest ONBld package pin mismatch

Дата: 23 декабря 2026 г., 22:50 UTC+5 (17:50 UTC)
Repository: Cadiocto/WhateverXe-MiniBook-X-N150
Branch: agent/oi-intel-n150-gpu
Request commit: 22e356825f08e8f5a395ed59f68e333ccae14633
Actions: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51395923925
Job: 158802376298
Final result: FAIL_OR_INCOMPLETE; no native compiler or dmake invocation.

## 1. Gates completed

Run #7 passed all host controls:
- QMP/KVM protocol: 6/6;
- A01 contract tests: 15/15;
- partial collector tests: 1/1;
- linker map tests: 3/3;
- Rust trace tests: 2/2;
- object/dependency tests: 9/9;
- independent inspector tests: 4/4;
- evidence seal tests: 2/2.

Owner request, ancestry and pinned-input validation passed. QEMU install passed (8.2.2, binary SHA-256 774bfda7b6e41beece5b3abff3568b08b268e0df126eb3b301c1d533a25f2510).

KVM host evidence:
- /dev/kvm accessible;
- KVM API 12;
- QEMU KVM-only preflight smoke PASS;
- QMP query-kvm enabled=true/present=true;
- TCG forbidden.
- qemu-guard.jsonl shows the actual OpenIndiana guest launch command included pc,accel=kvm and the wrapper decision was ACCEPT_KVM.

The post-VM KVM verification step was skipped because the guest command exited early. Do not mark the separate post-VM verifier PASS.

## 2. OpenIndiana guest identity and failure

The pinned OpenIndiana 202610-build qcow2 launched an OpenIndiana Hipster 2026.10 x86_64 guest with 4 vCPU and 8192 MiB. Runtime kernel reported:
illumos-336772c3cc

All required tool-path checks completed before the ONBld FMRI comparison, including:
- /usr/bin/dmake and /usr/bin/ld;
- /usr/gcc/14/bin/gcc and /usr/gcc/10/bin/gcc;
- /opt/onbld/bin/i386/ctfconvert, ctfmerge and ctfdump;
- elfdump, readelf, git, Python and GNU tools.

The guest script expected:
developer/build/onbld@0.5.11-2026.0.0.23356

The actual installed package in the fixed qcow2 was:
developer/build/onbld@0.5.11-2026.0.0.23349:20261101T115226Z

Because the exact package-string grep failed, the guest exited 1 in phase guest-identity. The script did not reach source transfer, Gate SDK build, guest Rust installation, UAPI/facade checks, dmake, compiler invocation or linker invocation. This is a package pin mismatch against the pinned VM image, not a driver source or compiler failure.

The runtime guest kernel is illumos-336772c3cc while the target Gate source/SDK pin is c893fd03ad8b8be59f62b9f3a1573835ff5b1b67. The corrected pipeline records both identities separately. Runtime ABI remains UNVERIFIED.

## 3. Evidence and hashes

Evidence artifact ID: 17690420812
Size: 36,504 bytes
SHA-256: 82d101059b4d7a223db424e06ca039db462726e9d167597e7738b29ad0da3fa8
Downloaded archive and all 36 SHA256SUMS entries verified.

Outputs artifact ID: 17690081490
Size: 1,306 bytes
SHA-256: 48896674c76b9d38c6088f75eef56982fa1e87eb93307624451c7b1ca7006995
Internal SHA256SUMS entry verified.

OpenIndiana qcow2 SHA-256:
9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82

QEMU binary SHA-256:
774bfda7b6e41beece5b3abff3568b08b268e0df126eb3b301c1d533a25f2510

## 4. Corrective change published

The guest identity gate now requires the exact ONBld FMRI actually shipped with the pinned 202610 qcow2: 23349. It records:
- exact installed ONBld FMRI and pkg info;
- running kernel and OpenIndiana release;
- GCC 14 / GCC 10 versions;
- dmake and linker versions;
- SHA-256 for GCC, linker, dmake, Git and onbld ELF/CTF tool executables.

The tool presence checks and exact GCC 14.3.0 check remain. The target illumos-gate source and target SDK build remain pinned to c893fd03ad. No compiler or dependency evidence is fabricated, and no driver is installed or loaded in this A0/A1 VM stage.

Current source blobs:
- guest_a01.sh: c1bff0cf9d5658ab79743968792fb234b9f948f7
- a01_contracts.py: cc891218af1070eab2e1abd22e78b95cdaf897e6
- test_a01_contracts.py: 05058314cb211d4bcfa12a69b291cbbd7afaeeac
- RETRY-8 template: 95a848c33df0b156ec7c947ab04a7dbe47ca881f
- workflow: ed742149a85380a952a29a9affb93f7a117743e0

## 5. Next operation

A new immutable request is prepared for RETRY-8 / logical attempt 9. Before creating it, refresh exact branch HEAD. The request commit must add only gpu-n150/ci/requests/run012-a01-retry-8.json, with approved_head equal to the exact parent and no [skip ci] / [ci skip] marker in its message. Then verify the Actions run by exact head SHA.

On the next run:
1. prove guest identity, ONBld 23349 and tool hashes;
2. build the target Gate SDK from exact source c893fd03ad;
3. run UAPI/facade ABI checks;
4. run A0 dmake build and retain actual .o/.d, linker argv/maps and ELF/CTF evidence;
5. independently inspect and accept A0 before A1;
6. repeat A1 only after A0 acceptance.

## 6. Status separation

| Gate | Result |
|---|---|
| Host suites | PASS |
| Request/source preparation | PASS |
| Runner KVM preflight | PASS |
| Guarded OpenIndiana VM launch | KVM accepted by wrapper |
| Guest identity | FAIL (stale ONBld expected FMRI corrected) |
| Target SDK build | NOT RUN |
| Native A0 | NOT RUN |
| Native A1 | NOT RUN |
| Native .o/.d, ELF/CTF, linker maps | NOT RUN |
| Module install/load/attach | NOT RUN |
| RUN013 | NOT RUN |
| Display / 2D / 3D / Mesa / video decode | NOT TESTED |
| Physical CHUWI | NOT TESTED |

No DMA, PCI, GGTT/PPGTT, submission/retirement, quarantine, boot or recovery protection was weakened.
