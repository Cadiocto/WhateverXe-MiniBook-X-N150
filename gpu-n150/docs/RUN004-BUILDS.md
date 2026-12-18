# RUN004 · Нативные проверки и журнал запусков

**Только офлайн.** Никаких модулей, прошивок или установщиков в выдаче. Публикуются диагностические ведомости, SHA и журналы. В [индексе](../evidence/run004/actions.json) учтены отдельные сборочные коммиты, предшествующий код, этапы CI, точные коды выхода там, где процессы их вернули, URL и сроки. Первые две строки относятся к принятым эталонам RUN003. Воспроизведение — [инструкция](../run004/README.md). Все сведения о времени ниже приведены из GitHub в UTC.

## Запуски

Идентификаторы запусков ведут на Actions, job открывает журнал. Промежуточные и финальные коммиты документации отделены от запросов CI.

| Этап | Запуск и попытка | Job | SHA запроса | Результат Actions |
|---|---|---|---|---|
| A0-R06 | [50152252293](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293) / 1 | [154652742548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/job/154652742548) | [6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f) | success |
| A1-R02 | [50164333482](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482) / 1 | [154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043) | [be8b145e97255fb7edfcc0d756421c1050608196](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/be8b145e97255fb7edfcc0d756421c1050608196) | success |
| R4-R01 | [50237934130](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130) / 1 | [154943285121](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130/job/154943285121) | [94aa674826b2e08b0e53c51eb4a4e8ae191d66f2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/94aa674826b2e08b0e53c51eb4a4e8ae191d66f2) | failure |
| R4-R02 | [50242039770](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770) / 1 | [154956693305](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/job/154956693305) | [d2c41a2c453143c532c2786fb32b230151bdddd4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/d2c41a2c453143c532c2786fb32b230151bdddd4) | success |
| N4-R01 | [50244297657](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657) / 1 | [154964114658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/job/154964114658) | [0e09c72378a98d72dd8945d07207248ec64cbf4d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/0e09c72378a98d72dd8945d07207248ec64cbf4d) | success |
| R4-R03 | [50250384606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606) / 1 | [154984062715](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/job/154984062715) | [3e111898bf91b11a50b4f0f804d8e0cd862edf68](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/3e111898bf91b11a50b4f0f804d8e0cd862edf68) | success |

## Файлы и доступность

| Этап | Архив и ID | Файлов в ведомости | SHA-256 ZIP | До UTC |
|---|---|---|---|---|
| A0-R06 | [Evidence 17162424737](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/artifacts/17162424737) | 213 | `ffa333d54678ff1d21baabf6d25e79446a0750ee140dd7b8241a958adc719697` | 2027-03-17T20:38:19Z |
| A0-R06 | [Outputs 17162379956](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/artifacts/17162379956) | 7 | `791458461ef29d343bd4fa53397c87a8432ea297638485ed21ed2153f4583e41` | 2027-03-17T20:38:19Z |
| A1-R02 | [Evidence 17171581051](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17171581051) | 259 | `5d3c5c2958afaba09298bbadec48e435938c354e32cef81ed1d51f7856faa12c` | 2027-03-17T21:41:14Z |
| A1-R02 | [Outputs 17170217371](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17170217371) | 7 | `5af93407c5563c3724d2f7c8888da4027fa7cef8f5dd54918aac5acae1214105` | 2027-03-17T21:41:14Z |
| R4-R01 | [Evidence 17202117528](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130/artifacts/17202117528) | 249 | `84ce34104866679743ee1b2f16b03ab1a7ee54fa73ec2607c5b577b53a29c3ac` | 2027-03-18T06:11:07Z |
| R4-R02 | [Evidence 17203805378](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/artifacts/17203805378) | 250 | `3dd69e7b65c26b1a3a01b4062fb713503a2f3066d24ebdb803554b91fbcb075b` | 2027-03-18T06:41:48Z |
| R4-R02 | [Outputs 17202284319](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/artifacts/17202284319) | 7 | `a9b22dce1232a9f0bc2e0fd72bd2c3dad73039f99d455116fa81ed88707ccec3` | 2027-03-18T06:41:48Z |
| N4-R01 | [Outputs 17205651058](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/artifacts/17205651058) | 7 | `c33d36c68232404a855ae598b6f72592841cee0f2b99a83a57fb61ded52d2ad1` | 2027-03-18T06:58:51Z |
| N4-R01 | [Evidence 17205456714](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/artifacts/17205456714) | 278 | `1a133b81d74c5208c2c35ccb5d3c7a664fa28914477fd1585161f28815b0d0ab` | 2027-03-18T06:58:51Z |
| R4-R03 | [Evidence 17205613987](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/artifacts/17205613987) | 253 | `98fdcf9fe245e4c9a5c1702e6d58f7c6b83a702d9ea9e59de5f2cc9d13824b9d` | 2027-03-18T07:42:53Z |
| R4-R03 | [Outputs 17205474411](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/artifacts/17205474411) | 7 | `fb3b54c1a24324960be41328c8eca6c4600a6a14551e360114f7735b9e642c03` | 2027-03-18T07:42:53Z |

