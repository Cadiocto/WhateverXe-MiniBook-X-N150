# MASTER HANDOFF — CHUWI MiniBook X N150 native touchpad

**As of:** 2026-12-06  
**Role:** Team Lead project continuity document.

## 1. Repository and target
- Repository: `Cadiocto/WhateverXe-MiniBook-X-N150`
- Only permitted branch: `touchpad-standalone`
- Verified HEAD: `7f9677e28e0155c5abadfa5e50e9bf6d569a8953`
- Verified tree: `1ca62812f8d09da53474a783a30245d69fe4aeda`
- Target OS: OpenIndiana Hipster 2026.10, x86_64
- Target illumos commit: `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`
- Expected source tree: `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`

## 2. Physical hardware findings

Linux runtime evidence from the physical laptop confirms `0000:00:15.3 / 8086:54EB → I²C3 / i2c-3 → XXXX0000:05 → HID 0911:5288`. The active ACPI endpoint is `\\_SB.PC00.I2C3.TPAD`, HID `XXXX0000`, CID `PNP0C50`, `_STA=0x0F` in the captured Linux boot.

AML indicates candidate address `0x2C`, speed `400000 Hz` and HID descriptor register `0x20`. OpenIndiana must use its own evaluated `_CRS`; the Linux boot does not prove that the same AML branch is selected in OpenIndiana.

Historical HID Report Descriptor: 686 bytes, SHA-256 `f10d3395fce4e4b7ee3718623f52df1ff7176634f5f918ff5abfd7c55172f599`. Historical raw capture: 2,744 reports; Report ID 1 observed; Report ID 2 descriptor-defined but not observed in the capture; five finger collections; Contact ID/Count, X/Y and button fields parsed. The 686-byte file is the Report Descriptor, not the HID-over-I²C Descriptor Register Block.

TPAD GPIO GSI is UNKNOWN. AML `INUM()` uses runtime SBRG and pad configuration. Linux PCI IRQ 33 is not the TPAD GPIO IRQ.

## 3. Code state

Phase D/E local candidate includes ACPICA `_STA`/`_CRS` adapter, I²C SerialBus/GPIO normalizer, i2cnex firmware endpoint API, two-phase client publication, Intel LPSS I²C3 PCI/DDI provider candidate, DW planner/executor/probe, BXT timing, IC_TAR retarget helper and seven ordered patches.

Phase E corrections: `chuwii2c3` naming, BXT 133 MHz profile (SCL fall 208 ns, SDA fall 171 ns, SDA hold 42 ns), HCNT/LCNT/SDA_HOLD, safe IC_TAR retarget, firmware-only reservation accounting, locking/identity and cleanup corrections.

Phase E host tests: existing portable suite 17 PASS/0 FAIL; BXT 4 cases PASS; IC_TAR 7 groups/11 scenarios PASS; cleanup fault injection 3 PASS; firmware lifecycle model PASS; static checks and ASan/UBSan PASS.

## 4. Evidence status

Seven patches pass `git apply --stat`. Some follow-up patches received synthetic apply checks. The complete series has NOT been applied to a full exact target tree. No production kernel build, module verification, module load, real MMIO, real I²C transaction, HID-over-I²C read, live report, native VUID/STREAMS event or physical cursor/button acceptance is verified.

Phase F attempt confirmed the exact target commit/tree through GitHub API, but Git transport and direct source archive retrieval failed because the agent environment could not resolve GitHub. It correctly did not claim a full checkout, `git apply --check` or kernel build.

## 5. Current next work

**Phase F:** obtain complete immutable source at the target commit/tree; apply seven patches sequentially; fix integration defects; build affected target kernel objects and production provider; verify ELF/CTF/symbols/PCI aliases.

**Phase G:** implement native HID-over-I²C client; read the actual HID Descriptor Register Block and Report Descriptor; receive live reports; connect parser and pointer-core.

**Phase H:** implement native OpenIndiana VUID/STREAMS input publisher.

**Phase I:** separately authorized physical tests: cursor movement, real button press/release, detach, reboot and supported power management.

## 6. Project rules
- Work only on `touchpad-standalone`.
- Never change pinned target kernel commit/tree.
- Preserve Stage 1 read-only diagnostic safety gates.
- Do not use Linux input APIs or SMBus as a substitute for native I²C.
- No speculative GPIO/GSI values or undocumented MMIO writes.
- No parallel builds.
- Scheduled automation remains disabled.
- No CI trigger, module installation or hardware operation without explicit authorization.
- Future GitHub publication must update driver source, README, architecture docs, tests, workflow, journal and SHA-256 manifests together.

## 7. GitHub publication status

This commit updates the touchpad documentation and append-only journal to the Phase E state. It does not publish the Phase E binary source archive or apply the candidate patches to the live kernel tree. Those source files remain in the local Phase E handoff package until exact target-tree integration is verified. The root `README.md` and the existing Stage 1 diagnostic workflow are intentionally unchanged.