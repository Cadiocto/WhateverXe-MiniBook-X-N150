## GPU-RUN012 · Independent candidate 0011 P0 review · 26 December 2026

- Re-read the exact #45 post-patch i915/LKPI source files and pinned upstream call graph. Confirmed primary errno overwrite in hardware-probe and probe cleanup; positive probe return accepted as LKPI attach success; duplicate Bus Master claim can reach resource unwind before late quarantine; current helper does not prove late GT/GEM/UC suspend before MASTER clear.
- Found an additional candidate 0011 lifecycle defect: `lkpi_pci_free()` destroys `lp_cmd_lock` twice although it is initialized once; pinned upstream baseline has only one `lp_lock` destroy. Host harness does not extract this function or full attach/free/probe control flow.
- Quarantine helper's module-hold failure is logged but does not prove driver-text lifetime. P0 remains OPEN. This documentation entry changes no source or patch and is not qualification.
- Full review: [0011 Independent P0 Review Addendum](docs/GPU-RUN012-0011-INDEPENDENT-P0-REVIEW-ADDENDUM-2026-12-26-RU.md).

# История изменений OI-Intel-N150

## GPU-RUN012 · Candidate 0011 host discovery and P0 review · 25–26 декабря 2026

- Production patch 0011 published in gpu-n150/patches/0011-linuxkpi-pci-busmaster-owner-teardown.patch (SHA-256 fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133) and integrated into stage-pair inventory. It changes LinuxKPI PCI ownership/config, PCI header API, i915 driver teardown, VGA I/O decode and LinuxKPI private symbol dependencies. This is a patch overlay, not a native-compiled source commit.
- Added host integration test harness gpu-n150/tests/test_lkpi_busmaster_integration_patch.py and runner. Run #45 reports 6 unittest methods and nested 21 C scenarios / 97 assertions. Test classification: extracted production functions + host stubs; not full kernel attach/remove/runtime.
- Run #44 failed patch apply at private.d/pci.txt:6 (step 5 rc=1). Commit b659 fixed the hunk. Run #45 applied/reversed and discovered A0/A1 trees; retained as DISCOVERY_ONLY.
- Static P0 re-review confirms error-value overwrite in i915 probe/unwind and unresolved teardown order before GEM late suspend. Duplicate claim + delayed quarantine and module-hold failure handling also require hardening.
- No strict qualification for 0011, native build, ABI/runtime load or hardware qualification. Published HOLD; physical attach/probe not run.
- Full details and exact evidence: [MASTER SNAPSHOT](docs/GPU-RUN012-MASTER-SNAPSHOT-2026-12-26-RU.md), [ACTIONS](docs/GPU-RUN012-ACTIONS-RECONCILIATION-2026-12-26.json).

## GPU-RUN011 · OFFLINE ONLY

## GPU-RUN011 · OFFLINE ONLY

- Владелец передал условное принятие RUN010 на f57833f1. По запросу TL воспроизведены и исправлены в моделях TL-GPU-003 и TL-GPU-004. Журнал возврата требует одноразового ответа. Критерий времени разделяет строгое сравнение, разрешение в одну микросекунду и накопление сдвига.
- Получены точные манифесты IPS, [сопоставлены заголовки и CTF](docs/RUN011-ABI.md), сверены четыре файла с RUN004. [Стенд GEM](docs/RUN011-DRM.md) проверяет оригинальный обработчик создания объекта на имитаторе. [Стенд ввода](docs/RUN011-INTEGRATION.md) проверяет две функции настоящего mouse 1.9.5. Драйверы ввода и Wi-Fi не менялись.
- Добавлены отдельные правила комплектации профилей Chuwi и VM, XCB Present и сверка цветных меток, частная шина MATE, обработка BDB 53, отмена и проверка подсветки на имитаторе, серии NV12/P010 и [контроль возврата](docs/RUN011-RECOVERY.md). Комплект к установке не допущен.