Все перечисленные артефакты скачаны до истечения срока, проверены внешний SHA-256, CRC и внутренние SHA-256 по всем путям, без пропусков. Число файлов в таблице не включает сам SHA256SUMS.txt. GitHub может потребовать вход для загрузки. В передаче соответствующие материалы находятся в evidence/ЭТАП-ID, распакованными. Оригинальные архивы CI в Git не добавлены. Сборочные каталоги недолговечны. В Outputs хранятся только шесть инвентарей и manifest. Отсутствие Outputs у R4-R01 ожидаемо при ошибке общего результата.

## Изоляция и повторяемость

- Единственная ветка GPU. [Workflow](../../.github/workflows/oi-intel-n150-gpu.yml) реагирует только на gpu-n150/ci/request.json, чтение contents, единая группа concurrency, отмена активного запуска отключена. Проверки CI продолжают собирать свидетельства при неуспехе. WIP и документация не инициируют сборок.
- В [pins.json](../ci/pins.json) закреплены образ, VM, Linux и порт, toolchain и зависимости. OpenIndiana 202610-build amd64, четыре vCPU и 8192 MiB. В N4 host.txt показывает для KVM False до подготовки. Из строки с производителем гипервизора нельзя вывести доступность ускорения. Отдельный Linux-hosted этап и отдельный гость. Никаких действий на ноутбуке.
- GCC 10.5.0 для gate, GCC 14.3.0 для порта, ld 5.11-1.1793, Rust/Cargo 1.97.1 для хоста и стабильных инструментов, nightly rustc e8e4541ff, Cargo eb94155a9 для kernel target. Условия [RUN003](NATIVE_BUILD_ENVIRONMENT.md) сохранены. Гость выполняет setup, install в собственный proto, check, lint, package в локальный IPS. Повторная сверка оригиналов до и после. Следы находятся в guest.log, steps.tsv, hosted.log, versions.txt, пакеты в packages.txt, списки .o, конфигурация и отчёты ELF в соответствующих evidence.
- Для чистого SDK N4 дополнительно доступны журналы gate-bootstrap, gate-setup и gate-uts, gate.env, gate-origin.txt, gate-mode.txt, gate-generated.sha256. Boot-ref относится к диску работающей VM, корневой sdk-proof.json к proto. На ноутбуке не строился SDK. Артефакты не содержат файлов владельца.
- Во всех прогонах должны сохраняться готовность только к статическому анализу, TARGET RUNTIME ABI UNVERIFIED и DRIVER LOAD NOT TESTED. Запрещено использовать сообщения PASS в качестве разрешения на установку.

## Отказы, исправления и положительные контроли

