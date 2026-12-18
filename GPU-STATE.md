# OI-Intel-N150 · Состояние проекта

**GPU-RUN004 · Target Kernel ABI & ADL-N Offline Qualification · 18 декабря 2026 г. · IN PROGRESS**

Ветка [agent/oi-intel-n150-gpu](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/tree/agent/oi-intel-n150-gpu). По заданию Team Lead от владельца 18.12.2026 RUN001 завершена, RUN002 принята, RUN003 принята в пределах нативной сборки, воспроизводимости и статической проверки. RUN004 разрешена в объёме A–E. Только чтение фактов с согласия владельца, изолированные прототипы, тесты, нативная сборка без установки. Не добавлять alias, не менять probe/attach, Gen12, IOMMU, действующие устройства и другие проекты. Никаких загрузок, MMIO и смены дисплея. RUN005 не разрешена.

**DONE** — восстановлен принятый 799b779f65cf116685416868b4538616588c8b72, исследован приватный архив Chuwi. Сверены A1, A0 и секции файлов VM. Изолированные B–E и проверки воспроизведены локально. Журнал и технические ограничения ниже.

**IN PROGRESS** — Проверить R4-R03 против A0-R06 и сопоставить с Chuwi, затем обновить документацию и проверить единую поставку. Код CI c4ef295fc937246e9e8f12561841eb3825ec4e2b, автономный анализ e25a9d87a5b1668aa205abda5a6b040e55025a72, упаковщик 5f41b944ca55743b167c30ffbc065d7de0076539.

**OPEN DEFECTS** — TARGET RUNTIME ABI UNVERIFIED. Поздний отказ на Gen12 потенциально снимает PCI bus mastering. Нет происхождения dirty и доказательства выбора функций в памяти работающего ядра. Допуск к железу закрыт. [Известные ограничения](gpu-n150/GPU-KNOWN-ISSUES.md).

**HYPOTHESES** — Гипотеза non-DEBUG воспроизведена в чистом gate. Неизвестен diff dirty. Проверяется влияние UTS_VERSION на .data #11. Приоритет прямых зависимостей проверен статически.

**TEST RESULTS** — Linux GCC -O2 и UBSan 4 608 877 условий, Python 47/47. В scratch LSan не стартовал, ASan/UBSan с проверкой утечек на hosted R4-R01 прошли предыдущую матрицу. Первый CI остановил тайм-аут Rust. На Chuwi только чтение диагностики. [Сравнение с A1](gpu-n150/evidence/run004/owner-summary.json).

**BUILD STATUS** — Последний успех R4-R03 [50250384606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606) / 1, [job 154984062715](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/job/154984062715), SHA 3e111898bf91b11a50b4f0f804d8e0cd862edf68. Активных запросов нет. Последний отказ R4-R01 [50237934130](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130) / 1, тайм-аут hosted. [Индекс попыток, шагов, SHA-256 и сроков](gpu-n150/evidence/run004/actions.json).

**NEXT STEPS** — Из gpu-n150/run004 выполнить `python3 -B verify_run.py "$VM" "$VM_SHA" "$A0"`, затем owner_summary.py по [инструкции](gpu-n150/run004/README.md). Не повторять сборку.

**RECOVERY INSTRUCTIONS** — выполнить сверку из [AGENTS.md](gpu-n150/AGENTS.md), изучить журнал ниже и [план](gpu-n150/docs/GPU-RUN004-PLAN.md). Из корня выполнить `git log -5 --oneline`, `git log -1 --format=%H -- gpu-n150/run004 gpu-n150/ci .github/workflows/oi-intel-n150-gpu.yml`, `gh run list -R Cadiocto/WhateverXe-MiniBook-X-N150 --branch agent/oi-intel-n150-gpu --limit 12`. Не дублировать активные запуски. [Протокол WIP](gpu-n150/AGENTS.md) действует, новые результаты сохранять до истечения 10 минут активной разработки. Запрещена публикация исходной диагностики.

## Журнал RUN004

- **2026-12-18 13:16 UTC+5** RUN004 · Возобновление по поручению владельца с подтверждённого TL 3fdef6b57cb398ee5e57f244dd22187b78d77afc. Проверены история, завершение job, шаги и журнал GitHub. Скачаны обе ведомости R4-R03, совпали SHA-256, CRC и 253 + 7 сумм. Все 28 кодов равны нулю. Шесть записей Outputs совпадают с inspection.json. Повторно получены девять архивов предыдущих запусков. Вложение Chuwi проверено отдельно, SHA-256 совпал с переданным TL, CRC и 2/2 сумм верны. Восстановлены GPU-STATE.md и evidence/run004/actions.json. Переход к локальной сверке. Новый запрос CI, работа с оборудованием и RUN005 исключены.

- **2026-12-18 12:56 UTC+5** R4-R03 шаг гостя OpenIndiana прошёл 12:44:22–12:52:24 UTC+5. Сводка изменений и устранённых ошибок добавлена в GPU-CHANGELOG.md. На момент последнего запроса hosted не завершён. Статус всего прогона и предсказание .data не закрыты до получения артефактов.

- **2026-12-18 12:50 UTC+5** Повтор на 5f41b944ca55743b167c30ffbc065d7de0076539 успешен. Это промежуточная проверка до R4-R03, не выдача. Временный ZIP распакован, проверены 1406 файлов, 114 файлов Git, 36 страниц, все SHA исходных CI и вложенных ведомостей. Из распакованного дерева воспроизведены 47 тестов, прогоны C, пересчёт A1, R4-R02, N4-R01, типы и сравнение заголовков. Приватные данные в поставку не включены.

- **2026-12-18 12:49 UTC+5** PACKAGING · Пробная упаковка на e7e04cd остановилась по политике приватности. В guest.log присутствует строка с именем созданного только внутри VM архива тестового читателя. Источник установлен сравнением 3 строк с timeline.tsv reader и reader-ctf. В handoff004.py добавлена строгая проверка внутри сверенного по SHA журнала CI, допускается ровно одна строка в интервале. Ни одно вложение ZIP, ELF или файл владельца не допускается. Содержимое свидетельств не изменено.

- **2026-12-18 12:48 UTC+5** Сохранён [промежуточный отчёт](gpu-n150/docs/GPU-RUN004-REPORT.md) с результатами A–E, точными размерами ELF, фактическим объёмом CTF и аппаратными ограничениями. Подтверждённые R4-R02 и N4-R01 отделены от текущего R4-R03.

- **2026-12-18 12:46 UTC+5** Сохранены [ход и артефакты](gpu-n150/docs/RUN004-BUILDS.md), evidence/run004/actions.json для завершённых R4-R01/02, N4-R01, ссылочных A0-R06 и A1-R02 с кодами выхода, источниками, сроками и SHA. Активный R4-R03 появится в индексе после проверки. Сведения из архива владельца в CI не включались.

- **2026-12-18 12:45 UTC+5** A · [RUN004-TARGET-ABI](gpu-n150/docs/RUN004-TARGET-ABI.md) содержит изменение только режима чистой сборки при одинаковых версиях, 27 generated, отдельные секции VM/N4 и ограничения сравнения релокаций. Указаны цепочки CTF через genunix, реальные типы из Rust, константы, переданные в RDI и ESI в ассемблере, и установленная причина ошибки v1. Анализатор e25a9d87a5b1668aa205abda5a6b040e55025a72. Драйвер не загружался.

- **2026-12-18 12:44 UTC+5** A · [release_delta.py](gpu-n150/run004/release_delta.py), README, handoff004.py, [сводка](gpu-n150/evidence/run004/release-delta.json). Проверка A1/N4 дала 13/13 равных файлов контроля. Из 27 внутренних generated после нормализации debug32/64 → obj32/64 изменились 5, в headers-used.txt драйвера этих имён нет. У VM/N4 равны все 11 179 записей exports по type/bind/vis/size. У DEBUG 168 дополнительных имён, отличаются размеры 2577 общих определений во всех таблицах (в используемом подмножестве 78). RDI=4294967297 и ESI=4 в обоих хвостовых переходах C. R4-R03 идёт, код прогона c4ef295fc937246e9e8f12561841eb3825ec4e2b.

- **2026-12-18 12:43 UTC+5** R4-R03 · Запрос gpu-n150/ci/request.json SHA 3e111898bf91b11a50b4f0f804d8e0cd862edf68 опубликован. [Run 50250384606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606), attempt 1, [job 154984062715](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/job/154984062715). Результат и артефакты ещё ожидаются. Изменён GPU-STATE.md.

- **2026-12-18 12:42 UTC+5** Режим A · ctf_padding.py принимает только закреплённую .SUNW_ctf с точным размером нулевого хвоста после валидного EOF. Не удаляет нули из checksum zlib. test_padding.py проверяет точный размер, неверный SHA, конкатенацию, усечение и ненулевые хвосты. 47 Python и 5 CI PASS локально. Изменены guest.sh, seal.py, verify_run, owner_summary, handoff004, README и offline.log. Для реальной проверки нужны совпадение 5 структур и 414 полей с ctfdump, эталон N4 уже получен. Никаких правок исходного чтеца или ядра.

- **2026-12-18 12:40 UTC+5** N4-R01 · success · исходники 0e09c72378a98d72dd8945d07207248ec64cbf4d · [50244297657](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657) attempt 1, [job 154964114658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/job/154964114658). PASS · Оба ZIP проверены, 278 + 7 записей. 190 Rust, 4 608 877 C, 16 memory, 6 KMOD статически. У A1 и N4 идентичны 1844 файла SDK, 548 .o, 33 proto, 6 ELF. С Chuwi в non-DEBUG совпадают 11179 экспортов, 1769 маршрутов, четыре гистограммы релокаций и 20/21 сохранённых хешей секций. Все 78 отличий st_size и unix:alloc_pages исчезли. CTF с genunix подтвердил обе сигнатуры specfs, GCC RDI и ESI. Для unix v1 отклоняет 108394 нулевых байта после zlib, одинаково в N4 и VM. Доказательства N4-R01, compare-A1-N4, owner-summary и spec-types в evidence/run004. Состояние загруженной BE неизвестно. [Outputs 17205651058](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/artifacts/17205651058) sha256:c33d36c68232404a855ae598b6f72592841cee0f2b99a83a57fb61ded52d2ad1 до 2027-03-18T06:58:51Z. [Evidence 17205456714](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/artifacts/17205456714) sha256:1a133b81d74c5208c2c35ccb5d3c7a664fa28914477fd1585161f28815b0d0ab до 2027-03-18T06:58:51Z.

