# GPU-RUN012 · Инженерный отчёт для Technical Team Lead

Дата: 21 декабря 2026 года  
Проект: OI-Intel-N150 GPU Driver  
Устройство: CHUWI MiniBook X N150, Intel 8086:46D4  
Система: OpenIndiana Hipster amd64  
Режим: **OFFLINE ONLY** · **Published HOLD**  
Ветка: `agent/oi-intel-n150-gpu`

## Решение для приёмки

**Обновление 21.12.2026 — R12-REPLAY attempt 6 завершена SUCCESS.** Run `50748654368`, attempt 1, job `156600232392`, source/request SHA `683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6`. Evidence artifact `17415209698`: 73,450 bytes, SHA-256 `c14a7c3d9f76937558dced171c6a032acbafa137819506a441b4552b543643f6`, CRC PASS, internal manifest 37/37. Outputs artifact `17416217252`: 1,050 bytes, SHA-256 `8a1ad3f7dda49673a9594c653c199b804dca8b5684f697e309e8ff8d7e8cba95`, CRC PASS, internal inventory 2/2. OpenIndiana Hipster 2026.10 amd64 under AnyVM v0.7.5 / QEMU TCG. GCC14 14.3.0 PASS; RUN010 Tables 5/5; RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12, RUN007 27/27, RUN008 48/48, RUN009 70/70, RUN010 57/57; legacy 299/299 PASS with `previous 242 new 57 skipped 0`; RUN011 75/75; RUN012 26/26; Actions10/10; replay-request7/7; TL003/004 PASS; TL005/006 baseline103 reproduced 18+17 deviations; fixed103 had zero and was byte-identical on two runs SHA-256 `130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4`. Result JSON overall PASS, failures empty. **This accepts regression replay only.** Attempt6 `link12-full-cli` remained BLOCKED because exact K02/J02 ZIPs were not staged before its guest transfer; their later recovery does not alter that historical result. Current remote HEAD at handoff is `bd676ef7fc2bf850bba312c7c3b9ccebdf8583f7`, distinct from source/request SHA above. verify12-full remains BLOCKED; runtime ABI UNVERIFIED; kernel not rebuilt, driver load/hardware NOT TESTED; Published HOLD.

**Обновление 21.12.2026:** R12-REPLAY attempt 5 завершена FAILURE, а не IN PROGRESS. Run 50736390079 / job 156561489927 / request SHA 85f6f3426f838a88b80304356c55848e7bdf24e5. Ошибка RUN010 — `FileNotFoundError: cc` в `test_tables10.Tables.setUpClass`; 242 предыдущих теста прошли, RUN010 выполнила 52 теста и завершилась одной ошибкой инициализации класса; пять методов Tables не исполнились. GCC14 14.3.0 по пути `/usr/gcc/14/bin/gcc` подтверждён в гостевом inventory. Code fix опубликован в commit `4a1a92b34c159a86ca9fd0db323c9facf2190073`; target OpenIndiana validation ещё ожидается. 299/299 и aggregate 374/374 остаются НЕ ПРИНЯТЫ.

RUN012 в текущей среде не может быть объявлен полностью квалифицированным. Доступная часть разработки и J02 доказательства сохранены; обязательные аппаратные и runtime зависимости остаются BLOCKED/NOT TESTED. Передаю состояние на независимую проверку TL, не снимая Published HOLD.

## Git и сохранность

Исходный HEAD: `8178587721ae28c2f9e8966d971057dc9203ca11`. Последний кодовый HEAD перед этим отчётом: `0c7c710a289fad811812771401dcac266010b9d9`. Три коммита опубликованы обычным fast-forward, без force push, в единственную разрешённую ветку. Действия ограничены `gpu-n150/` и `GPU-STATE.md`. Соседние проекты и ветки не изменялись. Активных Actions jobs нет.

## R12-J02 — фактический результат

Run 50594757269, job 156116211818, attempt 1, source SHA `a8405bffd32b9dc6795789de669037b898dff148`, OpenIndiana VM, 12/12 шагов SUCCESS.

| Проверка | Результат |
|---|---|
| MATE на собственном Xorg | PASS, 2/2 сеанса |
| Present | PASS, 16/16 кадров |
| GL_FRONT немедленное чтение | PASS, 20/20 |
| GL_FRONT синхронизированное чтение | PASS, 20/20 |
| Закрытие клиента | PASS, 2/2, без BadShmSeg |
| Повторная GLX-привязка | PASS |
| XI2 и CORE | PASS |
| Освобождение кнопки второго источника | PASS |
| Renderer | `softpipe` (CPU), не Intel GPU |
| DRI3 | недоступен / 0 |

J02 подтверждает исправление предыдущих пользовательских тестов на VM со software renderer. Она не доказывает аппаратный OpenGL, Iris, Glamor, DMA, реальную композицию или исполнение команд 46D4.

Артефакты:
- Evidence ID 17354691728, 937,967 bytes, SHA-256 `4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce`, 145 внутренних сумм.
- Outputs ID 17354477559, 2,290 bytes, SHA-256 `54bbd23d289eb2c246d3c8150532e1f6750564bdcfd59b52694cd128cabf96c2`, 2 внутренние суммы.
- Оба артефакта онлайн скачаны повторно и совпали с ZIP из исходного комплекта. Срок Actions retention: 2027-03-20 07:08:19 UTC.

## Учет J02 и независимая линковка

`gpu-n150/evidence/run012/actions.json` теперь содержит ровно одну запись J02 и сохраняет D01, J01, K01, K02. `actions12.py` проверяет branch source SHA, run/job/attempt, результат каждого шага и два точных artifact ID, digest, размер, expiry и head SHA. Исторические J01/K01 имеют отдельные неизменяемые проверки.

