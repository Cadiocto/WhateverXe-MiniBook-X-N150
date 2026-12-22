# GPU-RUN012 · Full-checkout link12 CLI blocker and recovery requirements

> **Уточнение 23.12.2026.** [Проверка исходных архивов и полного checkout](../evidence/run012/expert-baseline-recheck.txt) заменяет прежние статусы ниже. C07 PASS для полного RUN011, включая проверку records11. C08 BLOCKED только в части сквозной квалификации RUN012. Восстановлены входы RUN011, совпали данные consumer, DERIVED и отчёт ABI. C12 PASS для CLI R12-K02/J02 из полного checkout fdf2e00e. C13 FAIL. C15 имеет [сверку исторических экспортов и релокаций](../evidence/run012/adln-elf-baseline.txt), текущие runtime ABI и private layouts UNVERIFIED. [Текущий журнал](../../GPU-STATE.md).

## Историческая запись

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


## Re-attempt · GitHub REST exact-tree fallback · 21.12.2026

The prior DNS failure was not treated as the end of source acquisition. GitHub REST was exercised against the exact branch parent HEAD:

- Repository ref: agent/oi-intel-n150-gpu
- Commit: 7c105285ea1e6939d083ee3bbc6ebaa0ef37ea88
- Tree: 2611afdd07f149690ccf0466021f957e43bb098c
- Recursive tree: 1,378 entries, truncated=false.
- Exact source blobs were individually retrieved by immutable Git blob ID. The 16-file Python import closure totals 105,379 bytes:

| Path | Git blob | Bytes |
|---|---|---:|
| gpu-n150/run012/link12.py | 0c284d8643ad312fa038fdbb1b1b7f1e93a9c350 | 4442 |
| gpu-n150/run012/desktop12.py | 88779c41d337da431d4f86da334955cefd3afe7c | 15220 |
| gpu-n150/run011/git11.py | decd6cd82d6b2806484af2191981aae320a8dd5b | 9554 |
| gpu-n150/run011/desk_trial11.py | 3062f9a57261e269db840a611da9e51aba28a415 | 20410 |
| gpu-n150/run011/inputs11.py | 7589d51adfe22b338a227a5d4309fd82c7ffccaf | 1073 |
| gpu-n150/run011/xinputs11.py | 15a231a58c689203e051d41cc2c13cfecd8f013f | 4929 |
| gpu-n150/run010/inputs10.py | aa4f83dcd6c8354affbcdd95931adf78937041c9 | 2670 |
| gpu-n150/run011/input11.py | f4e317ccc22feb1f35907beda43e5dc7015a777b | 1103 |
| gpu-n150/run011/client11.py | d0be8f67f3ce0424cc3553265612e6a8f576a514 | 3684 |
| gpu-n150/run011/handoff11.py | 726f437094a479f659876ccc0e9b5f0f7d7d389a | 6725 |
| gpu-n150/run011/ips11.py | 0f67c9d541bc5d98a01b833192cc23c1927e6757 | 11260 |
| gpu-n150/run011/desktop11.py | 17feae8dd28a697ef77a07f8bc07cba9875b8913 | 8163 |
| gpu-n150/run011/sources11.py | 665fe0550630c26dfa90d4b8c14d742b003269fb | 6202 |
| gpu-n150/run008/inputs.py | 5f4144cf5d34030989bbf3a700d523b18536b956 | 3663 |
| gpu-n150/run007/focus_stage.py | 47893675fac4debf70ca17fd62eb937bebca98f7 | 2344 |
| gpu-n150/run007/stage.py | 0aee7052268986d44aba5c8f4f814676ab72e0f6 | 3937 |

Six required data/expected-output blobs were also identified in the same tree:

| Path | Git blob |
|---|---|
| gpu-n150/evidence/run011/owner.json | de1dc9b39ee1722cf77f452a1b037039ed2da18d |
| gpu-n150/run011/desktop-fmri.json | 4af940aa4513b55e63a5d906fcc4e8412a1ae3f1 |
| gpu-n150/run008/deps.json | b9c73f45cdbd88aa510731b899151daeaceba14a |
| gpu-n150/run006/stack-pins.json | 7e1d21e0b406af6f75bc1aaf02d397fa3736c5ba |
| gpu-n150/evidence/run011/N02-native.json | 379015a7499f8b0608376129ebc1df7c5df044da |
| gpu-n150/evidence/run012/link-J02.json | fa5b0869ed932e6325f58fc5b9cda357a22aed42 |

