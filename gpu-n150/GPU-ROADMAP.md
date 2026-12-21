# OI-Intel-N150 · Условия перехода между этапами

## RUN012 · 20.12.2026 · OFFLINE ONLY · INDEPENDENT REVIEW

R12-J02 SUCCESS 12/12: два сеанса MATE на собственном Xorg, Present 16/16, GL_FRONT 20/20 немедленно и синхронно, чистое закрытие и XI2/CORE. Рендерер — только softpipe, DRI3 отсутствует; аппаратное ускорение не доказано. TL-GPU-005/006: 103 сохранённых модельных сценария без нарушений (исходные 18+17 отказов сохранены). DDX imports 131/131 найдены, RELRO FAIL. Продолжаются офлайн-модели GEM/scanout/DSI/VA; реальное ядро, DSI, аппаратные 2D/3D и VA decode BLOCKED/NOT TESTED. [Матрица 21 пункт](docs/RUN012-CHECKS.csv). Published HOLD.

## Уточнение RUN011

1. Сохранить [отдельные профили](docs/RUN011-PROFILES.md) N02 и два успешных сеанса [Xvfb P11](docs/RUN011-SESSION.md). Нужны проверка MATE с собственным Xorg, трасса чтения GL_FRONT и проверка обработчика VUID в полном DDX. Сохранить приоритет [всех функций тачпада и AX101](docs/RUN011-CHECKS.csv) и раздельную проверку холодного старта и входа MATE.
2. Установить соответствие исполняемому ядру, включая функции без сигнатур и DDI. Продолжить границы GEM, devmap, привязку контекста, очередей и подтверждённое завершение. Ответ про IPS уже получен.
3. Подтвердить реальный профиль DSI и свет, подготовить безопасную замену заглушки, один поворот и [независимое восстановление без сети](docs/RUN011-RECOVERY.md). Приоритет у работоспособности прежней графики. Тестовая BE возможна только по отдельному решению. Никакого подключения на этом этапе.
4. После будущего допуска на устройстве измерить аппаратную отрисовку, плавность MATE, декодирование и показ по [матрице видео](docs/RUN011-VIDEO.csv). Vulkan, ANV и encode остаются вне обязательной приёмки. Это состояние зафиксировано на входе в RUN012; актуальные результаты RUN012 приведены в верхнем разделе.

**19.12.2026 · RUN011**. RUN010 принята с условиями. Офлайн только. [21 обязательная проверка](docs/RUN011-CHECKS.csv) охватывает сохранность функций тачпада, USB, AX101, Tray, MATE и возврат без сети. Обязательны отдельные результаты до GPU, с GPU и после возврата. Все аппаратные графы NOT TESTED. Холодная загрузка и повторный вход различаются. Потеря любой принятой функции блокирует переход. Published HOLD.

**Решение владельца от 18.12.2026.** Приёмка основной цели требует плавного рабочего стола и воспроизведения видео на встроенной панели. Приоритеты — аппаратные 2D и 3D с Mesa Iris, однократный поворот, VA-API decode и стабильность OpenIndiana. Vulkan и кодирование видео исключены из критериев основной приёмки.

RUN007 принята в пределах офлайн-проверок на 8208f5ae6d32880d62621fdd1ae0338934e6c03c. 19.12.2026 владелец передал решение Technical Team Lead. [RUN008](docs/GPU-RUN008-REPORT.md) на cb5a86a83c6feb8666a590aacd9c8377bd9d3fa3 принята OFFLINE ONLY. RUN009 принята на b0d15dbafdf46e3ce40be1645e6f97ec3040c09f. Разрешена только офлайн-разработка RUN010. Published HOLD. Установка, загрузка, испытания на Chuwi и переход к RUN011 требуют отдельного решения. [Матрица рабочего стола и видео](docs/RUN006-DESKTOP.md) описывает будущие проверки. Буквы ниже обозначают этапы общей дорожной карты. Базовые источники и ограничения зафиксированы в [архитектуре](docs/ARCHITECTURE.md), [матрице ADL-N](docs/ADLN_PORTING_MATRIX.md) и [разборах DDI](docs/KERNEL_API_GAPS.md). Текущий результат и допуск проверять по [состоянию](../GPU-STATE.md).