Точный исходник `gpu-n150/run012/link12.py` (blob `0c284d8643ad312fa038fdbb1b1b7f1e93a9c350`) исполнен в sandbox против оригинальных K02/J02 evidence. Использован минимальный harness только для чистых helpers `desktop12` (path constants) и `git11` (read/sha/require); 65 dependency keys получены из текущего GitHub N02-native.json blob `379015a7499f8b0608376129ebc1df7c5df044da`. Выход 4,958 bytes / SHA-256 `2ab7c40545161085d555a44eea551002df43db3166e5edeb834f6fa26d3a5af5`, Git blob `fa5b0869ed932e6325f58fc5b9cda357a22aed42`, байтово совпал с текущим `link-J02.json`. 65 путей, kbd 33/33, mouse 98/98, два UID 60001 сеанса. Это точный module replay с узким harness, не полный checkout CLI replay. Оба DDX без PT_GNU_RELRO; `-z now` сегмента не создаёт, `-z now,-z relro` rc=1. RELRO остаётся FAIL.

## TL-GPU-005 и TL-GPU-006

Сохранённое baseline evidence воспроизводит 18 нарушений late reply и 17 преждевременных/дрейфующих серий cadence. Исправленное evidence показывает:
- TL-GPU-005: 54 сценария, 0 нарушений.
- TL-GPU-006: 49 сценариев, 0 нарушений.
- Итого: 103 сценария, 0 нарушений.

В текущей сессии сверено содержимое независимого `tl-before.json` / `tl-after.json`; полный script replay в этой среде не запускался. Предыдущие отказные примеры не удалены.

## Доступная офлайн-разработка

| Область | Результат | Ограничение |
|---|---|---|
| GEM_CREATE | 643 вызова; 515 alloc/free; 128 copyout-held-until-close | исходный обработчик с моделируемыми file/BO callbacks; не настоящий DRM ioctl |
| GEM lifetime | 16 alias/fault orders; 64 alloc/free; stale epoch rejected | однопоточная модель |
| Scanout/KMS | 6 slots × 2 rotations × 4 retirement paths; 96 BO released | synthetic/no I/O |
| GETPARAM | 59 IDs + 2 unknown, 8 copy paths, state controls | обработчик в стенде, не runtime ioctl |
| SET_PAT | 140 ранних отказов + 3 boundary controls | модель, hardware not tested |
| MIPI DSI | 6 synthetic BDB fixtures, 35 rejects, 9,306 truncated prefixes, 132 graphs | нет реального VBT, host, PHY, питания, DCS, панели или подсветки; permitted=false |
| Geometry | две модели поворота, каждая 2,304,000 pixels | не выполнено на панели |
| Video | NV12/P010 serial ledger, cancel/retire models | нет VCS/decode/real present |
| VA/iHD | символы/файлы и decode link units H.264, HEVC, VP9, AV1 | профили UNQUERIED; аппаратный VLD NOT TESTED |
| Tray | 14 roundtrips и UI callbacks с mock, временный HOME | реальное приложение/радио не запускались |
| Recovery | бумажный план из 9 фаз и 10 unverified proofs | BE/rollback NOT TESTED; admission BLOCKED |

## Проверки и квалификация

- Root SHA256SUMS: 39/39 PASS.
- Task SHA256SUMS: 14/14 PASS.
- Девять Actions архивов: 1,496 внутренних checksum PASS.
- J02 online Evidence/Outputs digest: PASS.
- J02/K02/replay12 evidence checks: PASS.
- Новый Actions identity guard: 10/10 PASS, включая negative cases.
- Исторические регрессионные 374 tests (299+75): ранее записаны PASS, в этой сессии не перезапускались.
- TL-005/006 103 scenarios: сохранённое evidence 0 violations; текущий полный replay не выполнялся.
- Полный `verify12.py`: BLOCKED, не PASS.

### Причина блокировки полного verifier

`gpu-n150/run012/verify12.py` требует:
1. `history/GPU-RUN011-REVIEW-RUN012-RU.zip` — полный оригинальный review/input package RUN011;
2. корневой `evidence/` — сохранённые архивы и source evidence RUN011 и RUN010.

Они не присутствуют в загруженном resume ZIP и отсутствуют в корневом дереве репозитория (в нём 1,315 entries; root evidence/history отсутствуют). Загруженный `Original/GPU-RUN011-REVIEW-RUN012-RU.zip` — компактное ревью-досье, не полный базовый пакет. Подмена этих входов фиктивными файлами запрещена. Чтобы снять блокировку, восстановить именно исходный полный baseline package и выполнить из чистого checkout: `python3 -B gpu-n150/run012/verify12.py`.

## Состояние J01/K01 и другие отказы

- K01 Run 50551245819 — FAILURE на seal: 101 TU собраны, но `proto.sha256` содержит только 83 байта, objects inventory пуст, итоговый outputs отсутствует. Исторический FAIL сохранён.
- J01 Run 50548824258 — workflow success 12/12, но независимый component/evidence gate FAIL: два клиента показывали BadShmSeg на detach; XI2 не отпускал правую кнопку второго устройства. J02 позже закрывает эти тесты в своей VM-сборке; J01 raw evidence и исходный отказ не переписаны.
- X01 SIGSEGV: точная инструкция/причина исторически не установлена.
- RELRO остаётся FAIL, см. выше.
- Kernel runtime ABI остаётся BLOCKED, см. `docs/RUN012-ABI.md`.

## Матрица сохранности 21 пункта

См. `gpu-n150/docs/RUN012-CHECKS.csv`. 21 строка сохраняет прежние определения. Три hardware columns — «тестовая среда до GPU», «на Chuwi с GPU», «после возврата» — остаются `NOT TESTED` для всех пунктов. Модель/VM колонка содержит только доказанные узкие результаты. PAD/Wi-Fi/USB/Tray physical regressions не оценивались; функции не изменялись.

## Нерешённые P0