- **2026-12-18 12:38 UTC+5** N4-R01 · 50244297657/154964114658. Этап OpenIndiana прошёл 12:00:48–12:36:28 UTC+5. Статус всего CI пока не присвоен, hosted в работе. Артефакты и фактические изменения non-DEBUG ещё предстоит проверить. Ожидание единственной записанной job без локальных изменений.

- **2026-12-18 12:06 UTC+5** Этапы C–E · В RUN004-MEMORY сохранены 4 класса дефектов моделей и условия регрессии. В RUN004-FRAMEBUFFER учтена повторная проверка файла. RUN004-WITHDRAW разделяет полные 190 тестов и отдельный эксперимент. [План RUN005](gpu-n150/docs/GPU-RUN005-PLAN.md) только для решения TL. Инструмент упаковки a2389d4d1ce150fa095d14fc3be6e987a1cef0ff ещё не квалифицирован. Активный N4-R01 не повторять.

- **2026-12-18 12:04 UTC+5** Инструмент tools/handoff004.py собирает Git-файлы и конкретные Actions ZIP по будущему evidence/run004/actions.json, проверяет распакованные суммы и повторяет тесты. Доступ к приватной диагностике для упаковки не нужен. Синтаксис проверен, полный прогон только после завершения CI и добавления документов. Код проверки версии a600ca1baec1b2db01da03b1736ed9ad1efaa137. N4-R01 ещё в VM.

- **2026-12-18 12:01 UTC+5** A · Подготовлены version_probe.py, test_version.py, включены в следующий R4 через guest.sh, seal.py. verify_run сверит индексы, размеры и суммы обеих .data, owner_summary приватно сопоставит три прогноза. Только чтение unix в VM, изменяются отдельные bytes в процессе. Четыре новых теста с дублями имён и подменой shndx, всего 44/44 локальных Python, CI 5/5, синтаксис bash проверен. README и offline.log актуальны. N4-R01 0e09c72 запущен на предшествующем снимке.

- **2026-12-18 12:00 UTC+5** A · В 17203805378 unix содержит .data #1 и #11. Reader v1 при повторе имени оставляет только последнюю. Символ utsname относится к #11, OBJECT 1285 байт. Источники c893fd03ad common/os/vers.c:28–35 и common/sys/utsname.h:42–57 подтверждают поле UTS_VERSION. Уточнена граница 20/21 в RUN004-TARGET-ABI. Связь со строкой версии пока гипотеза. N4-R01 активен, сборок параллельно нет.

- **2026-12-18 11:59 UTC+5** N4-R01 · Запрос gpu-n150/ci/request.json SHA 0e09c72378a98d72dd8945d07207248ec64cbf4d опубликован. [Run 50244297657](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657), attempt 1, [job 154964114658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/job/154964114658). Результат и артефакты ещё ожидаются. Изменён GPU-STATE.md.

- **2026-12-18 11:58 UTC+5** R4-R02 · success · исходники d2c41a2c453143c532c2786fb32b230151bdddd4 · [50242039770](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770) attempt 1, [job 154956693305](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/job/154956693305). PASS. Проверены обе суммы ZIP, CRC и 250 + 7 записей. VM OpenIndiana и hosted 4 608 869 проверок, санитайзеры rc=0. Парсер genunix согласован с ctfdump 12/446. Шесть ELF, 548 объектов и 33 proto совпадают с A0-R06. Все 190 оригинальных тестов пройдены. В изолированной копии 10000 → 0 инкрементов после очистки. Ещё три раза 2/2 стресс-проверки. См. evidence/run004/R4-R02.json и R4-R02-drain.log. [Evidence 17203805378](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/artifacts/17203805378) sha256:3dd69e7b65c26b1a3a01b4062fb713503a2f3066d24ebdb803554b91fbcb075b до 2027-03-18T06:41:48Z. [Outputs 17202284319](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/artifacts/17202284319) sha256:a9b22dce1232a9f0bc2e0fd72bd2c3dad73039f99d455116fa81ed88707ccec3 до 2027-03-18T06:41:48Z.

- **2026-12-18 11:56 UTC+5** R4-R02 VM шаг success в 11:55:03 UTC+5. Остальные проверки ещё не оценены. [Инструкции](gpu-n150/run004/README.md) отделяют повторяемые тесты в Linux от работы только с доверенным приватным архивом. Анализатор типов 20c5919fbe6ef113fb4ec1fa924cce9a10f3b2fc. Запросить новую сборку только по результату активной.

- **2026-12-18 11:55 UTC+5** A · spec_types.py, test_spec_types.py и offline.log. На двух исходных парах A0 и A1 проверено индексирование 13458/13479 записей и распознавание dev_t, vtype_t через родителя. Функции предстоит проверить по новым дампам. 40 тестов прошли, включая подмену parent, указателя, коллизию идентификаторов, лишние и переставленные аргументы. Никаких данных с владельца не требуется для этой проверки.

- **2026-12-18 11:54 UTC+5** [Актуальные выводы A](gpu-n150/docs/RUN004-TARGET-ABI.md), GPU-ROADMAP, GPU-KNOWN-ISSUES, GPU-HARDWARE-TESTS. Не складывать повторные 323 смещения gfx_private с 446 genunix как независимые поля. Код сравнения и подготовки N4 8559be93c3c75bddd27bb9ebe12d86e7a8a037d4. Только офлайн, наблюдение владельца получено.

- **2026-12-18 11:52 UTC+5** A · owner_summary.py и owner-summary.json расширены сверкой с A0-R06 и артефактом 17202117528. Ведомость A0 проверена, все четыре файла CTF, SDK и providers.tsv VM совпали с A0. На ноутбуке совпали 20/21 хешей выбранных секций, включая все .text, .SUNW_ctf и .symtab. Отличается .data у unix. В остальных трёх ELF отличия вне полученных секций. Равны множества, размеры и типы 11 179 видимых определений. Не доказана идентичность загруженной BE. sdk_proof.py, verify_run.py будут сверять родительский CTF для обеих пар VM и N4. Повторно 36/36 Python. Тесты снимка 5285b549673d6c216d1059a7cd78886bd9c3eac2.

- **2026-12-18 11:51 UTC+5** A · test_summary.py добавляет 8 проверок транспорта, списка, версии, типов, видимости, неоднозначности ELF и неполного CTF. Всего 36/36 Python (evidence/run004/offline.log). Сохранены [сравнение](gpu-n150/evidence/run004/compare-A0-R4-R01.json) A0 и VM неудачного R4-R01, совпадение 1579 файлов upstream, 7071 SDK и шести модулей. Для N4 подготовка parent CTF и Rust SHA b929049cbed40e7ce71237d83327ca008f503ce9. Результат R4-R02 ещё ожидается.

- **2026-12-18 11:50 UTC+5** A · В A1-R02 дампы unix, specfs, gfx_private предупреждают об отсутствующем parent genunix. Уточнена команда ctfdump -p по gate cmd/ctfdump/ctfdump.c:1217, добавлены отдельные таблицы функций и типов для unix/specfs, контроль хеша vendor specfs.rs и диагностика причины отказа v1 на чистом SDK. Снимок Chuwi остаётся неизменным. В guest.sh эти проверки идут после основных тестов, их ошибки блокируют итог. bash -n, импорт Python и CI 5/5 PASS. Испытания нового пути ещё ожидаются. Код разбора ожидания 5d20855c2f56b3df0cb6089e9dc8b4bd131ec584.

- **2026-12-18 11:48 UTC+5** E · Код контроля gate и вызовов 312c4cc2b717f793a10991da69fbc632b65f036a. drain_model.py доказал существование цикла с прогрессом обоих читателей и писателя, который не видит 0 после отзыва, в ограниченной SeqCst модели. 57 состояний исходного и 86 кандидата. Удаление повторной проверки позволило получить guard после возврата withdraw. Граф и ограничения в [разборе](gpu-n150/docs/RUN004-WITHDRAW.md) и evidence/run004/drain-model.log. Причину конкретного расписания runner без трассы установить нельзя.

- **2026-12-18 11:47 UTC+5** A · В intel/ml/modstubs.S:119–140, 227–228, 280–286 для обоих дублей unix подтверждён NO_UNLOAD_STUB(specfs,…,nomod_zero). Это не вторая реализация specfs. В common/sys/fs/snode.h:153,156 сигнатуры struct vnode *(dev_t,vtype_t). В A1 sys/{types,vnode,fs/snode}.h совпали с gate по SHA. gate_check.py локально проверил 9 исходников, лог в evidence/run004. Для N4 добавлены call_abi.c, получение ассемблера только через -S, сверка деклараций в pinned Rust, ci/{guest.sh,seal.py}, verify_run.py. Пять локальных тестов CI прошли. Код граничных исправлений 2e79d48d97388400e75763d84523cc1c011bc303. Старый R4-R02 ещё идёт.

- **2026-12-18 11:44 UTC+5** C · После ba17efd добавлены неизменяемый снимок всех резервирований, точные типы домена, контекста и fence, выравнивание BAR, требование 68 MiB RMRR, проверка backing против BAR и верхнего порога PA. Промежуточный отказ 11 тестов из-за проверки метки пространства как int сохранён. Исправлена проверка метки на str, а номера домена на int. В safety.py 16/16, candidate.c в GCC и UBSan 4 608 877 условий, Linux 3072/3072 ожидаемых решений. Проверки CI 5/5. В N4 дополнительно включены 16 тестов VM, verify_run.py различает старые результаты. Логи boundary-*.log. Изменения пользовательского пространства лаборатории, рабочий драйвер не затронут.

- **2026-12-18 11:43 UTC+5** C · При проверке одноразового итератора Device теряет фиксированные зоны на втором проходе, ACPI ошибочно допущен. В Python True совпадает с ctx=1. Приняты смещение BAR0 на страницу, короткая RMRR и верхняя PA в C, в отличие от консервативной модели rootnex. Только модели. Добавлены отрицательные тесты и лог до исправления. R4-R01 сравнение с A0-R06 548/548 объектов, 33/33 proto и 6/6 ELF совпадают. Код R4-R02 3fdad16047fac5b2388987b1298c9964f1bd79b6, выполняется предыдущая матрица.

- **2026-12-18 11:41 UTC+5** R4-R02 · Запрос gpu-n150/ci/request.json SHA d2c41a2c453143c532c2786fb32b230151bdddd4 опубликован. [Run 50242039770](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770), attempt 1, [job 154956693305](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/job/154956693305). Результат и артефакты ещё ожидаются. Изменён GPU-STATE.md.

