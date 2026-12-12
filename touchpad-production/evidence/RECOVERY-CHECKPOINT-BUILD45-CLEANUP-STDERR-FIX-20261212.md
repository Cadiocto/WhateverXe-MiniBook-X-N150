# Recovery checkpoint — Build #45 cleanup stderr false-positive fix

Date: 2026-12-12
Repository: Cadiocto/WhateverXe-MiniBook-X-N150
Branch: touchpad-standalone
Pre-push remote HEAD: 5d90185fcc2b5711f07975b91c9614e455b59c71

## Build #44 preserved evidence

- Run ID: 48970446815; workflow ID: 444050016; event: push.
- Result: HOST_PREFLIGHT=FAIL, one failed check; OpenIndiana skipped; nightly not started.
- Artifact ID: 16614869003.
- Artifact SHA-256: 6177b5def265ea048430d11ee7935db912b399100d9eef823be8b9bb96fa2b11.
- Preserved archive: build44-evidence.zip.

## Root cause and minimal correction

The parent cleanup wrapper printed the child's stderr between stable
CHILD_STDERR_BEGIN / CHILD_STDERR_END delimiters. After that section, when
its own predicate failed, the parent emitted an AssertionError whose
diagnostic text included the word PermissionError. Searching all of p.stderr
therefore matched the parent's own message.

The corrected predicate extracts only the child stderr section with the
label-specific delimiters. It then:
- requires the child's final non-empty traceback line to equal the exact
  expected exception string (the injected AssertionError or RuntimeError);
- rejects a genuine child exception matching ^PermissionError\s*: within
  that extracted child section only;
- requires child exit code exactly 1 and preserves the existing cleanup,
  ownership-restoration, temporary-path, marker, and no-false-PASS checks.

The ownership restoration finally block, chown_tree(), repository fixture
lifecycle, and temporary-directory cleanup were not modified.

The preceding prepared test correction is retained in the same atomic tree:
the partial second-transition negative control verifies that the first
ownership transition occurred and uses its own reachable marker set, rather
than requiring Git checks that cannot run before the injected failure.

## Preserved production invariants

- Production runner SHA-1 blob: 42457c5b23a6610584eaef263214e5b7f37569e0.
- The three target-qualified git -C "$TARGET" commands and exact-path-only
  safe.directory trust remain unchanged.
- PATCH 0001–0025, PATCH 0025 SHA-256, canonical manifest SHA-256, Provider
  ABI V2, I2C limits, firmware API, hardware identity and pinned kernel/tree
  remain unchanged.

## Pre-push verification

- Build #44 artifact stderr was parsed using the same delimiter-scoped
  exception rules: the assertion control ended with its exact injected
  AssertionError; the second-transition control ended with its exact
  injected RuntimeError; neither child section contained a PermissionError
  exception.
- A synthetic child traceback containing a genuine PermissionError was
  detected by the exception-only matcher.
- The parent diagnostic's PermissionError text was outside the child delimiters
  and did not contaminate the child check.
- Full corrected ownership matrix, full host preflight, exact-target patch
  replay, VM startup, nightly, ELF/CTF checks and package verification are
  delegated to the single push-triggered Build #45. No result is claimed yet.

## Build #45 status

Not yet pushed at checkpoint creation. No Build #45 run ID is assigned yet.
Physical laptop installation and hardware acceptance remain NOT RUN.
