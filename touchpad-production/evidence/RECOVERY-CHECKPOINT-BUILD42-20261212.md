# Recovery checkpoint — prepare Build #42

Date: 2026-12-12
Repository: Cadiocto/WhateverXe-MiniBook-X-N150
Branch: touchpad-standalone
Baseline HEAD: 8da04afd4b33c98ced14be13ea35c35d31bc0816
Baseline tree: 70ca4e59cd414d15e39bb8ed4d276c060123bd34

## Preserved production evidence

- Build #40: run 48950097948, commit a6bde5657b91f10a3a0ef8880a79fdbd0cf74bb2.
  Artifact 16607225959; SHA-256
  5c8ae28b422ce84e5c0b4e80e0927068bccac9a76611dea66851de159f9580a9.
- Build #41: run 48954349650, commit 8da04afd4b33c98ced14be13ea35c35d31bc0816.
  Artifact 16607689865; SHA-256
  c3489e9ffd01eeff4a1b02a52ec73a78c8f61e08863a0a4cbe2889bd777da960.
- Both artifact ZIPs were downloaded and their SHA-256 values independently
  rechecked in the working session.
- Build #41 functional ownership assertions passed, but its process exited 1
  because TemporaryDirectory cleanup hit PermissionError on foreign-owned
  fixture files. OpenIndiana build was skipped; no nightly result exists.

## Invariants preserved

- Production safe.directory remains exact-path-only; no wildcard, recursive
  chown of the production illumos checkout, reclone, or reset.
- PATCH 0001–0025 are untouched. PATCH 0025 SHA-256:
  5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345.
- Canonical patch manifest SHA-256:
  7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c.
- Immutable illumos target commit:
  c893fd03ad8b8be59f62b9f3a1573835ff5b1b67.
- Immutable illumos target tree:
  9d4100ed5e07833d4ccabb21341749c11dbfb6ee.

## Scope of this correction

Only the Git safe-directory ownership regression, its host-preflight command
list, the README status/coverage description, and this checkpoint are changed.
The regression captures the original effective UID/GID, restores every
disposable repository tree in a finally block before TemporaryDirectory exits,
and verifies that the temp path is absent before reporting overall PASS.
The host preflight runs the normal test three times, two independent cleanup
negative controls, and an orphan-directory check. No driver implementation,
patch, firmware, ABI, hardware identity or kernel pin is changed.

Build #42 must be a single push-triggered run of workflow 444050016. The
production job's host preflight must pass before the OpenIndiana VM starts.