- **2026-12-18 11:41 UTC+5** TEST · SHA be05278b6aa9e7d88c6cd2cc9e4e48ea72faf092 для разбора вложения. В published.rs:45–69 после swap(NULL) новые читатели ещё меняют users, пока не выполнится withdraw, stop выставляется только позже (116–155). Есть механизм задержки. Конкретное расписание зависания R4-R01 не наблюдалось. Добавлены только изолированные published.diff и published.py (проверен SHA и контекст), ci/hosted.sh, seal.py, verify_run.py и workflow GPU. В исходном Rust полный набор, прежние 8 читателей × 50 раундов, сериализованы отдельные случаи, лимит 25 min на cargo с сохранением rc, 35 на шаг. Параллельно с инженерным анализом будет испытана отдельная копия. Пять локальных CI-проверок PASS. Никаких изменений upstream.

- **2026-12-18 11:39 UTC+5** R4-R01 · failure · исходники 94aa674826b2e08b0e53c51eb4a4e8ae191d66f2 · [50237934130](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130) attempt 1, [job 154943285121](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130/job/154943285121). TEST · FAIL. OpenIndiana и инспекция прошли. На Linux ASan/UBSan/LSan rc=0, 4 608 869 проверок. В hosted.log 180/181 ok в первом наборе Rust и единственный незавершённый published::tests::withdraw_waits_for_every_user. Таймаут шага 15 min, exit процесса cargo не получен. Не засчитывать оставшиеся тесты. Проверены SHA256, CRC и 249 внутренних файлов. Полный hosted.log в evidence/run004, outputs при отказе отсутствуют. [Evidence 17202117528](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130/artifacts/17202117528) sha256:84ce34104866679743ee1b2f16b03ab1a7ee54fa73ec2607c5b577b53a29c3ac до 2027-03-18T06:11:07Z.

- **2026-12-18 11:38 UTC+5** A · owner_summary.py, evidence/run004/owner-summary.json. Повторный расчёт по исходным readelf 6 потребителей A1, а не только ранее вычисленным маршрутам. Все 1769 имён по 6 спискам имеют ожидаемых поставщиков с учётом прямых зависимостей. Из 250 эталонных пар 249 общих. Тип, привязка и видимость одинаковы. Все 78 различий размеров — функции, unix 10, genunix 67, specfs 1. Вне этого набора для unix/genunix/gfx_private на 101/66/1 экспорт меньше, чем в DEBUG. В specfs и gfx_private совпадают .data и .rodata. Полных сведений о загруженном ядре нет. Предыдущий код N4 0111c7e4c1c56823b8c8ca556aecaa2fd467f9e8.

- **2026-12-18 11:37 UTC+5** Контроль HEAD 230c25f показал сохранение только состояния, ещё четыре пути были в рабочем каталоге. В этой точке публикуются sdk_proof.py, verify_run.py и ci/{guest.sh,seal.py}. Не запускать по одному описанию, проверять дерево Git.

- **2026-12-18 11:36 UTC+5** Подготовка N4 · В verify_run.py разделены поставщики запущенной VM и файлы proto, которые отличались бы по назначению. В sdk_proof.py, ci/guest.sh и seal.py добавлены сверка секций, контроль alloc_pages, типы релокаций и ctfdump -f для specfs и unix чистой цели. Без дополнительного запроса владельцу. Локально bash -n и 5 тестов инфраструктуры пройдены, выполнение в VM ожидается. Не менять v1, иначе проверка исходного ZIP потеряет воспроизводимость.

- **2026-12-18 11:35 UTC+5** Team Lead CONTINUE DEVELOPMENT. Вложение сверено напрямую с SHA-256 от TL, CRC, SHA256SUMS 2/2 и читателем v1. Заново пройдены все суммы оригинала 17171581051, эталон A1 совпал. В CTF genunix точны 12/446, gfx_private 4/323. Поиск по 1769 записям не дал пропусков. Четыре иные контрольные суммы файлов, unix CTF unsupported, 12 FileNotFoundError и pkg rc=3. c893fd03ad uts/common/vm/page.h:91 и vm_page.c:205,271 объясняют условное объявление uint_t alloc_pages[9] при VM_STATS. Код подготовки N4 79febdab243955ce43957ef42e890b61cc03fe45. R4-R01 ещё активен. Сырые данные не публиковать.

- **2026-12-18 11:31 UTC+5** P0 · Источник OBJECT установлен. В gate c893fd03ad common/vm/page.h:87–99 DEBUG включает VM_STATS, common/vm/vm_page.c:205–275 объявляет uint_t alloc_pages[9], 36 байт. Утверждать наличие этого экспорта на Chuwi неверно. Проверяется режим +d. В ci/{prepare.py,guest.sh,hosted.sh,target-sdk.sh,seal.py} подготовлен N4-Rxx для чистой non-DEBUG базы без изменения upstream, с полным набором A1 и отдельной проверкой mode в обоих логах. Никаких данных владельца в CI. Проверки синтаксиса и 5 тестов прошли. В R4-R01 получено подтверждение guest 4608869 и 12/446.

- **2026-12-18 11:28 UTC+5** A · Получен приватный результат сборщика v1. Проверены хеш сценария и обе суммы ZIP. Одна активная BE, 4 модуля с именами в modinfo, соответствующие файлы на диске старше загрузки по mtime. ROTFB совпал. 12 структур genunix/446 полей равны A1. abi.py compare вернул 2, 95 из 2070 условий не подтверждены: 4 отличающихся файла, 12 отсутствующих заголовков, 78 отличий размеров экспортов и отсутствие экспортированного unix:alloc_pages (OBJECT в DEBUG A1). specfs:specfind 273 вместо 323. Изменения типа у общих определений пока не выявлены. pkg list вернул 3, фильтр v1 не сохраняет частичный вывод. CTF unix не разобран, genunix доступен. Точная природа dirty неизвестна. verify_run.py добавлен как WIP до окончания CI. Нового аппаратного запуска нет.

- **2026-12-18 11:25 UTC+5** C–E · См. [RUN004-MEMORY](gpu-n150/docs/RUN004-MEMORY.md) и [RUN004-FRAMEBUFFER](gpu-n150/docs/RUN004-FRAMEBUFFER.md). i915n_headless_fb_reserve вызывается под I915N_DISPLAY и не даёт общей гарантии сохранности загрузочного GPU. Отсутствие EDID в выводе ROTFB не различает eDP и DSI. Резерв 9 216 000 байт только нижняя граница. Guest job 154943285121 завершила шаг VM успешно, проверки всего CI ещё не завершены.

- **2026-12-18 11:23 UTC+5** A, B · [Матрица и отказ](gpu-n150/docs/RUN004-ADLN.md), [ABI и инструкции](gpu-n150/docs/RUN004-TARGET-ABI.md). Кросс-проверены объявления dev_t, vtype_t и extern C на e82e75d4, тип gfp_t в port. Эталон в Git восстанавливает сравнение без доступа к архиву CI. Ожидание диагностики владельца не отменяет запретов. Тестовый SDK с неизвестным diff создавать нельзя.

- **2026-12-18 11:20 UTC+5** P0 · В i915_driver.c:871–881 отказ Gen12 вызывает pci_disable_device. lkpi_pci.c:489–520 для собственного устройства может записать PCI_COMMAND с очищенным MASTER. По исходному COMMAND=7 переход 7→3 возможен при достижении ветки, успешном доступе и неизменном значении. Никаких записей не выполнялось. Добавлены guard.py и evidence/run004/guard.log. python3 -B gpu-n150/run004/guard.py /path/to/illumos-drm прошёл 8 опорных проверок исходников, 65536 слов и 25 отказов переходов. Предложен veto до con_attach_early и LinuxKPI. Запрещено проверять через пробную загрузку.

- **2026-12-18 11:18 UTC+5** C · linux_oracle.py, evidence/run004/oracle.log. Сверены через GitHub blob 6b6f32f40cbeb4930193f2949c0d5cdd6da140ce и 1fdaabed14702072d32dce90a8146444c41d72fe на Linux 8d3ae592. python3 -B gpu-n150/run004/linux_oracle.py /path/to/linux сравнивает два раздельных процесса. Из 3072 векторов 3048 допустимых совпали, для 0 и 255 модель отказала 24 раза. Для 255 Linux вычисляет 64 MiB за пределом документированного комментария. Никаких обращений к PCI. Не интерпретировать как измерение реальной базы.

- **2026-12-18 11:17 UTC+5** C–E · gpu-n150/run004/safety.py, test_safety.py и evidence/run004/lifetime.log. Команда python3 -B gpu-n150/run004/test_safety.py -v — 13/13 моделей PASS. Защита разделяет CPU aperture, диапазон GGTT и backing, 2250 страниц на минимальной развёртке. Включены контексты с одинаковой VA, PRIME одного домена, запрет USERPTR, fences, карантин после timeout. rootnex.c:2952 и lkpi_dma.c:175 проверяют addr+size, последний PA под маской не допускается в модели привязки из-за риска copybuf. Синтетическая маска IOVA отдельно. Оборудование не трогалось.

- **2026-12-18 11:14 UTC+5** A · Из артефакта 17171581051 проверена ведомость и извлечены 250 пар «поставщик + имя» ядра, 12 структур, 446 полей. По kobj.c:2917,3023,3139,3403,3458 список прямых зависимостей обходится до primary, тип функции не верифицируется по имени. Созданы abi.py, test_abi.py, evidence/run004/{baseline.json,abi-tests.log}. Из gpu-n150/run004 команда python3 -B test_abi.py -v — 9/9 синтетических тестов. Подмена вида specfind и потеря linuxkpi выявлены. Для идентичного входа runtime остаётся UNVERIFIED. Запуск python3 -B abi.py compare /private/path/result.zip (2 = отличия/недостаток фактов). Не публиковать вход.

- **2026-12-18 11:11 UTC+5** R4-R01 · Запрос gpu-n150/ci/request.json SHA 94aa674826b2e08b0e53c51eb4a4e8ae191d66f2 опубликован. [Run 50237934130](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130), attempt undefined, [job 154943285121](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130/job/154943285121). Результат и артефакты ещё ожидаются. Изменён GPU-STATE.md.

