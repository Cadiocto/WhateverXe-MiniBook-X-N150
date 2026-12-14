# Interim preservation checkpoint — 2026-12-14

## Scope and honesty statement

This checkpoint preserves the **verifiable current state** after the PATCH27 qualification work. It does not claim that a PATCH28 or a STOP/recovery fix exists. A preceding chat message stated that a 58-assertion recovery harness had passed, but no PATCH28 source, harness, runner, stdout/stderr, exit code, local Git worktree, or corresponding GitHub Actions run could be found in the accessible runtime or GitHub tree when this checkpoint was made. That statement is therefore **unverified** and must not be used as evidence.

No production build was started. No production branch was modified.

## Git identity and isolation

- Production branch: `touchpad-standalone`
- Production HEAD: `f96dc9d6d07e3ae9179e0b173fa867bfd6efbca8`
- Production tree: `3348ff0bcc380dffa41140f90c7813f8db703c6d`
- Preserved original checkpoint branch: `checkpoint/fifo-rxflr-fix-build65`
- Original checkpoint commit: `cb24c37fe7e7be5e52211fc31be3ee2dde35abf6`
- Original checkpoint tree: `8d9088f1a987e068fec410b18aad7c0d786f5b34`
- Candidate branch: `agent/rxflr-stop-qualification-build65`
- Candidate HEAD: `9fcc1fadb172b82a9ff22f959a25daf34a69a270`
- Candidate tree: `5c286c48d9728768573592b51d5ee88dcbad8a40`

The candidate branch is seven commits ahead of production and zero behind. The compare against production shows only the PATCH27 checkpoint material and the isolated qualification workflow:

- `.github/workflows/qualify-touchpad-candidate.yml`
- `touchpad-checkpoint/README.md`
- `touchpad-checkpoint/SHA256SUMS.txt`
- `touchpad-checkpoint/logs/dw-fifo-race.stdout`
- `touchpad-checkpoint/logs/exact-target-replay-summary.txt`
- `touchpad-checkpoint/logs/preflight-summary.txt`
- `touchpad-checkpoint/logs/source-identity.txt`
- `touchpad-checkpoint/patches-candidate/0027-designware-rxflr-snapshot-accounting.patch`
- `touchpad-checkpoint/report.md`
- `touchpad-checkpoint/tests/dw-harness-fifo-race.c`
- `touchpad-checkpoint/tests/test-dw-i2c-fifo-race.py`

No P28 or recovery harness path exists in the candidate's recursive Git tree (818 entries; tree not truncated). A filesystem search under the available runtime locations found no Git `.git` worktree and no files named for PATCH28, STOP recovery, or a recovery harness. Consequently, a local staged/unstaged/untracked inventory cannot be produced: there is no accessible local Git worktree to inspect. The remote committed state is recorded above.

## GitHub Actions status

### Production workflow

- Workflow ID: `444050016`
- Latest production run: `49132340651`
- Result: `completed / success`
- Commit: `f96dc9d6d07e3ae9179e0b173fa867bfd6efbca8`
- Build #65 artifact ID: `16687182812`
- Artifact digest: `sha256:ec6f26d542ff3265f78d3c94618cf2045d4da11918d6416cd2712fea5d91d072`

No production run is queued, waiting, or in progress. This is the old Build #65 artifact, built before PATCH27/PATCH28 integration.

### Isolated candidate qualification workflow

