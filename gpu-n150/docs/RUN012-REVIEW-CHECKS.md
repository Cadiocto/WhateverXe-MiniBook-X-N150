# RUN012 · независимая матрица контрольных пунктов C01–C25

> **Уточнение 23.12.2026.** [Проверка исходных архивов и полного checkout](../evidence/run012/expert-baseline-recheck.txt) заменяет прежние статусы ниже. C07 PASS для полного RUN011, включая проверку records11. C08 BLOCKED только в части сквозной квалификации RUN012. Восстановлены входы RUN011, совпали данные consumer, DERIVED и отчёт ABI. C12 PASS для CLI R12-K02/J02 из полного checkout fdf2e00e. C13 FAIL. C15 имеет [сверку исторических экспортов и релокаций](../evidence/run012/adln-elf-baseline.txt), текущие runtime ABI и private layouts UNVERIFIED. [Текущий журнал](../../GPU-STATE.md).

## Историческая запись

Дата: 21.12.2026. Ревью-решение: CONTINUE WITH CONDITIONS · OFFLINE ONLY. Это рабочая матрица, а не утверждение полного принятия.

| ID | Область | Текущий статус | Фактическое основание / незакрытое условие |
|---|---|---|---|
| C01 | Review ZIP integrity | PASS | CRC PASS; SHA manifest 9/9. |
| C02 | Previous Agent ZIP | PASS | 8,993,571 bytes; SHA f3cb6b15…; CRC PASS; manifest 28/28. |
| C03 | Resume ZIP | PASS | 8,004,324 bytes; SHA 429b6b3c…; CRC PASS; root manifest 40/40. |
| C04 | Task manifest | PASS | Проверено из корня Task/: 15/15. |
| C05 | Git provenance | PASS WITH SCOPE | Verified parent HEAD 7c105285ea1e6939d083ee3bbc6ebaa0ef37ea88, base 8178587721ae28c2f9e8966d971057dc9203ca11, 49 ahead / 0 behind; all 41 changed paths are GPU-STATE.md or gpu-n150/**. This forensic update is fast-forward in the same scope. |
| C06 | GPU-STATE accounting | PASS AFTER CORRECTION | В этой ревизии исправлена сводка: repository HEAD, last implementation SHA и request/source SHA второй попытки разделены. |
| C07 | Full RUN011 baseline | BLOCKED | Full archive 390,537,260 bytes / SHA 6ff8f8bd… не найден. Доступен только compact 49,538-byte review ZIP. Exact source-only TAR recovered from commit/tree; не заменяет full package. |
| C08 | Full verify12.py | BLOCKED | Отсутствуют оригинальные root history/RUN011-manifest.json, changes/from-RUN011.patch, compact review at required path, root evidence/ and related profiles/chuwi/archive inputs. Не запускать с фиктивными файлами. |
| C09 | 374 legacy regressions | PASS · ATTEMPT 6 | Run 50748654368/job 156600232392 completed SUCCESS. GCC14 14.3.0; Tables5/5; RUN004–RUN010 51/25/9/12/27/48/70/57; legacy299/299 with previous242 new57 skipped0; RUN01175/75; RUN01226/26. Exact evidence 17415209698 SHA c14a7c3d…; outputs 17416217252 SHA 8a1ad3f7…. This is regression qualification only, no hardware claim. |
| C10 | TL-GPU-005 | PASS · MODEL REPLAY | Fresh VM replay: 54 baseline cases / 18 deviations; fixed 54 / 0. Fixed output identical in both repeated runs. Not hardware. |
| C11 | TL-GPU-006 | PASS · MODEL REPLAY | Fresh VM replay: 49 baseline cases / 17 deviations; fixed 49 / 0. Fixed output identical in both repeated runs. Not hardware. |
| C12 | link12.py full CLI | BLOCKED · NOT EXECUTED | K02/J02 originals remain integrity PASS. GitHub REST read the exact HEAD tree (tree 2611afdd..., 1,378 entries) and all 16 Python import-closure blobs plus six data/evidence blobs by immutable SHA, but this runtime has no supported local materialization/write bridge; git/raw GitHub DNS also fail. No CLI command, exit code or byte comparison exists. See RUN012-LINK12-CLI-BLOCKER.md. |
| C13 | RELRO | FAIL | DDX without PT_GNU_RELRO; -z now did not add segment; -z now,-z relro link rc=1. Не скрывать. |
| C14 | J02 VM graphics | ACCEPT — SOFTWARE ONLY | Run 50594757269, 12/12; renderer softpipe, DRI3 unavailable. Hardware GPU NOT TESTED. |
| C15 | Kernel runtime ABI | BLOCKED · COVERAGE GAP CLASSIFIED | C-only replay sees only drm_facade_ctf.c (187 symbols / 202 declarations, 0 C sites), not Rust object code. Pinned source audit confirms 143/143 C facade declarations have same-named Rust no_mangle definitions. This is source-level ABI inventory only: no Rust archive/object/final module or relocation mapping was found in the reviewed evidence. abi_review REQUIRED; runtime ABI and private layouts UNVERIFIED. |
| C16 | DRM/GEM/PRIME/USERPTR | MODEL / COMPILE ONLY | Mocked/single-threaded ownership model, no real ioctl/devmap/DMA/USERPTR/fences/IRQ. |
| C17 | KMS/DMA/GGTT/PPGTT | MODEL / NOT TESTED | Synthetic retirement/event sequence only; no register/MMIO, DMA bind/sync, IOMMU, GGTT/PPGTT or actual scanout. |
| C18 | MIPI DSI/panel/backlight | SYNTHETIC ONLY | Marked synthetic BDB256 fixtures; compile-only native projection. Physical VBT/PHY/DSI/power/PWM NOT TESTED. |
| C19 | Mesa/Iris/Glamor/VA | SOFTPIPE / NOT TESTED | J02 is software path; Iris/Glamor/DRI3/VA profiles and VLD unproven. |
| C20 | 21 preservation rows | PASS — MATRIX PRESERVED | 21 rows retained; all 63 device-specific cells stay NOT TESTED. |
| C21 | OFFLINE ONLY | ACTIVE / COMPLIANT | No Chuwi access, install, modload, attach, firmware, reboot or hardware test. |
| C22 | GitHub progress | COMPLIANT | Significant changes and run transitions pushed with [skip ci], each fast-forward and checked. |
| C23 | Actions concurrency | COMPLIANT | No active GPU workflow jobs at final verification. Latest completed GPU run remains 50748654368 / job 156600232392 / SUCCESS. No new run was dispatched. |
| C24 | Final package | PASS · LOCAL HANDOFF VERIFIED | Final ZIP GPU-RUN012-REMAINING-QUALIFICATION-TEAM-LEAD.zip: 3,725,413 bytes, SHA-256 29740aacf869dc6a859759ac3fc5647e69c885b1c3700658f230f9f4a6c30da8, 61 file entries, CRC PASS, clean extraction/root manifest 60/60 PASS. Original 0aa803 archive (3,715,318 bytes) and older 13150e archive (3,715,301 bytes) remain separately identified in the addendum; neither digest is conflated with final package. |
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


## 21.12.2026 · REST source fallback and Rust facade coverage update

- C05 remains PASS WITH SCOPE: verified parent HEAD 7c105285ea1e6939d083ee3bbc6ebaa0ef37ea88; 49 ahead / 0 behind; 41 paths in scope. This update is fast-forward only.
- C12 remains BLOCKED / NOT EXECUTED. Exact recursive source tree and immutable blob content are readable through GitHub REST, but current runtime cannot materialize the returned exact blob bytes into a local executable source tree. No substitute checkout or helper stub was used; no CLI exit/stdout/stderr/byte-compare result exists.
- C15 source-level investigation confirms 143 facade C ABI declarations and an exact same-name set of 143 Rust no_mangle definitions. This does not provide Rust object relocation/callsite, final ELF/link, runtime ABI or private type-layout evidence. Keep abi_review=REQUIRED, runtime_abi=UNVERIFIED, private_type_layout=UNVERIFIED.
- C24 package identity is 0aa803... (3,715,318 bytes / 63 entries / CRC PASS / clean extraction / 57 of 57 root hashes). The old 13150... identity is a distinct 3,715,301-byte historical record, not available for current recheck.
- C07/C08 verify12-full remains BLOCKED; C13 RELRO remains FAIL; hardware NOT TESTED; Published HOLD; RUN013 prohibited.


## Final Team Lead package · 21.12.2026 · verified after clean extraction

- Archive: GPU-RUN012-REMAINING-QUALIFICATION-TEAM-LEAD.zip
- Exact size: 3,725,413 bytes
- SHA-256: 29740aacf869dc6a859759ac3fc5647e69c885b1c3700658f230f9f4a6c30da8
- ZIP: 61 file entries; CRC PASS
- Clean extraction: PASS; root SHA256SUMS 60/60 PASS
- Contents preserve original K02/J02, attempt-5/6 evidence and outputs byte-for-byte; includes the new remaining-qualification addendum, Rust ABI forensic report and exact link12 source-closure inventory.
- This is a Team Lead evidence/report handoff, not a byte-complete Git source checkout and not full RUN012 acceptance.


## Continuation check record — 2026-12-21

| Gate | Command / evidence | Result | Boundary |
|---|---|---|---|
| Stage 0 baseline | GitHub branch/ref/tree, active runs, request.json blob, handoff ZIP checks | PASS | Remote HEAD `e26fd0e...`; active GPU jobs 0; request blob unchanged. No local Git worktree. |
| C12 full link12 CLI | Exact command and `c12-full-cli.stderr.txt` | BLOCKED, exit 1 | CLI actually invoked; import-time FileNotFoundError for exact `owner.json`; five data dependencies recorded; output compare not reached. |
| C12 source syntax | `python3 -B -m py_compile` over exact 16-file closure | PASS, exit 0 | Syntax only; not CLI pass. |
| C15 source matrix | `c15-source-contract-matrix.json` | PARTIAL, 142/142 | Names and argument counts line up; alias/type/layout/relocation/runtime ABI unverified. |
| C07/C08 owner package | Conversation/Library search and 5 pages of Actions artifact metadata; `c07-c08-owner-package-search.json` | BLOCKED | Exact 390,537,260-byte package not found; verify12 not run. |
| C13 RELRO | Original J02 evidence `link12.json` | FAIL | No PT_GNU_RELRO; `-z relro` rejected. |
| New Actions / regression replay | No command run | NOT RUN by prohibition | Attempt 6 and prior regression suites not repeated. |
| Kernel/Rust/module build | No command run | NOT RUN by prohibition | No target compile, load, VM or hardware claim. |
