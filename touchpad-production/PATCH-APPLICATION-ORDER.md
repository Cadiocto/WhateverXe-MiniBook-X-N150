# Exact-target patch application order

The canonical manifest is the single source of truth:
`patches/SHA256SUMS-PATCH-SERIES-0001-0026.txt`.

Immutable target:
- Repository: `illumos/illumos-gate`
- Commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- Tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`
- Kernel identity: `illumos-c893fd03ad`
- OS/build target: OpenIndiana Hipster 2026.10, x86_64/amd64

## Canonical series

The manifest contains exactly 26 entries, in monotonically increasing order.
The origin field controls where the helper resolves each file:
- `BOOTSTRAP`: immutable archive extracted to `patches/bootstrap/extracted/phaseh-production-patch-bundle/patches/`
- `OVERRIDE`: exact-target replacement stored in `patches/`
- `LATE`: later exact-target patch stored in `patches/`

| # | Origin | Patch |
|---:|---|---|
| 0001 | OVERRIDE | `0001-i2cnex-firmware-children.patch` |
| 0002 | BOOTSTRAP | `0002-intel-lpss-i2c-driver-build.patch` |
| 0003 | BOOTSTRAP | `0003-intel-lpss-i2c-pci-alias.patch` |
| 0004 | BOOTSTRAP | `0004-intel-lpss-i2c-source.patch` |
| 0005 | OVERRIDE | `0005-phase-e-provider-safety-and-timing.patch` |
| 0006 | BOOTSTRAP | `0006-phase-e-i2cnex-fw-port-detach-accounting.patch` |
| 0007 | BOOTSTRAP | `0007-phase-e-firmware-locking-and-identity.patch` |
| 0008 | OVERRIDE | `0008-phase-f-acpica-boundary-and-contract-fixes.patch` |
| 0009 | OVERRIDE | `0009-i2c-client-v1-raw-transfer.patch` |
| 0010 | BOOTSTRAP | `0010-intel-lpss-i2c-v1-raw-provider.patch` |
| 0011 | BOOTSTRAP | `0011-allow-gpio-less-acpi-i2c-hid-polling.patch` |
| 0012 | BOOTSTRAP | `0012-runtime-hid-config-register-acpi-dsm.patch` |
| 0013 | BOOTSTRAP | `0013-tp-iichid-native-client-attach.patch` |
| 0014 | LATE | `0014-tp-iichid-kernel-input-objects.patch` |
| 0015 | OVERRIDE | `0015-tp-iichid-kernel-input-dispatch-and-vuid.patch` |
| 0016 | LATE | `0016-tp-iichid-consms-dacf-link.patch` |
| 0017 | OVERRIDE | `0017-tp-iichid-streams-ioctl-and-recovery-fix.patch` |
| 0018 | LATE | `0018-intel-kernel-source-build-rules.patch` |
| 0019 | LATE | `0019-fix-firmware-descriptor-version-and-attach-diagnostics.patch` |
| 0020 | LATE | `0020-install-i2c-firmware-public-header.patch` |
| 0021 | LATE | `0021-fix-acpica-pnp-id-length-match.patch` |
| 0022 | LATE | `0022-designware-probe-runtime-diagnostics.patch` |
| 0023 | LATE | `0023-fix-lpss-init-before-designware-probe.patch` |
| 0024 | LATE | `0024-log-i2c-controller-error-details.patch` |
| 0025 | LATE | `0025-designware-256-limit-and-execution-diagnostics.patch` |
| 0026 | LATE | `0026-designware-long-read-single-transaction.patch` |

## Replay and fail-closed behavior

`build/prepare-patches.py` expands the immutable bootstrap transport, checks its
archive SHA-256, verifies all 13 files against the bootstrap's own provenance
manifest, and calls `build/apply-patch-series.py validate`.

The validator reads the canonical 26-entry manifest and checks:
- contiguous patch numbers 0001 through 0025;
- legal, distinct names and origins;
- path safety and file existence;
- real SHA-256 of every patch;
- unified-diff syntax for every selected patch.

The production runner then checks the immutable illumos commit and tree and
calls the same helper's `replay` command on a clean checkout. For every patch
it writes a distinct `APPLY` record, runs `git apply --stat`,
`git apply --check`, `git apply`, and `git diff --check`, and writes a
corresponding `PASS` record. A failure exits the runner before the compile
compatibility pass or nightly build starts.

The synthetic manifest-helper test validates a 26-entry sequence, the SHA
negative control, and rejection of a non-exact target. It does not pretend to
replay the illumos source. The production host preflight separately applies
all 26 real patches to a clean non-shallow exact-target Git checkout; its
`04-exact-target-replay-0001-0026.patch-application.log` is the evidence for
that source replay.

PATCH 0019 is diagnostic-only with respect to the firmware descriptor version:
PATCH 0012 remains the sole owner of the V1 descriptor assignment and runtime
HID-register implementation. PATCH 0020 adds the public `firmware.h` header to
`I2CHDRS`. Its complete hunk matches the immutable target Makefile lines
735–739 byte-for-byte, including the two TAB bytes after `ioctl.h` before the
continuation backslash. Corrected PATCH 0020 SHA-256:
`75126b9cd8d9956811552fd36a20b600d2dc9d17de0a3f7853946bea28976d5b`.
The host contract pins the full diff bytes and negative-controls TAB changes,
line-ending changes, hunk framing, and final-newline loss. The production
runner separately proves that the patch applies after PATCH 0019 to the exact
pinned illumos tree, and verifies the installed proto header and IPS manifest.
PATCH 0021 fixes ACPICA PNP-ID length matching where `Length` includes the
terminating NUL.

Passing manifest validation, synthetic replay, or host source checks is not
evidence of a target replay, kernel compilation, runtime attach, or physical
touchpad operation. Those acceptance states are reported separately.

PATCH 0022 preserves the read-only DesignWare probe's partial register snapshot and reports its exact status and failed register offset. It adds no MMIO reads/writes, controller initialization, or I²C transaction. A host C harness covers success, wrong component ID, failure at each identification register, unavailable parameters, invalid FIFO depth, and a too-small BAR.

## PATCH 0023 — LPSS initialization order

The post-install report showed the driver repeatedly failed during the
DesignWare component probe, before an `i2cnex` child could be materialized.
Disassembly of the installed Build #30 `intel_lpss_i2c` object confirmed that
`lpss_probe_component()` ran before `lpss_init_private_block()`.

PATCH 0023 corrects both call paths that enter the DesignWare core. In
initial attach, `lpss_init_private_block()` now runs before
`lpss_probe_component()`. The shared `lpss_reinitialize_locked()` path uses
the same order for I/O recovery and DDI resume. The existing
`sc_lpccaps_valid` guard remains first; private-block initialization then
re-reads and validates the LPSS capability register, deasserts the function
reset and programs the BAR remap window. Only after that setup does the driver
probe DesignWare `COMP_TYPE`, `COMP_VERSION` and `COMP_PARAM_1`.

The patch applies to the independently exported exact post-0022 source from
the pinned target commit/tree. The old published PATCH 0023 fails
`git apply --check` at its stale hunk; the regenerated patch passes
`git apply --check`, `git apply` and `git diff --check`. Host preflight also
reconstructs the LPSS translation unit through patches 0005, 0010, 0012, 0019
and canonical PATCH 0022, compares the resulting three files against the
exported source SHA-256 fingerprints, and asserts both resulting call orders.

This is not yet a physical-hardware acceptance result. The private-block
initialization performs the driver's normal LPSS MMIO reset/remap writes during
attach; it issues no I²C scan or transaction. Physical pointer input remains
unverified until the owner installs the resulting package, reboots, and tests
the touchpad.


## PATCH 0024 — raw I2C controller diagnostics

Build #37 post-install evidence shows the PCI 8086:54EB → i2cnex → TPAD
device chain is present and the HID child binds to tp_iichid. Attach then fails
on the first HID descriptor transfer. The prior adapter returned only the
generic I2C-core status and discarded the separate controller status.

PATCH 0024 logs the operation phase, 7-bit address, write/read lengths, and
both numeric error domains (i2c_error and i2c_ctrl) on every failed native
transfer. A failed transfer cannot be reported as success merely because the
core error field is empty; it now returns EIO in that case. No extra bus
transaction, controller register access, GPIO read, AML evaluation, retry,
or address change is introduced.

For the known HID descriptor request the expected diagnostic phase is
`write-restart-read`, address `0x2c`, write length 2, read length 30. The
`ctrl` value must be interpreted using the pinned illumos I2C error enum.


## PATCH 0025 — final production integration

Canonical PATCH 0025 SHA-256:
`e0f9ccd8277df8a1afdf11cc8392e70e9ed8f94e0a3ab6c696d9e7acf6072c9d`

Canonical manifest SHA-256:
`2f79e489c80506d30ef156ab08cb7fb23fc7c14d86fe951c7758667a3e897ea5`

PATCH 0025 completes the Provider ABI V2 path while preserving the legacy
`i2c_raw_req_t` layout (`sizeof=40`, alignment 8 and historical offsets). V2
request metadata and request IDs use a separate `i2c_raw_req_v2_t` context;
V0/V1 providers remain available and a tagged operation is explicitly rejected
when the selected provider cannot carry the tag. The new
`i2c_client_transfer_tagged` entry point is named in the I2C mapfile.

The DesignWare/LPSS write ceiling and FIFO working window are 256 bytes. Tagged
raw-v2 reads may stream up to `DW_I2C_TRANSFER_MAX` (4096) through bounded FIFO
batches; legacy/raw-v1 requests and public max-read/max-write properties remain
256. The public generic `I2C_RAW_REQ_MAX` remains 4096 bytes. PATCH 0025
also preserves both `i2c_error` and `i2c_ctrl` domains, prevents false success,
retains the first concrete error across fallback/recovery, and correlates HID,
i2cnex, LPSS and DesignWare diagnostics with a request ID. Controller snapshots
are limited to safe observations; unsafe/read-to-clear fields are reported as
UNAVAILABLE rather than destructively re-read.

The final PATCH 0025 additionally fixes the LPSS diagnostic locking race.
`lpss_log_api_reject()` consumes a local snapshot copied while `sc_mutex` is
held. Eight rejection paths use the lock-taking snapshot wrapper; the existing
not-ready/suspended path captures its snapshot and rejection reason while it
already holds the lock, then logs after unlock from local data only.
`lpss_reinitialize_locked()` asserts mutex ownership. No MMIO read was added to
the snapshot.

The saved source evidence for PATCH 0025 reports: LPSS locking 12/12;
DesignWare executor C harness 44 assertions; Provider V2 contract 25 checks;
mapfile/export source checks 9; i2cnex error C harness 9/9; source blockers 116;
DesignWare probe diagnostics 20; and read-only compatibility validation with
zero source mutations. PATCH 0026 adds a 686-byte tagged raw-v2 read harness
requiring one repeated START and one final STOP, while rejecting reads above
4096; updated source blockers total 117 checks. The LPSS race suite includes a
negative control fixture from the pre-fix implementation. These are host/static
and host-C results, not a physical touchpad acceptance.

The production host preflight performs a new full exact-target replay from a
non-shallow Git checkout at commit
`c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` and tree
`9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. OpenIndiana guest compilation uses
that same replayed checkout; it does not perform a second replay or run a
source-mutating compatibility repair.

