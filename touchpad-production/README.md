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
- `patches/`: canonical ordered 0001–0029 candidate series, exact-target overrides, bootstrap transport, and SHA-256 manifests.
- `tests/`: source blocker regression checks.
- `evidence/`: authoritative 0015 verification, exact-target replay log, and target identity records.
- `build/`: patch preparation and production build/module/package verification.
- `package/`: install, verify, uninstall and rollback scripts plus package metadata.

## Canonical production patch series — 14 December 2026

The Build67 candidate patch series is **0001–0029**. PATCH 0001–0026 remain unchanged; P27, P28 and P29 are append-only follow-ups. PATCH 0025 contains Provider ABI V2,
I²C error propagation, controller diagnostics and the 256-byte FIFO/write cap.
PATCH 0026 permits long reads for tagged raw-v2 requests without enlarging the bounded FIFO command window. PATCH 0027 fixes RXFLR snapshot accounting; PATCH 0028 fixes request-scoped STOP detection and recovery postconditions. PATCH 0029 preserves TX_ABRT_SOURCE before a specific abort clear, retires only stale START_DET/STOP_DET/ACTIVITY latches individually, and emits short ordered final-MMIO diagnostic records.

- PATCH 0025 SHA-256:
  `e0f9ccd8277df8a1afdf11cc8392e70e9ed8f94e0a3ab6c696d9e7acf6072c9d`.
- PATCH 0026 SHA-256:
  `6a56e86d0b22f11bc698daf853e27ce71a81709bab1553e226e7b5926e0e1502`.
- Historical P1–P28 manifest SHA-256:
  `b08aa4960bd313c76299d6000642006051c5e4d2a9fa7dbcf93cd880b60e9dfb`.
- P1–P29 candidate manifest SHA-256:
  `fb00e53128b703fa8789414113c7a6a8b39fc95696d0ce08e155adc9b5be62dd`.
- PATCH 0029 SHA-256:
  `3e6639c608d9157f9f20474e8aefe465c0cf0cab711b02e716405615510a24da`.
- Exact illumos target: commit
  `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree
  `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- Legacy `i2c_raw_req_t` remains 40 bytes, alignment 8, with historical
  offsets unchanged. V2 request correlation is carried out-of-line in
  `i2c_raw_req_v2_t`; tagged requests are rejected when the provider is V0/V1.
- The write limit and FIFO command working window remain 256. Tagged raw-v2
  reads can stream up to `DW_I2C_TRANSFER_MAX` (4096) through bounded FIFO
  batches; legacy and raw-v1 limits and public max-read/max-write properties
  remain 256. The generic `I2C_RAW_REQ_MAX` stays 4096 bytes.
- Both `i2c_error` and `i2c_ctrl` are preserved; error completion cannot report
  success when either domain indicates failure. Recovery preserves the
  original transfer error.
- LPSS diagnostic rejection logs use software snapshots copied while
  `sc_mutex` is held; logging after unlock uses only the local copy. No new
  MMIO or I²C operations are introduced by this snapshot.
- The latest historical exact-target qualification replay applied all 28 patches sequentially
  with no conflicts. Host regression evidence includes LPSS locking 12/12,
  DesignWare executor 49 assertions, Provider V2 25/25, mapfile/export 9/9,
  i2cnex error 9/9, source blockers 117, DesignWare probe diagnostics 20,
  negative controls, and read-only compatibility with zero source mutations.

The production workflow runs the complete host preflight before provisioning
the OpenIndiana 2026.10 x86_64 guest, then builds from the same exact-target
checkout. The preflight includes the 28-patch replay and SHA gates, LPSS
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

The Build67 candidate production workflow consumes exactly 29 ordered patches. Its candidate canonical manifest is `touchpad-production/patches/SHA256SUMS-PATCH-SERIES-0001-0029.txt`. The previous P1–P28 manifest is retained as a historical prefix and is checked unchanged.