- **2026-12-18 11:10 UTC+5** B–E · source_check.py сопоставил 9 исходников f65a9df3, защиту Gen12 и отсутствие alias в 183 строках. i915n_attach вызывает con_attach_early до lkpi_pci_attach, а та lkpi_intel_stolen до probe. Текущая проверка Gen12 не обеспечивает раннего отказа до этих действий. Нужен предохранитель до con_attach_early. Изменены GPU workflow и ci/{prepare.py,guest.sh,hosted.sh,seal.py}, добавлен vm_check.py. Только R4-Rxx включает модель и сравнение сборщика с ctfdump. Полный контроль A0 и hosted сохранён. Локально bash -n и 5/5 тестов test_ci.py прошли. Прежних активных запусков не обнаружено.

- **2026-12-18 11:08 UTC+5** B–D · test_candidate.c и local.sh, evidence/run004/local-c.log. Из gpu-n150/run004 команда bash local.sh с GCC 14.2 -O2 и UBSan прошла по 4 608 869 проверок, включая 256 GMS и все 2 304 000 пикселей. Отдельная попытка -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie завершилась с 1 в LeakSanitizer (fatal error, подсказка о ptrace, причина не доказана). Не считать ASan пройденным локально. Перенос полного запуска с ASan+UBSan+LSan на штатный Linux-hosted runner, без отключения LSan. Прототип в драйвер не входит.

- **2026-12-18 11:07 UTC+5** B–D · Сборщик 06d16d5d312db3816e8dc089212cf4407f6b92e3 передан владельцу (ZIP SHA-256 6583bc4fd7260765a807e526aec4bb5aa609135de31ec7b580e70146fb7c11ed). Данных пока нет. Изолированные candidate.c и candidate.h по ADL-P/N, A0/D0, BAR, GMS, BSM 0xc0/0xc4, DMA и повороту. Подтверждена проблема в lkpi_pci.c:1120–1169, неизвестная группа и старый 0x5c. При 0xff комментарий Linux заканчивается 0xfe, используем отказ. Подтверждены только исходники и расчёт геометрии, C-код ещё требует тестов.

- **2026-12-18 11:04 UTC+5** A · В gpu-n150/run004 добавлены chuwi_abi.py, CHUWI.txt, test_collector.py. Собственный разбор ELF и CTF v2 не требует onbld. Данные не содержат тел модулей. python3 -B gpu-n150/run004/test_collector.py -v — 3/3 локально (сжатый и обычный CTF, широкие поля, отказы, обезличивание, ZIP). Старт на Linux корректно отклонён. Реальная SunOS ещё не проверена. Запуск владельцем только из распакованного каталога через python3 -I -B chuwi_abi.py без sudo. Не помещать ответ в Git.

- **2026-12-18 11:01 UTC+5** Только GPU-STATE.md. HEAD сверён. Push финала RUN003 без CI, A1-R02 success с двумя доступными артефактами. В исходной диагностике нет ELF. Нужен сборщик.

## Архив RUN003 · записи ниже относятся к предыдущей итерации

**GPU-RUN003 · Native Build & ABI Qualification · 18 декабря 2026 г. (UTC+5) · READY FOR TEAM LEAD REVIEW**

Рабочая ветка [agent/oi-intel-n150-gpu](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/tree/agent/oi-intel-n150-gpu). Единственный источник текущего состояния — этот файл в GitHub, история его изменений, коммиты и соответствующие запуски Actions. При возобновлении прочитать [общие инструкции](AGENTS.md), [протокол GPU](gpu-n150/AGENTS.md) и все актуальные документы из раздела «Карта проекта». Сверить сведения с удалённой веткой до любых изменений.

## Сводка для восстановления

A0-R06, A1-R01 и повторная A1-R02 прошли. **8 запусков, 3 success, 5 failure, 0 активных, 0 отменённых, 11 проверенных архивов**. Последний запуск 50164333482, attempt 1, job 154695384043. Результаты этапа — [отчёт](gpu-n150/docs/GPU-RUN003-REPORT.md), [история](gpu-n150/GPU-BUILD-HISTORY.md), [описи и сроки](gpu-n150/docs/BUILD_ARTIFACTS_MANIFEST.md), [открытые вопросы](gpu-n150/GPU-KNOWN-ISSUES.md). Не запускать повторно выполненные работы.

**Подтверждено** — неизменённый upstream и отдельный SDK, пять целей dmake, шесть основных модулей, два варианта i915n, нативные ELF, CTF drm_core, DDI C/Rust 81, UAPI 729, facade 318, CTF genunix 12/446. Повтор чистой A1 совпал по шести ELF, 548 .o и 33 записям proto. Отдельно 190 hosted-тестов на Linux. В [последней сводке](gpu-n150/evidence/A1-R02.json) есть хеши заголовков, данные провайдеров, типы символов и счётчики. Сохранять приоритет linuxkpi для функции alloc_pages. В целевом unix это OBJECT. Встроенные пути с XMM статически проверены только при штатной маске SSE4.1.

**Осталось** — сверить реальное ядро c893fd03ad-dirty и его частный ABI, подтвердить восстановление, затем по решению TL оценивать ADL-N и безопасность памяти. TARGET RUNTIME ABI UNVERIFIED. Ни одного нового аппаратного опыта. Новая итерация не разрешена. Правило активной разработки — интервал публикации новых наработок до 10 минут, незавершённое отдельным WIP со статусом и [skip ci], после каждой отправки сверить GitHub. Подробно в [инструкциях](gpu-n150/AGENTS.md).

## GPU-RUN003 · Решение и текущая работа

**18 декабря 2026 г. UTC+5.** По распоряжению Team Lead, переданному владельцем в задании GPU-RUN003, RUN001 завершён, RUN002 и State Recovery Protocol приняты. Разрешены отдельный workflow GPU, нативная VM, неизменённый upstream A0, чистая A1, статическая квалификация и исправления инфраструктуры, сборочных сценариев, окружения, диагностики и упаковки. Входной HEAD 5ec5cbb447f290b5e2ae28b980e3f7b0c87e6422 проверен удалённо. Все 10 документов совпали с принятой передачей. В начале работы в Actions ветки было 0 запусков и не было артефактов GPU. Изменён GPU-STATE.md.

**Граница** — не менять семантику кода, bindings, illumos, защиту Gen12, aliases, IOMMU и probe. Никаких загрузок модулей, установки, изменений ROTFB, Wi-Fi, тачпада и оборудования. При необходимости функциональной правки передать воспроизведение и предложение TL. TARGET RUNTIME ABI UNVERIFIED. RUN004 требует нового разрешения.

**Следующий шаг** — Team Lead рассматривает GPU-RUN003 и отдельный план GPU-RUN004. До решения сохранять запрет загрузки, не начинать следующую итерацию. При возобновлении сверить HEAD и Actions командами ниже.

## События RUN003

- **2026-12-18 00:31 UTC+5 · A0 · INFRA** При проверке закреплённого vmactions найден BUILDER_VERSION=2.1.5. Принятый в RUN002 SHA-256 образа 2.1.6 относится лишь к первой из трёх частей. Решение — проверить все части 2.1.6 по SHA-256, загрузить локальную копию закреплённого action и явно выбрать этот образ. Новый .github/workflows/oi-intel-n150-gpu.yml запускается только при изменении gpu-n150/ci/request.json в GPU-ветке. Запрос пока отсутствует, VM не запускалась.

- **2026-12-18 00:34 UTC+5 · A0 · подготовка** Workflow опубликован в 983f45e2d5fa23ac1f924b973d4556589442d2ca. Подготовлены gpu-n150/ci/pins.json и prepare.py. Проверены хеши манифестов Rust, rust-src, rustup-init и AnyVM. На копии vmactions проверены точечная настройка версии, ограничение доступа KVM и синтаксис JS. Диск VM ещё не скачан, его три контрольные суммы взяты из метаданных релиза.

- **2026-12-18 00:36 UTC+5 · A0 · перед запуском** Входы CI закреплены в 99cf897a841ad83c982d2503bd1a1697bee5e980. В gpu-n150/ci добавлены guest.sh, collect.py, inspect_elf.py, seal.py и test_ci.py. Bash и Python синтаксически проверены, обе локальные группы тестов PASS, включая отказ при пустом комплекте, проверку сумм и контрольные инструкции SSE, x87, AVX. Готовится A0-R01. Предусмотрены отдельные отчёты display и headless. Публикуются отчёты и ведомости, бинарники оставлены в одноразовой среде до проверки состава и прав.

- **2026-12-18 00:37 UTC+5 · A0-R01** [A0-R01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640), [журнал job 154610176474](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640/job/154610176474), Run 50140159640, attempt 1, SHA aabe5c53bd47c50dc26ccdb680bc83698c8f882a — in_progress. Проверены отдельный запрос и статус подготовки VM. Изменены gpu-n150/ci/request.json и GPU-STATE.md. При проверке артефактов нет.

- **2026-12-18 00:43 UTC+5 · A1 · план SDK** В gpu-n150/ci/target-sdk.sh подготовлен чистый путь A1. По Makefile pinned gate, bldenv +d для tools/bootstrap, -d для setup и uts/install только в gate/proto/root_i386. Сохранены shadow GCC и smatch, отдельные карты DDI и providers. Проверено bash -n, нативная проверка впереди. Это не меняет дерево запущенной A0-R01.

- **2026-12-18 00:45 UTC+5 · A0-R01** [A0-R01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640), [журнал job 154610176474](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640/job/154610176474), Run 50140159640, attempt 1, SHA aabe5c53bd47c50dc26ccdb680bc83698c8f882a — failure. INFRA. В OpenIndiana Hipster 2026.10 amd64, illumos-b566148705 dirty, 4 vCPU, 8192 MiB пройдены refresh и install-tools. После копирования tar guest.sh:68 завершился rc=127. /usr/gnu/bin/sha256sum отсутствует даже при наличии file/gnu-coreutils. dmake ещё не вызывался. 404 apt для QEMU преодолён штатным обновлением индекса. Получен журнал, SHA-256 ZIP и 25 записей проверены после распаковки. Активных запусков нет. [Артефакт 17156514080](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640/artifacts/17156514080), SHA-256 f6e687764ea00ea44b8b636154df9b4822f85602ba923de99d67681b98942db0, 119189 Б, доступен до 2027-03-17T19:36:52Z.

- **2026-12-18 00:46 UTC+5 · A0-R02 · подготовка** Изменены gpu-n150/ci/{verify.py,guest.sh,collect.py,abi_layout.py,test_ci.py}. hashlib проверяет каждый файл и tar. Вместо обновления репозитория IPS проверяются уже установленные пакеты, включая onbld 23356. Добавлен отдельный тест 81 параметра разметки C и Rust по двум ET_REL. Локально bash -n и 4/4 тестов прошли, включая порчу данных и контроль чтения ELF. Нативное сравнение ещё не проверено.

