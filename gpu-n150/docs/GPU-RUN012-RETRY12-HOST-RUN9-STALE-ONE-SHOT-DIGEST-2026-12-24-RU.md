# GPU-RUN012 — Host-only Run #9: YAML passes, contract test found stale ONE-SHOT digest

Timestamp UTC: 2026-12-24T10:28:24Z
Branch: agent/oi-intel-n150-gpu
Branch HEAD before this report: fa5ed610152a2fc7868a6bc56fb1f01d6fb515d3
Host-only Actions run: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51565419171
Run ID: 51565419171; job ID: 159370710209; pushed SHA: b74d8fb8010b76d99d34288065636ac94f77c549.

## Result

The host-only run completed FAILURE. This time GitHub parsed the workflow and created a real runner job. Steps 1–3 succeeded; the YAML parser preflight passed; step 5 ran host tests and stopped at the A01 contract suite. No native VM or OpenIndiana guest was configured.

- Host KVM guard suite: 6/6 PASS.
- A01 contracts: 24 tests, 23 PASS, 1 FAIL.
- Failure: test_template_has_exact_reviewed_pins_but_no_launch_approval asserted that the base ONE-SHOT template stage_pair_sha256 equal the updated contract. Template still contained old b01c5704... while contract required 8a2a1569....
- Because workflow uses set -e, subsequent host suites, stage_pair clean checkout/replay, CTF generator test, py_compile and bash -n did not run.

## Evidence integrity

Artifact ID 17759393217; 1791 bytes; GitHub digest sha256:d2b4ad5cd7bb6728c4c51b2d869221f9049f71d2cd11bc5ee6886df3ba01ea99. Downloaded ZIP SHA-256 matches. It contains only host-control-tests.log and a01-contract-tests.log; neither a stage_pair INPUTS receipt nor native artifacts exist.

## Corrective action

Updated gpu-n150/ci/request-templates/RUN012-A0-A1-ONE-SHOT.json to stage_pair_sha256 8a2a1569c71c8ae36585ef1169fbbb434f64e4fa8ef0aa026841dbbe4ed1c053. The file is a template, not a request, so no immutable request has been modified. Current base template and a01_contracts.py digests were read back equal.

## Next

Run one more host-only no-VM qualification. It must complete all host tests, py_compile, shell syntax and clean pinned source-pair staging with positive/negative CTF generated flag/argv evidence, A0 manifest/tree, unchanged A1 manifest/tree and reverse proof. Only after full PASS may RETRY-12 immutable request be created.

PCI Bus Master ownership/teardown remains P0. No load/attach/probe, DMA, GPU submit, display/KMS, 2D, 3D, VA-API or physical CHUWI test was done.