| Очередь | Задача и зависимость | Свидетельство для приёмки |
|---|---|---|
| P0 · A | Контрольная A0, независимая A1, затем сверка с фактическим dirty-ядром. Rust DRM Core, LinuxKPI, DRM Helpers и i915n | Раздельные ELF, CTF, DDI/DKI, C/Rust FFI, UAPI, разрешение импортов. До допуска к оборудованию нужны происхождение и ABI целевого ядра, проверка восстановления |
| P0 · B | Защита загрузочного framebuffer и владельца vgatext. Проверка таблиц 46D4, ADL-N, исключений Gen12 в `i915_driver_probe()` | Офлайн-тесты классификации, отрицательные ID и ревизии. Изменение alias, attach, probe и снятие запрета потребуют отдельного решения |
| P0 · C | 64-битные диапазоны stolen и BAR, RMRR, IOMMU и DMA, GGTT, PPGTT, IRQ, GT, GuC и HuC | Граничные случаи выше 4 GiB, запрет отображения чужих страниц, тесты отказа/освобождения, подтверждённая доставка IRQ под нагрузкой |
| P0 · D | GEM, PRIME, USERPTR, графические контексты, планирование, fences и выполнение команд | Изоляция процессов и ошибки копирования, проверяемый результат команды и завершение на движке. Отдельно исключить программный fallback |
| P0 · E | Проверять [MIPI DSI](docs/RUN007-DSI.md) в первую очередь. MIPI DSI подтверждён в macOS. Установить модель панели и заводской профиль, подтвердить тактирование, яркость и возврат в OpenIndiana. Затем DRM/KMS и безопасная смена владельца | Проверка панели и внешнего выхода, атомарное обновление, vblank и возврат в ROTFB, без порчи активного изображения |
| P0 · F | Iris, OpenGL, EGL, GLX, GBM, DRI3/Present, Xorg Modesetting, аппаратные 2D Glamor, композиция MATE и поворот | Проверить renderer, реальные submissions и fences, снимки, четыре угла, ввод, отсутствие двойного поворота и программного пути. Включать по одному уровню |
| P0 · G | Декодирование H.264, HEVC, VP9, AV1 через VA-API/iHD | Для каждого кодека проверить профиль, VCS и кадры с контрольными суммами. В плеере и браузере измерить пропуски кадров, загрузку CPU, задержку представления и синхронность звука на одинаковых роликах |
| P0 · H | Подсветка, питание, suspend/resume, GPU reset и восстановление | Матрица повторов с журналами ошибок, памятью, стабильностью, сном и восстановлением изображения, регрессии AX101, тачпада и USB |
| Необязательно | Vulkan через Mesa ANV | После основной приёмки отдельно проверить устройство, очередь, вычисление, WSI и синхронизацию |
| Необязательно | Аппаратное кодирование видео | Эталонные потоки, измерения качества, нагрузки CPU/GPU, энергопотребления и скорости до и после |

## RUN010 · решение Technical Team Lead от 19.12.2026

[RUN009](docs/GPU-RUN009-REPORT.md) принята на b0d15dbafdf46e3ce40be1645e6f97ec3040c09f, ACCEPT — OFFLINE ONLY. Разрешена RUN010. Сохраняются результаты U01–U05, включая четыре отказа. Приоритеты — изолированный Xorg, полная XKB, проверка GLX, ABI и запуска без физических устройств. Одновременно требуются статические данные обеих таблиц i915n, проверка GETPARAM в памяти, модель DSI и возврата экрана, передача кадров, качество сборки и повтор 242 тестов. Аппаратура и RUN011 не разрешены, Published остаётся на HOLD.

## Результат RUN010 для независимой проверки

В K02 подтверждены две таблицы и поведение GETPARAM в памяти. В X03 получены два холодных старта собранного Xorg, ввод US/RU, GLX и совпадение цвета в виртуальном окне. Отдельно проверены модели узлов DSI, возврата владения, NV12 и P010. Ускорение на 46D4 и стабильность основного рабочего стола остаются будущими целями. [Матрица](docs/RUN010-READINESS.md) и [предложение следующего этапа](docs/GPU-RUN011-PROPOSAL.md) передаются на рассмотрение.

## Дальнейшие зависимости после RUN010