- **2026-12-18 00:46 UTC+5 · A0-R02** [A0-R02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816), [журнал job 154616797644](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816/job/154616797644), Run 50142077816, attempt 1, SHA 2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f — in_progress. Запрос зарегистрирован. Выполняется CI, результат ещё не получен. При проверке артефактов нет.

- **2026-12-18 00:47 UTC+5 · дорожная карта** Обновлены gpu-n150/GPU-ROADMAP.md и GPU-HARDWARE-TESTS.md. Сохранены P0–P2, критерии для каждого кодека и ускорения, четыре угла ROTFB и границы будущей проверки периферии. Результатов испытаний нового драйвера на Chuwi нет.

- **2026-12-18 00:51 UTC+5 · A0-R02** [A0-R02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816), [журнал job 154616797644](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816/job/154616797644), Run 50142077816, attempt 1, SHA 2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f — failure. TOOLCHAIN. Контроль gpu-inputs.tar прошёл. ld.so.1 не разрешил libgcc_s.so.1 для rustup-init в guest.sh:75, rc=137. Полный лог и readelf -d подтверждают зависимость, установлен gcc-14-runtime. Оснований объявлять OOM нет. 32/32 файла проверены, обновлены gpu-n150/GPU-BUILD-HISTORY.md и docs/BUILD_ARTIFACTS_MANIFEST.md. Активных запусков нет. [Артефакт 17156974368](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816/artifacts/17156974368), SHA-256 720d0562bac620920822817e0e1e03c5f09644301d6fa351e17cb6b250583793, 120805 Б, доступен до 2027-03-17T19:46:28Z.

- **2026-12-18 00:51 UTC+5 · A0-R03 · подготовка** В gpu-n150/ci/guest.sh добавлены поиск libgcc_s, libssp, libstdc++ через GCC -m64 и /usr/gcc, фильтр ELFCLASS64, локальный LD_LIBRARY_PATH_64 и сохранение ldd-rustup.txt. Без изменения системного crle, флагов модулей или upstream. Прошли bash -n, проверка вложенного Python и 4/4 локальных теста.

- **2026-12-18 00:51 UTC+5 · A0-R03** [A0-R03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866), [журнал job 154620452877](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866/job/154620452877), Run 50143111866, attempt 1, SHA fe57703d3898004023272e168c8538e5843472ec — in_progress. Запрос зарегистрирован. Выполняется CI, результат ещё не получен. При проверке артефактов нет.

- **2026-12-18 01:02 UTC+5 · A0-R03** [A0-R03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866), [журнал job 154620452877](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866/job/154620452877), Run 50143111866, attempt 1, SHA fe57703d3898004023272e168c8538e5843472ec — failure. Все пять целей upstream dmake, IPS list и проверка неизменности источников прошли. Первый нативный комплект из 11 ELF, включая обе версии i915n. CI failure. TEST rc=1 — 699 совпадений UAPI, отсутствуют 30 строк двух отдельных legacy VirtGPU C-проб. Проверка ABI пометила 10/20/20 инструкций XMM в helpers/headless/display, есть явные asm в drm_cache.c и i915_memcpy.c. Требуется доказать границы KFPU. Для шести модулей незакрытых сильных импортов 0. ZIP и 198 файлов проверены, журнал и ведомость обновлены. Активных запусков нет. [Артефакт 17157653718](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866/artifacts/17157653718), SHA-256 bf7331bdc3d083cbdc75b8b7187c26bef80d2b0672db37edb30819a257b2a904, 5247757 Б, доступен до 2027-03-17T19:51:47Z.

- **2026-12-18 01:04 UTC+5 · A0-R04 · подготовка** По README upstream:2723–2725 добавлены программы V1/V2 с неизменёнными MIT-заголовками virtgpu_drm.h (libdrm febfe0ad и Mesa 78c96ae5). В gpu-n150/ci изменены v1, v2, guest.sh, prepare.py, inspect_elf.py, kfpu.py. Для 50 XMM у R03 установлены все 5 локальных функций с парными релокациями FPU, маска CPUID ECX[19] в lkpi_cpu.c:150 и проверка вызывающей стороны i915_cmd_parser.c:1183. Требуем хеши источников, точные последовательности, границы и закрытие сильных импортов. Отдельные отрицательные тесты добавления fldz и подмены на addps для всех трёх ELF отклонены. Локально 4/4 тестов, bash -n. Зафиксирован чистый путь VM. Никаких изменений кода драйвера.

- **2026-12-18 01:04 UTC+5 · A0-R04** [A0-R04](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414), [журнал job 154629493061](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414/job/154629493061), Run 50145664414, attempt 1, SHA 9b6fd7377cf15bebae0447c1e0c1aeefb65dccae — in_progress. Запрос зарегистрирован. Выполняется CI, результат ещё не получен. При проверке артефактов нет.

- **2026-12-18 01:06 UTC+5 · A0-R03 · CTF** Добавлен gpu-n150/ci/compare_ctf.py для автономного сравнения ctfdump. На сохранённом R03 совпали размеры 12 структур и 446 именованных смещений полей между drm_core и genunix VM. Негативный контроль обнаружил искусственную замену смещения devo_rev с 0 на 8 бит в отдельной локальной копии. CTF относится к C-представлению, не доказывает работу Rust и dirty-ядра. По R03 также подтверждены 548 объектов, 7 IPS, 0 незакрытых сильных импортов, два имени с двойным поставщиком unix/specfs. Скрипт не входит в уже запущенный R04.

- **2026-12-18 01:08 UTC+5 · A0 · доказательства** Промежуточная передача в gpu-n150/docs — NATIVE_BUILD_ENVIRONMENT.md, UPSTREAM_BUILD_A0.md, BUILD_FAILURES_AND_FIXES.md. Включены исходные ревизии V1/V2, фактические версии компиляторов, времена, размеры серий тестов, стадии упаковки и причины R01–R03. Работающий R04 не перезапускался.

- **2026-12-18 01:10 UTC+5 · A0-R03 · поставщики** Добавлены gpu-n150/ci/providers.py и docs/KERNEL_SYMBOLS_REPORT.md. В первичной локальной обработке повторное объявление strdup вызывало отказ. Сценарий проверяет все 437 объявлений A0, затем считает 436 уникальных имён. Сверены все сильные ссылки шести ELF R03. По kobj.c:3403–3434 приоритет для makespecvp и specfind у прямой зависимости fs/specfs, в списке есть также unix. В локальной копии удаление kernel_fpu_begin из экспортов unix корректно вызывает отказ.

- **2026-12-18 01:20 UTC+5 · A0-R04** [A0-R04](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414), [журнал job 154629493061](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414/job/154629493061), Run 50145664414, attempt 1, SHA 9b6fd7377cf15bebae0447c1e0c1aeefb65dccae — failure. A0 dmake 5/5, заголовки VirtGPU и UAPI 729/729, facade 318/318, 6/6 проверок ELF (включая KFPU) прошли. Сравнение 12 структур CTF и поставщики повторены, providers совпали с R03. Дополнительные проверки не пройдены. TOOLCHAIN E0463 в ручном rustc DDI-пробы, core не найден для custom target. TEST 101 при линковке двух hosted cargo test внутри OI, в пользовательском процессе не разрешены символы ядра getf, setf, ddi_taskq_* и другие. Результат CI failure. 207 файлов проверены. Суммы ELF отличаются от R03, где путь был случайным. Активных запусков нет. [Артефакт 17157774911](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414/artifacts/17157774911), SHA-256 37e6d9167b94172f935ea2793659f20bb2019929e44db007a0117b5fc9449f8a, 5260239 Б, доступен до 2027-03-17T20:04:47Z.

- **2026-12-18 01:21 UTC+5 · A0-R05 · подготовка** Изменены workflow GPU и gpu-n150/ci/{guest.sh,abi_layout.py,hosted.sh,seal.py}. DDI-проба использует отдельный пакет с уже закреплённым ddi-sys и build-std под исходный custom target. Обе команды cargo test обязательны в hosted-части Linux, совпадают с upstream README:2742–2750. Результаты нативного запуска hosted в R04 остаются failure. Все нативные цели, пробы C/Rust и статические проверки выполняются как прежде. Проверены YAML, bash -n обоих сценариев и 4/4 теста.

- **2026-12-18 01:21 UTC+5 · A0-R05** [A0-R05](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518), [журнал job 154641188867](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/job/154641188867), Run 50148979518, attempt 1, SHA b1548eba6d6a73429d0624998b1932d05f4ba277 — in_progress. Запрос зарегистрирован. Выполняется CI, результат ещё не получен. При проверке артефактов нет.

- **2026-12-18 01:22 UTC+5 · A1 · изоляция SDK** Сопоставлены R03 и R04. Идентичны SDK, оба lock, FMRI, providers.tsv и original.sha256. Совпали 255/548 .o и 24/33 файла proto. Обнаружено также несовпадение vendor.json. Генератор включал порядок обхода каталогов в сериализацию JSON. В gpu-n150/ci/prepare.py упорядочены ключи и сохраняется полный vendor-content.json для сверки. Для A1 в guest.sh добавлена отдельная пересборка facade с -nostdinc и SYSINC, исключено наследование uid архива в VM. В target-sdk.sh добавлены сведения о gate и диске. Проверены bash -n и 4/4 теста. Активный R05 использует предыдущее дерево.

- **2026-12-18 01:24 UTC+5 · A0-R04 · ELF** Дополнен gpu-n150/docs/ELF_CTF_VALIDATION.md. На R04 подтверждены вызовы до и после всех пяти фрагментов явного asm по wc-disassembly, XMM в ELF остаются. Документированы ограничения маски, CTF и релокаций. A0-R05 остаётся отдельной попыткой проверки hosted, DDI и повторяемости.

- **2026-12-18 01:37 UTC+5 · A0-R05** [A0-R05](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518), [журнал job 154641188867](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/job/154641188867), Run 50148979518, attempt 1, SHA b1548eba6d6a73429d0624998b1932d05f4ba277 — failure. TEST. E0463 устранён. Cargo собрал core, alloc и ddi-sys. В сгенерированной probe.rs:78 и ещё 9 местах E0573, ddi_sys::uio — имя модуля, структуре нужен полный путь ddi_sys::uio::uio. R05 красная только по DDI-пробе. Обе hosted-команды прошли, 190 тестов. Dmake 5/5, ELF 6/6, UAPI 729/729 и facade 318/318. Между чистыми VM R04 и R05 побайтно совпали все 548 .o, 33 файла в proto, 6 основных ELF и таблицы поставщиков. Совпадение IPS-архива не утверждается. Проверены 211 файлов evidence. История и ведомость обновлены, активных job нет. [Артефакт 17161267204](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/artifacts/17161267204), SHA-256 a4bbf27c6d7008abc24cddcc90ad04ed002f4629e8a312354502a51517fa9769, 5261634 Б, доступен до 2027-03-17T20:21:28Z.

