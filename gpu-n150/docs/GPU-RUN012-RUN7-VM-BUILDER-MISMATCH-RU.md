# GPU-RUN012 — RUN #7: неправильная версия AnyVM builder из-за обхода подготовленного launcher

**Дата:** 23 декабря 2026 г., 22:55 UTC+5 (17:55 UTC)  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** agent/oi-intel-n150-gpu  
**Run:** 51395923925  
**Request commit:** 22e356825f08e8f5a395ed59f68e333ccae14633  
**Job:** 158802376298  
**Result:** FAIL_OR_INCOMPLETE; отказ до native compiler/dmake.

## 1. Run #7 gates

PASS:
- Host-control tests: QMP 6/6; A01 contracts 15/15; collector 1/1; linker map 3/3; Rust trace 2/2; object/dependency 9/9; inspector 4/4; sealing 2/2.
- Python compilation, shell syntax and request ancestry/pin validation.
- QEMU install.
- Actual runner KVM preflight: /dev/kvm accessible, KVM API 12, KVM-only QEMU smoke, QMP query-kvm enabled=true/present=true.
- Source/SDK staging and A0/A1 input export verification.

FAIL:
- OpenIndiana guest identity phase, exit 1. No Gate SDK build, guest Rust install, UAPI/facade compile, dmake or linker command was reached.

## 2. Observed guest and package mismatch

The guest was OpenIndiana Hipster 2026.10 x86_64, 4 vCPU, 8192 MiB. Runtime kernel was illumos-336772c3cc. Target SDK source is independently pinned to illumos-gate c893fd03ad8b8be59f62b9f3a1573835ff5b1b67.

Run #7 used ONBld FMRI:
developer/build/onbld@0.5.11-2026.0.0.23349:20261101T115226Z

The earlier known-good A0-R06 environment used:
developer/build/onbld@0.5.11-2026.0.0.23356:20261103T223658Z

The two runs used the same decompressed QCOW2 SHA-256:
9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82

So the package difference is due to the AnyVM builder release, not different qcow2 bytes.

## 3. Root cause

A0/A1 prepare_a01.py invokes common.machine("A1-R01"). gpu-n150/ci/prepare.py::machine() checks out the pinned vmactions action, retrieves and verifies the AnyVM v0.7.5 script and creates a local .gpu-vm launcher. configure_launcher() patches its conf/202610-build.conf from stock BUILDER_VERSION=2.1.5 to pins.json's release 2.1.6. It also uses the locally verified AnyVM script and guards against falling back to an unverified VM image.

The A0/A1 workflow incorrectly invoked the upstream action directly:
vmactions/openindiana-vm@b0669479e0325a25198dc7ed2a4b6089e98f91b3

Run #7's job log proves it used:
- Using BUILDER_VERSION: 2.1.5
- AnyVM invocation --builder 2.1.5
- image downloads from openindiana-builder release v2.1.5

The workflow therefore bypassed the already-prepared .gpu-vm launcher, booted the wrong package snapshot and stopped at guest-identity.

## 4. Historical control evidence

Successful A0-R06 Run 50152252293 (job 154652742548) used the generated local launcher. Its logs show AnyVM --builder 2.1.6 and its package inventory captured ONBld .23356.

- R06 evidence artifact: 17162424737
- R06 artifact ZIP digest: ffa333d54678ff1d21baabf6d25e79446a0750ee140dd7b8241a958adc719697
- R06 package snapshot file SHA-256: 3d7df320ab6be7d41acaa632e2af980b312cf7b1cba3e68b53c8fce058640ee7
- R06 guest image SHA-256: 9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82

Run #7 evidence artifact 17690420812, ZIP SHA-256 82d101059b4d7a223db424e06ca039db462726e9d167597e7738b29ad0da3fa8. The artifact was downloaded and all 36 internal checksum entries passed. Outputs artifact 17690081490, ZIP SHA-256 48896674c76b9d38c6088f75eef56982fa1e87eb93307624451c7b1ca7006995; it contains only status/checksum metadata, no native output.

## 5. Corrective commits

- 6914c197d081c2d03c700041a2a2a4f36fbc9b12 — workflow now invokes ./ .gpu-vm as local prepared action and passes token: ''.
- 956b33fcd766e81e0506cc3ebf3d3b4a222411ee — guest ONBld FMRI restored to .23356.
- 0233580b911f46a9860460ee92e50adf66036c91 — shared contract FMRI constant restored to .23356.
- 4ca19c9d2f5e38aac7d382bb05b339b5ce160f6f — regression test enforces use of prepared local action, AnyVM 2.1.6 pin, and .23356 package requirement.

The correction preserves the toolchain qualification and pinned target source; it does not lower requirements to match the wrong builder.

## 6. RETRY-8

RETRY-8 request commit d774064393133616e1478f5c00a5c140e91e859f, request path gpu-n150/ci/requests/run012-a01-retry-8.json, logical attempt 9, approved_head 66634d6b877d49b117276215b6b5a43120d5d4f1 (exact parent). No old request was edited.

Actions Run #8: 51399952849, job 158816395671. At the last checked point, host tests, request validation, QEMU install and KVM preflight passed. Pinned input/source preparation was still in progress. No result from the RETRY-8 guest has been assumed.

## 7. Qualification status

| Gate | Status |
|---|---|
| Host tests | PASS in Run #7 |
| KVM runner preflight | PASS in Run #7 |
| Pinned source/SDK preparation | PASS in Run #7 |
| Guest builder/image identity | FAIL in Run #7; correction published |
| OpenIndiana A0 native dmake | NOT RUN |
| OpenIndiana A1 native dmake | NOT RUN |
| ELF/CTF, linker maps, OI .o/.d | NOT RUN |
| VM runtime, driver load/attach | NOT RUN |
| RUN013 / display / 2D / 3D / Mesa / video decode | NOT RUN |
| Physical CHUWI qualification | NOT TESTED |

The next step is to verify Run #8 log says BUILDER_VERSION 2.1.6 and the guest package inventory reports ONBld .23356 before treating guest identity as PASS. The project continues; no native build success is claimed here.
