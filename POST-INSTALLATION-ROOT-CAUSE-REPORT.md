# POST-INSTALLATION ROOT CAUSE REPORT

**Date:** 8 December 2026  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** touchpad-standalone  
**Inspected HEAD:** d6087e0dbf18c8d224a5179560d8699914783b35  
**Inspected tree:** 48ce29a0277b3675e89c23326c9cce50b3eb1bd3  
**Immutable illumos target:** c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 / 9d4100ed5e07833d4ccabb21341749c11dbfb6ee

## Executive finding

PATCH 0012 is present in the effective Production Build #19 patch sequence. It already implements the HID Descriptor Register contract: ACPI _DSM evaluation, versioned firmware-descriptor extension, validation, transfer to i2cnex and publication of `acpi-hid-config-register` on the real I2C child. It must not be duplicated.

The confirmed source defect is one version mismatch at the LPSS caller. The firmware descriptor builder in PATCH 0004 still sets `I2C_FW_CLIENT_DESC_V0`, while PATCH 0012 requires HID-over-I2C descriptors to be V1 with `ifc_hid_config_register_valid == 1`. The V0 copy path deliberately copies only the old prefix, ending before the V1 extension. The HID validator therefore rejects the normalized descriptor. The LPSS attach path then unwinds before the firmware endpoint can be materialized by i2cnex. This is the first deterministic source-level rejection in that path, provided execution reaches firmware endpoint registration.

This explains why the module can be installed and appear in `modinfo` while the 54EB I2C3 child chain is absent. It is not proof that this was the first runtime failure on the laptop: Build #19 had no stage-specific attach diagnostics, and the supplied messages did not record the actual return value. The corrective patch switches the caller to V1 and adds diagnostics to identify any earlier failure on the next controlled boot.

## Evidence already supplied and independently checked

### Build #19

- GitHub Actions run: [48056420772](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/48056420772)
- Branch/commit: `touchpad-standalone` / `d6087e0dbf18c8d224a5179560d8699914783b35`
- Workflow conclusion: success.
- Artifact ID: `16170070295`; artifact SHA-256: `2e053a2ee83b9927769324201e48e1fbfabc1487c3a16e841474005bbcb2b662`.
- The artifact's patch log records successful sequential application of all 18 patches, including `0012-runtime-hid-config-register-acpi-dsm.patch`.
- `i2cnex`, `intel_lpss_i2c` and `tp_iichid` were built and passed the artifact's ELF64/AMD64/Solaris ET_REL, CTF, symbol and dependency verification. The install package was produced and its clean re-extraction check passed.
- Those checks prove build/package integrity, not runtime attach, HID communication or pointer operation.

### Physical post-install result

The user installed Build #19 and rebooted. The built-in touchpad did not work; an external USB mouse remained usable. The supplied `prtconf -D` hierarchy shows:

- PCI `8086:54EB` at `00:15.3` is assigned to `intel_lpss_i2c`.
- No `i2cnex` child appears below that 54EB controller.
- The visible `i2cnex` instances are descendants of PCI `8086:54A3` / `pchsmbus`; they are unrelated and do not satisfy the I2C3 requirement.
- The supplied `modinfo` output lists `intel_lpss_i2c` and `i2cnex`, but not `tp_iichid`.

Aliases and module presence do not prove that the controller registered its I2C nexus or that the firmware endpoint child exists. The previous ACPI property grep returning no lines also does not prove that the ACPI namespace endpoint is absent.

## Source trace and first deterministic failed transition

