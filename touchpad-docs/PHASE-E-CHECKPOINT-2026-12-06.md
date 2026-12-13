# CHUWI MiniBook X N150 — Phase E checkpoint

**Date:** 2026-12-06  
**Branch:** `touchpad-standalone`  
**Verified HEAD:** `7f9677e28e0155c5abadfa5e50e9bf6d569a8953`  
**Verified tree:** `1ca62812f8d09da53474a783a30245d69fe4aeda`  
**Target OS:** OpenIndiana Hipster 2026.10, x86_64  
**Target illumos commit:** `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Expected target tree:** `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`

## 1. Scope and evidence boundary

Phase E is a local implementation checkpoint. Phase D source, Phase E corrections, seven ordered patches and host-test evidence have been preserved. The exact target commit/tree identity is confirmed through GitHub metadata, but the complete target source checkout was not obtained. Therefore the seven-patch series has NOT been applied to the full target tree and no production kernel build is claimed.

Original Phase E package SHA-256: `a505d72a033e40c52cb0e72ea33e581402bd00a9c903288fe1a71d2b09d81a29`.

## 2. Implementation

### ACPICA and ACPI resources
- Adapter evaluates `_STA` and obtains selected OpenIndiana `_CRS` via ACPICA.
- SerialBus and GPIO resources are bounds-checked and copied into owned storage.
- Normalizer validates active state, controller path, I²C address/speed and GPIO interrupt metadata.
- Linux runtime confirms physical TPAD endpoint under I²C3; OpenIndiana runtime enumeration remains unproven.
- TPAD GPIO-to-GSI remains unknown.

### i2cnex firmware client bridge
- Firmware endpoint register/update/unregister API is implemented as a local candidate.
- Genuine i2cnex child lifecycle uses framework-owned parent-data and native device configure path.
- Phase E refined identity checks, locks, reservation accounting, detach and cleanup.
- Full target framework patch still needs exact-tree application and kernel compilation.

### Intel LPSS I²C3 provider
- Separate PCI/DDI provider candidate for Intel `8086:54EB`, BDF `00:15.3`.
- BAR is discovered through PCI/DDI rather than hardcoded.
- 32-bit MMIO adapter.
- DesignWare component probe and PIO executor integration.
- Native I²C provider callbacks and firmware endpoint publication.
- Attach/detach and suspend/resume candidate paths.
- No physical BAR access or I²C transaction has occurred.

### Phase E corrections
- Controller name: `chuwii2c3`.
- BXT profile: 133 MHz; SCL fall 208 ns; SDA fall 171 ns; SDA hold 42 ns.
- HCNT/LCNT and SDA_HOLD helpers.
- IC_TAR retarget includes disable/enable status, idle/FIFO checks and readback.
- Firmware-only reservation accounting corrected for `ip_ndevs_ds`.
- Firmware path/identity and lock ordering improved.
- Cleanup/unregister failures preserve state rather than freeing resources still potentially referenced.

## 3. Seven-patch series

Order is defined in `PATCH-APPLICATION-ORDER.md`:

1. `0001-i2cnex-firmware-children.patch`
2. `0002-intel-lpss-i2c-driver-build.patch`
3. `0003-intel-lpss-i2c-pci-alias.patch`
4. `0004-intel-lpss-i2c-source.patch`
5. `0005-phase-e-provider-safety-and-timing.patch`
6. `0006-phase-e-i2cnex-fw-port-detach-accounting.patch`
7. `0007-phase-e-firmware-locking-and-identity.patch`

All seven pass `git apply --stat`. Patches 0005 and 0007 passed synthetic apply/check with byte comparison. Patch 0006 passed a synthetic detach fixture check. These tests are not equivalent to applying the entire series to the full pinned illumos source tree.

## 4. Portable tests

- Existing portable suite: 17 PASS, 0 FAIL.
- BXT timing: 4 cases PASS.
- IC_TAR retarget: 7 groups / 11 scenarios PASS.
- Cleanup ownership fault injection: 3 PASS.
- Firmware lifecycle model: PASS.
- Phase D/Phase E static checks: PASS.
- ASan/UBSan: PASS.

These are host/static tests, not kernel tests.

The original `test_dw_i2c_plan.c` exists on the remote branch baseline with blob SHA `999ac9f5fbd151bfed4b9919a9286ffdbdd05c8a`. It should be retrieved and revalidated against the exact branch source when completing the full portable suite.

## 5. Not achieved

- Full exact illumos checkout.
- Full seven-patch apply/check against the complete target tree.
- Kernel object/module build.
- ELF/CTF/module validation.
- PCI attach, physical MMIO or I²C transfer.
- HID-over-I²C client and descriptor block read.
- Live HID reports.
- Native VUID/STREAMS publisher.
- Physical cursor movement or button acceptance.

## 6. Phase F next steps

Obtain full immutable illumos source at exact commit/tree; apply all seven patches in order; resolve actual integration defects; compile target i2cnex and provider; verify ELF/CTF/aliases. Only after this gate begin HID-over-I²C and native input integration.

## 7. Publication note

This checkpoint documents a local implementation candidate. The binary Phase E source package is preserved as a local handoff artifact and has not yet been added to the GitHub branch. This publication updates project status and journal only; it does not claim that candidate code is integrated into the active kernel build path. The Stage 1 diagnostic workflow remains unchanged.