- Четыре черновика восстановлены побайтно. Сохранены исходные отказы P04–P07. В отдельном профиле исправлены загрузка архивов с контролем SHA-256 и потоковая проверка Python 3.9. Сборка N02 сохранена.
- Проверены [обработчики Tray](docs/RUN011-INTEGRATION.md) на имитаторе. Исправление потери клика в копии VUID прошло 82 944 случая. Двоичный модуль в комплекте остался исходным.

- [P11](docs/RUN011-SESSION.md) прошла два сеанса MATE на Xvfb. Привязаны меню Caja, одна панель, Marco и частный клиент PyGObject. Закреплён отрицательный контроль штатного gi и проверен механизм перезаписи цвета в softpipe.

## GPU-RUN010 · 19 декабря 2026 года, UTC+5

- Восстановлена история после принятой ревизии RUN009 b0d15dbafdf46e3ce40be1645e6f97ec3040c09f. [Независимый контроль TL](docs/RUN010-RECOVERY.md) воспроизведён. Аппаратные ограничения сохранены.
- По [K01 и K02](docs/RUN010-KERNEL.md) закреплены заголовки UAPI, сверены два объекта i915n, обработка GETPARAM и статические измерения ABI. Дополнены проверки входов и 21 отрицательный опыт.
- Для [изолированного Xorg](docs/RUN010-SESSION.md) подготовлены полные карты US/RU, dummy и void, пять частных путей, проверка клиента XTEST и GLX, программный вывод пикселя. Исправлены источники [диагностик Mesa](docs/RUN010-MESA.md). Сохраняются оригиналы предыдущих отказов.
- Проверены [модель VBT и узлы DSI](docs/RUN010-DISPLAY.md), [передача владения и возврат](docs/RUN010-RECOVERY-PLAN.md), [видеоповерхности и метрики](docs/RUN010-VIDEO.md). Исключены потеря неподтверждённой стадии DSI, повторное владение, подмена привязки и неверный тип размера кадра.

- [Результат RUN010](docs/GPU-RUN010-REPORT.md) включает X03 с двумя завершёнными сеансами US/RU и программным GLX, проверку 299 локальных тестов и 30 подмен сеанса. R9-B02 закрыт в стенде. [Предложение RUN011](docs/GPU-RUN011-PROPOSAL.md) ожидает решения.

## GPU-RUN009 · 19 декабря 2026 года, UTC+5

- Принято решение TL по RUN008. Исходная ревизия cb5a86a83c6feb8666a590aacd9c8377bd9d3fa3. Продолжение только офлайн.
- [Графический стек](docs/RUN009-STACK.md) получил отдельный профиль UNIFIED с Mesa до Xorg и libva-glx, инспекцию серверного GLX, проверку ABI, изоляцию путей, общий тест линковки, исправления Mesa и Intel. [Инфраструктура](docs/RUN009-CI.md) сохраняет S10 и отказы без манифеста.
- Добавлены [сверка DTD и GDTD, обработка видеоповерхностей и модель возврата](docs/RUN009-DISPLAY.md), [сопоставление поставщиков ядра](docs/RUN009-KERNEL.md), [инвентаризация шести ELF и критерии переходов](docs/RUN009-READINESS.md). Решение о подключении не принято.
- В [пяти нативных попытках](GPU-BUILD-HISTORY.md) сохранены четыре отказа. Выбрана штатная утилита illumos elfedit, ограничено время получения вспомогательных файлов, исправлено освобождение ссылки GLSL без инициализации и [заполнение записей XKM](docs/RUN009-XKB.md). U05 прошла 27/27. Дополнительно проверены цепочки зависимостей, семантика карт и отказ на десяти искажениях после инспекции.
- [Отчёт RUN009](docs/GPU-RUN009-REPORT.md) подготовлен к независимой проверке в пределах OFFLINE ONLY. ABI, DSI, реальная графика и возврат остаются открыты. [Предложение RUN010](docs/GPU-RUN010-PROPOSAL.md) ожидает решения.

## GPU-RUN008 · 18–19 декабря 2026 года, UTC+5

