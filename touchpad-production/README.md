# CHUWI MiniBook X N150 native touchpad driver

Target: OpenIndiana Hipster 2026.10, x86_64.

## Immutable target and hardware identity

- illumos commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- illumos tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`
- kernel identity: `illumos-c893fd03ad`
- LPSS I²C3 PCI function: `8086:54EB`, BDF `00:15.3`
- ACPI child: `\\_SB.PC00.I2C3.TPAD`
- HID/CID: `XXXX0000` / `PNP0C50`
- I²C address: `0x2C`; HID descriptor register: `0x20`; bus speed: 400 kHz.
- PCH SMBus `8086:54A3` is not the controller used by this driver.

Do not change the pinned kernel commit/tree, PCI/ACPI identity, HID identity, I²C address, firmware API, main branch, Wi-Fi AX101, or unrelated branches.

## Driver architecture

`Intel LPSS I²C3 -> i2cnex firmware child -> tp_iichid -> HID-over-I²C -> HID report parser -> HMT -> pointer/VUID -> STREAMS Firm_event`.

## Patch-series identity

The current isolated Build68 candidate has a canonical, sequential **P1–P31** patch series. P1–P30 are retained byte-for-byte; P31 is appended and fixes the Build67 LPSS compile failure by threading the current request ID into `lpss_dw_configure()`.

- P1–P30 manifest SHA-256: `8300fbc0912a351907e7355f70ebd5ffd8843ec568851e997374cab38d589bd2`.
- P31 patch SHA-256: `4e0d8ee46470b41a5102cb728ddfe9c593cd13628a4993088efd0ca46287376b`.
- P1–P31 manifest SHA-256: `80d97c9cc5406e0111f15a1063afc709423e64ab64b7f11a43ce66342603aaf7`.
- Canonical manifest: `patches/SHA256SUMS-PATCH-SERIES-0001-0031.txt`.
- Historical P1–P30 manifest remains at `patches/SHA256SUMS-PATCH-SERIES-0001-0030.txt`.

P31 changes only `usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c`:
- `lpss_dw_configure()` accepts a `uint64_t reqid`.
- Recovery passes the actual request ID from `lpss_reinitialize_locked()`.
- Initial attach passes request ID `0`, because no I²C request exists yet.
- Existing P30 S2 diagnostics remain request-correlated during recovery.

P31 does not alter the legacy `i2c_raw_req_t` ABI (40 bytes, alignment 8, unchanged offsets), Provider V0/V1/V2 contract, mapfile/export contract, firmware API, transfer limits, target hardware identity, or kernel pin.

The existing limits remain: generic raw API 4096 bytes; DesignWare write/request and LPSS max transfer 256 bytes; legacy/raw-v1 read maximum 256 bytes; tagged raw-v2 reads up to 4096 bytes. The 686-byte HID Report Descriptor remains one combined I²C transaction.

## Build67 postmortem

Build67 run `49475641396` completed with failure. The OpenIndiana 2026.10 VM started, exact P1–P30 replay and host qualification passed, and the guest build ran. `nightly` failed while compiling `intel_lpss_i2c.c`:

```
error: 'reqid' undeclared (first use in this function)
```

P30's S2 diagnostic lines referenced `reqid` inside `lpss_dw_configure()`, where it was not in scope. This prevented `intel_lpss_i2c` from being generated under `proto`; it was not removed from the repository. `i2cnex` and `tp_iichid` were built, but partial modules are not a production package.

P31 addresses that exact compiler error. Host source regression checks verify the parameter, recovery forwarding, attach's zero request ID, and all three call sites.

## Build68 status and release gates

- Candidate branch: `agent/build67-p31-lpss-buildfix-20261215`.
- Production branch: `touchpad-standalone` remains unchanged at `1dc64d534b37529b07f81c4bc7e02a2ff78bc191`.
- PR #3 remains a historical P1–P30 candidate and is not modified or merged by this P31 work.
- `.github/workflows/qualify-build68-candidate.yml` runs host-only P1–P31 qualification; it does not start an OpenIndiana VM.
- `.github/workflows/build68-candidate-production.yml` is manual-only (`workflow_dispatch`). It is not to be dispatched until host qualification passes and the owner explicitly approves the next native production build.

A successful host gate does not prove a native OpenIndiana compile. A completed native build does not prove driver attach or physical touchpad operation.

Production release checks must verify all three kernel modules (`i2cnex`, `intel_lpss_i2c`, `tp_iichid`), ELF64/AMD64/Solaris ET_REL, CTF, dependencies, symbols, package manifest, ZIP CRC, Build identity, and module/package SHA-256.

## Physical acceptance criteria

Only the laptop owner installs the offline package, reboots, collects fresh diagnostics, and performs the physical tests. Do not claim hardware acceptance from host tests, module presence, build completion, or `prtconf` aliases.

Required MVP:
- relative X/Y movement;
- first contact sets baseline without a cursor jump;
- no false movement when Contact ID changes;
- lift/recontact resets the baseline;
- physical left and right buttons produce the correct clicks.

The status labels remain separate:
- `BUILD SUCCESS`: complete and verified OpenIndiana target build and package;
- `DRIVER ATTACH SUCCESS`: `tp_iichid` really attaches and the HID/input initialization path completes;
- `HARDWARE ACCEPTANCE=PASS`: the owner confirms the physical MVP above.