1. Фактическое ядро владельца: происхождение dirty, loaded module identity, полное ABI/CTF/krtld и runtime DDI.
2. Защита boot framebuffer / vgatext и отдельные будущие решения по PCI/probe/Gen12 — ограничения не сняты.
3. Реальный stolen/BAR/RMRR/IOMMU/DMA/GGTT/PPGTT, IRQ/GT/GuC/HuC.
4. Реальные DRM core/GEM/PRIME/USERPTR/context/execbuffer/fences, DMA и завершение на движке.
5. Native KMS/MIPI DSI, профиль панели, питание, backlight, vblank и безопасный rollback/BE.
6. Iris/OpenGL/GBM/DRI3/Present, Glamor, Xorg Modesetting, MATE composition и отсутствие software fallback.
7. VA-API VLD на 46D4 для H.264/HEVC/VP9/AV1, профили, VCS и предъявление кадров.
8. Сон, reset, power, стабильность, повторный вход/холодный запуск.
9. Независимый recovery без сети и проверка сохранности всех 21 функций до/с GPU/после возврата.



## Дополнение продолжения 21.12.2026

- Review/handoff/resume manifests перепроверены: review 9/9, handoff 28/28, resume root 40/40, Task 15/15, nested compact review 15/15.
- R12-K02 Evidence artifact 17350637484 получен напрямую из GitHub: SHA-256 `3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c`; 549 внутренних контрольных сумм PASS.
- Точный исходник link12.py исполнен в sandbox с узкими helper stubs на оригинальных J02/K02 evidence. Результат byte-for-byte совпал с удалённым link-J02.json (Git blob `fa5b0869...`, 4,958 bytes, SHA-256 `2ab7c405...`). DDX imports 33/33 и 98/98; 65 dependency paths. RELRO остаётся FAIL.
- 374 регрессионных теста и 103 TL сценария пока не повторены; следующая разрешённая Actions job предназначена только для replay, без сборки kernel/Mesa/iHD. Full verify12.py остаётся BLOCKED до восстановления exact 390,537,260-byte RUN011 archive и полных исторических evidence.



## WIP продолжения 21.12.2026

Подготовлен изолированный `R12-REPLAY` stage в пределах `gpu-n150/ci`: он восстанавливает RUN011 source snapshot по точным commit/tree, запускает 374 прежних regressions, 26 RUN012 regressions, 10 Actions-contract и 7 replay-request tests, повторяет 103 TL-005/006 baseline cases и 103 fixed cases дважды для проверки воспроизводимости. Stage не собирает kernel, Mesa, iHD, DRM/KMOD и не загружает драйвер. Полный `verify12.py` запускается только при наличии полного исторического evidence; иначе статус явно остаётся BLOCKED. Перед VM в prepare выполняются Python compile preflight, `bash -n` и два request/Actions contract test suites. В sealed step ledger предусмотрена отдельная запись `replay-hosted\t0`; без неё seal должен отказать. До отдельного изменения `request.json` job не отправляется.

## Дополнение source audit 21.12.2026

Добавлен `gpu-n150/docs/RUN012-MODEL-BOUNDARIES.md`, который построчно разделяет модельные проверки GEM/scanout/GETPARAM/PAT/VBT/DSI/rotation/VA и фактические runtime требования. В частности, GEM adapter — single-threaded с mock callbacks; scanout — без регистров, ioctl и worker threads; DSI — только marked synthetic BDB256 parser, а native projection compile-only; media12 не загружает iHD и не запрашивает VA profiles. Поэтому эти PASS не переводятся в runtime ABI или HARDWARE PASS.

## Коммиты RUN012

- `82a505a389564141a2c6c62156b5a69eded49411` — добавить J02 и link evidence, обязательный verifier gate.
- `74aeff6458b0373f4d0c6353cee7fd7796208c41` — исправить artifact ID assertion и изолировать тестовые fixtures.
- `0c7c710a289fad811812771401dcac266010b9d9` — восстановить корректный action-test hook в verify12.py.

## Команды воспроизведения

Из корня полного checkout:
```sh
python3 -B Checks/check_j02.py
python3 -B Checks/check_k02.py
python3 -B Checks/replay12.py
python3 -B -m unittest discover -s gpu-n150/ci -p 'test_actions12.py' -v
python3 -B gpu-n150/run012/verify12.py
```
Первые три команды относятся к предоставленному resume evidence kit; последняя требует полного baseline package, указанного выше.

**Вердикт Coding Agent:** handoff на independent Technical Team Lead review. RUN012 не объявляется полностью принятой; Published HOLD; physical Chuwi NOT TESTED; RUN013 не начат.


## Attempt 1 · инфраструктурный failure · 21.12.2026

- Run: `50674426561`, job `156365616133`, source commit `2b30babdd315c80a928c1c8cc9dbcc603333adf7`.
- Failure evidence: artifact `17384809840`, 10,226 bytes, SHA-256 `f1ddbc35d118ec5362669383ad0571fd9cc9c982e27c8aedd63d5960acf5d758`; ZIP CRC PASS; internal manifest 16/16 PASS.
- RUN011 baseline: exact Git commit `a40a4ea9d5807eb0521639d48c67463cc0d875b2`, tree `d75e05beb88b828e806740dee1b4a3fdd888075b`; source tar 448 regular files, 2,641,920 bytes, SHA-256 `b89488643dcd3b1939d039dd656963fdf182ed3bda8fda00f8023928f2004a95`. This is a source snapshot, not the missing full 390,537,260-byte RUN011 Team Lead package.
- Host preflight contract suites: Actions 10/10 PASS; replay request 7/7 PASS.
- VM boot failure: Azure nested runner, `KVM False`; AnyVM attempted the KVM path and QEMU returned `Could not access KVM kernel module: Permission denied`. The OpenIndiana guest did not boot; 374 legacy tests, RUN012 26 tests and TL-005/006 103 scenarios were NOT RUN.
- Optional original Actions evidence downloads (K02 artifact 17350637484, J02 artifact 17354691728) returned HTTP 401 because the workflow token has no actions:read and credentials are intentionally not passed into the guest. Both were recorded BLOCKED, not substituted.
- Hosted placeholder completed; inspector/seal failed because no guest replay results existed. Attempt 1 remains FAILURE.

