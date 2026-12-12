# Recovery checkpoint — Build #44 host-preflight failure

Date: 2026-12-12
Repository: Cadiocto/WhateverXe-MiniBook-X-N150
Branch: touchpad-standalone
Remote HEAD: 5d90185fcc2b5711f07975b91c9614e455b59c71

## Build #44 evidence

- Run ID: 48970446815
- Run number: 44
- Workflow ID: 444050016
- Event: push
- Commit: 5d90185fcc2b5711f07975b91c9614e455b59c71
- Result: failure in host preflight; OpenIndiana skipped; nightly not started.
- Artifact ID: 16614869003
- Artifact SHA-256:
  6177b5def265ea048430d11ee7935db912b399100d9eef823be8b9bb96fa2b11
- Artifact URL:
  https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48970446815/artifacts/16614869003

The complete artifact ZIP is preserved in the working files as
build44-evidence.zip.

## Build #44 preflight result

- PATCH 0025 SHA and canonical manifest SHA matched.
- Exact target commit/tree matched and was not shallow.
- All 25 canonical patches replayed successfully.
- All 32 host-preflight commands except 17f exited 0.
- Three consecutive normal ownership regressions passed.
- Assertion cleanup negative control passed and reached the intentional
  AssertionError after all Git boundary checks.
- No-orphan temp directory check passed.
- Production runner CWD contract passed.
- The only red gate was
  17f-git-safe-directory-second-transition-cleanup-negative-control.
- OpenIndiana VM was skipped. No nightly log, modules or installer exist.

## Exact 17f defect

The test deliberately raises
RuntimeError: INTENTIONAL_SECOND_OWNERSHIP_TRANSITION_FAILURE
after changing ownership of the first disposable repository and before
changing ownership of the second. Its finally block restores ownership of all
three repositories and TemporaryDirectory removes the fixture tree.
Build #44 artifact stdout shows AFTER_RESTORATION checks over the full trees
for all three repositories and TEMPORARY_DIRECTORY_CLEANUP=PASS. The child
exited 1 for the deliberate RuntimeError and had no PermissionError.

The parent wrapper incorrectly reused assertion-cleanup requirements, which
expected the Git status/diff controls to run. Those controls are intentionally
not reached in the partial-second-transition negative control. Therefore
17f returned 1 even though the intended RuntimeError and cleanup occurred.

## Correction prepared but not published

- Ownership evidence lines now include each repository's name.
- The second-transition test checks the first repository's owner after the
  partial transition before intentionally raising the RuntimeError.
- Cleanup wrapper accepts a distinct marker set per control:
  - assertion control requires all three old Git rejections, all three fixed
    target-qualified Git successes, and strict outer/unlisted trust checks;
  - second-transition control requires the partial-transition ownership
    marker and restoration evidence for all three repository trees, without
    incorrectly requiring Git operations.
- Both controls require exact child exit 1, expected exception in stderr,
  ownership restoration markers for all three trees, TEMPORARY_DIRECTORY_CLEANUP=PASS,
  removed temporary path, no PermissionError, and no false overall regression
  PASS in the child.
- Production runner remains unchanged from Build #43/#44.
- PATCH 0001–0025, Provider ABI V2, firmware API and pinned kernel unchanged.

## Release status

Build #44 has completed and failed; its single push-triggered run is preserved.
No Build #45 was started. Do not push this pending correction until the owner
authorizes a new production run; a push to this branch triggers workflow
444050016 automatically.
