# GPU-RUN012 — Host-only Run #11: negative GCC host PIE precondition fixed

Timestamp UTC: 2026-12-24T10:35:31Z
Branch: agent/oi-intel-n150-gpu
Branch HEAD before this report: 73f3278b9b30efd2afa3d2b402af01973871a42c
Host-only Actions: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51566475548
Run: 51566475548; job 159374246477; pushed SHA c7ed0036230b3fadd853ec92e6cfabd10dea5e79.

## PASS results

- Workflow YAML parser: PASS.
- Host controls: 6/6 PASS.
- A01 contracts: 24/24 PASS.
- Partial collection: 1/1 PASS.
- Link capture: 3/3 PASS.
- Rust trace: 2/2 PASS.
- Object/dep pairing: 9/9 PASS.
- Independent object/dep inspector: 4/4 PASS.
- Seal tests: 2/2 PASS.
Total: 51/51 PASS.
- A0 clean export: tree 572a49a1f6603b0f3b3d0505800638da48401ef6; 1579 files; manifest SHA-256 46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1.

## Exact failure

The baseline negative control correctly generated the native-equivalent command arguments: naked token \"drm_facade_ctf\", -MD -MF <negative/drm_facade_ctf.d>, -c probe.c, -o drm_facade_ctf.o, no KBUILD_BASENAME macro. GCC returned 1 but stderr was only: `cc1: error: code model kernel does not support PIC mode`. This was a host GCC PIE compatibility failure and occurred before the intended missing-input diagnostic. The run did not proceed to A1 source patch replay.

## Correction

Positive host GCC smoke already appended -fno-pie to accommodate Ubuntu runner's default PIE while using kernel code model. The negative control now uses the same host-only -fno-pie compatibility flag. It preserves the native-equivalent negative argv separately and records both native argv and host argv in receipt/log. The native-equivalent argv remains unchanged; the shim is explicitly labelled and is not part of OpenIndiana build args.

New stage_pair SHA-256: b79c412397a27ad6335b4cf6295b54cdae981d7a63fe49dda462662be48ac262. Synced across a01_contracts.py, host regression test, ONE-SHOT template and RETRY-12 template.

Artifact ID 17759601919, size 74546 bytes, outer SHA-256 6fac1f60ea1611919a0da900cd1eb987f6484a1e4041b40077296ed076ae1c3d; downloaded ZIP SHA matched GitHub digest.

## Next

Run one additional host-only no-VM qualification. Require negative GCC to pass cc1 setup with -fno-pie, then fail specifically on missing naked drm_facade_ctf; require positive host compile and depfile, A1 replay/manifest and full reverse proof. No RETRY-12 request commit/native guest until full PASS.

PCI Bus Master ownership/teardown remains P0. No load/attach/probe, DMA, GPU submit, display/KMS, 2D, 3D, VA-API or physical CHUWI test was done.