- [Нативная сборка A+B](docs/RUN008-STACK.md) согласовала DRI и версии частных GL/EGL/GBM. Xorg и Mesa собраны вместе. После исправлений UAPI, кода для SunOS и отбора VC-1 отдельно собран [iHD](evidence/run008/R8-S10-media.json) с libdrm и GmmLib. Сверены зависимости и точка входа для libva. [Итог A–G](docs/GPU-RUN008-REPORT.md) содержит результаты и границы доказательств.
- [TL-GPU-002](docs/RUN008-CI.md) исправлен с отрицательными тестами и повтором предыдущей ведомости. [Модели](docs/RUN008-DISPLAY.md) охватывают профиль панели, яркость, поворот, три поверхности и отзыв устаревших подтверждений восстановления. Физических изменений нет.

## GPU-RUN007 · 18 декабря 2026 года, UTC+5

- Принятый итог [RUN006](docs/GPU-RUN006-REPORT.md) сохранён с отчётом и журналами. Сверены исходные базы ядра. Учтено собственное испытание MIPI DSI под macOS, составлен перечень недостающих компонентов.
- Разработаны групповой жизненный цикл BO, синтетический разбор VBT и контроль сопоставимости метрик видео. Внешние входы и пределы проверки описаны в [инструкции](run007/README.md).
- В рабочем каталоге VM собраны ядро библиотеки libdrm, libva с DRM, X11 и GLX и GmmLib с изменениями для SunOS. В анализаторе VBT исправлена ошибка длины R7-E01 и выполнена независимая сверка с WhateverXe. [История запусков](GPU-BUILD-HISTORY.md) и [матрица](docs/RUN007-STACK.md) сохраняют исходные отказы. Действующие драйверы и разрешения не менялись.

## GPU-RUN005 · 18 декабря 2026 года, UTC+5

- Обновлены критерии основной приёмки. Обязательны аппаратные Glamor, Iris/OpenGL, композиция и поворот, декодирование VA-API и стабильность. ANV и кодирование видео остаются на будущее.
- Добавлены изолированные копии i915n и контроль отказа до ранней консоли. В штатных ветвях выполнения, PCI aliases и защите Gen12 изменений нет.
- В модели исправлены TL-GPU-001 и пересечение подтверждённых карт PA/IOVA. Добавлены регрессии полномочий, конкуренции, отмены карты, очистки после сбоев и карантина.
- Сверены манифесты IPS. Проведено отдельное ревью Published. Добавлены нативное сравнение, контроль имени выходного ELF и [повтор передачи](run005/README.md).

## GPU-RUN004 · 18 декабря 2026 года, UTC+5

- Принят переход Team Lead к A–E, допуск действует только на статическую квалификацию и содержание изолированных тестов. Изменения проекта ограничены веткой GPU. Восстановление начинается с [GPU-STATE.md](../GPU-STATE.md).
- [Сборщик только для чтения](run004/chuwi_abi.py), [проверяющий код](run004/owner_summary.py) и агрегаты физического Chuwi. Оригинал сборщика сохранён. Добавлены статическая модель выбора поставщика и стенд сопоставления CTF с родителем.
- Идентификация 46D4, проверка раннего отказа и всех COMMAND, расчёт BSM/GMS и доменов DMA, модели BO, PRIME, GGTT и PPGTT, контекстов, fence, консоли и ввода. [Отрицательные случаи до исправления](evidence/run004/boundary-before.log), [исправление и повтор](evidence/run004/boundary-after.log). Никаких изменений PCI, kernel, firmware или действующих устройств.
- Нативные R4 и N4 на основе [workflow RUN003](../.github/workflows/oi-intel-n150-gpu.yml). Зафиксированы отказ hosted Rust и [изолированное предложение](run004/published.diff), изменён режим тестового запуска. Сохранено 190 исходных проверок. Выделены [отдельный SDK и доказательства](docs/RUN004-TARGET-ABI.md).
- [Инструмент воспроизводимой проверки поставки](tools/handoff004.py) сравнивает Git и пересчитывает результаты из распакованных свидетельств. При пробной упаковке проверка приватности обнаружила имя файла, порождённое самим тестом в VM. Теперь такая строка допустима только в проверенном журнале гостя внутри его временного интервала reader. Архивы владельца не попадают в выдачу.
- Условия дальнейшей разработки описаны в [предложении RUN005](docs/GPU-RUN005-PLAN.md). Его запуск, установка и привязка GPU не согласованы.
- После восстановления с 3fdef6b подтверждён R4-R03 без перезапуска. [Сравнение с A0](evidence/run004/R4-R03.json) даёт 6/6 идентичных модулей. [Проверка версии и CTF](docs/RUN004-TARGET-ABI.md) объясняет последнюю .data VM и подтверждает 414 смещений unix в VM. Сырые данные Chuwi исключены.
- [Повторная сверка](run004/verify_run.py) проверяет поимённые смещения, размеры и индексы. Упаковщик сопоставляет точный состав каждого архива и все успешные Outputs с Evidence. Добавлены [четыре проверки](run004/test_replay.py). Документированы результаты и пределы [RUN004](docs/GPU-RUN004-REPORT.md).

