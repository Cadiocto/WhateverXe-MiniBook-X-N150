# GPU-RUN012 · Full-checkout link12 CLI blocker and recovery requirements

**Date:** 21 December 2026  
**Status:** BLOCKED / NOT EXECUTED  
**Regression replay:** PASS (attempt 6)  
**Published:** HOLD

## What is already verified

The original immutable K02/J02 Actions evidence archives are present locally and were reverified from their original artifact IDs. No archive was repacked or reconstructed.

| Stage | Artifact ID | Size | SHA-256 | ZIP CRC | Internal entries |
|---|---:|---:|---|---|---:|
| K02 | 17350637484 | 3,129,012 bytes | 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c | PASS | 549/549 |
| J02 | 17354691728 | 937,967 bytes | 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce | PASS | 145/145 |

Each archive also passed exact ZIP file inventory, duplicate path check, member path traversal check and internal SHA-256 validation.

## Why the exact CLI did not run

The CLI contract is:

```sh
python3 -B gpu-n150/run012/link12.py <K02-evidence-dir> <J02-evidence-dir>
```

The execution container currently contains the verified handoff and original archives, but no complete repository working tree or .git checkout. git ls-remote https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150.git refs/heads/agent/oi-intel-n150-gpu was attempted and failed because this runtime cannot resolve github.com. The GitHub content connector can read UTF-8 files but does not materialize a byte-complete repository archive into the execution container. Therefore the exact source tree and all actual imports required by desktop12.py cannot be run as the current checkout here.

The existing GPU workflow does not offer a host-only full CLI stage. Its workflow file is outside the authorized changed-path set (.github/workflows/** is not allowed), and the current workflow permission is contents:read, not actions:read. Adding a new workflow or granting artifact-read permissions would exceed the current Team Lead scope. Re-running R12-REPLAY is unnecessary and expressly not justified: its regression suite already passed, and its guest transfer was prepared before these archives were restored.

**No CLI was executed. No exit code or byte-comparison result exists.** The previous helper-only replay remains a narrow partial result and is not promoted.

## Exact future execution gate

In an authorized complete checkout at the current branch HEAD:
1. Capture exact git rev-parse HEAD, clean status, Python version and CLI command.
2. Reverify K02/J02 expected size and outer SHA-256, CRC, unique inventory, safe paths and every internal manifest entry.
3. Extract each archive into a fresh temporary directory without overlaying the worktree.
4. Execute the exact command above and capture complete stdout/stderr/exit code.
5. Hash stdout and compare the bytes with gpu-n150/evidence/run012/link-J02.json.
6. Require exit 0 and byte-for-byte equality to mark full CLI PASS. Record the actual link records, preserving RELRO FAIL unless independent source-backed evidence proves otherwise.

Until those conditions are met: link12-full-cli=BLOCKED / NOT EXECUTED, not PASS.