## Production shell fail-closed regression gate

The production host preflight runs `tests/test-production-build-failclosed.py`.
It checks that the build driver restores `set -e` immediately after capturing
the nightly exit status, records both nightly outcomes, treats nonzero nightly
as fatal, and continues module/package verification under fail-fast shell
behavior. Its negative control removes the `set -e` restoration and must be
detected. The full host-preflight runner records command/stdout/stderr/exit-code
files. The latest local pre-publication run contains 25 successful commands
and zero failures. It includes a workflow contract check, YAML parsing,
Python syntax compilation, shell/package syntax checks and release-critical
file presence checks in addition to the 26-patch replay and regression suites.


## PATCH 0026 — long HID Report Descriptor read

PATCH 0026 keeps the 256-byte DesignWare command/FIFO working window and the
write ceiling. It raises the planner/executor read ceiling to
`DW_I2C_TRANSFER_MAX` (4096) and applies that larger limit only to the tagged
raw-v2 provider callback. Legacy and raw-v1 transfers retain the 256-byte cap.
The 686-byte HID Report Descriptor is read as one combined I²C transaction:
register write, repeated START, all report bytes, and one final STOP. The C
harness checks that exact transaction shape and rejects requests above 4096.

PATCH 0026 SHA-256:
`09470b4777764fccce025393eb2f58c71589ada9d7e45e7738acdb349cd28c11`