## GPU-RUN003 · 18 декабря 2026 года, UTC+5

Изменения только в ветке `agent/oi-intel-n150-gpu`. Техническая база RUN002 и резервный ROTFB сохранены. Все технические изменения этого этапа относятся к сборке, квалификации и документации. Патчей поведения i915n, LinuxKPI и ядра нет.

| Контрольная точка | Изменение |
|---|---|
| [93fe5ce](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/93fe5cee4ce427c748526078bdd89599c3ee2b07) | В GPU-STATE.md сохранено разрешение Team Lead, сверены входной HEAD и предыдущие документы |
| 983f45e, 99cf897, e70388e, 3959090 | Изолированный workflow, закреплённые входы и VM, одноразовый staging, раздельные A0 и A1 |
| 780506f, 0d35cdd | Перенос проверки SHA на Python, отказ от обновления IPS, обнаружение GCC runtime |
| 8eb0e24, 92c2913, 3472b9c | Две legacy-пробы VirtGPU, анализ скрытого пути SSE, сравнение CTF и правила выбора поставщиков |
| 0a0e488, 7b8adcb, 737690e | Изолированный Cargo build-std, разделение hosted и native, правильный тип uio. Зафиксированы входы SDK и отдельная facade |
| [6e13bd1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f) | Первая полностью успешная A0, проверены контрольные суммы и все дополнительные тесты |
| [c8b5652](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/c8b5652d8ff75b3f3d3df54147259d2593bcf43a) | Первая успешная A1, отдельный целевой SDK и собственные поставщики |
| ddca143, [be8b145](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/be8b145e97255fb7edfcc0d756421c1050608196) | Расширено сохранение ELF и generated headers. Повторная A1 прошла с побайтным совпадением драйверов |
| 615d6de, 028b820, 115ad9d | Уточнён 10-минутный протокол, опубликован отдельный WIP, затем завершён и испытан автономный инструмент сравнения. Эти коммиты CI не запустили |
| Итоговый пакет | GPU-STATE.md, GPU-ROADMAP.md, GPU-BUILD-HISTORY.md, GPU-KNOWN-ISSUES.md, GPU-HARDWARE-TESTS.md, GPU-CHANGELOG.md, девять документов в docs и компактные результаты в evidence |

Полные SHA и действия доступны в Git и в `evidence/commits.txt` итогового ZIP. [Журнал сборок](GPU-BUILD-HISTORY.md) отделён от [журнала исправлений](docs/BUILD_FAILURES_AND_FIXES.md).

## Предыдущие принятые результаты

- RUN001 завершена. Владельцем подтверждён резервный режим ROTFB Build №12. Восстановление BE пока не испытано.
- [RUN002](docs/GPU-RUN002-REPORT.md) принята на e496afaf768ff53df02d28694ba40eb20feeb490. Аудит и выбранная архитектура сохранены.
- Состояние и инструкции приняты на 5ec5cbb447f290b5e2ae28b980e3f7b0c87e6422. В RUN003 дополнены правила активной разработки. Корневой AGENTS.md не изменён.
