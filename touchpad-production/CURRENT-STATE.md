# CHUWI MiniBook X N150 — Current Engineering State

**As of:** 10 December 2026  
**Target:** OpenIndiana Hipster 2026.10, x86_64/amd64  
**Immutable illumos kernel:** `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Expected tree:** `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`  
**Runtime identity:** `illumos-c893fd03ad`  
**Repository/branch:** `Cadiocto/WhateverXe-MiniBook-X-N150` / `touchpad-standalone`

## Objective

Achieve physical built-in touchpad operation: controller attaches to PCI `8086:54EB`; the native `i2cnex` child appears beneath that controller; `tp_iichid` attaches and reads HID descriptors; input reports become pointer/button events. A production module build alone is not acceptance.

## Verified baseline

- Live branch at takeover refresh: HEAD `29278e007cb38dc760d978e6ee39d735bab185a5`; tree `a14e8a00fc33229719867208f139ac70ef21db24`.
- Exact-source export run `48414534536` completed successfully after replaying patches 0001–0022 against the pinned target commit/tree. Artifact ZIP SHA-256: `4ba6528279e3aa7940e63dd2158e653f5834a46ba6c5a03191064d0b6570fdc8`.
- The exported post-0022 `intel_lpss_i2c.c` fingerprint is `069f3927bd4248c44359c8146966f3363459c0e2ce29b8ceeb820217595c6498`. The reconstructed host-test fixture matches the exported hashes for that file and the two DesignWare probe files.
- The old PATCH 0023 fails to apply to the exact exported source at its stale line-864 hunk. The corrected PATCH 0023 (SHA-256 `774d39025a7e6df16d66e606008b37525c0bb40b67d863cd8fde020191c79764`) applies cleanly and changes both initial attach and shared resume/recovery ordering.
- Last actual production build remains Build #30, run `48316556231`, patches 0001–0021. The owner installed it and rebooted; built-in touchpad did not work, external USB mouse remained usable. The recent successful exporter run is not a production build.

## Runtime architecture blocker

The owner-provided runtime report showed `intel_lpss_i2c` associated with PCI `8086:54EB`, but no native `i2cnex` child beneath it. The shown `i2cnex` instances belonged to distinct PCH SMBus device `8086:54A3`. `tp_iichid` was not confirmed attached. The next controlled hardware diagnostics must use the corrected compiled driver and PATCH 0022 register snapshot, but hardware activation still requires separate permission.

## Current source change

PATCH 0023 now initializes the LPSS private block before probing DesignWare in both:
1. `lpss_attach()`;
2. `lpss_reinitialize_locked()`, used by resume and recovery.

The exact manifest, real-apply regression test, source fingerprints, patch-application guide and Phase H journal are updated atomically. Exact post-0022 patch replay/export passed; exact new PATCH 0023 apply passed locally. The 23-patch production replay/build has not yet run.

## Acceptance gates

| Gate | State | Required evidence |
|---|---|---|
| P0 — provider attach | NOT PROVEN at runtime | 54EB DDI attach and successful provider registration |
| P1 — native child | NOT PROVEN | Genuine `i2cnex` child under `pci8086,54eb@15,3` |
| P2 — HID contract | NOT PROVEN at runtime | Valid DSM property on child; `tp_iichid` attach; HID/report descriptor reads |
| P3 — production build | NOT PROVEN for 23-patch series | Full exact-target replay, all 3 modules, ELF/CTF/dependencies, proto/header, full nightly/protocmp, verified package |
| P4 — physical input | NOT PASSED | Built-in cursor movement and left/right buttons |

## Safety and invariants

No kernel pin changes. No other branch changes. No AX101/Wi-Fi work. No SMBus fallback, hardcoded touchpad address or HID register, synthetic child node, or `_DSM` execution. No hardware operation has been performed in this session. Install/module activation/reboot and physical testing require separate owner authorization. Never run concurrent production builds.