1. [Статические проверки ядра](docs/RUN010-KERNEL.md) продолжать от K02. Сопоставить одну активную BE и SDK после ответа через TL. Сохранить барьеры Gen12 и Published.
2. [Изолированный Xorg](docs/RUN010-SESSION.md) проверять отдельно от рабочего стола и физического пути. Для MATE требуется совместимая среда с компонентами сеанса. Для графики Chuwi остаются обязательны реальная Iris, DRI3, Present, Glamor и подтверждение исполнения.
3. [Тракт DSI](docs/RUN010-DISPLAY.md) и [возврат](docs/RUN010-RECOVERY-PLAN.md) требуют согласованного профиля и подтверждения владения. Поворот должен быть один, резерв сохраняется при неопределённом состоянии.
4. [Видео](docs/RUN010-VIDEO.md) квалифицировать от профиля до представления отдельно для каждого кодека и приложения. Критерии плавности, потерь и занятости GPU остаются самостоятельными.
5. [Матрица](docs/RUN010-READINESS.md) перечисляет нерешённые вопросы. Ежедневное использование требует проверки возвращения штатной графики, стабильности, сна, энергопотребления и отката после независимых допусков. Vulkan, ANV и кодирование остаются необязательными.

## RUN009 · единая сборка и готовность к оборудованию

[Офлайн-квалификация завершена](docs/GPU-RUN009-REPORT.md). Решение принято 19.12.2026 в объёме OFFLINE ONLY. [U05](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366) прошла 27/27 в одном чистом госте. Подготовленный стек переносится в другой частный каталог этой VM. Известны происхождение 310 адресов GL и выбор libdrm загрузчиком iHD. Выполнены 242 локальные проверки, повторены оба исхода R8-S10 с запросом и без него. Один успешный профиль не устанавливает совместимость с ноутбуком.

D, E и G · Реализована отдельная сверка таймингов LFP и GDTD, обработка неполного захвата экрана, логика освобождения и возврата в моделях. Данные SDK сопоставлены с R7-R01. Для первого физического подключения сохраняется BLOCKED. Vulkan, ANV и кодирование отложены.

## Итоги разработки RUN009 и условия дальнейшего допуска

1. **Совместимость ОС.** Открыт [единственный запрос](docs/RUN009-OWNER-REQUEST.md) по пакетам и BE. Фактический ABI [заблокирован](docs/RUN009-KERNEL.md). Нужны происхождение, воспроизводимый SDK, CTF и проверка DDI для конкретного ядра.
2. **Ресурсы и панель.** Есть [сверка LFP и GDTD и последовательная модель обмена](docs/RUN009-DISPLAY.md). Следующая граница — DSI host, коннектор и подсветка конкретного экземпляра, реальный жизненный цикл DMA, защита резервов и подтверждённый возврат экрана. Published на HOLD.
3. **Сборка и окружение.** В [едином профиле](docs/RUN009-STACK.md) Mesa предшествует Xorg и libva-glx. Последовательно исправлены [выбор редактора ELF, задержка загрузки, завершение Mesa и запись XKM](GPU-BUILD-HISTORY.md). Открыты RELRO и обмен GETPARAM с ядром. Для сеанса остаются окончательная раскладка XKB и модулей, проверка ввода и разрешения системных символов.
4. **Аппаратные цели.** В [матрице](docs/RUN009-READINESS.md) разделены подключение, первая операция, 3D, 2D с дисплеем, видео, MATE и готовность к ежедневному использованию. У каждого этапа отдельные условия остановки. [Предложение RUN010](docs/GPU-RUN010-PROPOSAL.md) передаётся только для рассмотрения.

## Исторические условия после RUN008

1. [Ядро](docs/RUN008-OWNER-REQUEST.md) · Сопоставить 23344 и 23356 с активной BE, происхождением dirty, CTF и SDK. Сохранить запрет Gen12 и отсутствие новых PCI aliases.
2. [Дисплей и ресурсы](docs/RUN008-DISPLAY.md) · Отдельно согласовать штатный профиль, потребителей BO, полномочия DSI host, ответы контроллера яркости и полный возврат к резерву. Модель не открывает доступ к дисплею.
3. [Пользовательский стек](docs/RUN008-STACK.md) · В S06 совместно собраны Iris и Xorg, в S10 отдельно получен iHD. После решения TL согласовать постоянные пути, выбор GL и провайдера drmIoctl. Загрузку, DRI3/Present и взаимодействие с iHD проверять только при соответствующем допуске. Затем оценить [плавность MATE и декодирование](docs/RUN007-DESKTOP-TESTS.md). Vulkan, ANV и кодирование не блокируют основной проект.

## История зависимостей после RUN007