- **2026-12-18 01:38 UTC+5 · A0-R06 · подготовка** Исправлен путь именно в gpu-n150/ci/abi_layout.py, без изменений DDI или драйвера. В test_ci.py добавлен контроль 81 записи и 10 выражений для типа uio. 5/5 локальных тестов прошли. Нативное подтверждение требуется на чистой VM.

- **2026-12-18 01:38 UTC+5 · A0-R06** [A0-R06](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293), [журнал job 154652742548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/job/154652742548), Run 50152252293, attempt 1, SHA 6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f — in_progress. Запрос зарегистрирован. Выполняется CI, результат ещё не получен. При проверке артефактов нет.

- **2026-12-18 01:39 UTC+5 · A0 · контрольные суммы** В gpu-n150/docs/UPSTREAM_BUILD_A0.md сохранены SHA-256 шести ELF, подтвердились cmp для обоих списков объектов и proto R04/R05. В BUILD_FAILURES_AND_FIXES.md отражены отрицательный hosted-тест в OI, успешная проверка логики на Linux и шаги исправления пробы DDI.

- **2026-12-18 01:53 UTC+5 · A0-R06** [A0-R06](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293), [журнал job 154652742548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/job/154652742548), Run 50152252293, attempt 1, SHA 6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f — success. PASS. Проверены 213 записей evidence и 7 outputs. Нативный полный цикл dmake, hosted 190, C/Rust DDI 81, UAPI 729, facade 318, шесть ELF и сравнение CTF 12/446 прошли. R04, R05 и R06 имеют одинаковые inspection.json, 548 .o, 33 proto и таблицы поставщиков. Бинарники не публикуются. История и ведомость обновлены. Активных запусков нет. Следующая длительная операция — чистая A1-R01 по c893fd03ad, через target-sdk.sh. Драйвер и compiler flags без изменений. [Артефакт 17162424737](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/artifacts/17162424737), SHA-256 ffa333d54678ff1d21baabf6d25e79446a0750ee140dd7b8241a958adc719697, 5371320 Б, доступен до 2027-03-17T20:38:19Z. [Артефакт 17162379956](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/artifacts/17162379956), SHA-256 791458461ef29d343bd4fa53397c87a8432ea297638485ed21ed2153f4583e41, 3248 Б, доступен до 2027-03-17T20:38:19Z.

- **2026-12-18 01:54 UTC+5 · A1-R01** [A1-R01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865), [журнал job 154663295344](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/job/154663295344), Run 50155249865, attempt 1, SHA c8b5652d8ff75b3f3d3df54147259d2593bcf43a — in_progress. Запущен первый чистый цикл A1 с собственными заголовками, картой DDI и провайдерами. Ожидается длительная сборка gate. При проверке артефактов нет.

- **2026-12-18 01:55 UTC+5 · A0-R06 · архив** Для восстановления после истечения артефактов сохранён gpu-n150/evidence/A0-R06.json. Перепроверены rc всех native-tools.tsv, ELF, 81 сравнение разметки и реальные инструкции call по десяти релокациям KFPU. Обновлены UPSTREAM_BUILD_A0.md и BUILD_FAILURES_AND_FIXES.md. Это сводка из проверенных архивов, не новый запуск.

- **2026-12-18 02:36 UTC+5 · A1-R01 · нативный этап** A1-R01, run 50155249865 job 154663295344. GitHub отметил нативный этап success. По доступной части журнала 17 декабря UTC — 21:01:37 gate-bootstrap, 21:02:01 gate-setup, 21:03:16 gate-uts, 21:29:32 verify-sdk, 21:29:33 setup DRM, 21:29:40 install DRM. Hosted in_progress при проверке. Общий результат и статический анализ ещё не подтверждены.

- **2026-12-18 02:38 UTC+5 · A1-R01** [A1-R01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865), [журнал job 154663295344](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/job/154663295344), Run 50155249865, attempt 1, SHA c8b5652d8ff75b3f3d3df54147259d2593bcf43a — success. PASS по CI. Gate bootstrap, setup и uts/install rc=0, новый SDK 1844 файла, пять целей dmake, 548 объектов, 6/6 ELF, UAPI 729, DDI 81, отдельная facade SDK 318, hosted обе группы прошли. Сверены поставщики и 12 структур / 446 полей CTF с genunix из прототипа. 224 записи evidence и 7 outputs прошли CRC и SHA-256. Опубликована сводка gpu-n150/evidence/A1-R01.json. Обновлены история и ведомость, проверены все 9 архивов 7 запусков. Активных задач нет. TARGET RUNTIME ABI UNVERIFIED. [Артефакт 17167500395](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/artifacts/17167500395), SHA-256 3c6b9f9152df5affdb850e079bd0557f61eebb9127f725705763aafe1069c9dd, 5770329 Б, доступен до 2027-03-17T20:53:58Z. [Артефакт 17166831220](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/artifacts/17166831220), SHA-256 2ed3a5c8c074afbac2933283de71f8f9c739442969169abb3680bf7426bcf401, 3245 Б, доступен до 2027-03-17T20:53:58Z.

- **2026-12-18 02:40 UTC+5 · A1 · сравнительный анализ** A0-R06 против A1-R01. Сверены все 548 .o, 1579 исходников, 13 внутренних карт и 1343 пути заголовков, они совпали. Из 1451 общего пути SDK 5 изменены. 4 из 6 основных ELF имеют другие хеши, у них различается порядок релокаций при тождественных мультимножествах строк. В A1 найдено второе определение alloc_pages в unix наряду с linuxkpi. По kobj.c:3139,3403 ожидается явная зависимость linuxkpi. Для независимой повторяемости целевого набора и проверки типа поставщиков нужен повтор в чистой VM с подробными таблицами ELF. Не изменять компиляцию, поведение или проверки драйвера.

- **2026-12-18 02:40 UTC+5 · A1-R02 · подготовка** Для повторной квалификации реальных ELF расширен только сбор данных. В gpu-n150/ci/collect.py учитываются новые заголовки и .inc из gate/usr/src/uts. В inspect_elf.py сохраняются readelf -Ws всех изученных объектов и поставщиков и хеши всех файловых секций. В test_ci.py проверена сумма известной секции. 5/5 тестов, git diff --check пройдены. Состав входов, flags, upstream и условия приёмки A1 не менялись.

- **2026-12-18 02:41 UTC+5 · A1-R02** [A1-R02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482), [журнал job 154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043), Run 50164333482, attempt 1, SHA be8b145e97255fb7edfcc0d756421c1050608196 — in_progress. Запрос зарегистрирован. Выполняется CI, результат ещё не получен. При проверке артефактов нет.

- **2026-12-18 02:43 UTC+5 · A1 · границы вывода** Обновлены gpu-n150/docs/TARGET_ABI_A1.md и KERNEL_SYMBOLS_REPORT.md. Сопоставлены данные физической системы RUN002 и SDK. В исходном снимке 125 файлов и нет самих ELF. У A1 появился ddi_ncpus_expected, его модули не используют. Полное соответствие выборов поставщиков в A0 и A1 подтверждено по таблицам. На 4 модулях порядок релокаций отличается, мультимножества совпадают. Дополнительный A1-R02 проверяет типы и повторяемость.

- **2026-12-18 02:44 UTC+5 · RUN003 · план после ревью** В gpu-n150/GPU-KNOWN-ISSUES.md и docs/GPU-RUN004-PLAN.md зафиксированы оставшиеся P0 и условия будущей офлайн-квалификации фактической BE, классификации ADL-N и 64-битных диапазонов. Это предложение, не начало RUN004. Доступа к физическому GPU не было.

- **2026-12-18 03:21 UTC+5 · протокол владельца** По дополнению владельца уточнён gpu-n150/AGENTS.md. Интервал для новых наработок не более 10 минут активной разработки, незавершённое отдельным WIP с GPU-STATE.md и [skip ci], проверка публикации после каждого push. Не ждать предупреждения о лимите. Сохранять патчи, исходники, тесты, команды и выводы без бинарников, кешей, VM и диагностики. На момент проверки A1-R02 in_progress, прочих незавершённых изменений в рабочем дереве не было.

- **2026-12-18 03:22 UTC+5 · WIP · воспроизведение** WIP. Добавлен gpu-n150/tools/compare_runs.py. Из корня выполнить python3 -B gpu-n150/tools/compare_runs.py --require-identical-modules "$R04" "$R06" для распакованных каталогов evidence A0, rc=0. Сравнение R06 с A1-R01 без флага вернуло 0, с требованием побайтового совпадения ожидаемый 1. Результат повторной A1 ещё не получен. В журнале A1-R02 сборка gate дошла до setup DRM.

- **2026-12-18 03:26 UTC+5 · A1-R02** [A1-R02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482), [журнал job 154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043), Run 50164333482, attempt 1, SHA be8b145e97255fb7edfcc0d756421c1050608196 — success. PASS, проверены 259 записей evidence и 7 outputs. Повторная проверка tools/compare_runs.py завершена rc=0 для двух A1, совпали 6/6 ELF, 548/548 .o, 33/33 proto, карты, SDK, шесть поставщиков. Сохранены 27 созданных заголовков/включений по хешам. Подтверждена коллизия alloc_pages — в unix это OBJECT 36 байт, у linuxkpi FUNC 169 байт, требуемый поставщик для обоих i915n именно linuxkpi. Новые сводки в gpu-n150/evidence, обновлены история и ведомость. 8 запусков и 11 архивов сверены, активных нет. TARGET RUNTIME ABI UNVERIFIED. RUN004 не начиналась. [Артефакт 17171581051](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17171581051), SHA-256 5d3c5c2958afaba09298bbadec48e435938c354e32cef81ed1d51f7856faa12c, 6573905 Б, доступен до 2027-03-17T21:41:14Z. [Артефакт 17170217371](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17170217371), SHA-256 5af93407c5563c3724d2f7c8888da4027fa7cef8f5dd54918aac5acae1214105, 3246 Б, доступен до 2027-03-17T21:41:14Z.

