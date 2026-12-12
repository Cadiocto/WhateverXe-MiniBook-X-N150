# CHUWI MiniBook X N150 native touchpad driver

Target: OpenIndiana Hipster 2026.10, x86_64.
Immutable illumos target:
- commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`
- kernel identity `illumos-c893fd03ad`

## Driver architecture

`Intel LPSS I²C3 -> i2cnex firmware child -> tp_iichid -> HID-over-I²C -> HID report parser -> HMT -> pointer/VUID -> STREAMS Firm_event`.

## Repository layout

- `driver/`: canonical kernel source overlay and Makefile integration reference.
- `patches/`: canonical ordered 0001–0025 series, exact-target overrides, bootstrap transport, and SHA-256 manifests.
- `tests/`: source blocker regression checks.
- `evidence/`: authoritative 0015 verification, exact-target replay log, and target identity records.
- `build/`: patch preparation and production build/module/package verification.
- `package/`: install, verify, uninstall and rollback scripts plus package metadata.

## Canonical production release — 12 December 2026

The current canonical patch series is **0001–0025**. PATCH 0001–0024 are
historical inputs and are not rewritten; PATCH 0025 contains the final
Provider ABI V2, I²C error propagation, DesignWare diagnostics, 256-byte
executor limit, and LPSS diagnostic snapshot locking correction.

- PATCH 0025 SHA-256:
  `5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345`.
- Canonical manifest SHA-256:
  `7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c`.
- Exact illumos target: commit
  `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree
  `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- Legacy `i2c_raw_req_t` remains 40 bytes, alignment 8, with historical
  offsets unchanged. V2 request correlation is carried out-of-line in
  `i2c_raw_req_v2_t`; tagged requests are rejected when the provider is V0/V1.
- DesignWare and LPSS per-direction transfer limits are 256 bytes. The generic
  `I2C_RAW_REQ_MAX` stays 4096 bytes.
- Both `i2c_error` and `i2c_ctrl` are preserved; error completion cannot report
  success when either domain indicates failure. Recovery preserves the
  original transfer error.
- LPSS diagnostic rejection logs use software snapshots copied while
  `sc_mutex` is held; logging after unlock uses only the local copy. No new
  MMIO or I²C operations are introduced by this snapshot.
- The latest saved exact-target replay applied all 25 patches sequentially
  with no conflicts. Host regression evidence includes LPSS locking 12/12,
  DesignWare executor 44 assertions, Provider V2 25/25, mapfile/export 9/9,
  i2cnex error 9/9, source blockers 115, DesignWare probe diagnostics 20,
  negative controls, and read-only compatibility with zero source mutations.

The production workflow runs the complete host preflight before provisioning
the OpenIndiana 2026.10 x86_64 guest, then builds from the same exact-target
checkout. The preflight includes the 25-patch replay and SHA gates, LPSS
locking, ABI/error/DesignWare suites, read-only helper checks, workflow/YAML
and script syntax gates, and the dynamic fail-closed shell harness. The Git
ownership-boundary regression runs three consecutive times under the actual
GitHub Actions runner UID. It verifies the foreign-repository rejection,
one exact safe.directory entry (no wildcard), restoration of every disposable
repository file and directory to the original UID/GID inside a finally block,
and successful TemporaryDirectory removal. The working-directory regression
creates a foreign-owned outer workspace, a separate foreign-owned approved
target, and a second unapproved target. All three old unqualified status/diff
commands must fail in the outer workspace, while the three matching
git -C "$TARGET" commands must succeed from that same cwd. The outer workspace
and second target must remain untrusted. Separate negative controls inject an
assertion after ownership changes and fail the second ownership transition;
both must preserve the original error, restore ownership, and remove the temp
directory. A final check requires zero /tmp/chuwi-safe-directory-* leftovers.
Each command stores stdout, stderr, its exact invocation and exit code.

Build #40 (run 48950097948, commit a6bde5657b91f10a3a0ef8880a79fdbd0cf74bb2)
passed host preflight and started the OpenIndiana guest, but failed on the
first Git operation because the sshfs-exposed target checkout had different
ownership. Build #41 (run 48954349650, commit
8da04afd4b33c98ced14be13ea35c35d31bc0816) retained the exact-path
safe.directory production fix and passed all other host checks; its ownership
regression emitted all functional PASS records but returned nonzero when
TemporaryDirectory cleanup encountered files still owned by nobody. The
OpenIndiana job was skipped and nightly did not start. Preserved evidence:
Build #40 artifact 16607225959 (SHA-256
5c8ae28b422ce84e5c0b4e80e0927068bccac9a76611dea66851de159f9580a9) and
Build #41 artifact 16607689865 (SHA-256
c3489e9ffd01eeff4a1b02a52ec73a78c8f61e08863a0a4cbe2889bd777da960).
Build #42 (run 48964253966, commit
521b6694a5327ed8ff8c1c5a7e4581a3b6d3edc2) passed all 31 host-preflight
commands, replayed all 25 patches, and passed guest source/identity checks.
The OpenIndiana 202610-build VM booted and package installation completed.
It then failed before nightly (SSH exit 128) on the first unqualified
git status --short in run-production-build.ksh, which inherited the outer
GitHub workspace cwd. The guest was uid 0, while the outer workspace and the
sshfs-mounted exact target were owned by uid/gid 1001:1001. The target's exact
safe.directory exception worked; the unrelated outer checkout remained
untrusted, as intended. No nightly log or nightly exit code exists. The
Build #42 artifact is 16613021626, SHA-256
d49e1d0af3fa0cf6651e7840c38218dbbf851b321884fb17200a390180652331.
The correction is limited to target-qualifying the three status/diff calls
and extending the ownership regression. Driver code, patch series, ABI,
firmware and kernel pin remain untouched. No physical hardware test ran.

## Runtime DesignWare probe diagnostics — PATCH 0022

PATCH 0022 preserves the status and partial read-only snapshot returned by the existing DesignWare component probe. On attach failure it logs the probe status/name, BAR size, valid-register mask, failed MMIO register offset, and the values already read from COMP_TYPE, COMP_VERSION and COMP_PARAM_1, together with the decoded FIFO/APB/speed fields. It performs no additional MMIO reads or writes and issues no I²C transactions. The purpose is to replace the previous generic attach failure with evidence that identifies the exact rejection path.


## PATCH 0023 — LPSS ordering correction

PATCH 0023 moves LPSS private-block initialization ahead of the DesignWare component-register probe in both initial attach and the shared resume/recovery path. This preserves the existing 54EB profile and the native i2cnex child flow. It does not hardcode touchpad addresses or cause an I²C scan. The production workflow must prove exact patch replay and a fresh build before any hardware activation is considered.


## PATCH 0025 — raw I2C controller diagnostics

The adapter previously returned only `i2c_error` and discarded the
independent `i2c_ctrl` field. On transfer failure, PATCH 0025 logs the
operation phase, address, write/read lengths, and both numeric error values.
It also returns `EIO` if the transfer reports failure while the core error
field is empty, rather than accidentally propagating success. The first
descriptor request should identify itself as
`phase=write-restart-read addr=0x2c write=2 read=30`.


## Canonical production release

The production workflow consumes exactly 25 ordered patches. The canonical
manifest is `touchpad-production/patches/SHA256SUMS-PATCH-SERIES-0001-0025.txt`;
PATCH 0025 SHA-256 is
`5503244e005546fa5805bd9497b9e9273f445ce87e6b4d7fb5f5432dfeb12345` and the
manifest SHA-256 is
`7556b9952d7e9b7125d2cc0f202f900a63c440dc2009b93cc1cdfefff2f2c96c`.

The host preflight checks the exact non-shallow illumos commit/tree, replays all
25 patches, and runs LPSS locking, DesignWare, Provider ABI V2, mapfile/export,
i2cnex error, source-blocker, diagnostics, negative-control, read-only
compatibility, and production-shell fail-closed regression tests before
creating the OpenIndiana guest. The runner records the exact command, stdout,
stderr, and exit code for every gate. The guest builds from that same replayed
checkout; it does not apply a second patch series.

PATCH 0025 retains the 40-byte legacy `i2c_raw_req_t` layout and adds tagged
request IDs through a separate V2 context. The DesignWare and LPSS maximum is
256 bytes per read/write transfer; `I2C_RAW_REQ_MAX` remains 4096. It includes
error propagation, request-correlated controller diagnostics, safe MMIO
snapshot reporting and the LPSS diagnostic snapshot mutex fix.

Production outputs are checked as ELF64/AMD64/Solaris ET_REL modules with
`.SUNW_ctf`, CTF decoding, symbol/dependency validation and explicit proof that
`i2c_client_transfer_tagged` is defined by `i2cnex` and imported by `tp_iichid`.
The workflow creates a driver offline ZIP with a kernel identity guard; it is
not a full IPS repository. No production build or physical touchpad acceptance
is implied by host test results alone.