- Workflow: `.github/workflows/qualify-touchpad-candidate.yml`
- Latest candidate run: `49170188558` (run #6)
- Result: `completed / success`
- Commit: `9fcc1fadb172b82a9ff22f959a25daf34a69a270`
- Artifact ID: `16699488585`
- Artifact size: `219162` bytes
- Artifact digest: `sha256:9af0c1f1dc5512d9c8a27a3690f32e0ad491b0d2590dea873a319afbfdb9af70`

There are no active candidate runs. Run #6 qualifies PATCH27 only. It does **not** contain a STOP/recovery test step, a PATCH28 step, a complete P1–P27 canonical replay, or an OpenIndiana guest build.

The first three candidate qualification attempts failed because of test-workflow validation-script defects, not a source regression:
1. Run #1 compared the entire patched-tree `git diff --name-only` to a one-file PATCH27 expectation; the P1–P26 baseline changes were also present.
2. Run #2 compared tab-delimited `git apply --numstat` output with a space-delimited expected string.
3. Run #3 generated literal backslash-t text in the expected string instead of actual tab delimiters.

The comparison was then changed to parse the tab-delimited fields. Runs #4, #5, and #6 completed successfully. All failed-run artifacts and successful-run artifacts are retained in the handoff ZIP.

## PATCH27 — saved candidate, not canonical production patch

- File: `touchpad-checkpoint/patches-candidate/0027-designware-rxflr-snapshot-accounting.patch`
- SHA-256: `4a51288d3b034e62dafe6e911f1d68a88ecb37dee1b4483f5d61081fbb5395fd`
- Changed target file: `usr/src/uts/intel/intel_lpss_i2c/dw_i2c_exec.c`
- Diff size: 7 insertions / 7 deletions.
- `dw_i2c_plan.c`, ABI, provider API, P25/P26, hardware IDs, firmware API, and pinned kernel identity remain unchanged.

The exact diff replaces the second RXFLR MMIO read after the earlier RXFLR snapshot has already been accounted and drained with `rx_level = 0`. Late-arriving data remains pending until the next polling iteration obtains a new first snapshot; planner FIFO validation remains enabled.

### Qualification evidence for PATCH27

The successful run #6 shows:
- Full P1–P26 baseline preflight: 33 commands; 0 failed commands.
- Exact pinned source commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`.
- Exact pinned source tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- Source checkout was not shallow.
- P1–P26 patch replay passed.
- Captured pre-fix race was reproduced: 69 commands submitted, TXFLR 62, RXFLR 1, three bytes accounted/drained and one late byte visible; inferred `read_pending=64`, so the second snapshot would produce 65 against depth 64. The captured failure was `DW_I2C_PLAN_FIFO_STATE_INVALID`.
- Candidate 686-byte transfer passed: 688 DATA_CMD entries, 686/686 bytes received/drained, one repeated START, one final STOP observed after execution, no FIFO overflow/underflow; command-stream hash `85a2a56814cff4a0`.
- Boundary reads passed: 30, 255, 256, 257, 686, and 4096 bytes; command counts 32, 257, 258, 259, 688, and 4098; poll counts 7, 36, 36, 36, 89, and 516. The captured inter-snapshot schedule took 91 polls for the 686-byte transfer.
- Candidate-specific DesignWare executor harness: 49 PASS assertions, exit 0.
- Provider V2 contract: 25 PASS assertions, exit 0; ABI assertions retain size 40, alignment 8 and offsets 0/8/12/16/24/32/36.
- Host C harnesses: 9 PASS, including all nine two-domain i2cnex error combinations, exit 0.
- LPSS locking regression: 12 PASS, 0 failures, exit 0.
- Mapfile export: 9 PASS, exit 0.
- Source blockers: 120 PASS, exit 0.
- Negative controls: expected mutant failures were detected; the negative-control runner finished PASS.
- PATCH27 passed `git apply --check`, applied to the exact P1–P26 replay tree, and target `git diff --check` passed. Only `dw_i2c_exec.c` was changed by PATCH27 (7/7 numstat).
- Exact post-P27 source snapshot, including the key LPSS/I2C nexus and tp_iichid source files, is in the successful run #6 artifact with its SHA256 manifest.

These are host-side tests using production C sources and a synthetic MMIO/FIFO model. They are not laptop hardware validation.

## STOP timeout — remains open

Build #65 runtime evidence previously recorded:
- 4-byte write; 4 commands attempted/planned/written.
- STOP planned, but STOP_DET not observed.
- `TXFLR=4`, `RXFLR=0`, `RAW_INTR_STAT=0`, `TX_ABRT=0`, 20002 polls.
- `STATUS=0x6` is not proven to be a final-timeout snapshot; it may be a prior idle snapshot. Do not rely on it as the final state.

Source path inspected in the exact post-P27 `tp_iichid.c`:
`tp_iichid_attach` → failed prepare/report descriptor fetch → cleanup → `tp_iichid_power_off` → `tp_ihid_set_power(..., 0)`.
The wire helper forms four bytes as little-endian `command_register`, then `0x01` (POWER_OFF), then `0x08` (SET_POWER opcode). The actual numeric `command_register` value was not captured in the saved runtime logs. The HID Descriptor Register `0x20` is a different field and must not be substituted.

No verified PATCH28 exists. No recovery test stdout/stderr/exit code was retained. No P28 test run is present in GitHub Actions. Therefore the following remain **NOT RUN / NOT VERIFIED**:
- 4-byte SET_POWER OFF reproducer against the real production executor, before/after PATCH27.
- Failed 686-byte transfer → controller recovery → 4-byte cleanup write.
- ABORT/STOP_DET/TX_ABRT sequencing and clear-on-read semantics.
- Post-recovery FIFO/interrupt idle proof before `ready=1`.
- MMIO read/write faults, non-master state, absent STOP, short RX, stale interrupt and recovery matrix.
- PATCH28 diff, test harness, runner, canonical manifest and exact P1–P28 replay.

The previous chat statement that a P28 harness had 58 PASS assertions is unsubstantiated in the current evidence and is explicitly not recorded as a pass.

## Canonical series and production status

- Canonical series remains P1–P26.
- P27 is still in `patches-candidate`, not in the canonical manifest.
- PATCH28 does not exist in the accessible state.
- P1–P27 canonical manifest/replay: NOT RUN.
- Production branch integration: NOT RUN.
- Production build after PATCH27: NOT RUN.
- OpenIndiana guest module build after PATCH27: NOT RUN.
- ELF/CTF/dependency/package/installer/rollback verification after PATCH27: NOT RUN.
- New offline installer: NOT RUN.
- Hardware acceptance: PENDING.

## Preserved artifacts

The interim handoff ZIP contains:
- Original Build65 checkpoint ZIP, report, candidate PATCH27, logs, SHA manifest and preflight summary.
- Original Build65 production artifact ZIP.
- Candidate qualification artifacts #1–#6 (including the three failed workflow attempts).
- Successful run #6 logs and exact post-P27 source snapshot.

The exact pinned illumos source artifact is retained separately at the path recorded in the handoff manifest; it is not embedded inside the interim ZIP due to its 393 MB size. Its SHA-256 is recorded there.

No production build, production-branch update, installer deployment, laptop installation, or reboot was performed for this checkpoint.
