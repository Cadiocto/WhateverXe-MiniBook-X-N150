# Exact-target patch application order

The canonical manifest is the single source of truth:
`patches/SHA256SUMS-PATCH-SERIES-0001-0024.txt`.

Immutable target:
- Repository: `illumos/illumos-gate`
- Commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- Tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`
- Kernel identity: `illumos-c893fd03ad`
- OS/build target: OpenIndiana Hipster 2026.10, x86_64/amd64

## Canonical series

The manifest contains exactly 24 entries, in monotonically increasing order.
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

## Replay and fail-closed behavior

`build/prepare-patches.py` expands the immutable bootstrap transport, checks its
archive SHA-256, verifies all 13 files against the bootstrap's own provenance
manifest, and calls `build/apply-patch-series.py validate`.

The validator reads the canonical 24-entry manifest and checks:
- contiguous patch numbers 0001 through 0024;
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

A synthetic test exercises 24 ordered applications and the SHA negative
control. That test validates the helper, not the illumos source. The production
artifact's `patch-application.log` is the evidence for the actual exact-target
replay.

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
