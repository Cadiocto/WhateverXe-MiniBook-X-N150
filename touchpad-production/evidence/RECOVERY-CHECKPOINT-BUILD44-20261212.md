# Recovery checkpoint — Build #43 regression classification fix / Build #44

Date: 2026-12-12
Repository: Cadiocto/WhateverXe-MiniBook-X-N150
Branch: touchpad-standalone
Baseline HEAD: 248dc7ef072ef4da7dc517908c705869ac3d5c95

## Preserved Build #43 evidence

- Run: 48967397836
- Workflow: 444050016
- Event: push
- Commit: 248dc7ef072ef4da7dc517908c705869ac3d5c95
- Result: failure in host preflight; OpenIndiana skipped; nightly not started.
- Artifact: 16614460211
- Artifact SHA-256:
  cb24ab96945d0f5840a7bc38e6a620aa6c3a362f4358c5c00d00a45dbe1f2e53
- Artifact URL:
  https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48967397836/artifacts/16614460211

## Build #43 diagnosis

- 25/25 exact-target patches replayed successfully.
- 27 other host checks passed.
- Failing gates: 17b, 17c, 17d and 17e.
- The old status negative control returns Git dubious-ownership as expected.
- The old diff-stat negative control returns exit 129 with the diagnostic
  warning: Not a git repository. Use --no-index to compare two paths outside
  a working tree.
- The test rejected the diff diagnostic because it required dubious ownership
  for all three commands. The assertion cleanup child stopped before its
  intended injected assertion.
- The second-transition cleanup negative control and no-orphan check passed.

## Current production runner fix retained unchanged

The production runner remains the Build #43 version. Its three commands are
already target-qualified:
- git -C "$TARGET" status --short
- git -C "$TARGET" diff --stat
- git -C "$TARGET" diff --check

No safe.directory exception is added for the outer workspace. No wildcard,
recursive chown of production source, reclone, reset, or target deletion.
BUILDVERSION_EXEC='git describe --always --all --long --dirty' remains
unchanged and is evaluated after cd "$TARGET/usr/src" when nightly runs.

## Final regression correction

The ownership test now classifies old command rejections by command:
- status requires nonzero exit and dubious ownership;
- diff-stat and diff-check accept only nonzero plus one of
  dubious ownership, not a Git repository, or outside a working tree;
- unrelated nonzero failures are rejected.

Every old command records its label, exit code, matched category and exact
stderr line. The three fixed git -C "$TARGET" commands must succeed from the
same outer cwd. The test proves the outer repository and second unlisted
target remain untrusted and wildcard safe.directory remains absent.

Cleanup negative-control wrappers now require that each child first pass all
three old-command negative controls, all three fixed target commands, and the
outer/unlisted trust checks before the injected assertion/runtime failure is
accepted. They also require ownership restoration evidence, no PermissionError,
TEMPORARY_DIRECTORY_CLEANUP=PASS, absent temporary path, no false overall
regression PASS, and child nonzero exit.

Host preflight adds a standalone production-runner CWD/source contract command.
The existing three sequential normal runs, both cleanup negative controls,
and no-orphan check remain.

## Local validation context

A local Git command simulation using GIT_TEST_ASSUME_DIFFERENT_OWNER=1
reproduced the exact repository trust boundary without changing ownership of
any production path:
- old status: exit 128, dubious ownership;
- old diff-stat and diff-check: exit 129, not a Git repository;
- target-qualified HEAD/tree/shallow/status/diff and all three fixed commands:
  exit 0 from the outer cwd;
- outer repository and unlisted target remained rejected;
- only the exact target path appeared in safe.directory; no wildcard.

The execution sandbox itself is uid/gid 1000 and its noninteractive sudo
cannot perform chown (sudo reports that a password is required). Therefore
the authoritative real-ownership and cleanup matrix is the production
GitHub Actions host runner with its available sudo privilege; the next
production preflight executes that matrix before the OpenIndiana guest starts.

## Immutable production invariants

- PATCH 0001–0025 unchanged.
- PATCH 0025 SHA-256:
  5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345.
- Canonical manifest SHA-256:
  7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c.
- Kernel commit:
  c893fd03ad8b8be59f62b9f3a1573835ff5b1b67.
- Kernel tree:
  9d4100ed5e07833d4ccabb21341749c11dbfb6ee.
- Provider ABI V2, 40-byte legacy request ABI (alignment 8),
  I2C_RAW_REQ_MAX=4096, DW/LPSS request maximum 256, LPSS locking,
  firmware API, hardware identity, I2C 0x2C, HID register 0x20, and
  400 kHz bus speed remain unchanged.

## Build #44 release gate

The next commit is to be a normal single-parent fast-forward on
touchpad-standalone. Before pushing, verify the live branch head still equals
248dc7ef072ef4da7dc517908c705869ac3d5c95 and there is no active production
run. The push must create exactly one workflow 444050016 run with event
push, run number 44. If Build #44 fails, do not start Build #45.
The acceptance target is OpenIndiana VM startup, target-only guest Git
operations, exact-target integration, and actual illumos nightly launch.
No physical laptop installation is permitted.