- **2026-12-18 03:27 UTC+5 · RUN003 · офлайн-проверка** Завершена WIP-проверка gpu-n150/tools/compare_runs.py. Добавлены запрет самосравнения, требование шести ELF и проверка SDK, карты, lock и target для режима идентичности. Повторно пройдены A0 R04/R06, A1 R01/R02 и статическое сравнение A0/A1. Обе сохранённые сводки JSON воспроизведены побайтно. Самосравнение и требование идентичности разных SDK корректно отвергнуты. Изменён только автономный инструмент после сборки.

- **2026-12-18 03:28 UTC+5 · RUN003 · финальная проверка** Готов автономный инструмент сравнения 115ad9dd9745624cece70eb5e898c05e19dd09cb. Дополнены TARGET_ABI_A1, KERNEL_SYMBOLS_REPORT, ELF_CTF_VALIDATION и BUILD_ARTIFACTS_MANIFEST. Сверены 9 flags.mk без случайного FLAGS_TOKEN. По REST из ветки получено ровно 8 запусков нужного workflow, проверены их SHA, attempt=1 и результат. 3 success, 5 failure, активных нет.

- **2026-12-18 03:31 UTC+5 · RUN003 · передача** Добавлены gpu-n150/docs/GPU-RUN003-REPORT.md и gpu-n150/GPU-CHANGELOG.md. Проверены 19 документов в docs, локальные ссылки, 5/5 локальных проверок и отсутствие изменений десяти предыдущих документов и корневого AGENTS.md. Исходники, CI и результаты сохранены. Стадия — контроль автономной передачи.

- **2026-12-18 03:34 UTC+5 · RUN003 · Передача** На опубликованном дереве 7a7eff89c15cab97f4377d4c20b5dd9eac118db9 проверена передача GPU-RUN003-TEAM-LEAD.zip. После распаковки совпал 51 файл из Git, проверены общий и 11 внутренних манифестов, автономный HTML с 27 документами и внутренними ссылками. Два сравнения из распакованного комплекта воспроизвели JSON побайтно. Для финальной выдачи пересобрать и повторить эти проверки с SHA настоящей записи в GIT-MANIFEST.json и START-HERE.txt. В Git меняется только GPU-STATE.md. Работы RUN003 по нативной сборке и доступной статической проверке переданы на рассмотрение. TARGET RUNTIME ABI UNVERIFIED.

## Контрольная точка

| Поле | Проверенное состояние |
|---|---|
| Цель | CHUWI MiniBook X N150, Intel ADL-N, PCI 8086:46D4, subsystem 1E50:8039, rev 00, 00:02.0. OpenIndiana Hipster 2026.10 amd64. Сохранить экран, AX101, I²C-тачпад и USB. |
| Начало GPU-ветки | [cf51935accf6576b15aa3c0e993a838f1ab969b4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/cf51935accf6576b15aa3c0e993a838f1ab969b4) — унаследованное дерево macOS. |
| Последний коммит исходного кода OI GPU | Последнее изменение автономного инструмента 115ad9dd9745624cece70eb5e898c05e19dd09cb. Код CI ddca1434b059a0aff2c77343206f117f97250df0. Дерево сборки A1-R02 с запросом be8b145e97255fb7edfcc0d756421c1050608196. Драйвер f65a9df3079f57a8479cd1d966bcd400e5def710 не изменён. |
| Последний технический отчёт | [GPU-RUN003-REPORT.md](gpu-n150/docs/GPU-RUN003-REPORT.md). Отчёт RUN002 принят на e496afaf768ff53df02d28694ba40eb20feeb490. Текущий SHA состояния определяется через `git log -1 --format=%H -- GPU-STATE.md`. |
| Проверка GitHub Actions | [A1-R02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482), [журнал job 154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043), Run 50164333482, attempt 1, SHA be8b145e97255fb7edfcc0d756421c1050608196 — success. См. события выше. |
| Последняя успешная сборка OI GPU | [A1-R02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482), [журнал job 154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043), Run 50164333482, attempt 1, SHA be8b145e97255fb7edfcc0d756421c1050608196 — success.  |
| Последняя неудачная сборка OI GPU | [A0-R05](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518), [журнал job 154641188867](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/job/154641188867), Run 50148979518, attempt 1, SHA b1548eba6d6a73429d0624998b1932d05f4ba277 — failure.  |
| Тесты VM нового драйвера | Результаты по попыткам в журнале RUN003. Модули не загружались. |
| Тесты нового драйвера на физическом Chuwi | Не проводились. Результаты имеющегося режима приведены отдельно. Отдельный BE и резервная копия созданы по данным владельца. Практическое восстановление не проверено. |

## Выполнено и изменённые файлы

- Проверены оба архива и 9/9 SHA-256 входных файлов. Изучены 125 файлов диагностики, 112 результатов команд, включая 77 OK, 26 MISSING и 9 ERROR. Методика, пробелы и точные пути к источникам сохранены в [аудите](gpu-n150/docs/SOURCE_AUDIT.md).
- Зафиксированы 39 ревизий. С Linux сверены 849 исходных хешей, 831 файл совпал побайтово, 18 изменены в порте, 6 заголовков заменены отдельно. Проверены 14 архивов Cargo и 7 файлов firmware. Сравнены 32 файла двух ревизий gate, различаются три.
- Восстановлено происхождение ROTFB №12. По формулам Xorg проверены углы, уникальность и обратимость всех 2 304 000 пикселей. Это локальная проверка расчёта.
- [e4ed67c9b474fe1fa34e68beaae4a56579cf380c](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/e4ed67c9b474fe1fa34e68beaae4a56579cf380c) добавил первые девять документов из карты ниже. [e496afaf](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/e496afaf768ff53df02d28694ba40eb20feeb490) добавил отчёт. При повторном чтении все десять оригиналов совпали с манифестом передачи по SHA-256.
- **18 декабря 2026 г.** Введён обязательный протокол сохранения. Добавлены `GPU-STATE.md` и `gpu-n150/AGENTS.md`. Корневой AGENTS, исходники, другие проекты и workflows оставлены без изменений. Формат передачи — один ZIP со всеми разрешёнными оригиналами и контрольными суммами. Предыдущий пробел передачи устранён добавлением самих Markdown-файлов к сводному HTML.

## Журнал восстановления

**18 декабря 2026 г., 00:19 UTC+5 · GPU-RUN002 · PASS для восстановления документации.** Протокол опубликован в [0ad1da501cf8667808508d6f36ebc4cf31ad8e33](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/0ad1da501cf8667808508d6f36ebc4cf31ad8e33). В чистом каталоге выполнены первые два блока команд из раздела возобновления. Подтверждены ветка, SHA, доступность этого файла, обоих AGENTS и десяти документов. Локальные ссылки разрешаются, рабочая копия чистая. Оба новых файла при повторном чтении через GitHub совпали побайтово. Для коммита протокола проверены push, workflow_dispatch и pull_request, запусков не найдено. Команды gh проверены на синтаксис оболочки, данные Actions получены отдельно через API. Изменён только файл состояния для записи результата. Переход на RUN003 не разрешён.

## Подтверждённая исходная система и резерв ROTFB

**Физический Chuwi, данные снимка владельца.** Ядро `illumos-c893fd03ad` с пометкой `dirty`. Владелец GPU — vgatext. Xorg 1.19.7, Video ABI 23.0, libdrm 2.4.109, Mesa 21.3.9. Загружены illumosfb и ShadowFB. Реальный framebuffer 1200×1920, 32 bpp, pitch 4800. Логический рабочий стол 1920×1200. Преобразование `(x, y) → (1199 − y, x)`. Ввод через относительный `/dev/chuwipad`. В снимке присутствуют iwx, intel_lpss_i2c, i2cnex и tp_iichid. GLX использовал DRISWRAST и softpipe, OpenGL 3.3 без ускорения. Render node в обследованных путях отсутствует.

**Внешний эталон, отдельная ветка gop-rotation-hook.** Последняя проверенная рабочая версия DDX — [исходники 26529144cade11fe4210d199e44b1faf72c8b287](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/tree/26529144cade11fe4210d199e44b1faf72c8b287/rotfb-ddx). [Build №12, Run 45057199241](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/45057199241), [job 137314941949](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/45057199241/job/137314941949) успешен. В VM зафиксированы 47 PASS, 52 разрешённых сильных символа и 6 проверок LoaderSymbol. Это проверка резервного DDX.

- [Артефакт 14768635183](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/45057199241/artifacts/14768635183) при проверке доступен до `2026-12-22T18:54:54Z` по API. ZIP 101 024 байта, SHA-256 `a1926ebdc8a58b6fb496da42c241fcaebda6b4ebe971f2fd64801cc4dc477fed`.
- `illumosfb_drv.so` 30 504 байта, SHA-256 `db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720`. Скачанная копия совпала с эталоном, в снимке установленного DDX тот же хеш. После истечения ссылки использовать закреплённые исходники и сверять хеш резервной копии у владельца. Не считать будущую пересборку идентичной без проверки.
- **Выявленный дефект манифеста ROTFB.** Workflow записал только имя `librotfbprobe.so` без каталога `xorg-loader-probe/`. При проверке по фактическому относительному пути совпали 48/48 сумм. Исправлена проверка в рабочей копии аудитора. Чужой workflow не менялся. Для будущих поставок сохранять относительные пути и проверять распакованный архив.

**Не подтверждено на OI с новым драйвером** — DRM/KMS, безопасная привязка, DMA и IRQ, реальная команда GPU, аппаратный поворот, Iris/OpenGL, Glamor, Vulkan/ANV, декодирование H.264, HEVC, VP9 и AV1 через iHD, сон, восстановление и отсутствие регрессий ввода и сети. Отсутствие vainfo не устанавливает возможности видеодекодирования.

## Архитектурные решения и открытые задачи