The N02 evidence input gpu-n150/evidence/run011/N02-native.json is 103,899 bytes and contains the 65-path system dependency inventory. The expected committed output gpu-n150/evidence/run012/link-J02.json is blob fa5b0869ed932e6325f58fc5b9cda357a22aed42, 4,958 bytes, SHA-256 2ab7c40545161085d555a44eea551002df43db3166e5edeb834f6fa26d3a5af5.

### Materialization / execution result

The REST API read route succeeded, but the bytes could not be materialized into the execution container:

- Container is at /, Python 3.13.5, Linux x86_64; no project Git worktree or .git checkout exists.
- git ls-remote https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150.git refs/heads/agent/oi-intel-n150-gpu returned exit 128: fatal: unable to access ... Could not resolve host: github.com.
- getent ahostsv4 raw.githubusercontent.com returned exit 2 with no resolver records.
- GitHub connector can return text/blob contents, but provides no clone/export/local-file materialization or remote code-execution surface in this session. No connector response was treated as a local checkout.
- A host-only Actions stage or expanded permissions would require .github/workflows/** changes, explicitly outside the allowed write scope. No workflow was edited and no Actions run was dispatched.

Outcome: source identities and import closure established; local execution snapshot NOT MATERIALIZED. The exact CLI was not launched. No exit code, stdout, stderr, output hash from a CLI execution, generated record set or byte comparison exists. The earlier helper-only replay remains a narrow helper result and is not promoted.

Status remains link12-full-cli=BLOCKED / NOT EXECUTED. Required recovery is either a real clean checkout at the exact current branch HEAD in an execution host, or a supported GitHub REST blob-to-filesystem transfer mechanism followed by full closure hash validation. Then run the exact command in this document's opening section against the two original extracted evidence directories. Keep RELRO FAIL unchanged.


## Continuation update — 2026-12-21: full CLI was invoked

The previous "NOT EXECUTED" description is historical and is superseded by this executed attempt; the gate itself remains BLOCKED.

Exact command:

```sh
python3 -B gpu-n150/run012/link12.py \
    /tmp/gpu-run012-link12/R12-K02-evidence \
    /tmp/gpu-run012-link12/R12-J02-evidence
```

Environment: Linux x86_64, Python 3.13.5. Source baseline: `e26fd0e6e7d96b82b9e7d2fd641d4816a20a430e`, tree `b25fbf313033020893caf1cbbbc898ec27ebc700`.

The exact 16-file Python import closure was reacquired from the GitHub tree; each local file was checked against its Git blob identity and SHA-256. `python3 -B -m py_compile` over the 16 files exited 0. This verifies syntax only, not CLI functionality.

The full CLI exited **1** before evidence processing or output generation. Import chain:

`link12.py → desktop12.py → desk_trial11.py → ips11.py → sources11.py`.

First failure:
`FileNotFoundError: /tmp/oi-link12-source/gpu-n150/evidence/run011/owner.json`.

Exact missing data dependencies in the isolated materialized source root:

| Path | Git blob | Size |
|---|---|---:|
| `gpu-n150/evidence/run011/owner.json` | `de1dc9b39ee1722cf77f452a1b037039ed2da18d` | 572 |
| `gpu-n150/run011/desktop-fmri.json` | `4af940aa4513b55e63a5d906fcc4e8412a1ae3f1` | 6,178 |
| `gpu-n150/run008/deps.json` | `b9c73f45cdbd88aa510731b899151daeaceba14a` | 4,717 |
| `gpu-n150/run006/stack-pins.json` | `7e1d21e0b406af6f75bc1aaf02d397fa3736c5ba` | 6,811 |
| `gpu-n150/evidence/run011/N02-native.json` | `379015a7499f8b0608376129ebc1df7c5df044da` | 103,899 |

Actual stderr: 1,525 bytes, SHA-256 `0ec45bf890ce38c7850098ae944238e8ae1a09e4093b063aaf65182f3eed23a4`; captured at `evidence/run012/c12-full-cli.stderr.txt`. Stdout was empty (SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`). Execution record: `evidence/run012/c12-full-cli-execution.json`.

Expected output remains `evidence/run012/link-J02.json`, 4,958 bytes, SHA-256 `2ab7c40545161085d555a44eea551002df43db3166e5edeb834f6fa26d3a5af5`, Git blob `fa5b0869ed932e6325f58fc5b9cda357a22aed42`. Generated output was not reached; byte comparison was not performed. No expected output was changed.

**C12 status: BLOCKED — full CLI attempted, import/data closure incomplete.** No source-code defect is demonstrated. Next: acquire and verify all five exact data blobs, then repeat only this CLI. Do not use stubs, monkeypatches, test doubles or reconstructed JSON.
