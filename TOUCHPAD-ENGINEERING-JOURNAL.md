# CHUWI Touchpad Engineering Journal

Append-only engineering record for the native CHUWI MiniBook X N150 touchpad driver on OpenIndiana Hipster 2026.10.

## RUN index

| RUN | run_id | attempt | commit | result | failed stage | incident | fix | next |
|---|---:|---:|---|---|---|---|---|---|
| 2 | 47212665221 | 1 | 1b418fd4ff3de38c5cc821224da6f754fd9d4b2d | FAILURE | target source checkout preflight | INC-002 | FIX-002 | RUN 3 |

## INC-002 — RUN #2 selected the wrong illumos checkout

- Timestamp: 2026-12-04 00:11 Europe/Helsinki (2026-12-03 22:11 UTC review time).
- Status: CONFIRMED from GitHub Actions job log.
- Workflow run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47212665221
- Run ID: 47212665221; run number: 2; attempt: 1.
- Branch: touchpad-standalone.
- Commit: 1b418fd4ff3de38c5cc821224da6f754fd9d4b2d.
- Job: build-touchpad-diagnostic; job ID 144633894343; conclusion FAILURE.
- Steps: checkout SUCCESS; create log directory SUCCESS; OpenIndiana VM step FAILURE; artifact upload SUCCESS as a step but warned no files found. GitHub artifact list is empty.
- Exact failure: immediately after cloning illumos-gate, workflow executed `test "$(git rev-parse HEAD)" = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"`. Actual cloned HEAD was `4a9390ddf8d29a0f419988ae5294dacd754b4460`; test exited 1. The subsequent `git checkout --detach c893fd...` was never reached.
- Root cause: workflow validated the default branch HEAD before checking out the required immutable target commit. A normal clone resolves current upstream HEAD, not the laptop's pinned revision.
- Consequence: target commit/tree identity was NOT established in this run; patch application, nightly, native C compile, linking, ELF inspection and module creation were NOT RUN. This is not a compiler failure.
- No build artifact was uploaded; the upload step reported no files. The job log itself is the evidence.
- Historical reference commit 098e958... remains prohibited. Required target remains commit c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 and tree 9d4100ed5e07833d4ccabb21341749c11dbfb6ee.

## FIX-002 — checkout target before validating identity

- Addresses: INC-002.
- Change: move `git checkout --detach c893fd...` before both HEAD and tree assertions. Add a workflow concurrency group `touchpad-standalone-openindiana` with `cancel-in-progress: false`.
- Reason: validate the actual detached target checkout, not the default branch commit returned by clone. Concurrency prevents a newer run from cancelling the active run; the controller still checks queue state before any new push.
- Regression evidence: the prior run is a negative control: clone produced 4a9390d... and the old pre-check correctly failed. The revised ordering makes the checkout command precede the identity assertions. A full guest rerun is required to prove this in the target environment.
- Tests: workflow text replacement anchored to exact live blob SHA; remote blob fetched back and compared byte-for-byte. Full YAML parser/actionlint and OpenIndiana guest validation are NOT RUN in this automation pass.
- Commit: pending at journal creation.
- Next: exactly one push-triggered RUN 3 after this combined workflow+journal commit. Do not start another run until RUN 3 is terminal and analyzed.