**База принята Team Lead для RUN003.** Воспроизводить [isoriano1968/illumos-drm](https://github.com/isoriano1968/illumos-drm/tree/f65a9df3079f57a8479cd1d966bcd400e5def710) `f65a9df3079f57a8479cd1d966bcd400e5def710` целиком с Rust DRM core, LinuxKPI, C i915n и LKMS. Встроенный Linux v7.2 — `8d3ae59288f1e7d58d76558a6ee96d533bc5019f`, illumos-ddi — `e82e75d406275cb4a0bf5c23e294d87c37a9a96c`. Резервный вариант — выборочный перенос из той же версии Linux с опорой на FreeBSD drm-kmod. Для восстановления экрана сохранить ROTFB и старый Xorg в отдельном BE.

| Очерёдность | Проблема и установленная причина или гипотеза | Что остаётся проверить или исправить |
|---|---|---|
| P0 · A | Ранее наблюдалась VM 336772c3cc. В этой квалификации VM b566148705 dirty. В проверенном G c893fd03ad и VM отличаются пять общих заголовков и выбор карты DDI. Сравнения прежних исходных ревизий в RUN002 имеют отдельную область | A0 и A1 пройдены по заданным статическим критериям. Проверить ABI активной BE, в том числе коллизию имён alloc_pages. |
| P0 · B | В исходниках есть 46D4, но в 183 aliases его нет. `i915_driver_probe` отказывает Gen12, допустимы только отдельные Gen6–9.5 | Оставить отказ для A. До привязки нужны ранняя проверка идентичности и владения, rollback и сохранность GOP. |
| P0 · B/C | Старый декодер stolen не покрывает ADL-N. Два BAR выше 4 GiB, DMA 39 бит, PPGTT 48 бит. В DMAR RMRR 68 MiB. `device_iommu_mapped` всегда false, реальная трансляция неизвестна | Сверить BSM/GMS, резервы, DDI cookies, IOVA, PTE, GGTT/PPGTT, защиту scanout. В сборке без display исключена часть защиты GOP. |
| P0 · C | IRQ, reset и uC на N не испытаны. В пакете есть только DMC SKL/KBL | Проверить выбор `tgl_guc_70.bin`, `tgl_huc.bin` и `adlp_dmc.bin`. Подтвердить submit, fence, IRQ и readback с отрицательным контролем. |
| P0 · D | Разъём и тайминги неизвестны, DSI частично заглушён. Display 13 не объявляет 90/270 для universal plane | После допуска проверить VBT и доступный EDID, atomic TEST_ONLY, flip, VT. Один поворот через GPU-композицию RandR/Glamor. Не менять оси тачпада. |
| P0 · E | В старом стеке нет подходящего Iris. Риски ложного определения USERPTR и нулевого размера PRIME при импорте пока гипотезы | Проверить два процесса и корректный BO. Затем libdrm 2.4.134, Mesa 26.2.7 Iris, EGL/GBM, Xorg 21.1.25, Glamor, DRI3/Present, модули ввода и результат реального кадра. |
| P1 · F/G | iHD, DDI suspend/resume и стабильность не подтверждены | Проверить libva 2.22.0, GmmLib 22.5.5, media-driver 24.4.4, VCS и YUV для каждого кодека. Затем сон, питание, AX101, тачпад, USB и возврат. ANV после устойчивого базового стека. |

**Исправления кода драйвера пока отсутствуют.** Технические ограничения установлены чтением кода. Их нельзя записывать как сбои на устройстве. Варианты, отклонённые при аудите, не испытывались на Chuwi. Не добавлять один ID к legacy i915, не снимать проверку поколения без защиты памяти, не отключать IOMMU, не загружать headless на загрузочном GPU, не применять `pkg fix` к рабочему ROTFB. Не считать FPS, плавность или `direct rendering: Yes` доказательством аппаратного ускорения.

## Карта проекта

| Документ | При восстановлении использовать для |
|---|---|
| [SOURCE_AUDIT.md](gpu-n150/docs/SOURCE_AUDIT.md) | 39 закреплённых ревизий, снимок системы, источники ROTFB |
| [ARCHITECTURE.md](gpu-n150/docs/ARCHITECTURE.md) | Выбор базы и альтернативы |
| [ADLN_PORTING_MATRIX.md](gpu-n150/docs/ADLN_PORTING_MATRIX.md) | 46D4, steppings, GT, media, display |
| [KERNEL_API_GAPS.md](gpu-n150/docs/KERNEL_API_GAPS.md) | Реализация DDI, память, синхронизация, права и отрицательные тесты |
| [PANEL_ROTATION_PLAN.md](gpu-n150/docs/PANEL_ROTATION_PLAN.md) | Поворот, владение и откат |
| [FIRMWARE_REQUIREMENTS.md](gpu-n150/docs/FIRMWARE_REQUIREMENTS.md) | Контрольные суммы, выбор firmware и испытания |
| [USERSPACE_COMPATIBILITY.md](gpu-n150/docs/USERSPACE_COMPATIBILITY.md) | Контракты UAPI и версии стека |
| [BUILD_PLAN.md](gpu-n150/docs/BUILD_PLAN.md) | Образ, компиляторы, последовательность dmake, артефакты, приёмка A–G |
| [LICENSE_AUDIT.md](gpu-n150/docs/LICENSE_AUDIT.md) | Реестр 855 файлов и лицензий, прямые зависимости |
| [GPU-RUN002-REPORT.md](gpu-n150/docs/GPU-RUN002-REPORT.md) | Сводка и проект поручения RUN003 |
| [GPU-RUN003-REPORT.md](gpu-n150/docs/GPU-RUN003-REPORT.md) | Результат и решение TL |
| [NATIVE_BUILD_ENVIRONMENT.md](gpu-n150/docs/NATIVE_BUILD_ENVIRONMENT.md) | VM и цели сборки |
| [UPSTREAM_BUILD_A0.md](gpu-n150/docs/UPSTREAM_BUILD_A0.md) | Версии входов, пути и стабильные суммы |
| [TARGET_ABI_A1.md](gpu-n150/docs/TARGET_ABI_A1.md) | SDK, сравнение и повтор |
| [KERNEL_SYMBOLS_REPORT.md](gpu-n150/docs/KERNEL_SYMBOLS_REPORT.md) | Типы и порядок выбора поставщиков |
| [ELF_CTF_VALIDATION.md](gpu-n150/docs/ELF_CTF_VALIDATION.md) | Границы проверок CTF и KFPU |
| [BUILD_FAILURES_AND_FIXES.md](gpu-n150/docs/BUILD_FAILURES_AND_FIXES.md) | R01–R05 и подтверждённые исправления |
| [BUILD_ARTIFACTS_MANIFEST.md](gpu-n150/docs/BUILD_ARTIFACTS_MANIFEST.md) | Ссылки, сроки и хеши |
| [GPU-RUN004-PLAN.md](gpu-n150/docs/GPU-RUN004-PLAN.md) | Условное предложение, нет допуска |

Также прочитать [дорожную карту](gpu-n150/GPU-ROADMAP.md), [аппаратный журнал](gpu-n150/GPU-HARDWARE-TESTS.md) и [журнал изменений](gpu-n150/GPU-CHANGELOG.md). Изменены только `GPU-STATE.md`, `.github/workflows/oi-intel-n150-gpu.yml` и проект `gpu-n150/`. Полный список изменений относительно принятого протокола даёт `git diff --name-only 5ec5cbb4..HEAD`.

## Команды возобновления

Для новой рабочей копии использовать следующий блок. Для существующей начать со второго блока в корне нужного репозитория. Действия не запускают сборку.

```sh
git clone --branch agent/oi-intel-n150-gpu --single-branch --no-tags https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150.git oi-intel-n150
cd oi-intel-n150
```

```sh
set -eu
repo=Cadiocto/WhateverXe-MiniBook-X-N150
branch=agent/oi-intel-n150-gpu
git remote get-url origin
test "$(git branch --show-current)" = "$branch"
git status --short --branch
git fetch --no-tags origin "refs/heads/$branch"
tip=$(git rev-parse FETCH_HEAD)
git log -8 --format='%H %cI %s' "$tip"
git log -1 --format='%H %cI %s' "$tip" -- GPU-STATE.md
git diff --name-status HEAD "$tip"
git show "$tip:GPU-STATE.md"
git show "$tip:AGENTS.md"
git show "$tip:gpu-n150/AGENTS.md"
git ls-tree -r --name-only "$tip" -- gpu-n150 .github/workflows
git ls-tree -r --name-only "$tip" -- gpu-n150/docs | while IFS= read -r doc
do
    git show "$tip:$doc"
done
```

Проверить URL origin, SHA и локальные изменения. В чистой отстающей копии после проверки выполнять только `git merge --ff-only "$tip"`. При расхождении истории сохранить локальную работу и разобраться с разницей. Не применять reset, force push или автоматическую перезапись. При отсутствии GitHub CLI использовать доступные операции GitHub API. При ошибке доступа отметить «не удалось проверить».

```sh
gh api --method GET "repos/$repo/actions/runs" -f branch="$branch" -F per_page=100 --paginate \
  --jq '.workflow_runs[] | [.id,.run_attempt,.head_branch,.head_sha,.name,.status,.conclusion,.html_url] | @tsv'
```

Для каждого нового или незавершённого запуска задать `run_id` из проверенного вывода в той же оболочке. Сопоставить SHA и ветку с записью о запуске. Учесть повторные попытки. Для старого ROTFB допускается отдельное чтение с `run_id=45057199241`.

```sh
gh api "repos/$repo/actions/runs/${run_id:?}" --jq '[.head_branch,.head_sha,.run_attempt,.status,.conclusion,.html_url]'
gh api --paginate "repos/$repo/actions/runs/$run_id/jobs?filter=all&per_page=100" --jq '.jobs[] | [.id,.run_attempt,.name,.conclusion,.html_url] | @tsv'
gh api --paginate "repos/$repo/actions/runs/$run_id/artifacts?per_page=100" --jq '.artifacts[] | [.id,.name,.size_in_bytes,.digest,.expired,.expires_at] | @tsv'
```

## Повтор офлайн-проверки

Из корня синхронизированной копии, без запуска новой CI

```sh
git log -1 --format='%H %s' -- gpu-n150/ci .github/workflows/oi-intel-n150-gpu.yml
git log -1 --format='%H %s' -- gpu-n150/tools
python3 -B gpu-n150/ci/test_ci.py
gh run view 50164333482 --repo "$repo" --json status,conclusion,headSha,jobs
```

Пока артефакты доступны, распаковать по [инструкции](gpu-n150/docs/BUILD_ARTIFACTS_MANIFEST.md) ID 17162424737, 17167500395 и 17171581051 и выполнить [сравнение](gpu-n150/docs/TARGET_ABI_A1.md). В поставке эти каталоги уже есть. После истечения срока использовать сводки gpu-n150/evidence и журнал с закреплёнными входами. Для повторной нативной сборки только при наличии основания применять сценарий [NATIVE_BUILD_ENVIRONMENT.md](gpu-n150/docs/NATIVE_BUILD_ENVIRONMENT.md). Повтор или загрузка не нужны для чтения результатов.