1. **PCI match and DDI attach.** The LPSS driver is configured for PCI `8086:54EB`. The DDI attach path validates PCI identity, maps BAR0 and probes the DesignWare component.
2. **Hardware profile and controller setup.** The source selects the N-Series/BXT I2C LPSS profile for 54EB, obtains the evaluated bus speed, initializes the LPSS private block and configures the DesignWare controller. Build #19 compiled this path; the supplied runtime data does not establish that each stage completed on the laptop.
3. **ACPI controller association.** The provider obtains the ACPI handle associated with its DDI node and compares it with `\\_SB.PC00.I2C3`. It then walks the controller's direct ACPI device children for a single active `XXXX0000` / `PNP0C50` endpoint.
4. **ACPI resource validation.** The endpoint's `_STA` and `_CRS` are evaluated. The parser extracts the I2C SerialBus controller ResourceSource and SourceIndex, validates the path association, 7-bit address mode, address, speed and other resource fields. No address or HID register is hardcoded by the corrective change.
5. **HID Descriptor Register.** Existing PATCH 0012 evaluates the HID-over-I2C _DSM (UUID `3CDFF6F7-4267-4555-AD05-B30A3D8938DE`, revision 1, function 1, empty package), requires an integer response within the 16-bit range and stores the result with an explicit valid flag. It then copies these fields into the firmware descriptor and publishes `acpi-hid-config-register` from `i2c_fw_device_props()`.
6. **First confirmed source-level rejection.** The LPSS `lpss_build_fw_desc()` caller still set V0. PATCH 0012's version-aware copy routine uses the old-prefix length for V0, so the appended V1 HID-register extension is not copied. The subsequent validator rejects HID IDs `XXXX0000` and `PNP0C50` unless the descriptor is V1 and the valid flag equals 1. This rejection is propagated by `i2c_ctrl_fw_client_register()`; LPSS attach takes its failure cleanup path before the firmware endpoint is successfully queued/materialized.
7. **Native child materialization.** PATCH 0001 uses the normal i2cnex port BUS_CONFIG path. It reserves the endpoint, calls `i2c_device_init()`, and then the standard `i2c_nex_bus_config_one()` / DDI child path creates the real child and publishes firmware properties. This path is not a substitute for the missing successful controller/firmware registration.
8. **Client attach.** Only after the child exists can the `tp_iichid` ACPI aliases match, read the firmware properties, create its I2C client and fetch the HID and Report Descriptors. The supplied runtime tree does not show evidence that this stage was reached.

### Why the controller bus-ops check is not the identified defect

The pinned illumos `i2c_ctrl_register()` checks that the controller's `devo_bus_ops` is the I2C nexus controller bus-ops. The LPSS module's `_init()` calls `i2c_ctrl_mod_init(&lpss_dev_ops)`, which installs that bus-ops pointer. The module's static `devo_bus_ops = NULL` initializer is therefore not, on its own, evidence of a bad-mod-type failure.

## Corrective changes in the new patch series

- **0019 — firmware descriptor caller and attach diagnostics.** Changes only the LPSS builder's descriptor version from V0 to V1. It does not add another HID-register field, repeat the _DSM code or duplicate the property publisher. It adds stage-specific diagnostics for ACPI endpoint discovery, DesignWare probing/initialization, controller registration, descriptor construction and firmware endpoint registration. The register failure message includes endpoint/controller path, descriptor version, valid flag and return status.
- **0020 — public header installation.** The Production Build #19 full nightly returned exit code 1 because `system-i2c.p5m` declared `usr/include/sys/i2c/firmware.h`, but the header was absent from the proto area. The immutable target's `I2CHDRS` list omitted `firmware.h`. PATCH 0020 adds it to that list, preserving the manifest entry and installing the public header into proto.
- **Regression coverage.** A new static contract test verifies the exact bootstrap bundle SHA, PATCH 0012's _DSM/descriptor/publication implementation, the V1 caller correction, the normal i2cnex child path, the header install rule and negative controls for V0/missing/invalid register metadata. The exact-target production script independently checks the patched LPSS source and the actual proto header.

## Confirmed facts vs. remaining unknowns

**Confirmed:** PATCH 0012 is in Build #19's effective 18-patch series; the V0/V1 caller/validator mismatch is present in source; V0 drops the V1 extension; the validator rejects HID endpoints in that state; LPSS handles the returned error by unwinding; the supplied tree has no i2cnex child under 54EB; the 54A3 nexuses are unrelated; the full-nightly proto/manifest discrepancy is real.

**Not yet proved:** whether the laptop's actual attach reached _DSM or firmware registration; whether _DSM returned a valid register on that firmware; the actual I2C address and timing selected by firmware; whether the controller reached a ready state; whether the corrected build will make the real DDI child appear; whether HID and Report Descriptors can be read; whether the input/STREAMS/VUID path operates.

The supplied diagnostics are sufficient for this source investigation. No further copy of `prtconf`, `modinfo`, `/var/adm/messages`, `dumpadm`, `fmdump` or crash dump is requested. Crash-dump investigation remains out of scope.

## Production build and physical acceptance boundary

The corrected commit is configured to trigger one production workflow on `touchpad-standalone`; no manual duplicate dispatch is issued. The build remains pinned to the exact illumos commit/tree above. The build script separately records the actual full-nightly exit code, independently verifies all three module outputs, checks the public firmware header in proto, and creates both the tar installer and a cleanly re-extracted, verified ZIP installer.

A green build is not physical acceptance. The corrected ZIP is for the user to install; no installation, module load/unload, I2C transaction, MMIO/GPIO write or controller reset is performed by this agent. Acceptance remains pending until the user confirms built-in pointer movement and physical button events after installing the corrected package and rebooting.