## Attempt 2 · исправление QEMU/KVM · WIP

Attempt 1 доказал: RUN011 baseline archive 448 files / 2,641,920 bytes, SHA-256 `b89488643dcd3b1939d039dd656963fdf182ed3bda8fda00f8023928f2004a95`, host request tests 17/17 PASS. Guest не запускался из-за недоступного nested KVM. Переход на TCG закрепляется только для `R12-REPLAY`: AnyVM v0.7.5 получает `--tcg` и `--boot-timeout-sec 1800`; `prepare.py` не требует `/dev/kvm` для этого stage; локальный action index.js пропускает KVM access/chmod только в этой ветке. Остальные workflow stages остаются KVM-only. Добавлены четыре unit tests к существующим 17 (всего 21) и включены в preflight. Никаких изменений .github/workflows или GPU component source.


## Attempt 2 · запуск TCG replay · IN PROGRESS

Run `50679625274`, attempt 1, source/request commit `7cf6e114fc0032e1cf1cb8bf0935e6baf519f685`, job `156381993836`. Checkout and evidence initialization SUCCESS; host preflight is currently in progress; guest VM is pending. This run uses the isolated AnyVM `--tcg` fallback with 1800-second boot timeout. No GPU component build, no KMOD, no driver load, no hardware pass-through. Results are not yet available.


Attempt 2 checkpoint: host preflight SUCCESS. Pinned AnyVM v0.7.5 `--tcg` path and 1800s boot timeout passed capability and launcher validation; `node --check`, Python compile, both shell syntax checks and 21 contract tests passed. VM image preparation completed and the workflow is now in the OpenIndiana guest step. This does not yet prove that QEMU started, the guest booted, or any of the requested guest test suites passed.


## Deep ABI source audit · 21.12.2026

The preserved `abi12.json` confirms 20,108 declaration-unit records, 219 distinct consumer declarations across 207 signatures (191 EXACT, 12 typedef ALIAS, 14 NO_CTF, 2 UNSPECIFIED). Localized caller-site replay is 3,459/3,459 across linuxkpi, display, headless, drm_kms and drm_helpers. `drm_core` remains a material coverage gap: 94 distinct names, 2,613 CTF/declaration sites but no mapped/replayed caller sites in this evidence. 14 CTF/header matches; SDK paths 1,046 IPS + 646 DRM/private + 6 DTrace + 2 generated. The comparator explicitly audits source prototypes, not loaded kernel bytes. Runtime ABI and private type layout remain UNVERIFIED. Details recorded in `gpu-n150/docs/RUN012-ABI.md`.


## Team Lead review crosswalk (C01–C25)

See gpu-n150/docs/RUN012-REVIEW-CHECKS.md for the current 25-point ACCEPT/FAIL/BLOCKED/IN PROGRESS matrix. The full verifier blocker and exact missing inputs are in gpu-n150/docs/RUN012-VERIFY12-BLOCKER.md.


## Clean extraction and input provenance · 21.12.2026

All four supplied inputs were freshly extracted into empty directories and rechecked. Review ZIP 9/9; previous Agent handoff 28/28; resume root 40/40; Task 15/15. Re-ran check_j02.py, check_k02.py, replay12.py from the clean resume root and test_actions12.py from the clean Agent root (10/10). Nine Actions evidence archives / 1,496 internal hashes pass. Full stdout and exact outer/inner hashes are committed in gpu-n150/evidence/run012/input-clean-extraction.log. These checks do not claim a fresh run of the 374 inherited regressions or the TL 103 replay.


## Build history / known issues / roadmap synchronized

Added the two R12-REPLAY attempts to GPU-BUILD-HISTORY.md, documented the nested Azure KVM failure, scoped TCG fallback and HTTP 401 optional evidence limitation in GPU-KNOWN-ISSUES.md, and recorded the remaining RUN012 execution sequence in GPU-ROADMAP.md. Published HOLD and hardware NOT TESTED remain.


## Attempt 2 · TCG guest run · 21.12.2026 · FAILURE with actionable harness findings

Run 50679625274, job 156381993836, source SHA 7cf6e114fc0032e1cf1cb8bf0935e6baf519f685, evidence artifact 17388486673 (55,922 bytes, SHA-256 643c65b9d2253b7a1ded92450c6fc951e394cd82ba72df8e9cea1cf7523a0eb5, CRC PASS, internal manifest 35/35). TCG OpenIndiana Hipster 2026.10 amd64 booted successfully; KVM=false, no GPU passthrough. RUN011 source baseline exact commit/tree PASS (448 files / 2,641,920 bytes, SHA b8948864...). RUN011 75/75, RUN012 26/26, Actions 10/10, request 7/7, TL003/004 PASS. TL005+006 baseline 103 cases reproduces 18+17 deviations; fixed 103 cases 0 deviations in two identical runs (hash 130099c3...).

Only legacy-299 failed. It reached run004 51/51 and run005 25/25, then ci/ 9 tests encountered two assembler errors because test_ci.py called system Sun as --64, and 14 failures because seal.py used hashlib.file_digest, absent in guest Python 3.9. The suite aborted before run006–run010. This is a real test-harness portability defect; 299 is not accepted. The next patch makes test assembler calls use pinned /usr/gcc/14/bin/gcc -m64 -x assembler, changes seal hashing to streaming SHA-256 compatible with Python 3.9, and embeds a SHA compatibility assertion into the existing transfer test (no test-count change). Full verifier and link12 CLI remain BLOCKED.


## Attempt 2 root cause and portability fix · 21.12.2026

TCG successfully booted the disposable OpenIndiana guest. The full replay ran: RUN011 75/75 PASS; RUN012 26/26 PASS; Actions 10/10 PASS; request 7/7 PASS; TL003/004 PASS; TL005/006 baseline 103 cases reproduce 18+17 baseline deviations, fixed 103 cases 0 deviations twice with identical output hashes. Only the inherited legacy-299 wrapper failed: 51 run004 and 25 run005 tests passed, then the CI sub-suite failed because test_ci.py invoked system Sun assembler as --64, and seal.py called hashlib.file_digest unavailable in Python 3.9. The suite therefore aborted before run006–run010. Attempt2 is recorded as FAILURE, not PASS.