1. [A и B](docs/RUN007-OWNER-REQUEST.md) — подтвердить загруженное ядро и производителя снимка PCI до пересмотра ограничений. [Ресурсы](docs/RUN007-RESOURCES.md) — пройти DDI, DMA, GEM и изоляцию с доказательствами завершения. Буква D из поручения RUN007 означает конкретную интеграцию Published, которая остаётся на HOLD.
2. [DSI](docs/RUN007-DSI.md) — от синтетической инвентаризации 40/52/53/58 перейти после решения TL к согласованию источников режимов, модели команд и проверке возврата. Аппаратные переходы закрыты.
3. [Пользовательские компоненты](docs/RUN007-STACK.md) — закрепить сборки базового DRM, GmmLib и libva DRM/X11/GLX. Подготовить согласованные зависимости LLVM 21 и Xorg, закрыть отличия UAPI iHD. Затем проверить взаимодействие Mesa, Xorg и iHD. Репетиция установки и отката только после отдельного решения. Полноценные MATE, браузер и плеер остаются целью.
4. [Матрица MATE и восьми видеопар](docs/RUN007-DESKTOP-TESTS.md) требует замеров после допуска. [Предложение RUN008](docs/GPU-RUN008-PROPOSAL.md) разрешено только офлайн.

## Как проверять плавность после отдельного аппаратного допуска

Сравнить с сохранённой исходной конфигурацией при одинаковых разрешении 1920×1200, частоте, питании и задачах. Для прокрутки, перемещения окон и композиции сохранить распределение интервалов между кадрами (медиана, p95, p99), долю пропусков vblank и нагрузку CPU/GPU. Согласовать пороги с TL до замеров с учётом фактической частоты панели. Проверить углы, отсутствие двойного поворота и программного fallback. Повторить после сна и при длительном просмотре. Без проверенного отката BE и ROTFB переход к испытаниям запрещён.

## Общие ограничения

- Закреплённые версии пробных сборок — libdrm 2.4.134, Mesa 26.2.7, Xorg 21.1.25, libva 2.22.0, GmmLib 22.5.5, Media Driver 24.4.4. Условия совместимости собраны в [отдельном документе](docs/USERSPACE_COMPATIBILITY.md).
- GuC `tgl_guc_70.bin`, HuC `tgl_huc.bin` и DMC `adlp_dmc.bin` остаются кандидатами. Применять [закреплённые хеши и условия](docs/FIRMWARE_REQUIREMENTS.md), проверить фактическую ветвь выбора и лицензию перед распространением.
- Перед первым опытом с оборудованием подтвердить автономное восстановление BE, резервный DDX и возвращение управления экраном. Не загружать headless на загрузочном GPU. Не выключать IOMMU. Для каждого этапа требовать воспроизводимый откат и [матрицу аппаратных проверок](GPU-HARDWARE-TESTS.md).


## RUN012 continuation · current execution order · 21.12.2026

1. Complete one isolated R12-REPLAY run in a disposable OpenIndiana amd64 VM. Attempt 1 failed before guest boot because nested runner KVM was unavailable; attempt 2 uses pinned AnyVM v0.7.5 TCG only for this replay stage. It does not build/load kernel, DRM/KMOD, Mesa or iHD.
2. On successful guest boot, review exact test counts and all per-test logs: 299 legacy + 75 RUN011 + 26 RUN012; 21 Actions/request/TCG contract checks from preflight; TL-GPU-005 54 + TL-GPU-006 49 baseline and fixed replay (fixed repeated twice for determinism).
3. Full verify12.py remains BLOCKED until original full RUN011 package and root history/evidence inputs are restored. Source-only RUN011 TAR is not equivalent.
4. Full link12 CLI remains BLOCKED until original immutable Actions evidence ZIPs are accessible to the runner. The narrow-harness replay matches link-J02.json but is not the full checkout CLI.
5. Kernel runtime ABI, GEM/KMS/DSI/Iris/VA remain source/model/compile-only or NOT TESTED. All 21-function hardware columns remain NOT TESTED.
6. Only after independent Team Lead review may a future hardware phase be considered. Published remains HOLD; RUN013 is prohibited.


## R12-REPLAY attempt 4 · next allowed action

