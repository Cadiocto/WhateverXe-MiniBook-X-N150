# RUN012 · независимая матрица контрольных пунктов C01–C25

Дата: 21.12.2026. Ревью-решение: CONTINUE WITH CONDITIONS · OFFLINE ONLY. Это рабочая матрица, а не утверждение полного принятия.

| ID | Область | Текущий статус | Фактическое основание / незакрытое условие |
|---|---|---|---|
| C01 | Review ZIP integrity | PASS | CRC PASS; SHA manifest 9/9. |
| C02 | Previous Agent ZIP | PASS | 8,993,571 bytes; SHA f3cb6b15…; CRC PASS; manifest 28/28. |
| C03 | Resume ZIP | PASS | 8,004,324 bytes; SHA 429b6b3c…; CRC PASS; root manifest 40/40. |
| C04 | Task manifest | PASS | Проверено из корня Task/: 15/15. |
| C05 | Git provenance | PASS WITH SCOPE | Branch HEAD 41ecd402…; base 81785877…; 31 ahead / 0 behind; 39 changed paths, все только gpu-n150/ и root GPU-STATE.md; fast-forward only. |
| C06 | GPU-STATE accounting | PASS AFTER CORRECTION | В этой ревизии исправлена сводка: repository HEAD, last implementation SHA и request/source SHA второй попытки разделены. |
| C07 | Full RUN011 baseline | BLOCKED | Full archive 390,537,260 bytes / SHA 6ff8f8bd… не найден. Доступен только compact 49,538-byte review ZIP. Exact source-only TAR recovered from commit/tree; не заменяет full package. |
| C08 | Full verify12.py | BLOCKED | Отсутствуют оригинальные root history/RUN011-manifest.json, changes/from-RUN011.patch, compact review at required path, root evidence/ and related profiles/chuwi/archive inputs. Не запускать с фиктивными файлами. |
| C09 | 374 legacy regressions | FAIL · FIX PUBLISHED | Attempt 4 RUN004 51, RUN005 25, CI 9, RUN006 12, RUN007 27 PASS; RUN008 47/48, one Solaris nm vs GNU nm error; RUN009–RUN010 not run. Fix 41ecd402… explicitly selects verified GNU nm; local targeted 1/1 PASS. A fresh OpenIndiana replay must still prove legacy 299 and aggregate 374. |
| C10 | TL-GPU-005 | PASS · MODEL REPLAY | Fresh VM replay: 54 baseline cases / 18 deviations; fixed 54 / 0. Fixed output identical in both repeated runs. Not hardware. |
| C11 | TL-GPU-006 | PASS · MODEL REPLAY | Fresh VM replay: 49 baseline cases / 17 deviations; fixed 49 / 0. Fixed output identical in both repeated runs. Not hardware. |
| C12 | link12.py full CLI | PARTIAL / BLOCKED | Exact source module replay с узким harness побайтно совпал с link-J02.json. Полный checkout CLI и original artifact CLI replay ещё не завершены; GHA artifact fetch вернул HTTP 401. |
| C13 | RELRO | FAIL | DDX without PT_GNU_RELRO; -z now did not add segment; -z now,-z relro link rc=1. Не скрывать. |
| C14 | J02 VM graphics | ACCEPT — SOFTWARE ONLY | Run 50594757269, 12/12; renderer softpipe, DRI3 unavailable. Hardware GPU NOT TESTED. |
| C15 | Kernel runtime ABI | BLOCKED | Source/prototype comparison only; drm_core caller replay gap; loaded kernel/module/provider/runtime binding and private layouts unverified. |
| C16 | DRM/GEM/PRIME/USERPTR | MODEL / COMPILE ONLY | Mocked/single-threaded ownership model, no real ioctl/devmap/DMA/USERPTR/fences/IRQ. |
| C17 | KMS/DMA/GGTT/PPGTT | MODEL / NOT TESTED | Synthetic retirement/event sequence only; no register/MMIO, DMA bind/sync, IOMMU, GGTT/PPGTT or actual scanout. |
| C18 | MIPI DSI/panel/backlight | SYNTHETIC ONLY | Marked synthetic BDB256 fixtures; compile-only native projection. Physical VBT/PHY/DSI/power/PWM NOT TESTED. |
| C19 | Mesa/Iris/Glamor/VA | SOFTPIPE / NOT TESTED | J02 is software path; Iris/Glamor/DRI3/VA profiles and VLD unproven. |
| C20 | 21 preservation rows | PASS — MATRIX PRESERVED | 21 rows retained; all 63 device-specific cells stay NOT TESTED. |
| C21 | OFFLINE ONLY | ACTIVE / COMPLIANT | No Chuwi access, install, modload, attach, firmware, reboot or hardware test. |
| C22 | GitHub progress | COMPLIANT | Significant changes and run transitions pushed with [skip ci], each fast-forward and checked. |
| C23 | Actions concurrency | COMPLIANT | Run 50684356686 is completed FAILURE; currently zero active GPU Actions jobs. |
| C24 | Final package | IN PROGRESS | Updated ZIP not yet generated; prior ZIP is preserved and verified. |
| C25 | RUN013 | PROHIBITED / COMPLIANT | No RUN013 commit or CI request; do not start. |

