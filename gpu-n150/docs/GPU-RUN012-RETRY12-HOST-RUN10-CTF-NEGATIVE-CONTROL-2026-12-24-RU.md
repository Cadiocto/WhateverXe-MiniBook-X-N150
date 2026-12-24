# GPU-RUN012 — Host-only Run #10: all 51 host tests pass; negative-control invocation mismatch fixed

Timestamp UTC: 2026-12-24T10:32:34Z
Branch: agent/oi-intel-n150-gpu
Branch HEAD before this report: 68bd2c29d045ca4d0bf582c1bb2346ccf46f27e6
Host-only Actions: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51565746840
Run: 51565746840; job: 159371837257; pushed SHA: e34ce48ce5100df43b745e5cc05ff647209c0bd5.

## Host qualification result

YAML parser, pinned DRM checkout, KVM guard controls, py_compile, bash syntax, readelf/objdump preflight all passed. All unit suites passed: 6 + 24 + 1 + 3 + 2 + 9 + 4 + 2 = 51/51.

Clean staging reached and exported A0 after common patch 0008 was applied before A0: tree 572a49a1f6603b0f3b3d0505800638da48401ef6; 1579 files; manifest SHA-256 46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1.

Run failed in the host CTF negative control before A1-specific source patches were applied. No OpenIndiana guest or native compilation started.

## Exact negative-control mismatch

The baseline source has empty BASENAME_CPPFLAG as intended. But native dmake invocation supplies DEPFLAGS=-MD -MF on the command line. The first host implementation omitted that command-line override in its baseline Make invocation, so it did not reproduce the exact failing GCC argv from RETRY-11.

Correction to stage_pair.py: both positive and negative GNU make calls now pass DEPFLAGS=-MD -MF on the make command line. The positive export gets BASENAME_CPPFLAG from the common patch; the baseline negative control stays without it. It additionally requires the negative argv to retain exactly one naked quoted drm_facade_ctf token and the same -MD/-MF <target>.d sequence, logs argv/return code/stderr, and requires GCC to fail with a missing-input diagnostic mentioning drm_facade_ctf.

Updated stage_pair SHA-256: 0f9ab0cc02ddd2fa7a1c305920812526bca6282b50bf560ef052c5bf1cae466b. This value is synchronized in a01_contracts.py, test_a01_contracts.py, ONE-SHOT template and RETRY-12 template.

Run #10 artifact ID 17759593570; size 74069 bytes; outer SHA-256 aa8ee90b067f89d9e7fe1f99963577afb5e401bd5d8e8b1b418b07a81271315f. Local downloaded ZIP SHA equals the GitHub artifact digest. It contains A0.sha256 and the full host suite logs.

## Next

Trigger one more no-VM host workflow run. Require the exact GCC positive argv/object/depfile smoke and exact negative missing-input reproduction, then continue A1-specific overlay, A1 export, old-root comparisons and full reverse proof. Native RETRY-12 request remains uncreated until full host PASS.

PCI Bus Master ownership/teardown remains unresolved P0. No load/attach/probe, DMA, GPU submit, display/KMS, 2D, 3D, VA-API or physical CHUWI test was done.