Corrective WIP commit f186055ac3de0dc220ae15a7b515b2187003ef58: test_ci.py now emits its assembler fixture using pinned /usr/gcc/14/bin/gcc -m64 -x assembler; seal.py adds portable chunked SHA-256; existing test_transfer verifies it without changing the historical test count; preflight compiles test_ci.py. One third isolated replay is required to establish 299/299 and 374/374.


## Portability patch local smoke · 21.12.2026

On the local Linux host, the exact GCC-driver invocation assembled the .gpu_abi fixture and all four instruction controls; objdump produced expected prohibited-instruction counts 0/1/1/1. The streaming digest helper returned SHA-256 `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad` for `abc`, matching hashlib.sha256. This is a local command smoke only; it is not OpenIndiana validation. Attempt 3 must confirm on the target VM.


## Attempt 3 · portability-fixed replay · IN PROGRESS

Run `50682177638`, job `156390046120`, attempt 1, source/request commit `f952e1b5ec69b28c603661c79ce354c754c902e1`. Checkout and evidence initialization SUCCESS; host preflight in progress; guest VM pending. This run contains the Python 3.9-compatible seal SHA helper and GCC14 assembler test fix from commit `f186055ac3de0dc220ae15a7b515b2187003ef58`. TCG remains forced only for R12-REPLAY; no driver/kernel component build, module load or hardware testing.


## Attempt 3 · OpenIndiana layout fixture macro collision · 21.12.2026

Run 50682177638 / job 156390046120 / source f952e1b5ec69b28c603661c79ce354c754c902e1. Evidence artifact 17389126901: 56,154 bytes; SHA-256 d7455d540a529f8e38c8d0551549eaee064c614a03d25f77aa055d841f184590; CRC PASS; internal manifest 35/35.

Guest booted OpenIndiana Hipster 2026.10 amd64 under TCG. Host preflight passed. RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12 passed. RUN007 executed 27 tests: 26 passed and one error at test_mipi_layout_against_pinned_header. Its layout.c unconditionally defines __packed; OpenIndiana system <sys/ccompile.h> already provides the macro, and -Werror makes redefinition fatal. This is a second, independent portability problem in a synthetic VBT fixture, not a driver defect. The legacy wrapper stops before RUN008–RUN010, so legacy-299 remains FAIL. RUN011 75/75 and RUN012 26/26 pass; Actions 10/10, request 7/7, TL003/004 pass; fresh TL005/006 baseline 103 cases reproduces 18+17 deviations, fixed 103 cases 0 deviations twice with identical output hashes. Full verify12 and link12 CLI remain BLOCKED.

Corrective patch: wrap the fallback #define __packed __attribute__((packed)) in #ifndef __packed / #endif in gpu-n150/run007/layout.c. This uses the native OpenIndiana compiler macro when already defined, keeps the fallback for other platforms, preserves -Werror, packed structure semantics and existing layout size/offset assertions. A fourth single replay is required to prove all 299/374.


## Attempt 3 corrective patch · synthetic packed macro · 21.12.2026

Commit 6027173cb8ebd53a885ff4064a6d0a8985012bcc guards the fallback __packed macro in run007/layout.c with #ifndef __packed. The native OpenIndiana macro is therefore preserved when declared by system headers; other compilers retain GNU packed attribute fallback. Local GCC smoke with -Werror passed both when a platform macro exists and when fallback must be defined (sizeof=5, offsetof(v)=1). This is Linux-only command smoke; OpenIndiana validation remains attempt 4.


## Attempt 4 · guarded layout macro replay · IN PROGRESS

Run 50684356686, attempt 1, source/request commit 2b256466b66e37f69be001904166984eefab8b92. This attempt tests the published `#ifndef __packed` fix in OpenIndiana, retaining `-Werror`, pinned header hash and all layout assertions, together with previous Python 3.9 SHA/GCC14 assembler fixes. OFFLINE TCG only; one GPU Actions job; no driver/kernel component build, no module load, no hardware test. Final test statuses not yet available.


## Resume checkpoint · attempt 4 actual failure · 21.12.2026

Remote branch at resume: agent/oi-intel-n150-gpu, HEAD 48b1299554dec0118fdb76ea7d382bc40ca4c80f, 29 commits ahead / 0 behind original base, 35 allowed paths. No local worktree/process/VM was active; no GitHub Actions job remained active.

Run 50684356686, attempt 1, source 2b256466b66e37f69be001904166984eefab8b92, job 156396898018: completed FAILURE. Evidence artifact 17390530939, 56,641 bytes, SHA-256 6dde74fffb379e0af4e1fd096fe5b293a1eb11044aa1b2843bc1c19759372af1; ZIP CRC PASS and internal manifest 35/35.

The __packed guard fix is confirmed by the run: RUN007 27/27 passed. Python 3.9 SHA/GCC assembler fixes also confirmed: CI 9/9 and RUN004 51/51, RUN005 25/25, RUN006 12/12 all passed. New failure at RUN008: 48 tests, 47 pass and one ERROR, test_media_abi.Declarations.test_native_constant_record, at test_media_abi.py:36. Exact command is nm -C --defined-only control.o; the OI guest PATH is /usr/gcc/14/bin:/opt/onbld/bin/i386:/opt/onbld/bin:/usr/bin:/usr/sbin:/usr/gnu/bin, so unqualified nm resolves to native /usr/bin/nm, whose options differ. The same guest confirms /usr/gnu/bin/nm exists and package developer/gnu-binutils@2.46.1 is installed. This is a tool-selection mismatch, not a bad media ABI constant. RUN009 and RUN010 did not run; full legacy 299 and aggregate 374 remain FAIL.