Attempt3 booted TCG OpenIndiana and passed RUN004/RUN005/CI/RUN006 plus RUN011/RUN012/TL, but failed at one RUN007 synthetic layout fixture warning promoted to error: __packed macro collision. Commit 6027173cb8ebd53a885ff4064a6d0a8985012bcc guards only the fallback macro. Next single job should replay the entire chain from RUN004 through RUN010, RUN011/RUN012, and TL005/006; no component build or hardware. Mark legacy-299/374 PASS only after RUN010 and every expected test count completes. Full verify12 and link12 CLI remain separately blocked.


## R12-REPLAY attempt 5 · current active run · 21.12.2026

The RUN008 GNU nm fix is published in commit 41ecd402f29a4152f252be75dfaf19a84422162c. Run 50736390079 / job 156561489927 / source SHA 85f6f3426f838a88b80304356c55848e7bdf24e5 is the single active R12-REPLAY TCG run. Host preflight passed all 21 contracts, Python compile checks, shell syntax, pinned AnyVM TCG support, launcher node syntax and VM image verification. Guest step is IN PROGRESS. Review evidence when the step ends; do not start a parallel run. Full legacy 299 / aggregate 374 remains FAIL until all expected counts through RUN010 pass. Full verify12 and link12 CLI remain separately BLOCKED for missing original inputs / HTTP 401. Published HOLD; RUN013 prohibited; no Chuwi testing.


## R12-REPLAY attempt 5 · completion and next gate · 21.12.2026

Attempt 5 completed FAILURE after successfully booting OpenIndiana Hipster 2026.10 amd64 under TCG. RUN004–RUN009 passed 242/242. RUN010 ran 52 tests and errored during `test_tables10.Tables.setUpClass` because `cc` was absent; five table methods were not executed. The guest inventory confirms GCC14 14.3.0 at `/usr/gcc/14/bin/gcc`. RUN011 75/75, RUN012 26/26, Actions10, request7, TL003/004 and TL005/006 (103 baseline/fixed cases, fixed zero deviations in two identical runs) passed. This does not qualify 299/299 or 374/374.

The narrow fix at commit `4a1a92b34c159a86ca9fd0db323c9facf2190073` reuses the established GCC14 resolver for the RUN010 C fixture and preserves all compiler flags, fixture data and assertions. The next guest replay first checks GCC14 14.3.0 and Tables 5/5, then full RUN010 57/57; only the full wrapper result `previous 242 new 57 skipped 0` permits 299/299 and 374/374. One R12-REPLAY job at a time, pinned AnyVM TCG, 1800-second timeout. Published HOLD, RUN013 prohibited, no physical Chuwi or hardware testing.

## R12 immutable evidence recovery · 21.12.2026

Original K02/J02 Actions evidence was retrieved using artifact IDs 17350637484 and 17354691728. Exact sizes/SHA/CRC: K02 3129012 bytes / 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c / CRC PASS (550 members); J02 937967 bytes / 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce / CRC PASS (146 members). The input-availability issue for link12 is resolved; run the full-checkout CLI only against the exact source/evidence layout. Until that CLI actually executes and its output is compared, status is NOT YET QUALIFIED, not PASS. Full verify12 remains BLOCKED by absent exact RUN011 package/history. Keep TCG-only, Published HOLD, RUN013 prohibited, no physical Chuwi or hardware testing.

## R12-REPLAY attempt 6 completed · 21.12.2026

Regression replay is PASS, not full RUN012 acceptance. Run 50748654368 / job 156600232392 / source SHA 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6 completed SUCCESS. Evidence artifact 17415209698: 73,450 bytes, SHA-256 c14a7c3d9f76937558dced171c6a032acbafa137819506a441b4552b543643f6, CRC PASS, 37/37. Outputs artifact 17416217252: 1,050 bytes, SHA-256 8a1ad3f7dda49673a9594c653c199b804dca8b5684f697e309e8ff8d7e8cba95, CRC PASS, 2/2. Results: GCC14 14.3.0; Tables 5/5; RUN004–RUN010 51/25/9/12/27/48/70/57; legacy299 PASS (`previous 242 new 57 skipped 0`); RUN011 75/75; RUN012 26/26; Actions10; request7; TL003/004; TL005/006 baseline103 reproduced 18+17, fixed103 zero twice identically. Do not rerun regression only to repeat this success.

