# GPU-RUN012 Stage A — Published Retest Handoff

Date: 2026-12-22

## Repository
- Repository: Cadiocto/WhateverXe-MiniBook-X-N150
- Branch: agent/oi-intel-n150-gpu
- Parent commit for this publication: ea1c18f5d4cf194bd7e3c658e9b26c38a17f93aa
- Starting tree: e395b38c835a046372c86e91adf633a945ac3857
- gpu-n150/ci/request.json remains unchanged at blob e7178cc6425da1f333ecab381a3562a550268ef4.

## Corrected fixtures
- gpu-n150/tests/adln_pci_resources_test.c — blob a541ea18274073b3e56ecd40f7b4a9772ac34404.
- gpu-n150/tests/adln_pci_ranges_test.c — blob f54f5411a04ed83ec88e46f94fc276a5e64023b1.
- The resources fixture checks non-overlapping adjacent CPU intervals: BAR0 [0x70000000, 0x80000000), BAR1 [0x80000000, 0x90000000).
- The bridge positive prefetch case sets both child and parent prefetch flags. The negative mismatch regression remains intact.
- Production parser files, framebuffer helper and patches 0001–0005 were not changed.

## Published binary artifacts
Source bundle:
- Path: gpu-n150/qualification/GPU-RUN012-OFFLINE-HOST-BUNDLE-RETEST.zip
- Size: 31,594 bytes
- SHA-256: 7a97994dbbed885691c77a305ae9f51829584e3589083bb824aa70d7db9eb81b
- Git blob SHA-1: 35e4d26ed41e5178f3d618648164c3de55679fa8

Results archive:
- Path: gpu-n150/qualification/GPU-RUN012-STAGE-A-RESULTS-RETEST.zip
- Size: 7,126 bytes
- SHA-256: 791e03bfc08faf982f201dcbc11e6666865149c17d01d4a2251a5bf257b5e545
- Git blob SHA-1: a684bbe59b32b6ba941da06e664140f65255bd2d

The archives are native binary Git blobs, not Base64 text files. Their Git blob SHA-1 values exactly match independent local calculations over the original ZIP bytes. SHA-256 sidecars are published alongside them.

## Stage A host qualification
Compiler: x86_64-linux-gnu-gcc (Debian 14.2.0-19) 14.2.0.
Flags: -std=c99 -Wall -Wextra -Werror -pedantic; optimized runs use -O2; UBSan runs use -O1 -g -fsanitize=undefined -fno-sanitize-recover=all.

Six sequential suites:
| Suite | Checks | Failures | Exit |
|---|---:|---:|---:|
| PCI resources — GCC C99 | 101 | 0 | 0 |
| PCI resources — UBSan | 101 | 0 | 0 |
| PCI ranges — GCC C99 | 72 | 0 | 0 |
| PCI ranges — UBSan | 72 | 0 | 0 |
| Framebuffer — GCC C99 | 205 | 0 | 0 |
| Framebuffer — UBSan | 205 | 0 | 0 |
| Total | 756 | 0 | 6 × 0 |

This records local host qualification only. It does not establish hardware functionality, target integration, or a functioning framebuffer caller.

## Archive integrity
Source bundle: 21 ZIP entries; 19 SOURCE-MANIFEST rows; 20 SHA256SUMS entries; CRC and internal checksum verification passed. It contains 17 tracked repository inputs and two bundle-generated support files.
Results archive: 22 ZIP entries; 21 internal checksum entries; six individual stdout and six individual stderr files plus runner output and execution metadata. CRC and internal checksum verification passed.

## Publication and restrictions
This handoff is part of the Stage A publication commit on the authorized branch. The publication was prepared without changing request.json; the inspected workflow filters do not match these paths, so no workflow was expected to run. No CI was manually triggered.

No target/kernel/KMOD build, installation, module load/unload, probe/attach or PCI ID/alias change, MMIO/PTE read, firmware/DSI/panel/backlight/power operation, physical hardware qualification, BE operation, RUN013, Stage B or driver integration was performed.

Status: Stage A retest evidence published. Independent Technical Lead post-publication review remains required. Full GPU-RUN012 acceptance is NOT granted. Framebuffer API remains BLOCKED. Current project status remains OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED.