Independent suites: RUN011 75/75 PASS; RUN012 26/26 PASS; Actions 10/10; replay-request 7/7; TL003/004 PASS; TL005/006 baseline 103 cases reproduces 18 +17 known deviations; fixed 103 cases 0 deviations on both runs, identical SHA 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4f. Full verify12 and full link12 CLI remain BLOCKED for missing historical package inputs and Actions artifact API HTTP 401 respectively.

First correction: gpu-n150/run008/test_media_abi.py must explicitly select GNU nm (/usr/gnu/bin/nm on OI, otherwise locate an executable whose --version output identifies GNU), preserve -C --defined-only semantics, and assert GNU identity. Do not remove any symbol or constant assertions; do not add/skip a test. Then run the targeted test on OI and continue the existing R12-REPLAY suite.


## Attempt 4 correction WIP · GNU nm selection · 21.12.2026

The failure was caused by utility shadowing, not a bad ABI constant: guest PATH orders /usr/bin before /usr/gnu/bin, so nm -C --defined-only selected native Solaris nm. The checked guest contains /usr/gnu/bin/nm and developer/gnu-binutils 2.46.1. The source correction in gpu-n150/run008/test_media_abi.py explicitly prefers /usr/gnu/bin/nm, checks --version output contains GNU, then retains -C --defined-only; fallback PATH lookup is also accepted only if GNU. All original GETPARAM and negative-output assertions remain. Test-method count stays three in this module and legacy regression count unchanged. Local Linux targeted test test_native_constant_record: 1/1 PASS with GNU nm 2.44. This is a host smoke only; OpenIndiana replay is still required.


## Attempt 5 · GNU nm OpenIndiana replay · IN PROGRESS

Run 50736390079, attempt 1, source/request commit 85f6f3426f838a88b80304356c55848e7bdf24e5, job 156561489927. The request uses the GNU nm resolver fix from code commit 41ecd402f29a4152f252be75dfaf19a84422162c. At launch: checkout and evidence initialization SUCCESS, host preflight IN PROGRESS, guest PENDING. Latest checkpoint: host preflight SUCCESS (21/21 contracts, Python compile, both shell syntax checks, pinned AnyVM TCG, Node launcher check, verified VM image); OpenIndiana guest step IN PROGRESS. The job is the only active GPU Actions run. It remains TCG-only and offline, with no component build, driver load or hardware testing.


Attempt 5 host-preflight checkpoint: SUCCESS. All 21 contract tests (10 Actions + 7 replay-request + 4 TCG override) passed. Python syntax checks, both shell syntax checks, pinned AnyVM v0.7.5 TCG capability, launcher Node syntax and verified VM image staging passed. The job has advanced to the disposable OpenIndiana guest step, which remains IN PROGRESS. No regression suite is yet accepted from attempt5.


Repeat local target test · same published source commit 41ecd402f29a4152f252be75dfaf19a84422162c. Command `python3 -m unittest -v test_media_abi.Declarations.test_native_constant_record` returned `Ran 1 test ... OK`; GNU nm version `GNU nm (GNU Binutils for Debian) 2.44`. Raw unittest log SHA-256 `871c3df9862810ddc48074ce366ef1986508cdabd42a3794a55118dce8544864` (stored at `gpu-n150/evidence/run012/attempt4-gnu-nm-local-smoke.log`). Local Linux evidence only; attempt5 OpenIndiana VM remains authoritative.


## R12-REPLAY attempt 5 · completed failure · 21.12.2026

Run 50736390079 / attempt 1 / job 156561489927; request/source SHA `85f6f3426f838a88b80304356c55848e7bdf24e5`. Completed FAILURE. Evidence artifact 17411153779, 57,971 bytes, SHA-256 `3e36a25096f5d1f54cefc56c4910360a006452c033ca7af4b778d81a9860d276`; ZIP CRC PASS; internal manifest 35/35 PASS.

- OpenIndiana Hipster 2026.10 amd64 booted under pinned AnyVM v0.7.5 TCG; kernel `illumos-b566148705`. GCC14 package `developer/gcc-14` 14.3.0 and executable `/usr/gcc/14/bin/gcc` confirmed by guest tool inventory.
- Host preflight 21/21 PASS. RUN004 51/51; RUN005 25/25; CI 9/9; RUN006 12/12; RUN007 27/27; RUN008 48/48; RUN009 70/70 PASS (242/242 previous tests). RUN010: 52 tests ran, one `setUpClass (test_tables10.Tables)` ERROR; five Tables methods did not run. Exact failure: `FileNotFoundError: [Errno 2] No such file or directory: 'cc'` at `gpu-n150/run010/test_tables10.py:21`. Therefore the legacy 299 suite and aggregate 374 suite remain FAIL / NOT QUALIFIED.
- RUN011 75/75 and RUN012 26/26 PASS; Actions contracts 10/10; replay request 7/7; TL003/004 PASS. TL005/006 baseline: 103 cases reproduce 18+17 deviations; fixed: 103 cases, zero deviations, two byte-identical runs (SHA-256 `130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4`).
- Fix commit `4a1a92b34c159a86ca9fd0db323c9facf2190073` applies the accepted GCC14 resolver pattern, preserving all C fixture content and compiler flags. A target guest gate for GCC14 14.3.0 and Tables 5/5 has been added before full regression; no OpenIndiana result is claimed yet. Next RUN012 replay must pass the full RUN004–RUN010 chain and report `previous 242 new 57 skipped 0`.
- Active GPU jobs at verification: 0. Full `verify12.py` and full `link12.py` CLI remain BLOCKED for their exact original historical/evidence inputs. No build/load, runtime ABI or hardware validation. Published HOLD; RUN013 prohibited; physical Chuwi OFFLINE ONLY.


## Update · original immutable link12 inputs restored · 21.12.2026

The previous runner-side HTTP 401 did not alter the evidence source. The original GitHub Actions archives were successfully downloaded again directly by immutable artifact ID:

- K02 artifact 17350637484; 3129012 bytes; SHA-256 `3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c`; ZIP CRC PASS; 550 entries.
- J02 artifact 17354691728; 937967 bytes; SHA-256 `4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce`; ZIP CRC PASS; 146 entries.