- PATCH 0025 SHA-256: `e0f9ccd8277df8a1afdf11cc8392e70e9ed8f94e0a3ab6c696d9e7acf6072c9d`
- PATCH 0026 SHA-256: `6a56e86d0b22f11bc698daf853e27ce71a81709bab1553e226e7b5926e0e1502`
- PATCH 0027 SHA-256: `4a51288d3b034e62dafe6e911f1d68a88ecb37dee1b4483f5d61081fbb5395fd`
- PATCH 0028 SHA-256: `314585b66d59cfa57e90b1dab6d8622326e74019379a9aeada9e5ea03eaa4358`
- P1–P28 manifest SHA-256 (unchanged historical prefix): `b08aa4960bd313c76299d6000642006051c5e4d2a9fa7dbcf93cd880b60e9dfb`
- PATCH 0029 SHA-256: `3e6639c608d9157f9f20474e8aefe465c0cf0cab711b02e716405615510a24da`
- P1–P29 candidate manifest SHA-256: `fb00e53128b703fa8789414113c7a6a8b39fc95696d0ce08e155adc9b5be62dd`.

The host preflight checks the exact non-shallow illumos commit/tree, replays all
29 patches, and runs LPSS locking, DesignWare, Provider ABI V2, mapfile/export,
i2cnex error, source-blocker, diagnostics, negative-control, read-only
compatibility, and production-shell fail-closed regression tests before
creating the OpenIndiana guest. The runner records the exact command, stdout,
stderr, and exit code for every gate. The guest builds from that same replayed
checkout; it does not apply a second patch series.

PATCH 0027 prevents double-counting newer RXFLR snapshots against already-accounted planner state. PATCH 0028 does not count a stale STOP_DET latch as completion of the next request, requires current-request STOP_DET plus fresh empty TX/RX FIFO and idle/TFE evidence, and fails recovery closed instead of publishing ready on an unverified controller. The host regression simulates FIFO enqueue, independent controller execution, and STOP only after the STOP command actually executes; it is not a physical I²C test.

PATCH 0025 retains the 40-byte legacy `i2c_raw_req_t` layout and adds tagged
request IDs through a separate V2 context. It includes error propagation,
request-correlated controller diagnostics, safe MMIO snapshot reporting and
the LPSS diagnostic snapshot mutex fix. PATCH 0026 leaves writes and legacy /
raw-v1 reads capped at 256 bytes, while tagged raw-v2 reads can be streamed up
to 4096 bytes through the bounded FIFO. The 686-byte HID Report Descriptor
remains one combined I²C request with one repeated START and one final STOP.

Production outputs are checked as ELF64/AMD64/Solaris ET_REL modules with
`.SUNW_ctf`, CTF decoding, symbol/dependency validation and explicit proof that
`i2c_client_transfer_tagged` is defined by `i2cnex` and imported by `tp_iichid`.
The workflow creates a driver offline ZIP with a kernel identity guard; it is
not a full IPS repository. No production build or physical touchpad acceptance
is implied by host test results alone.

### P1–P28 qualification evidence (14 December 2026)

The production integration qualification completed successfully in GitHub Actions run
[49231623875](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/49231623875).
Its production integration host-preflight artifact is
`chuwi-production-integration-p1-p28-49231623875.zip`, SHA-256
`36aa3c61b80168c17b0e24db82010a106a3043e9efa3d989470a10bd60868287`.
The artifact contains 34 command records with zero failures, all 28 sequential patch
replay entries, the 21-assertion STOP/recovery C harness, the 11-assertion source
contract and the pre-PATCH28 stale-STOP negative-control output.

This is host qualification only. The OpenIndiana native production build and physical
touchpad acceptance remain separate release gates.


### BUILD67 candidate — current engineering status

P29 is append-only; P1–P28 are retained byte-for-byte. The A regression uses the exact production executor/planner and a finite asynchronous 64-entry FIFO model: the P1–P26 negative control reproduces the captured 69-command / three-RX-byte / TXFLR=62 / RXFLR=1 failure, while P27 passes the same schedule and the 30, 255, 256, 257, 686 and 4096-byte boundaries. B validates per-register stale START/STOP/ACTIVITY retirement, TX_EMPTY handling and TX_ABRT_SOURCE preservation.

The C harness verifies bounded timeout, an ordered valid final-register snapshot, fail-closed recovery postconditions and a successful next transaction **in the controller model only**. It does not establish why the physical Intel 8086:54EB DesignWare controller stopped consuming DATA_CMD on the laptop. P29 improves evidence and checks recovery state, but the hardware no-progress root cause remains unresolved. Therefore no Build67 production integration/build is authorized by this evidence yet; the owner must not be told that the physical touchpad works.