| Событие | Причина, исправление и проверка |
|---|---|
| Локальный LeakSanitizer | В scratch получена fatal error среды LSan, подсказка про ptrace не устанавливает первопричину. GCC -O2 и UBSan выполнены локально. Полный ASan/UBSan с detect_leaks=1 проверен на Linux runner. Отключения санитайзеров для получения PASS не было |
| R4-R01 | Нативный гость и ELF прошли. Тайм-аут после 15 мин на hosted, код незавершённого Cargo отсутствует. См. [журнал](../evidence/run004/R4-R01-hosted.log) и [анализ](RUN004-WITHDRAW.md). Шаг seal зафиксировал FAIL. Изменён запуск независимых случаев libtest и добавлен отдельный эксперимент в [3fdad160](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/3fdad16047fac5b2388987b1298c9964f1bd79b6) |
| R4-R02 | 190 исходных тестов пройдено, измерение на отдельной копии и 3 повтора по 2/2 пройдены. Удержана реальная конкуренция восьми читателей. Нельзя считать исправленной задержку в рабочем исходнике. [Итог](../evidence/run004/R4-R02.json) |
| Граничные модели | [Неудачные контроли и устранение](RUN004-MEMORY.md). Раннее число условий C 4 608 869. После переноса граничных проверок в общий набор 4 608 877 |
| N4-R01 | [Статический результат](../evidence/run004/N4-R01.json) с 16 проверками памяти в госте и всей обновлённой C-матрицей. Проверена [идентичность модулей A1](../evidence/run004/compare-A1-N4.json). Наблюдалось несоответствие v1 из-за нулевого заполнения unix. Заголовки и режимы сравниваются в [отчёте](RUN004-TARGET-ABI.md) |
| Дополнительные пробелы v1 | Общий запрос pkg вернул 3 и потерял частичный вывод. Два индекса .data в unix дали один ключ. Первоначальный сценарий оставлен неизменным для проверки версии и воспроизведения. Разделение по индексам выполняется на доступных оригиналах VM и SDK |

## Итог R4-R03

[Job 154984062715](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/job/154984062715) завершилась с результатом success. Все 12 шагов Actions прошли. Внутренние ведомости содержат 24 гостевые операции и 4 проверки на хосте, все с кодом 0. Время complete в guest.exit — 07:52:05 UTC. Оба артефакта опубликованы к 07:58:26 UTC. Последний коммит с кодом нативной проверки — `c4ef295fc937246e9e8f12561841eb3825ec4e2b`. Повторный запуск не потребовался.

| Проверка | Установленный результат |
|---|---|
| Связь с Actions | Одна попытка. В манифестах совпали SHA запроса, Run ID, этап и номер попытки. В Evidence совпала ветка. Проверены размер ZIP (6 252 855 и 3 247 байт), SHA-256, CRC, точный состав и суммы. Все 6 инвентарей Outputs совпали с inspection.json |
| Регрессия к A0-R06 | [verify_run.py](../run004/verify_run.py) и [его результат](../evidence/run004/R4-R03.json). Совпали SHA всех 1 579 исходных файлов, 7 071 входа SDK, 548 объектов, 13 карт, 33 файлов proto и 6 ELF. У шести модулей совпадают импорты, поставщики, nm и наборы релокаций, различий порядка нет |
| OpenIndiana | 4 608 877 условий в C. Модели памяти 16/16, исходный сборщик 3/3, проверка заполнения CTF 3/3, версия 4/4. [Восстановление unix](RUN004-TARGET-ABI.md) проверено сравнением с ctfdump |
| Linux | Повтор C с ASan, UBSan и detect_leaks=1. Исходные тесты Rust 181 + 2 + 1 + 6 = 190. [Отдельный замер](../evidence/run004/R4-R03-drain.log) и три повтора прошли. Риск длительного ожидания в неизменённом порте остаётся |
| Локальная проверка после CI | [51 тест Python, 5 проверок CI и 2 прогона C](../evidence/run004/final-local.log). В тесте test_missing_and_failed_vm намеренно отсутствует гость. Ожидаемые FAIL и MISSING в его выводе подтверждают отказ выдачи. Реальный неудачный R4-R01 также отклонён verify_run.py по status |
| Состав передачи | 11 исходных архивов из 6 запусков, включая обе базы RUN003. Проверены 1 537 записей внутренних ведомостей и 30 выходных инвентарей. В ZIP находятся распакованные файлы с отдельными ведомостями в каждом каталоге. Версия [сценария упаковки](../tools/handoff004.py) и автономной сверки — `6f24c892be278e3bc2baea2f9c837fdda39b3e6f` |

В конце job GitHub предупредил о принудительном использовании Node.js 24 для закреплённых checkout и upload-artifact с целью Node.js 20. Оба действия успешны. Обновление зависимостей workflow не входит в эту передачу. Состояние исполнения и разрешение на оборудование остаются отдельными решениями.