Both match the exact expected identities in `gpu-n150/run012/actions12.py`. This closes the missing-archive retrieval issue only. The existing exact-source narrow helper replay still matches `link-J02.json`; **full-checkout CLI replay has not yet been performed**, and `link-J02.json` is not a full CLI acceptance record. Full verify12 stays BLOCKED on the absent exact RUN011 Team Lead package and historical root inputs. RELRO FAIL remains open.


## Next qualification · full-checkout link12 CLI · 21.12.2026

The original immutable K02/J02 archives are available and verified by size, outer SHA-256, ZIP CRC, exact inventory, duplicate-path guard, safe-relative-path guard and every internal SHA-256 entry: K02 artifact 17350637484, 3,129,012 bytes, SHA-256 `3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c`, 549 internal entries; J02 artifact 17354691728, 937,967 bytes, SHA-256 `4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce`, 145 internal entries. Attempt 6 is not retroactively changed: its CLI remains BLOCKED for lack of staged archives. The next check is the exact current-checkout command `python3 -B gpu-n150/run012/link12.py K02-dir J02-dir` and byte-for-byte comparison with committed `link-J02.json`. RELRO FAIL is retained unless separately disproven.

## Update · post-replay link12 and ABI audit · 21.12.2026

### link12 full checkout

Original immutable K02/J02 inputs are restored and verified (K02 ID 17350637484, 3,129,012 bytes, SHA-256 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c, CRC PASS, 549 inner hashes; J02 ID 17354691728, 937,967 bytes, SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce, CRC PASS, 145 inner hashes). However, the exact full-checkout CLI was NOT run: the execution container has no repository checkout, GitHub hostname resolution failed, and the authorized path scope excludes workflow changes needed to create a remote host-only stage with actions:read. Do not promote the previous narrow helper replay. Current status: link12-full-cli=BLOCKED / NOT EXECUTED. See gpu-n150/docs/RUN012-LINK12-CLI-BLOCKER.md.

### drm_core ABI coverage

The zero caller-site result is now forensically classified as a source-selection/method coverage gap. units12.json includes only the CTF-shadow unit drm_facade_ctf.c for drm_core; original K02 consumers.json reports 187 symbols/202 declaration occurrences, 0 sites. The pinned file documents that it defines no code/data used by the module and exists to emit CTF for an otherwise Rust module. The present C parser only processes selected C compile commands and ELF RELA records. Thus the zero is not proof of no Rust caller sites. ABI closure still requires source-bound Rust object/relocation evidence. Keep abi_review=REQUIRED, runtime_abi=UNVERIFIED, private layouts UNVERIFIED; hardware NOT TESTED.

Full verify12 remains BLOCKED on the exact absent RUN011 Team Lead package and historical root inputs. RELRO FAIL is unchanged. No kernel rebuild, driver load or hardware action.


## Final handoff package · 21.12.2026

Created and verified the updated cleanly extractable handoff ZIP: GPU-RUN012-POST-REPLAY-TEAM-LEAD.zip, 3,715,301 bytes, SHA-256 13150e7e63b72c33e7a40c05495403ef790c36cb39b25eb6225ab9fb5a02e43f; ZIP CRC PASS; clean extraction and root SHA256SUMS 57/57 PASS. It retains original attempt5/6 evidence, outputs and immutable K02/J02 archives, with the corrected state snapshot, attempt6 regression result, full-checkout CLI blocker, ABI forensic explanation and verify12 blocker. This ZIP is an evidence/report handoff, not a byte-complete Git source checkout.



## GPU-RUN012 remaining qualification · continuation result · 21.12.2026

### Remote state and handoff identity

Immediately before this documentation commit, branch agent/oi-intel-n150-gpu was re-read at 7c105285ea1e6939d083ee3bbc6ebaa0ef37ea88; base 8178587721ae28c2f9e8966d971057dc9203ca11, 49 ahead / 0 behind. Latest Actions remains 50748654368 SUCCESS; active GPU job count 0. Attempt 6 evidence/output identities are unchanged. No GPU Actions run was launched.

The available GPU-RUN012-POST-REPLAY-TEAM-LEAD.zip bytes were verified as 3,715,318 bytes, SHA-256 0aa80319bebf279062663c92c6746a58432b49ccf8ffd443327e864907412e14, 63 ZIP entries, CRC PASS, clean extraction and 57/57 root-manifest hashes PASS. The separate 3,715,301-byte / 13150e7e... identity occurs in the earlier committed record, but those exact bytes were not available in this runtime and were not independently reverified.

### Full link12 CLI — still BLOCKED / NOT EXECUTED

The exact branch parent recursive tree was obtained from GitHub REST (commit 7c105285..., tree 2611afdd07f149690ccf0466021f957e43bb098c, 1,378 entries, not truncated). The exact Python import closure (16 files / 105,379 bytes) and six JSON/data dependencies were resolved to immutable blob IDs and retrieved through the connector. Their identities are enumerated in RUN012-LINK12-CLI-BLOCKER.md.

However, this environment cannot materialize those connector-returned blobs into a local checkout. git ls-remote returned exit 128 due to unresolved github.com; raw GitHub host DNS also failed. The execution container is Linux x86_64 / Python 3.13.5 at /, with no project .git. No local source tree was synthesized. Workflow/permission changes are out of scope. The exact command was not run and there is no CLI exit code, stdout/stderr, generated result, stdout SHA or byte comparison. The narrow helper replay remains partial. C12 stays BLOCKED / NOT EXECUTED.

### Rust ABI source investigation

Pinned source commit/tree, Cargo staticlib/build-target configuration, link script, export map and generated facade maps are inventoried in RUN012-ABI.md and RUN012-RUST-ABI-FORENSICS.md. The current bindings.rs exposes 143 unique facade declarations; source-level Rust no_mangle definitions match the 143-name set exactly (0 missing / 0 extra). This is not object relocation, final link, calling convention, private-layout or runtime proof.