Next task: full current-source checkout execution of `gpu-n150/run012/link12.py <K02-dir> <J02-dir>` using exact original immutable K02/J02 artifacts, verify ZIP inventories and hashes, capture stdout/stderr/exit, compare stdout byte-for-byte with committed `link-J02.json`. Keep RELRO FAIL unless separately proven. Then investigate the drm_core caller-coverage gap in ABI docs. Full verify12 remains BLOCKED by the unavailable full RUN011 owner package. No kernel rebuild, driver load, physical Chuwi or hardware tests. Published HOLD, RUN013 prohibited.

## Post-replay continuation · exact CLI/runtime blocker and ABI evidence · 21.12.2026

Regression attempt 6 is accepted PASS; do not repeat it. Original K02/J02 artifacts are now reverified by immutable ID and exact digest, but the full-checkout link12.py command was not run. The current execution runtime has no git worktree and cannot resolve github.com; a new host-only Actions stage needs workflow/permission changes outside the authorized gpu-n150/** and root state scope. Keep link12-full-cli=BLOCKED / NOT EXECUTED rather than using helper stubs. The exact future execution contract is in RUN012-LINK12-CLI-BLOCKER.md.

ABI forensic review establishes that drm_core's 0 caller sites arise from a C-only source-selection path: the selected current TU is the CTF facade shadow, while actual drm_core implementation is Rust. K02 consumers.json reports 187 symbols / 202 declarations, 0 sites, exactly in that CTF-only TU. That is a coverage gap, not proof of no callers. Rust object/source-bound callsite mapping remains required; runtime ABI UNVERIFIED. Full verify12 remains BLOCKED for missing exact RUN011 history package. RELRO FAIL, no kernel rebuild/module load/hardware test, Published HOLD.


## RUN012 · remaining evidence gates after source audit · 21.12.2026

1. Full link12 CLI: first obtain a supported byte-preserving materialization of the exact current GitHub branch source closure in a local execution host. The REST recursive tree/blob identities and closure are recorded in docs/RUN012-LINK12-CLI-BLOCKER.md. Then run the actual command against cleanly extracted original K02/J02 and compare stdout bytes to link-J02.json. Do not change expected JSON to force a match. No workflow edits are authorized.
2. Rust ABI: source-level facade names match (143 declarations/143 Rust definitions), but no exact drm_module.a or final drm_core object evidence was recovered. Seek an already-existing immutable archive plus source/build metadata, dep-info, link map and symbol/relocation records. Any newly generated Rust object requires separate Team Lead authorization. No kernel/module build or load is authorized.
3. verify12: remain BLOCKED until the original RUN011 Team Lead archive and all root history/evidence inputs are restored and verified.
4. Keep RELRO FAIL, runtime ABI UNVERIFIED, private type layout UNVERIFIED, hardware NOT TESTED and Published HOLD. Stop for independent Team Lead review; do not self-accept RUN012.


## 2026-12-21 · continuation priority after C12/C15/C07/C13 review

1. **C12:** obtain exact Git blobs for the five runtime data dependencies recorded in `evidence/run012/c12-full-cli-execution.json`; verify local Git blob identity and SHA-256; rerun only the full `link12.py` CLI and compare generated JSON byte-for-byte with the committed output. No fixtures or hand-written substitutes.
2. **C15:** acquire the exact pinned external DDI dependency revision `e82e75d406275cb4a0bf5c23e294d87c37a9a96`; expand all aliases and qualifiers into target LP64 definitions; resolve callback and `drm_debug` representation/access semantics. Keep runtime ABI and object relocation gates unverified until real immutable objects/link evidence exist.
3. **C07/C08:** recover the exact original RUN011 owner package only; verify size and SHA before running verify12. Do not reconstruct or substitute.
4. **C13:** preserve FAIL. Identify exact linker build/version from existing evidence if available; prepare a separately approved RELRO qualification plan. No linker flags or ELF rebuilds now.
5. **Production implementation:** continue source-level defect review and host-only tests within authorized `gpu-n150/**`. The pinned production driver source is external `isoriano1968/illumos-drm`; obtain explicit source-write authorization for that repository/branch or an approved vendored source path before changing production implementation code.
6. **Build-ready gate:** only after accessible source defects are resolved, assemble a source-bound Build-Ready package and request exact approval for prohibited target builds. No GPU Actions, module build/load, VM/hardware test or RUN013 without separate approval.

Target device remains `8086:46D4`; do not alter identity, aliases, probe/attach policy, Gen12 ban or any unrelated component. Physical CHUWI remains OFFLINE. Published HOLD remains unchanged.
