# Recovery checkpoint — Build #42 failure / Build #43 fix

Date: 2026-12-12
Repository: Cadiocto/WhateverXe-MiniBook-X-N150
Branch: touchpad-standalone
Baseline HEAD: 521b6694a5327ed8ff8c1c5a7e4581a3b6d3edc2
Baseline tree: 40478ada3350b78bbf001d33530d357edc66b64a

## Preserved Build #42 evidence

- Run: 48964253966
- Workflow: 444050016
- Event: push
- Commit: 521b6694a5327ed8ff8c1c5a7e4581a3b6d3edc2
- Result: failure, before nightly.
- Artifact: 16613021626
- Artifact SHA-256:
  d49e1d0af3fa0cf6651e7840c38218dbbf851b321884fb17200a390180652331
- Artifact download URL:
  https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48964253966/artifacts/16613021626

The complete artifact ZIP is preserved in the working files as
build42-evidence.zip. The workflow job log was also captured and reviewed.

## Verified Build #42 facts

- Host preflight: PASS; 31 commands, zero failures.
- Exact-target replay: 25/25 PASS.
- PATCH 0025 and canonical manifest SHA-256 both matched.
- OpenIndiana VM booted successfully.
- Guest package installation and Perl checks completed.
- Exact target safe.directory entry was present and wildcard was absent.
- Exact illumos HEAD/tree/shallow identity was validated.
- Guest source integration reached TP_IICHID_OBJECT_LIST=PASS (9).
- Guest UID/GID: 0:0.
- sshfs-mounted target checkout owner: 1001:1001.
- The first wrong-CWD command failed:
  git status --short > "$LOGDIR/target-changed-paths.txt"
- Exact diagnostic:
  fatal: detected dubious ownership in repository at
  '/home/runner/work/WhateverXe-MiniBook-X-N150/WhateverXe-MiniBook-X-N150'
- SSH exit status: 128.
- The next unqualified git diff --stat and git diff --check were not reached
  because the runner uses set -e.
- No nightly log or nightly exit code exists. No module verification or
  installer was produced.

## Root cause and correction scope

The production runner adds only the exact validated $TARGET to global
safe.directory. Identity checks already use git -C "$TARGET". Three later
commands accidentally used the inherited GitHub workspace cwd. They must be:

- git -C "$TARGET" status --short
- git -C "$TARGET" diff --stat
- git -C "$TARGET" diff --check

No exception for the outer workspace is permitted. No wildcard, broad Git
trust, recursive chown, reclone, reset, or checkout mutation is permitted.

The BUILDVERSION_EXEC='git describe --always --all --long --dirty' command
is intentionally retained. The runner explicitly changes directory to
$TARGET/usr/src before creating the nightly environment and invoking nightly,
so the build-version command executes within the pinned illumos tree.
The regression verifies this ordering and audits every Git invocation in
the production runner.

## Regression design

The ownership regression creates three disposable repositories:
1. a foreign-owned outer workspace,
2. a separate foreign-owned approved target,
3. a second foreign-owned unapproved target.

It adds only the target's exact path to safe.directory. The three old
unqualified status/diff operations are negative controls and must be rejected
from the outer cwd. The exact git -C "$TARGET" equivalents must succeed
from the same cwd. The outer repository and unlisted target must remain
rejected. All disposable repository trees are restored to the original
effective UID/GID in a finally block before TemporaryDirectory cleanup.
The previous assertion-failure and second-transition-failure cleanup controls
remain enabled.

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
- Provider ABI V2, LPSS locking, DesignWare, firmware API, hardware
  identity, I2C 0x2C, HID register 0x20, and 400 kHz speed unchanged.

## Next release gate

Publish one normal fast-forward commit on touchpad-standalone after checking
the remote HEAD and confirming no active production workflow. Exactly one
push-triggered Build #43 (workflow 444050016) is allowed. Do not start Build
#44 automatically if Build #43 fails. The next acceptance target is to pass
the second Git ownership boundary and reach the actual illumos nightly.