Actions artifact metadata search covered 492 records (92 GPU-labelled). K02/J02 and selected R11 N01/N02 evidence/output archives were inspected; no matching source-bound drm_module.a, Rust object, final drm_core ELF or relocation/link evidence was recovered. No build was attempted. Required archive/build metadata and final object-level evidence remain missing. Keep abi_review=REQUIRED, runtime_abi=UNVERIFIED, private_type_layout=UNVERIFIED.

Full verify12.py remains BLOCKED by the exact missing RUN011 owner archive and root history/evidence inputs. RELRO FAIL unchanged. No component/kernel build, module load, install, reboot, passthrough or hardware test. Published HOLD, RUN013 prohibited, physical CHUWI OFFLINE ONLY. Stop for independent Team Lead review; do not self-accept RUN012.


## Final Team Lead package · 21.12.2026 · verified after clean extraction

- Archive: GPU-RUN012-REMAINING-QUALIFICATION-TEAM-LEAD.zip
- Exact size: 3,725,413 bytes
- SHA-256: 29740aacf869dc6a859759ac3fc5647e69c885b1c3700658f230f9f4a6c30da8
- ZIP: 61 file entries; CRC PASS
- Clean extraction: PASS; root SHA256SUMS 60/60 PASS
- Contents preserve original K02/J02, attempt-5/6 evidence and outputs byte-for-byte; includes the new remaining-qualification addendum, Rust ABI forensic report and exact link12 source-closure inventory.
- This is a Team Lead evidence/report handoff, not a byte-complete Git source checkout and not full RUN012 acceptance.


## TEAM LEAD REPORT — GPU-RUN012 continuation checkpoint · 2026-12-21

### STAGE / ISSUE

C12 full CLI materialization, C15 Rust/C source FFI review, C07/C08 owner package search, C13 RELRO evidence update, source defect backlog.

### BEFORE

- Branch: `agent/oi-intel-n150-gpu`
- Remote HEAD before work: `e26fd0e6e7d96b82b9e7d2fd641d4816a20a430e`
- Parent: `45148bbc61a90f7447b860cd75f80e27507385cd`
- Tree: `b25fbf313033020893caf1cbbbc898ec27ebc700`
- GPU Actions active jobs: 0
- `gpu-n150/ci/request.json` blob: `e7178cc6425da1f333ecab381a3562a550268ef4`
- Local worktree absent; no existing local Git changes to preserve.

### ROOT CAUSE / FINDINGS

- **C12:** the exact 16-file Python import closure was materialized and syntax-checked, but the complete runtime data closure was not. Full CLI stopped at import-time while reading the absent exact `owner.json`; four additional exact data dependencies were identified. No `link12.py` code defect was proven.
- **C15:** 142 C prototypes, 142 Rust bindings and 142 exported Rust definitions align by name and parameter count. External DDI aliases remain unresolved; the separate `drm_debug` C volatile / Rust Atomic representation requires further proof.
- **C07/C08:** exact original RUN011 owner archive not found by current uploads/Library or current branch Actions artifact metadata. No replacement was synthesized.
- **C13:** RELRO test evidence continues to fail as previously recorded. No source or linker flags changed.
- **Production-source write boundary:** current allowed paths are `GPU-STATE.md` and `gpu-n150/**`; the pinned DRM implementation is external `isoriano1968/illumos-drm`. Root `WhateverXe/**` is the separate macOS component and was not modified.

### IMPLEMENTATION / EVIDENCE

- Added full C12 execution record and exact stderr.
- Added detailed 142-row C15 source-contract matrix and a targeted checker/unittest.
- Added C07/C08 search record, C13 RELRO forensic JSON and machine-readable defect backlog.
- Appended C12, C15, review-check and roadmap/state updates.
- No production kernel/driver source file was changed.
- No new build, Actions run, VM test or hardware operation was performed.

### TESTS

- Exact 16-file Python closure `py_compile`: exit 0.
- C15 matrix structural verification against the fetched exact GitHub blob: 142 rows, 142 unique names, 0 argument-count inconsistencies.
- Full `link12.py`: exit 1 at import-time missing `owner.json`; stderr SHA-256 `0ec45bf890ce38c7850098ae944238e8ae1a09e4093b063aaf65182f3eed23a4`; generated JSON not reached.
- No full regression replay or forbidden compile/build/test was run.

### STATUS

| Domain | Result |
|---|---|
| Source inventory | PARTIAL |
| Host Python syntax | PASS |
| C12 full CLI | BLOCKED |
| C15 source name/argument matrix | PASS for checked dimensions only |
| Exact C/Rust type ABI | REQUIRED / PARTIAL |
| Compile | NOT RUN |
| VM qualification | NOT RUN |
| Runtime ABI / relocation | UNVERIFIED / BLOCKED |
| Hardware execution | NOT TESTED |
| GPU-RUN012 acceptance | NOT ACCEPTED |
| Published status | HOLD |

### REMAINING / NEXT ACTION

1. Materialize the five exact C12 data blobs, verify Git object IDs and SHA-256, then rerun only full `link12.py`.
2. Retrieve and inspect pinned DDI dependency source to expand C/Rust aliases; do not overstate source-level matching as ABI proof.
3. Continue searching for exact RUN011 owner package; do not run verify12 on substitutes.
4. Preserve C13 FAIL and identify exact linker build/version if available in captured evidence.
5. Continue only permitted `gpu-n150/**` work until production source write scope is clarified.

### TEAM LEAD DECISION REQUEST

Please explicitly authorize one of these exact production-source boundaries before any production implementation edits:
- direct source changes in `isoriano1968/illumos-drm` at pinned commit `f65a9df3079f57a8479cd1d966bcd400e5def710`, on a specified working branch; or
- a specified vendored production-source path under this repository's `gpu-n150/**`.

No source writes outside the current authorized paths have been made. No build, module load, VM, Actions or physical hardware permission is requested in this report.
