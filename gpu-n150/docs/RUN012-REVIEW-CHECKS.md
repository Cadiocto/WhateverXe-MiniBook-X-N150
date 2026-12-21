# RUN012 · независимая матрица контрольных пунктов C01–C25

Дата: 21.12.2026. Ревью-решение: CONTINUE WITH CONDITIONS · OFFLINE ONLY. Это рабочая матрица, а не утверждение полного принятия.

| ID | Область | Текущий статус | Фактическое основание / незакрытое условие |
|---|---|---|---|
| C01 | Review ZIP integrity | PASS | CRC PASS; SHA manifest 9/9. |
| C02 | Previous Agent ZIP | PASS | 8,993,571 bytes; SHA f3cb6b15…; CRC PASS; manifest 28/28. |
| C03 | Resume ZIP | PASS | 8,004,324 bytes; SHA 429b6b3c…; CRC PASS; root manifest 40/40. |
| C04 | Task manifest | PASS | Проверено из корня Task/: 15/15. |
| C05 | Git provenance | PASS WITH SCOPE | Verified HEAD before final handoff-status checkpoint: 7e427b4192c3873f1f0a1c84e7e0e0a5e244355d, base 8178587721ae28c2f9e8966d971057dc9203ca11, 48 ahead / 0 behind; all historical changed paths are GPU-STATE.md or gpu-n150/**. Final checkpoint is a normal fast-forward in the same scope. No force push/reset/history rewrite. |
| C06 | GPU-STATE accounting | PASS AFTER CORRECTION | В этой ревизии исправлена сводка: repository HEAD, last implementation SHA и request/source SHA второй попытки разделены. |
| C07 | Full RUN011 baseline | BLOCKED | Full archive 390,537,260 bytes / SHA 6ff8f8bd… не найден. Доступен только compact 49,538-byte review ZIP. Exact source-only TAR recovered from commit/tree; не заменяет full package. |
| C08 | Full verify12.py | BLOCKED | Отсутствуют оригинальные root history/RUN011-manifest.json, changes/from-RUN011.patch, compact review at required path, root evidence/ and related profiles/chuwi/archive inputs. Не запускать с фиктивными файлами. |
| C09 | 374 legacy regressions | PASS · ATTEMPT 6 | Run 50748654368/job 156600232392 completed SUCCESS. GCC14 14.3.0; Tables5/5; RUN004–RUN010 51/25/9/12/27/48/70/57; legacy299/299 with previous242 new57 skipped0; RUN01175/75; RUN01226/26. Exact evidence 17415209698 SHA c14a7c3d…; outputs 17416217252 SHA 8a1ad3f7…. This is regression qualification only, no hardware claim. |
| C10 | TL-GPU-005 | PASS · MODEL REPLAY | Fresh VM replay: 54 baseline cases / 18 deviations; fixed 54 / 0. Fixed output identical in both repeated runs. Not hardware. |
| C11 | TL-GPU-006 | PASS · MODEL REPLAY | Fresh VM replay: 49 baseline cases / 17 deviations; fixed 49 / 0. Fixed output identical in both repeated runs. Not hardware. |
| C12 | link12.py full CLI | BLOCKED · NOT EXECUTED | Original K02/J02 archives are restored and pass outer SHA/size, CRC, exact inventory, safe path and inner manifest checks. Full CLI was not executed: no complete project checkout in the runtime; github.com DNS unavailable; authorized changed paths exclude .github workflow changes for a host-only actions:read stage. Prior pure-helper replay remains PARTIAL only. Exact command and recovery gate in RUN012-LINK12-CLI-BLOCKER.md. |
| C13 | RELRO | FAIL | DDX without PT_GNU_RELRO; -z now did not add segment; -z now,-z relro link rc=1. Не скрывать. |
| C14 | J02 VM graphics | ACCEPT — SOFTWARE ONLY | Run 50594757269, 12/12; renderer softpipe, DRI3 unavailable. Hardware GPU NOT TESTED. |
| C15 | Kernel runtime ABI | BLOCKED · COVERAGE GAP CLASSIFIED | drm_core zero replay sites are from one CTF-shadow C TU (drm_facade_ctf.c) selected in the C-only plan; pinned drm_core implementation is Rust. K02 CTF shadow has 187 symbols / 202 declaration records, 0 code sites. This proves a source/method coverage gap, not no callers. Rust object/source-bound callsite mapping, live loaded-kernel/provider identity, runtime calling convention and private layouts remain UNVERIFIED. |
| C16 | DRM/GEM/PRIME/USERPTR | MODEL / COMPILE ONLY | Mocked/single-threaded ownership model, no real ioctl/devmap/DMA/USERPTR/fences/IRQ. |
| C17 | KMS/DMA/GGTT/PPGTT | MODEL / NOT TESTED | Synthetic retirement/event sequence only; no register/MMIO, DMA bind/sync, IOMMU, GGTT/PPGTT or actual scanout. |
| C18 | MIPI DSI/panel/backlight | SYNTHETIC ONLY | Marked synthetic BDB256 fixtures; compile-only native projection. Physical VBT/PHY/DSI/power/PWM NOT TESTED. |
| C19 | Mesa/Iris/Glamor/VA | SOFTPIPE / NOT TESTED | J02 is software path; Iris/Glamor/DRI3/VA profiles and VLD unproven. |
| C20 | 21 preservation rows | PASS — MATRIX PRESERVED | 21 rows retained; all 63 device-specific cells stay NOT TESTED. |
| C21 | OFFLINE ONLY | ACTIVE / COMPLIANT | No Chuwi access, install, modload, attach, firmware, reboot or hardware test. |
| C22 | GitHub progress | COMPLIANT | Significant changes and run transitions pushed with [skip ci], each fast-forward and checked. |
| C23 | Actions concurrency | COMPLIANT | No active GPU workflow jobs at final verification. Latest completed GPU run remains 50748654368 / job 156600232392 / SUCCESS. No new run was dispatched. |
| C24 | Final package | PASS · LOCAL HANDOFF VERIFIED | GPU-RUN012-POST-REPLAY-TEAM-LEAD.zip generated, CRC PASS, clean extraction verified, root SHA256SUMS 57/57 PASS. SHA-256 13150e7e63b72c33e7a40c05495403ef790c36cb39b25eb6225ab9fb5a02e43f. Contains original evidence and full current status report; it is not the complete Git source checkout. |
| C25 | RUN013 | PROHIBITED / COMPLIANT | No RUN013 commit or CI request; do not start. |



## Post-replay update · 21.12.2026

- C09 regression qualification: PASS on attempt 6; see run 50748654368, original evidence artifact 17415209698 and outputs artifact 17416217252. Preserve the earlier attempts 1–5 and their failures in the history.
- C07/C08 full verify12: BLOCKED pending exact full RUN011 owner package and historical root inputs; attempt6 verifier reported the exact missing baseline inputs.
- Full link12 CLI: NOT YET QUALIFIED. Attempt6 was accurately BLOCKED because its transfer had no K02/J02 ZIPs. Original artifacts are now reverified and staged locally by their immutable IDs; execute the exact full-checkout CLI and byte-compare with committed link-J02.json.
- C15 runtime ABI: BLOCKED / UNVERIFIED; drm_core caller-site coverage remains unresolved. RELRO FAIL remains. Driver load and hardware remain NOT TESTED; Published HOLD.


## Post-replay forensic update · 21.12.2026

- C12: Original inputs PASS; full-checkout CLI NOT EXECUTED / BLOCKED for missing local checkout and inability to fetch the repository tree into this runtime. Creating a remote host-only workflow would require paths/permissions outside the currently authorized scope. Do not classify helper replay as full CLI PASS.
- C15: Zero current drm_core caller sites are explained as an inventory/method coverage gap: current GCC C unit inventory contains only the CTF facade shim; the pinned driver core implementation is Rust. K02 data shows 187 symbols / 202 declaration occurrences and 0 sites in that shim. Rust callers were not analysed by this C-only flow. Runtime ABI remains UNVERIFIED.
- C07/C08 remain BLOCKED for the full historical RUN011 package. C13 RELRO remains FAIL. C21 OFFLINE ONLY, C25 RUN013 prohibited, Published HOLD.
