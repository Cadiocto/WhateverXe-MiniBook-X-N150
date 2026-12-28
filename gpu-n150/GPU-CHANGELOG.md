## GPU-RUN012 · TL13 · 2026-12-28T23:52:37+05:00 · Восстановление с 6a88593 и исправление GU Misc на частном headless

После перезапуска среды получены и заново проверены Git от 51811de7, комплект 49/49, все 27 коммитов TL13, входы A0/A1 и Gate. Перерыв между публикациями включал недоступность среды и восстановление несохранённого черновика службы. В Paired headless при private_epoch не включаем GSE без обработчика. Проверены реальные функции и неизменность трёх остальных вариантов. Перепроверены 365 записей PCI, GuC, Iris, BAR4, протокол tl13/evidence/irq.txt. Деревья 12425df17cd4a150ee5fc6109cf153d49f87906b и caf135f4630329f9213e69c2fd84f6e9c138a758. OI №12 https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52351992402 Paired SUCCESS, ZIP 18076437872 и 18076398641 скачаны, SHA совпали. Stock выполняется. Дальше tl13/platform/check.sh и привязка DDI worker к проверке вызовов. HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T23:35:46+05:00 · Paired распознаёт ADL-N до guard, STOP отслеживает одну очередь GuC

После 36bb43e исправлен момент заполнения platform_mask, 365 строк PCI, 15 восстановленных отказов, 46D4 распознан, Gen12 остаётся закрыт. В обоих деревьях закрыты 52 ложных локальных успеха STOP при изменении CT, прошивки и IRQ. Повторены 16 компиляций драйвера, контрольные проверки и Iris 2/9 BO. Команды tl13/gen12 и tl13/halt, протокол tl13/evidence/adln.txt. A0 19392130ee5edc193d8d356df0d334296a28cd89 и A1 b6f34547bd1a0027c4619dcc906f7b89e243d451. Нативная №12 52351992402 ещё на предыдущем составе, следующая после завершения. Следующий шаг — очередь службы vgatext и повторная проверка изменённых профилей. HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T23:29:25+05:00 · Linux №22 проверен, состав headless и display разделён

Исходники a152971, запрос 111da927. https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52356723267 SUCCESS. ZIP 18077370193 SHA-256 ab12c02e3767e4b6029e83f846d897b1c05d27c719e702621e26d58dc06e80dd. Проверены входы и ведомости №20–22. Исправлена проверка ожидаемого состава по данным nm и конфигурации display. Изменился только paired headless i915_gem_execbuffer.o в A0 и A1, stock без изменений. Подробно tl13/evidence/linux.txt. OI №12 52351992402 ещё выполняется, после завершения нужна новая пара на составе с BAR4 и сравнением Iris. HOLD, оборудование не запускалось.

## GPU-RUN012 · TL13 · 2026-12-28T23:19:22+05:00 · Драйвер сверяет программу, дескрипторы и активные байты CHECK-3

На базе ed28f47 добавлена проверка ядра i915n_iris.inc до отправки и при захвате. При наличии синхронизированного владельцем Iris проверяются 1072 байта по фактическим диапазонам VMA, адрес BTI0, код SIMD8 и обе служебные записи. Эталон из оригинала №6. Код с иным размещением требует отдельной проверки. См. tl13/iris/README-RU.md. В A0 и A1 одинаково отклонены 8576 однобитных изменений, пройдены 34 новых и 19 прежних сценариев, контрольные тесты GT и 16 компиляций C двух изменяемых единиц. A0 8a47aa03d0ce6102b9fe4e811b2fa24321274efa, A1 a3cc47d8a0e2558406dda750038e354b46693dbf.
Далее Linux на новых входах. Нативный №12 52351992402 Paired ещё собирается на составе до изменений BAR и программы. Не повторять до завершения и проверки. Нужен новый согласованный запуск после него. ВМ возврата №18 PASS, но для физического исполнения остаются ENODEV, доверенная служба сеанса, независимые аппаратные подтверждения и проверка на машине. HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T23:14:59+05:00 · Восемь возвратов OVMF, проверка Iris и исправление PCI-свойств Chuwi

[OVMF №18](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52354483644) 386e547c, 18074228364, SHA-256 650bb08b7e14e766bf73533c626aa710d12b41b1566d0bd2b20de9473d6b6569. Восемь фаз, три прерывания, общие VARS, неизменная основа, 174 изменения отклонены. Физический возврат не проверен. [Iris №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52354138282) 18075511080 SHA-256 7119fb588c49a128b8130c64b55d2ce5cc7d2eec1c3c09a0a06e81686ae95176. Выгружены дескрипторы и программа Mesa SIMD8. BTI 0, RAW 4096, смещение 2044, XOR и запись. Далее проверка на реальных байтах. TL13 media устраняет приём коротких экспортов, пройдены модели VA и CPU для четырёх кодеков.
По сохранённому PCI обнаружены ещё два независимых отказа. Исправлены vgatext и Gate для BAR4 и трёх декодирований VGA. См. tl13/evidence/bars.txt, два варианта по 1408 проверок битов, 2250 искажений PTE. Дерево Gate 78b944f40adf0e2e0d1cbd4f3ab0672591ef2504. OpenIndiana №12 52351992402 ещё работает на предыдущем Gate. Не дублировать. После обеих проверок №12 понадобится следующий изолированный запрос для нового состава. Защита Gen12 сохранена. HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T23:06:48+05:00 · Второе ядро на неизменном диске, окно наблюдения консоли

На d1f3ec5e [OVMF №17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52352865543) архив 18072534670 SHA-256 63c6bbb6be578fdc6e868205c07b4d2f381746ce9c23ad6844713cabc183b8d1. return-0 теперь видит ОС, загрузчик, ядро и ровно один PS1. Второй снимок через 490 мс не подтвердил приглашение. К концу ожидания нижняя полоса 14×28. См. tl13/return/return-17.json. Убраны паузы между наблюдениями, выдержка считается от первого снимка с прежним минимумом 450 мс. Локально 20 случаев времени, 21 проверка загрузки, три проверки баннера и 118 мутаций. Исправлен устаревший критерий test_actual для неизменяемого диска. Следующий шаг — повтор на изменённом коде. Ввод в ВМ исключён. [Iris №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52354138282) ee05dfeb и OpenIndiana №12 52351992402 в работе, не повторять. HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T23:04:49+05:00 · Дескриптор и косвенные ресурсы Iris Gen12

База 352a3b9ff505efeb3c9ea78a36c5cc3a76a8cc34. Добавлено чтение только синтетических ресурсов без WRITE внутри одноразового CPU shim, с разбором фиксированного пакета №5, адресов кода, таблицы и формата RAW. Mesa b69adc2a использует сдвиг 3 для смещения таблицы на Gen12. tl13/iris/test_indirect.py с объединённой записью new от replay.py проверил одну синтетическую цепочку и семь отказов. Проверены синтаксис C с libdrm и bash. Следующий шаг — отдельный запрос Iris, проверка фактических полей, дизассемблирования и совпадения с №5. Это не реализация доверенного владельца устройства. Остальные активные проверки 52351992402 и 52352865543, не повторять. HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T23:02:42+05:00 · Девять BO через обе проверки драйвера, сверка Linux №20 и №21

После d1f3ec5efb354d32c4a094e45205ddba9e706bab для A0 и A1 одинаково пройдены 28 новых и 19 контрольных сценариев под ASan и UBSan. Команды и границы доказательства в tl13/iris/README-RU.md. При фиксированной модели шейдера оригинальный запрос №4 даёт EIO, исправленный №5 проходит capture и preemit. Без модели при отсутствии доказательства шейдера стенд отвечает ENODATA. Новые проверки tl13/linux/README-RU.md воспроизвели входы, карты и 2212 записей об объектах каждого запуска, 16 изменений отклонены. DDI по манифесту. Готова дополнительная проверка вызовов tl13/native/audit.py.
Контроль gh run view 52351992402 (OpenIndiana №12, Paired выполняется, Stock ждёт) и gh run view 52352865543 (возврат №17). После загрузки архивов применить tl12/recheck.sh с review-head 8b8f32f6ee4f0773d001df3375fd4926fb5e7f10. Далее нужны косвенные данные программы Iris. Gen12 и физическая установка HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T22:55:19+05:00 · Нативная сборка №12 запущена, изоляция диска возврата

На коде 7f59ecaa47c613f095b983968fc77a062311300a прошла [Linux №21](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52348776825) cd47b816, archive 18073236352 SHA-256 c523fa5a584b961d47d8834d1364bed3e010f740dc2e1ac15b1a88eea52d62f9. [Linux №20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52343747086) также SUCCESS. [Нативная OpenIndiana №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52351992402) 0f85fdef00a72b8f4a5f955cf08113f7d559b657, родитель e7c8537c, попытка 1. Paired 161921743348 готовит ВМ, Stock 161921742662 в очереди. Контроль gh run view 52351992402. Не дублировать. По завершении нужны 4 архива одной попытки и tl12/recheck.sh с фиксированным review-head. Последний принятый нативный результат №11, последняя ошибка №10. Между активными сессиями прерывалась публикация контрольной точки, изменения восстановлены по индексу Git. Ничего на Chuwi не выполнялось.
[OVMF №16](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52348797442) 18072027807, см. tl13/return/return-16.json. На return-0 растровая проверка подтверждает PS1, признака ядра нет. Вводится отдельный опыт с неизменяемым штатным носителем и общими VARS. Локально QEMU TCG проверена цепочка дисков, cold/early/cold. python3 -IB gpu-n150/run012/tl13/return/test_persistent.py отклоняет 118 изменений. Не заявлять результат для повторно используемого записываемого тома и физического возврата.

## GPU-RUN012 · TL13 · 2026-12-28T22:09:59+05:00 · Удержание VMA, повторная проверка GT, третья роль Iris

На ecd1fafd7412083215d9d4d1b1c4f9369fddd09a вызван [Linux №20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52343747086) 28892883. Затем воспроизведено отсутствие собственного pin у PIN_VALIDATE. Применён tl13/vm/pins.diff через tl11/stage.py с полным обратным применением. После проверки адресов берётся собственное удержание до выхода из eb_submit, при отказе откатывается уже набранная часть. Из gpu-n150/run012 выполнить bash tl13/vm/check.sh "$PAIR/A0" и повторить для A1. 405 проверок на вариант. Прежняя остановка пропускала 27 поздних изменений. Повтор проверки GT, MIA, очередей, IRQ после GGTT и контроль после PM выявили 27/27. См. tl13/evidence/{kernel-gt,pins}.txt. A0 4ff3fccef4e012d01979fb55e8a78f096637096a, A1 ac67e304c8a99ea649238723d3444cd13ed61920. Тесты стендовые. На Chuwi остаются запрет Gen12 и HOLD.
[Iris №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52342118296) 18070500841. Сравнение с №4 показало единственное изменение байта 164 записи с 0xd8 на 0xdc. WRITE на workaround_bo, смещение 128, цель и fine-fence отдельно. Все четыре командных пакета идентичны. [Возврат №15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52342096132) 18068969410 снова без подтверждения ядра return-0. Добавлена проверка шрифтов c893, 147 испытаний. Локально повторены сверка двух CSV Present №7, 19 отказов и 32 серии DRI3 с ASan и UBSan. Далее повтор OVMF, Linux для новых деревьев и согласованная нативная сборка.

## GPU-RUN012 · TL13 · 2026-12-28T21:58:54+05:00 · Дополнительные привязки i915 до выдачи задания

В tl11/kernel/i915n_check3.h, i915n_exec.inc и i915n_guard.inc добавлена повторная сверка GEM, резервирования, таблицы страниц, ресурса VMA и двух отдельных адресов служебных записей по данным доверенной проверки. Не меняет публичный ioctl или запрет Gen12. tl12/iris/release.diff сбрасывает временные ссылки перед put. После расширения структуры первый повтор регрессии не собрал consumed.c. Синхронизированы три стенда. Из gpu-n150/run012 выполнить bash tl13/platform/regress.sh "$PAIR" и bash tl12/iris/check.sh "$PAIR/A0", повторить для A1. На новых деревьях A0 928a273073de838fc97f9113a8255e680c2ed63d и A1 1d5ec51bbd7829cc892fa76b327443a4686d1d9f пройдены привязки, старые 19 случаев и повторные проверки ядра. Новое полное прохождение девяти BO проверяется отдельно.
Предыдущая публикация d63b46f6545aa28344ffb495c7852371f1467057. Активны [Iris №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52342118296) 5255b7ab и [OVMF №15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52342096132) 57869b51. Следом tl11/linux/request.txt, затем проверка отдельного нативного запроса. Установка и испытания на Chuwi HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T21:56:51+05:00 · Учёт записи в workaround_bo и повтор OVMF

Коммит отзыва допуска 5f08761fab5036081d25abb3abd532ec33b216d1. В пакете CPU Iris №4 команды на байтах 64, 200, 404 и 452 задают немедленную запись по смещению 128 в BO №1, который отсутствует в списке WRITE. В Mesa iris_batch.c workaround_bo намеренно учитывается отдельно. Частный патч tl11/first/mesa-26.2.7.diff теперь отражает фактический доступ в списке CHECK-3. Наблюдатель проверяет три разных роли через ссылки Mesa. Запланирован повтор tl12/iris/request.txt, затем проверка декодирования по двум проходам.
В [OVMF №14](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52340533689) 18068773318 на return-0 за 125 секунд не распознан баннер ядра. Загрузка до входа не считается доказательством всех стадий. Сокращён период наблюдения, добавлена отдельная очередь OCR. Из gpu-n150/run012 выполнить python3 -IB tl13/return/test_banner.py. Три сценария и ещё 21 контроль лаборатории, 6 проверок инвентаризации пройдены. Далее повтор tl11/recovery/lab/request.txt. Доступ на ноутбуке закрыт.

## GPU-RUN012 · TL13 · 2026-12-28T21:55:17+05:00 · Отзыв допуска CHECK-3 при зависании обработчика

На 0cff44dd DISCONNECT оставлял gate=1, live=1. В tl12/stop/route.diff и tl12/owner/owner.diff отключение и таймер закрывают выдачу через атомарный переход без ожидания потока посетителя. На повторе gate=3, live=0, ресурсы HELD. Из gpu-n150/run012 выполнить bash tl13/platform/check.sh и bash tl13/platform/channel.sh. 1024 гонки, 20 сценариев канала между процессами, 2250 изменённых PTE и вызовы консоли 10/0 проверены на Linux. Физических IDLE и DRAIN нет. Пересчитаны и проверены деревья tl11/trees.txt.
[Marco №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52340558274) 56035fad, artifact 18067814760. Обе серии 300/300 на Xvfb сверены из архива, tl13/evidence/present7.json. [Iris №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52340382381) artifact 18069177471 прошёл. В двух проходах 768 байт совпали, SHA-256 b084f3193824cbe9c894f10c660c336795b3df3417dbd5d943120a54ea8e978b. [OVMF №14](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52340533689) 5aaf5cbd, job 161882434423 в проверке. Исходники этих двух проверок рабочего стола и возврата 29aa7442a6508e5f2be35a63249b979bb660be07. Далее проверить все BO и отдельный адрес fine-fence до выдачи, затем нативные профили. Chuwi HOLD.
№14 завершилась ошибкой при поиске признака ядра return-0. Найдены четыре адресованные workaround_bo операции PIPE_CONTROL при отсутствии WRITE. Требуется контроль частного пути Mesa.

## GPU-RUN012 · TL13 · 2026-12-28T21:47:56+05:00 · Отдельные проверки возврата и Present

Исходник Iris 0afc192fe0d82994d478227af445a97c5c921e34. Начат [CPU Iris №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52340382381) на f7f67ee0b9e952c92cbdf367061c1183995a5509, attempt 1. Далее получить артефакт и сверить запись. Для OVMF добавлена проверка с общими VARS и раздельными носителями в tl13/return. В tl11/marco и tl13/graphics добавлена сверка двух очередей Present при воспроизведении. Локальные команды из gpu-n150/run012 — python3 -IB tl13/graphics/test_join.py и python3 -IB tl13/return/test_persistent.py. Следом отдельные запросы return-lab и Marco. ВМ, физический возврат и GPU проверяются раздельно, Chuwi HOLD.

## GPU-RUN012 · TL13 · 2026-12-28T21:46:23+05:00 · Mesa Iris, первый отказ в контрольном стенде

База 0cff44dd5417b5db204baf72d851c1b9639bab96, дерево f02dff5d2cff056ec829162086ae94d41a34c688. TL и владелец разрешили разработку TL13 и изолированные сборки. Из ZIP проверено 49/49, восстановлены 39 коммитов и сверены оба AGENTS и четыре журнала. GitHub на старте без новой сборки после №11. Локально пройдены quick.sh, check-return.sh, check_present.py. Диагностика gpu-n150/run012/tl13/evidence/baseline.txt показывает 2 BO и 64 байта против 9 и 768. В tl11/first/followup/record.h полный список доходит до inspect_ranges и принудительного -EOPNOTSUPP. Содержимого пакета в №3 нет. Для проверки включён ограниченный съём пакета CPU shim с отдельной fine-fence и сверкой деревьев. Далее отдельный запрос tl12/iris/request.txt, проверка A0/A1 и обработка зависимых ресурсов. Аппаратное исполнение, установка, Gen12 и независимый возврат HOLD.

## GPU-RUN012 · TL12 → TL13 · 2026-12-28T21:34:27+05:00 · Приёмка тимлида №11 · Paired и Stock PASS · первый тест HOLD

Тимлид восстановил состояние после 17057c57. [OpenIndiana №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965) прошла целиком, Paired 161766076490 и Stock 161766076965. На Linux сверены четыре ZIP, повторена проверка двух профилей, клиентов и 40 ELF. [Решение и состояние](run012/tl13/02-STATE-RU.md), [оригиналы и суммы](run012/tl13/evidence/run11.json). Статика принята. Физическое испытание, установка и RUN013 остаются на HOLD. Новый запрос CI не отправлялся.

[Задание TL13](run012/tl13/01-AGENT-RU.md) в рамках RUN012. Начать с `python3 -IB gpu-n150/run012/tl13/coverage.py` из корня Git и воспроизводящего теста. Стенд использует 2 объекта и 64 байта, Mesa на CPU дала 9 объектов и 768 байт. В параллельной работе нужны поддержка Gen12, владелец, IDLE и DRAIN, ответ в исходное открытие, независимый возврат и графический стек. Не повторять №11 без изменения входов.

Добавлены независимые проверки нативного архива №11, формы запроса Iris и метрик Present. Патчи драйвера, системные компоненты и файлы запросов CI не менялись.

## GPU-RUN012 · TL12 · 2026-12-28T19:46:23+05:00 · Paired №11 PASS · устранение ошибки DDI подтверждено нативными объектами

На [d95889f5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/d95889f5dbb63419363d461a96750e6948e04fa0) проверен [Paired №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965/job/161766076490). [Архивы](run012/tl12/evidence/paired-11.txt) 18057924002 и 18057869028 приняты для одного профиля. В lkpi_npe_receipt_v1 обе релокации теперь указывают на bcmp. Сверены 20 исходников клиента, 16+14 испытаний в VM, по 1842 импорта модулей и 12 общих структур DDI для A0 и A1. В ELF консоли подтверждены 8 вызовов. По одному вызову сохранения результата в каждой паре headless (объект и модуль), ни одного в display. Дальше [Stock №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965/job/161766076965), затем статическая приёмка всех четырёх архивов 52306499965/1 с фиксированным review-head d95889f5. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T18:38:04+05:00 · Новая изолированная OpenIndiana №11 после исправления DDI

Запущена [№11, попытка 1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965) на [f7736daf](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/f7736daf4cb38e95ff26b3ae130e4a4591bbbb12), родитель [67fbeadb](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/67fbeadb7e1d05df6aef5de75ee737006966f1e4). [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965/job/161766076490) выполняется, [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965/job/161766076965) в очереди. Исправленные деревья A0 51002348 и A1 9e056a23. Предыдущая попытка завершена. Далее проверить первые архивы через check-profile и после успеха обоих заданий выполнить [полную перекрёстную проверку](run012/tl12/recheck.sh). При отказе исследовать исходные журналы. Аппаратное исполнение на Chuwi и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T18:37:13+05:00 · Проверен Stock №10, завершён разбор попытки

На [6cda6a5d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6cda6a5dd87e23d46475325f7e8908f0793f5a68) завершены проверки [Stock №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512290). В [архивах 18055680214 и 18053749427](run012/tl12/evidence/stock-10.txt) подтверждены сборка Stock и статическая проверка клиента. Попытка 52291378633/1 завершилась ошибкой Paired при линковке LinuxKPI. Исправление 6131e98e проверено локально и в Linux №19. Следующий шаг — нативная проверка изменённых A0 и A1 в обоих профилях одной новой попытки, без заимствований из №10. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T17:54:29+05:00 · Linux №19 и повтор 6131e98e · проверены все 28 наборов импортов

На [fe4133df](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/fe4133dfc7bce9c1cbf1257ed0759548d0b42385) [Linux №19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52298343176/job/161738682728) прошёл. В [архиве 18050792801](run012/tl12/evidence/linux-19.txt) сверены 3376 входов и 2212 записей об объектах. Сопоставлены [все 28 групп](run012/tl12/evidence/abi-delta.txt) с №17. Единственное новое имя импорта lkpi_npe_snapshot_v1 относится к обоим Paired headless и обеспечивается LinuxKPI. На [6131e98e](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6131e98efdb87ef33e4b1f4675405343ff5e5dc3) [полная локальная проверка](run012/tl12/evidence/linux-6131e98e.txt) успешна, совпали протоколы 41 проверки владельца, 19 вариантов GEM и поставщиков консоли. Ждём окончания Stock №10, после проверки его результатов нужен один новый нативный запрос. Аппаратное исполнение и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T17:48:14+05:00 · Paired №10 · SDK и DRM Core прошли, устранён импорт memcmp в LinuxKPI

На [175b98e2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/175b98e2e381fba7c37125dfb81fda39eb6dce28) [Paired №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512789) прошёл клиент, UTS, ABI и сборку DRM Core. В нативном vgatext подтверждены восемь вызовов. [Первая ошибка](run012/tl12/evidence/paired-10.txt) A0-linuxkpi-all — неразрешённый импорт memcmp. Найдены две релокации в lkpi_npe_receipt_v1. Вариант ядра использует bcmp из штатной DDI. [Проверены](run012/tl12/stop/compare_import.sh) A0 и A1, остальные 83 импорта совпали, обе матрицы по 14 сценариев прошли. Исправлена проверка импортов Linux, прежний результат №18 закономерно отвергается по новому критерию. Деревья 51002348 и 9e056a23 подготовлены, оба профиля прошли native/prepare.

Далее повторить полную проверку Linux и отдельно проверить [Stock №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512290). Нативный повтор только после окончания текущей попытки. Физический запуск и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T17:06:53+05:00 · Повторная нативная проверка №10 после исправления vgatext

На [175b98e2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/175b98e2e381fba7c37125dfb81fda39eb6dce28) с родителем [353f95d9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/353f95d9eae17899eebb2f351f134cc16a948af1) запущена [сборка 52291378633/1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633). [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512789) выполняется, [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512290) в очереди. Законченная №9 проверена до запроса. В Stock №9 отсутствуют приватные вызовы в vgatext и восьми проверенных ELF. Дальше проверить обе пары артефактов только №10 через [recheck.sh](run012/tl12/recheck.sh). При отказе разобрать первую ошибку по исходным логам. [Сводка](run012/tl12/MASTER-SNAPSHOT-RU.md) обновлена. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T17:05:49+05:00 · Stock №9 проверен отдельно, исправленные входы готовы для следующей пары

На [295caca8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/295caca81cd3e7843acfcacd689a408afbf3d3e3) проверен [Stock №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668105487). [Артефакты](run012/tl12/evidence/stock-9.txt) 18047044052 и 18049235173 прошли проверку отдельного профиля. Нативный клиент совпал с [Paired №9](run012/tl12/evidence/paired-9.txt). Вся попытка 52277154308/1 завершилась неудачно из-за Smatch. Для повторной квалификации нужен новый отдельный запуск с [d36e65e0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/d36e65e089fbd29e442a769507e72f34d7c6ff1d). Результат Stock №9 не переносится в следующую сборку. Затем проверить четыре архива одной новой попытки. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T16:09:03+05:00 · Кандидат d36e65e0 после Smatch · полная проверка Linux и MASTER SNAPSHOT

На [d36e65e0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/d36e65e089fbd29e442a769507e72f34d7c6ff1d) повторён [полный изолированный прогон](run012/tl12/evidence/linux-d36e65e0.txt) с чистого checkout. Результаты всех выбранных групп совпали с №9. В собранном на Linux vgatext восемь проверяемых вызовов для Paired, ноль для Stock. Обновлена [сводка по 16 пунктам](run012/tl12/MASTER-SNAPSHOT-RU.md). В момент записи [Stock №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668105487) выполняется, повторное задание не запущено. Дальше закончить разбор Stock, проверить статус всей №9, запустить отдельную нативную квалификацию исправленных входов. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T16:04:20+05:00 · Paired №9 · клиент прошёл, исправлены пять отказов Smatch в vgatext

На [34a8ec70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/34a8ec70f7b1d72d6e7a88fd867ace3d4aaeef7f) [Paired №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668104886) дошёл до shared-target-sdk. [Архивы](run012/tl12/evidence/paired-9.txt) 18044096585 и 18044197318 проверены. Клиент прошёл, 16+14, DSO d63d48b0…, без встроенного пути. Первая ошибка — Smatch illumos_kernel не распознал __atomic_load_n и __atomic_store_n в vgatext. Модули в этом профиле не собраны.

Сохранён [переход на атомарные операции Gate с барьерами](run012/tl12/owner/owner.diff). Собран Smatch из c893, [повтор](run012/tl12/evidence/smatch.txt) показал 5 ошибок до изменения и 0 после. Подготовка обоих профилей, 41 проверка на каждое дерево, 2250 подмен PTE и 77/31 импортов прошли. Верификатор не ослаблялся. Далее завершить проверку [Stock №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668105487), по окончании №9 запустить одну новую пару с исправлением. Установка, физический запуск и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:57:13+05:00 · Подтверждена роль второй записываемой страницы Iris в программной модели

На [0e2208c3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/0e2208c3b89335682d10061e4c35a77326d803ee) проверено восстановление Git из приращения от 51811de7, SHA и дерево совпали. [Изолированное наблюдение №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52279534690/job/161676094781) на b9aa7744 завершилось успешно. [Архив 18043267034](run012/tl12/evidence/iris-3.json) принят. Снимок EXECBUFFER2 до и после наблюдения совпадает побайтно с №2. [Назначение объекта 8](run012/tl12/iris/RESOURCES-RU.md) подтверждено ссылками fine-fence. Объект 3 относится к данным. Выявлены все 15 пропусков в изменённых протоколах. Эти сведения не подтверждают фактических записей GPU. Далее дождаться Paired №9, проверить его пару evidence/native, затем проверить Stock и обе конфигурации вместе. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:53:17+05:00 · Регрессия Linux на входах №9 и команды независимого воспроизведения

На [b9aa7744](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b9aa7744332c67367f441bda19250ee266c7aaf9) выполняется [отдельное наблюдение Mesa №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52279534690/job/161676094781) с обязательным побайтным сравнением записи до и после. На [чистой копии запроса №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/34a8ec70f7b1d72d6e7a88fd867ace3d4aaeef7f) [полная проверка Linux](run012/tl12/evidence/linux-full9.txt) прошла. На обоих деревьях повторены 41 случай владельца, 19 вариантов GEM, 14 проверок доставки и сравнение с №7. Подтверждены 2250 подмен PTE. Локальный клиент 16+14, проверка имён зависимостей и отказ со встроенным путём прошли.

Сохранены [команды повторения](run012/tl12/REPLAY-RU.md) и [проверка нативной пары](run012/tl12/recheck.sh), локально повторены 32 теста инструментов. Следующий шаг — сверить оригиналы нативной №9 и результат наблюдателя Iris. Никаких действий на ноутбуке, RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:50:32+05:00 · Измерен набор объектов Iris в тесте Mesa

На [06345677](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/06345677bfe827762af9de374ad3a74cde1bf021) проверен архив 18042013532 [Iris №2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52278269259), контрольная сумма записи совпала с №1. [Измерено](run012/tl12/evidence/iris-2.json) 725 страниц, девять объектов. Помимо 12 КиБ данных, WRITE запрошен ещё для одной страницы. Для различения объектов собрана дополнительная проверка ссылок в отдельной копии Mesa на CPU. Далее сравнить побайтно записи до и после наблюдения и проверить принадлежность второй страницы.

[Сводка ABI](run012/tl12/static_summary.py) проверена на принятой №7 отдельно. Paired №9 выполняется. Для повторного прогона Linux на 34a8ec70 исправлен PATH после отсутствия rustc, используется закреплённый Rust 1.97.0-nightly. Запуск на Chuwi и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:45:39+05:00 · Проверен отказ на 46D4, приняты регрессии Mesa и контрольных протоколов

На [f9ed514a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/f9ed514a85daab891403c8fef3aa7848abf34446) [инвентаризация Iris №2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52278269259/job/161671863465) собирает данные без GPU. Локально повторена [проверка функции n150_iris_check3_v1](run012/tl12/iris/mesa/RESULTS.txt), 27 подмен полей, отдельный syncobj с прежним номером и баланс ссылок. Обе версии shim собраны. [Репетиция №13](run012/tl12/return/return-13-check.txt) прошла обе проверки. При повторе Tesseract отвергнуты курсор и история, [94 изменённых протокола](run012/tl12/return/test_rehearsal.py) отклонены.

В [исходниках A0 и A1](run012/tl12/evidence/guard.txt) воспроизведено решение i915_driver_probe_reserved на 20 значениях поколения. При достижении этой проверки 46D4 получает -ENODEV до i915n_private_prepare. Защита сохранена. Дальше сверить результаты нативной №9 и опись девяти объектов Iris. Запуск на Chuwi и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:42:21+05:00 · OVMF прошёл восемь этапов, частная Mesa сформировала запрос в CPU shim

На [fe5dd77c](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/fe5dd77cbc4bc2453ca75e499d1d8cb7c94b717c) завершена [репетиция №13](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277311165/job/161668628942). Оба рецензента подтвердили [OVMF_STOCK_ONLY](run012/tl12/evidence/return-13-accepted.json), 8/8. [Отчёт](run012/tl12/evidence/return-13.json) содержит пять холодных запусков, включая возврат после остановки до загрузчика, в загрузчике и после старта ядра. Каждая пара снята с живой VM до OCR с промежутком 480–486 мс. Диск не изменился. Кандидата и GPU в VM нет. Доказательств восстановления Chuwi нет.

На [60a8c337](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/60a8c3375cff2d37d0405741bf472a2f0ec61047) принята [сборка Iris №1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52276989479/job/161667573535). [Протокол](run012/tl12/evidence/iris-1.txt) подтверждает сборку Mesa 26.2.7 и один EXECBUFFER2 в CPU shim с 9 объектами, сигналом и 768 байтами. Проверена привязка всех 9 диапазонов на A0 и A1. JOB и выпуск команды отклонены как требуется. Добавлен [разбор размеров и прав всех объектов](run012/tl12/iris/inventory.py), включая отказы по размеру, флагам и пересечению. Пройдены два локальных теста, далее получить отдельный обезличенный перечень из изолированной Mesa. Нативная №9 выполняется. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:36:25+05:00 · Оба отказа №8 воспроизведены. Запущена нативная проверка №9

[Оба профиля №8](run012/tl12/evidence/failure8.txt) завершились с идентичным SHA клиента и отказом RPATH/RUNPATH. Проверены оригинальные четыре архива, первичная ошибка подтверждена отдельно на Paired и Stock. После исправления 4a18e3d0 и окончания №8 запущена [сборка №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308) на [34a8ec70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/34a8ec70f7b1d72d6e7a88fd867ace3d4aaeef7f), [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668104886) и [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668105487). Отдельно выполняется [тест Iris №1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52276989479/job/161667573535) на [60a8c337](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/60a8c3375cff2d37d0405741bf472a2f0ec61047) без GPU.

Для OVMF добавлена съёмка первого PS1 параллельно распознаванию предыдущего кадра. Обязательны два полных растровых совпадения и живая VM, обработка паники сохраняется. Повторены 21 тест лаборатории. Следующий шаг — наблюдение №13 после изменения стратегии съёмки и приёмка архивов №9. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:34:16+05:00 · Репетиция №12 · только SeaBIOS, подготовка отдельной проверки Iris

На [4a18e3d0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/4a18e3d0038f5dd463efc49898d7f5e2b4d824f4) сверена [серия №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52275658667/job/161663142167). Артефакт 18043245360, SHA-256 968781cab1dd2d7915efe246cb080eefe1a4cb4bafebcf5e632da6f9ec9e27be. [Данные](run012/tl12/evidence/return-12.json) подтверждают восемь фаз SeaBIOS, 5 пар консоли. OVMF получил лишь одно подтверждение, 34 пропуска по ширине, штатный диск неизменен. return_review отклонил uefi_path. Далее отделить обнаружение первого кадра от задержки предыдущего распознавания. Физический возврат HOLD.

Подготовлена отдельная проверка привязки приватного Mesa Iris 26.2.7 к клиенту в Linux без GPU. Локально отсутствует полный комплект средств Meson, Ninja и LLVM. Изолированная проверка предназначена для сборки и повторения формата запроса через штатный CPU shim. Она не исполняет команд на Intel и не меняет нативный профиль. Проверен синтаксис сценариев. Далее отдельный запрос и анализ его результата.

## GPU-RUN012 · TL12 · 2026-12-28T15:29:32+05:00 · Исправлена компоновка DSO клиента, отрицательный контроль оставлен

На [4357085d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/4357085dcff5dcca5c757de95a12dbc14bf4895a) воспроизведён отказ на исходном ELF Paired №8 a84f0cd82f98c59f4495da4ba9a91d7b2312e3a4e196a982f2813954c5bc0545. [Разделены GCC и ld](run012/tl12/client/build.sh). В Linux принята чистая DSO, отвергнута копия с тем же встроенным путём. Синтетические проверки 16+14 пройдены. Запрет RPATH/RUNPATH не менялся. Для испытания в OpenIndiana нужен следующий запуск после завершения Stock №8 и разбора его архива.

Проверен [распознаватель с реальным Tesseract](run012/tl12/return/pair-real-ocr.txt), обе правильные пары приняты и все 12 ложных отвергнуты. [Репетиция №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52275658667/job/161663142167) выполняется. Дальше сверить два независимых кадра на каждом холодном старте и все периоды прерывания. Физический запуск HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:27:42+05:00 · Linux №18 принят локально, OpenIndiana №8 остановилась на проверке клиента

На [7383cd0f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/7383cd0f97e8c1b6fdb137cabe2229ea7a5ab1de) запущена [репетиция №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52275658667). Полный прогон в [чистой копии №8](run012/tl12/evidence/linux-full8.txt) успешен. Проверены [описи Linux №18](run012/tl12/evidence/linux-18.txt), 3376 входов и 2212 записей об объектах. На Linux повторены [DRI3 и графика](run012/tl12/desktop/RESULTS.txt), 49 кадров Canvas, 12 кадров 3D с MSAA, 48 кадров четырёх кодеков на CPU. См. [учёт ресурсов](run012/tl12/iris/RESOURCES-RU.md) и [сравнение 14 сценариев](run012/tl12/evidence/stop-comparison.txt).

В [Paired №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274230505/job/161658404421) на 68073691 DSO собрана, ABI 224/240 и 16+14 проверок успешны. Затем client/review.py отклонил RPATH и RUNPATH /usr/gcc/14/lib/amd64. Evidence 18042740247, Native 18041781819, оба SHA-256 сверены. Stock ещё в работе. Далее проверить окончание Stock, разделить компиляцию GCC и линковку DSO системным ld с сохранением строгой проверки. Запускать новый запрос только после завершения №8 и проверки исправления. HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:25:46+05:00 · Два независимых снимка QMP до распознавания

На [a7ee5022](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/a7ee5022fadaecc1cf44a4b92d0cb6f332a8da38) проверена задержка обработки снимков. В №11 один положительный полный кадр в каждом контроле. Два прохода распознавания могли занять всё оставшееся окно. Отделены съёмка и OCR, до разбора первого кадра берётся второй отдельный снимок через 450–3000 мс при подтверждённой работе VM. Не учитываются один курсор, прошлое приглашение, одно наблюдение или история входов. Локально пройдены 20 тестов лаборатории и 4 проверки протокола. Далее изолированное наблюдение №12 без драйвера, GPU, ввода и сети. До его приёмки независимый возврат HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:22:42+05:00 · Кандидат №8 в OpenIndiana и полный путь отмены от владельца

На [36f1feb3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/36f1feb315e8962e770bbff05bc40b7f2e9d896a) подготовлен нативный клиент. Запущены [Linux №18](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274100512/job/161657969459) на [bd9dc270](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/bd9dc270d4664506265665306f76bd07439753b9) и [OpenIndiana №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274230505) на [68073691](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/68073691930c0f694ef62f1b8da4a0d74c92038b), [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274230505/job/161658404421) и [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274230505/job/161658404044) последовательно. Полный локальный прогон прошёл. В отдельной чистой копии №8 идёт контрольное воспроизведение. По [77 импортов Paired и 31 Stock](run012/tl12/evidence/console-link.txt) сверены предварительно на Linux с провайдерами №7.

Добавлены [три соединённых испытания](run012/tl12/owner/README-RU.md) через общий канал консоли и LinuxKPI. По 41 проверке A0 и A1. Пройдены 6 старых и 2 новых теста [статических мест вызова](run012/tl12/qualify.py). Нативные архивы пока не проверены. [Репетиция №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52273564700/job/161656209270), артефакт 18041772422, SHA-256 3e7cd462a709668b24f38b35fb4ee067c921e0b34307b94bea7b2c66659403ad, [отказ](run012/tl12/evidence/return-11.json). В обоих контролях лишь один подтверждённый кадр. Все 69 пропусков относятся к ширине. Далее проверить задержку OCR до второго снимка и результаты CI. Физический запуск HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:16:04+05:00 · Клиент CHECK-3 для изолированной OpenIndiana и контроль снятия драйвера

На [557fd55d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/557fd55d08fa4ba1ee7128d1133ced5f2dd61e9d) добавлена [сборка клиента](run012/tl12/client/README-RU.md) в обоих гостях. Локально пройдены Linux ELF, 16 синтетических сценариев, 14 проверок ответа, отказ без частного контекста и GCC 14 с заголовками c893 и Mesa 21.3.9. Проверка 12 объектов A0/A1 обоих профилей и [частичная проверка импорта](run012/tl12/evidence/partial-link.txt) пройдены. Гостевая сборка и совместимость ноутбука пока не проверены.

Полный локальный прогон остановился в старой выборке poststop из-за отсутствия новой функции i915n_snapshot_stop. Теперь выборка включает её и явно моделирует отсутствие подписчика. Повторено по 72 отрицательных сценария для каждого дерева. Дальше завершить полный прогон и квалификацию нового кандидата. Физический запуск HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:14:14+05:00 · Однократная выдача отмены и проверка владельца A0/A1

На [65583b46](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/65583b4614c45bec2488269a576f0b51ad5676fa) начата [репетиция №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52273564700). На Linux прошли [две серии A0/A1](run012/tl12/evidence/owner-linux.txt) по 85 проверок и 38 дополнительных сценариев vgatext на дерево. Для отмены через BEGIN, EBUSY и удаление получен один ответ с тем же поколением, повтор отклонён. Изменение поколения отклонено, при GT timeout и потере TLB сохраняется HELD. Все 3072 слова в отмене неизменны. Пройдено [14 проверок доставки](run012/tl12/evidence/stop-linux.txt), включая 128 повторов с двумя читателями. Исправлен результат гонки для уже выданного ответа.

Проверены [19 сценариев Iris](run012/tl12/evidence/iris-linux.txt) на каждом дереве до и после. В контрольном случае при пяти возвратах больше нет заимствованных ссылок, отмена при недостоверном завершении ничего не освобождает. Реальные функции клиента, ioctl и учёта, модель платформы и исполнения. В отдельной серии vgatext моделируются также таймер и выдача. До аппаратного допуска нужны доверенная служба с независимым транспортом, фактическое подтверждение домена, памяти, наблюдения RCS и возврата. Далее завершить локальный прогон, проверить нативный клиент и оба профиля. HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:12:58+05:00 · Контроль №10 · остановка подтверждения консоли, причина пропусков

На [2a9e7dca](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2a9e7dca2c9dcb6b8f41f4c96b2f5e3e4064ee8a) [репетиция №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52271012157/job/161647759736) завершилась отказом. [Протокол](run012/tl12/evidence/return-10.json) из артефакта 18041760184, SHA-256 8790c6fd13908b88db1883944eaae207c98550bf5cad8044fa004eb3f8f16f0d. QMP running, OVMF 125,05 с, одно полное приглашение, 20 пропусков по ширине, последняя полоса 14×28. Основной контроль SeaBIOS успешен, ещё 62 пропуска в трёх возвратах. Все 82 причины учтены. Исходный диск неизменен. Гипотеза о №9 остаётся гипотезой.

Добавлен более частый пассивный опрос в переходном интервале и проверка QMP уже при первом полном кадре. По-прежнему нужны два независимых подтверждения. Пройдены 19 тестов, отдельная проверка не принимает узкую полосу за приглашение. Далее отдельный запрос №11 на штатном образе без драйвера, сети и GPU. Физический запуск и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:05:56+05:00 · WIP · передача STOP через LinuxKPI и отзыв ссылок Iris

На [2a9e7dca](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2a9e7dca2c9dcb6b8f41f4c96b2f5e3e4064ee8a) запущена [контрольная VM №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52271012157/job/161647759736), пока без результата. В RAM проверены [EFI/ZFS](run012/tl12/return/efi-zfs-ram.txt) и три теста валидатора. Независимый возврат остаётся HOLD.

Добавлены [одноразовый ответ](run012/tl12/stop/receipt.h), [сохранение в remove](run012/tl12/stop/route.diff) и [сброс заимствованных ссылок](run012/tl12/iris/release.diff). Исправлено объявление структуры stage до прототипа LinuxKPI. Обратимая подготовка A0/A1 и прежние 85 сценариев на каждом дереве пройдены в RAM. Проверка приёма клиентом ещё впереди. Дальше соединить тест отмены с выдачей ответа, закончить испытание Iris, которое пока не собрано из-за незавершённых вызовов, проверить импорты и нативный клиент. Защиты и HOLD сохранены.

## GPU-RUN012 · TL12 · 2026-12-28T14:57:20+05:00 · Восстановление №7 и подтверждённая потеря STOP

Решение тимлида [51811de7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/51811de77af694fed7e62904f6aafc65c64b679e) получено fast-forward. Владелец поручил TL12 в RUN012. SHA-256 задания 5a1b700c9193551c8204a492b5414cd7dfe417b1a2f3093e52d639ca09e2b545. 25/25, прочитаны 00–03. [Нативная №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) и Linux №17 приняты в границах сборки, репетиция №9 остановлена до возврата. Повтор CI с тем же кодом, CHECK-0 и CHECK-1A+ не нужен. Разрешены содержательные проверки в изолированных VM, по одной нативной сборке. Физические действия и RUN013 остаются HOLD.

На Linux восстановлены [четыре дерева](run012/tl12/evidence/base7.txt), исходные 85 проверок по каждому варианту совпали с протоколом тимлида. Новый [тест](run012/tl12/stop/before.sh) подтвердил [отказ](run012/tl12/evidence/before.txt) для A0 и A1. После END с EBUSY и снятия в remove внутренний STOP_OK есть, повторный END получает EPERM. Клиенту требуется отдельный однократный ответ после завершения remove. Это отмена без вычисления.

Проверено [изменение диагностики возврата](run012/tl12/return/README-RU.md). 17 локальных проверок наблюдения, 882 изображения, 936 пар, предыдущие решения не изменены. Далее отдельное наблюдение OVMF без ввода клавиш и реализация передачи результата по [14 критериям](run012/tl12/stop/cases.tsv).

## GPU-RUN012 · TL11 · 2026-12-28T14:40:24+05:00 · Решение тимлида по №7 · сборка принята, аппаратный запуск HOLD

Независимая приёмка [OpenIndiana №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) на базе 0c696c5f. Paired и Stock приняты по нативной сборке и статике. Установка и испытание Chuwi остаются на HOLD. Входной ZIP 8c508dd9… проверен, 16/16. Из четырёх оригинальных артефактов попытки 1 повторно получен побайтно тот же внутренний архив 51c248e3… и [отчёт вызовов](run012/tl11/evidence/oi-7-calls.json). На Linux воспроизведены [сценарии A0/A1](run012/tl11/evidence/controller-85.txt) в памяти с готовыми входами Gate.

Проверка 40 ELF через GNU binutils подтвердила прямой вызов reserve только в Paired headless A0 и A1. На обоих путях проверка поколения отклоняет Gen12 до private_prepare. При [репетиции №9](run012/tl11/evidence/return-9.json) не получено подтверждение текущей консоли в контрольной VM. До проверки возврата не дошли. Нужны владелец, изолированный контекст Iris и страницы, независимые IDLE и DRAIN, однократное подтверждение STOP после remove и проверка восстановления. Сохранить защиты. Повторять №7 без изменений и CHECK-1A+ не нужно. Действий на ноутбуке и новых запросов CI нет.

Проверена отдельная экспериментальная диагностика недоступности нижней полосы экрана. На 936 парах искусственных наблюдений прежние решения и счётчики совпали. В рабочую ветку патч не внесён. Причина отказа №9 ещё не установлена.

## GPU-RUN012 · TL11 · 2026-12-28T14:28:29+05:00 · Комплект проверки №7 сохранён для независимой приёмки

На [bb5fb7e5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/bb5fb7e5407d3cddb03ee29f94aeef8aa121a2b7) собран OI-N150-TL11-7-REVIEW-RU.zip, 26 492 727 байт, SHA-256 8c508dd9abc31e9e9a52b7404b01b3c8170f329728eed54a3b671b8dd210801d. Отдельная распаковка прошла 16/16 по SHA256SUMS.txt. Вложенный архив [№7, попытка 1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) повторно прошёл verify. Вложенные test_image.py и test_calls.py пройдены. Включены 16 пунктов отчёта, результаты A0/A1, описание [контрольной точки](run012/tl11/evidence/master-after-oi-7-RU.md) и отдельно обозначенный отказ репетиции возврата №9. Материалы предназначены для независимой приёмки. Решения лида ещё нет.

Нативная сборка PASS, физический тест HOLD. Восстановление штатной системы не доказано. Дальше подключить доверенного владельца консоли, однократное подтверждение после remove, реальный контекст Iris и независимый STOP с полным учётом страниц. Сохранить отказ Gen12 и удержание при неопределённости. На ноутбуке действий не было. Новый запрос CI не отправлялся.

## GPU-RUN012 · TL11 · 2026-12-28T14:27:01+05:00 · OpenIndiana №7 SUCCESS · Paired и Stock прошли одну попытку

На [bbf1676a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/bbf1676ac6f5e7ed258255279f47093d705b8537) проверена [сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280), попытка 1, e97fa251, родитель ff032266. [Paired 161575699771](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699771) и [Stock 161575699191](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699191) завершились успешно. [Архивы и SHA-256](run012/tl11/evidence/oi-7-target.json) 18033599404, 18034442377, 18038725894, 18038620509. Проверены обе пары и единый набор. [Stock](run012/tl11/evidence/oi-7-stock.txt) содержит по 1808 импортов модулей. В каждом профиле испытаны 8 поставщиков и 12 модулей двух вариантов. Все 12 структур DDI согласованы внутри профиля. dev_info имеет разные размеры, 1304 и 720. Объединение профилей запрещено.

[Вызовы](run012/tl11/evidence/oi-7-calls.json) подтверждены до и после линковки только в Paired headless A0 и A1. [Два идентичных архива проверки](run012/tl11/evidence/oi-7-verify.txt) на review-head 69dbc348, SHA-256 51c248e3cdf53a81cf898a3702a08a3ce128a569c54b6dcb646e957e109870c6. Дальше передать материалы лиду и продолжать по [MASTER SNAPSHOT](run012/tl11/evidence/master-after-oi-7-RU.md) с доверенного владельца и доставки результата после remove. Загрузка на Chuwi HOLD. Физических действий нет.

## GPU-RUN012 · TL11 · 2026-12-28T13:32:36+05:00 · Paired №7 PASS, в обоих модулях подтверждён вызов reserve

На [69dbc348](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/69dbc34833fd0f1cd16687f4f8963e8014f8c808) сверены [Paired 161575699771](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699771) и [результаты](run012/tl11/evidence/oi-7-paired.txt) попытки 1. Запрос e97fa251, код 8e278d84. Архивы 18033599404 и 18034442377 прошли SHA-256, распаковку и повторный статический анализ. KVM API 12 подтверждён на двух этапах. Для каждого варианта A0 и A1 проверены 14 ELF, 1841 импорт модулей, 70 импортов консоли, 21 приватное определение SDK и 12 структур DDI. dev_info 1304 байта, drm_device 8528 байт.

В Paired headless обеих версий прямой вызов из i915n_private_register после линковки сохранился. В display его нет. Перед private_prepare сохранён отказ для Gen12. Среди проверенных модулей нет межмодульного импорта vgatext_npe_transfer, lkpi_npe_probe_check3, lkpi_npe_submit и lkpi_npe_shutdown. Для [Stock 161575699191](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699191) началась сборка. Дождаться результата этой же попытки, проверить Stock, затем собрать, проверить и передать единый архив экспертизы. До независимой проверки владельца, контекста Iris, отзыва памяти и возврата — HOLD для Chuwi.

## GPU-RUN012 · TL11 · 2026-12-28T13:20:34+05:00 · Повторена полная проверка Linux и проверена репетиция №9

На [60895f98](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/60895f98ce5c83b65043191dbb4cc4203991a43e) из нового каталога завершён [05-LINUX.sh full](run012/tl11/evidence/linux-60895f98.txt). Повтор отдельного стенда подтвердил побайтово [85 случаев](run012/tl11/evidence/controller-85.txt) в каждом варианте. Пройдены 30 проверок package, 18 проверок lab, 27 локальных проверок preflight на искусственных входах. Скрипту теста CHECK-1A требуется запуск из его каталога. Повтор на ноутбуке не выполнялся. Видео проверено программно по 12 кадров H.264, HEVC, VP9 и AV1. [Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) продолжает Paired 161575699771 на e97fa251, Stock 161575699191 ожидает. Далее сверить нативные модули каждого профиля.

[Отдельная репетиция №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52254524367/job/161593362009), попытка 1, родитель 3eec256c. SHA-256 18034620182 — 0390ba5ca931a2c8f6e02413253832ab1161727495bdb1cc54d2d4cea15f91dc. [Результат](run012/tl11/evidence/return-9.json) не подтвердил готовность сеанса. В OVMF видны признаки оболочки, но 21 кадр не дал распознаваемой полосы. На SeaBIOS есть также признак диагностического сообщения. Базовый диск не изменился. Полноцветного сопоставления недостаточно. Та же репетиция не будет повторена без воспроизводимого исправления. Требуется независимая проверка состояния консоли, сохранён HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T13:12:39+05:00 · Воспроизведён отказ проверки цветной консоли

На [890f2b10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/890f2b105ffbf19b4448053c9e24e8ad97a2b71c) после отказа [репетиции №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52253084971) проверена локальная причина. Ранее достаточно было одного цветного элемента в любом месте снимка для отказа растровой сверки, а порог яркости мог скрыть тусклую строку. Реальные пиксели репетиции не сохранялись, поэтому это подтверждённый дефект проверяющего, но причина отказа №8 ещё не установлена. Сравнение теперь учитывает отличие от цвета фона по любому каналу. Добавлены шрифты c893. [Тесты](run012/tl11/recovery/lab/test_fonts.py) прошли 882/882 и 15/15 проверок наблюдения. Отдельно увеличенная последняя строка пригодна только для диагностики.

Далее проверить исправление в отдельной серии на копиях штатного образа. [Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) в процессе. Входы e97fa251 неизменны, второго запроса нет. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T13:10:29+05:00 · Проверен повтор STOP в remove для A0 и A1

На [64b7ca25](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/64b7ca25a9f51aba325843441b46d99c8ff8c662) дважды проверено [по 85 случаев](run012/tl11/evidence/controller-85.txt) с ASan и UBSan. Протоколы совпали побайтово. Реальные BEGIN, диспетчер END, check3_stop, cancel и LinuxKPI соединены на стенде. При обычном END вне remove возвращается EBUSY. Повтор из зарезервированного callback при моделируемой остановке GT один раз освобождает ссылку. Повторный END получает EPERM. Потеря поколения, тайм-аут GT или потеря TLB оставляют HELD. Нужен отдельный получатель подтверждения после remove. Клиенту успех не доставлен.

[Анализатор вызовов](run012/tl11/package/calls.py) проверяет и слинкованную .text. 6/6 тестов прошли. В восьми модулях №6 ожидаемо отсутствует вызов reserve. [Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) в процессе, попытка 1 на e97fa251, Paired 161575699771, Stock 161575699191. Далее сравнить вызовы до и после линковки на №7. Состав драйвера с момента запроса не менялся.

В отдельной [репетиции №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52253084971/job/161588709657) на bc0897d7 проверен [протокол](run012/tl11/evidence/return-8.json), архив 18032723325, SHA-256 268c9ffd41bfa2c8f3d5dd928fc39648baef63bb28b4cbe8061ebfcb4eb3eed3. В последней строке OVMF оба масштаба распознают только признак оболочки. Полного совпадения нет. Исходный диск неизменен. Далее проверить нормализацию цвета и полную нижнюю строку с учётом синтаксиса PS1. Повтор без обоснованного изменения не запускать. Ноутбук HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T13:07:05+05:00 · Проверка 29 внешних функций SDK и 379 отложенных ссылок

На [bc0897d7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/bc0897d76999a2c7f6474084d2a01170ddf2565b) запущена [репетиция возврата №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52253084971/job/161588709657), попытка 1, родитель 880e893e. 14 локальных проверок наблюдения и 4 группы проверок отчёта прошли. [Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) в процессе, попытка 1, e97fa251. Ждать Paired, затем Stock. Дубликатов нет.

[Сверка ОС](run012/tl11/package/README-RU.md) теперь учитывает импорты вне восьми файлов SDK. На четырёх наборах №6 проверены 377 SDT и 2 SMAP, отложенные kobj.c c893. Исходники 27 функций pcie и 2 acpica найдены в закреплённом дереве Gate. Оба профиля отклонили по 29 подстановок функции в другой модуль. Следующий шаг — повтор на №7. Подтверждения внешних ELF целевой ОС по-прежнему нет. Семь совпадений CHECK-1A+ касаются файлов загрузчика. Chuwi HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T13:02:40+05:00 · Контроль №7 возврата остановлен, добавлена проверка шрифтов консоли

На [e0a28e51](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/e0a28e51c04fbb79107647dc409430c1628e7b18) сверена отдельная [репетиция №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52251184763/job/161582599369), попытка 1 на 3d2fc03d. SHA-256 18033350004 — 0d438f78d3119ad98fab08f4bc76e1ba0870ecb2ae8f646759d4f44642ca054e. [Протокол](run012/tl11/evidence/return-7.json) подтверждает ядро и ОС, но два масштаба OCR не обнаружили терминал на последней строке. Исходный диск остался неизменным. Добавлена [сверка](run012/tl11/recovery/lab/console_pixels.py) с точной растровой строкой из 18 шрифтов c893. Локально 324 проверки, включая другой символ, продолжение строки и следующую строку. Сохраняются только категории. Нужны два последовательных кадра без сбоев и подтверждение QMP. Далее проверить на чистой копии в отдельной репетиции после сверки формы штатного приглашения.

[Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280), попытка 1 на e97fa251, по-прежнему на шаге 7 Paired 161575699771, Stock 161575699191 ожидает. Далее проверить оба архива каждого профиля в этой попытке. Новых нативных запросов нет. Для Chuwi HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:54:26+05:00 · Регрессия с диагностикой прошла на 3d2fc03d

На [3d2fc03d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/3d2fc03db59ad20b18edeb4af3cc55e7f14ca4a3), дерево 79a47cf736c42d9fb699b9990f76f23954f89492, полный локальный прогон из проверенного TL10 повторно прошёл с отдельным сборщиком диагностики. [Протокол](run012/tl11/evidence/linux-3d2fc03.txt). Для исходных комплектов A0 94e5a0a0 и A1 bccbc209 входы сборки ядра не менялись после [нативной №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280). Paired 161575699771 на шаге 7, Stock 161575699191 ожидает. Повторов нет.

Отдельная [репетиция возврата №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52251184763/job/161582599369) на 3d2fc03d, попытка 1, родитель f9dc291f. Добавлена [сверка артефакта](run012/tl11/package/return_review.py). Локально 4 группы тестов, включая отказы по каждому из восьми запусков. Отчёты №3 без QMP и №4–6 без завершённой серии отклонены. Далее сверить артефакт реальной репетиции, не смешивать её данные с нативной проверкой драйвера. Запуск на Chuwi HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:49:37+05:00 · Уточнены зависимости c893 и режим основной консоли образа v2.1.6

На [670ec1cd](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/670ec1cd553046b6e4dbb09ce0355e8d8bbe4213) получен [протокол №6 возврата](run012/tl11/evidence/return-6.json), попытка 1 [161578297717](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249839113/job/161578297717). SHA-256 18032580651 — 21dec4d4177d1eafb2c0030dd52b7b9723c1f72e6cf348d012f8de4bbe99252d. Оба масштаба отклонили строку выше последней. Нажатия не было. Проверен [vm_finalize.sh](https://github.com/anyvm-org/openindiana-builder/blob/c850fa35740e602b313901afceadc24385cd1574/hooks/vm_finalize.sh), Git blob 32a3e4d7. Образ сам открывает сеанс на консоли. Убран код нажатия клавиш. Добавлена пассивная проверка двух последовательных полных снимков терминала и QMP. Локально 13/13. Далее повторить отдельную репетицию на чистых копиях диска.

[Сравнение с деревом ОС](run012/tl11/package/README-RU.md) испытано на двух копиях SDK №6. Восемь поставщиков каждого профиля распознаны. Отклонены 16 смешений и по пять искажений или подмен файлов каждого профиля. Уточнение к предыдущим журналам — среди пяти внешних имён DT_NEEDED четыре отдельных модуля. Запись dtracestubs пропускается загрузчиком c893. Актуальная [нативная №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) на e97fa251 ещё выполняется. Дальше повторить сравнение образов на №7, проверить вызовы и подготовить материалы лиду. Установка HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:45:14+05:00 · Сбор диагностических данных CHECK-3 без изменения ABI драйвера

На [92c9c701](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/92c9c7011c8909e378dc96ab970adff45ff805e0) подготовлен отдельный [пользовательский сборщик](run012/tl11/first/README-RU.md). Используются точные байты пяти принятых ответов и единственная копия 3072 слов из отображения. После закрытия сессии проверяются поколение, контекст, GEM, задача, fence, срок и STOP. Несогласованные данные не получают полного комплекта. Ошибки поставщика, операции и очистки разделены.

[Локальные результаты](run012/tl11/evidence/capture-host.txt). 17 сценариев транспорта и 16 сценариев сохранения прошли, при отсутствии контекста отказ до ioctl. Базовая библиотека совпала побайтово с предыдущей. Изменения относятся только к отдельной программе Linux. Проверка её компиляции в OpenIndiana ещё нужна. Деревья ядра и модулей не изменились.

[Нативная №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) на e97fa251, попытка 1, Paired 161575699771 в VM, Stock 161575699191 ожидает. [Репетиция №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249839113/job/161578297717) на 92c9c701 выполняется отдельно, попытка 1, родитель bfafedf3. Далее сверить протокол загрузки, подготовить сравнение образа ОС с обоими профилями и проверить фактические вызовы в архивах №7. Итог для ноутбука HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:40:05+05:00 · Linux №17 прошёл, установлено положение приглашения в репетиции №5

На [b0815b0f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b0815b0f05b00801a79aa86ab5a05e885ec7226c) сверены [Linux №17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248993299/job/161575591855) и [архив 18031691956](run012/tl11/evidence/linux-17.txt). 3372 входа совпали побайтово с локальным развёртыванием. Сверены состав 2212 записей объектов, 28 карт и 28 отчётов nm. В новых локальных объектах обеих Paired headless есть прямой вызов reserve из i915_driver_probe. Новый [анализатор](run012/tl11/package/calls.py) отличает определение от вызова. 5/5 тестов прошли. На [№6](run012/tl11/evidence/oi-6-calls.json) вызова ещё нет. [№7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) выполняется, попытка 1, e97fa251, Paired 161575699771, Stock 161575699191. Потребуется проверить вызовы на нативных объектах №7.

[Репетиция №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248434400/job/161573802529) завершилась ошибкой контрольного входа. SHA-256 архива 18031076963 719eae7772bbf4e78bf0fa4cf3e495daa8380909f295d5e61420acba854e5554. [Возврат](run012/tl11/evidence/return-5.json) зафиксировал по 21 кадру earlier-login для обеих прошивок. Старая строка не подтверждает текущий вход. Подготовлена разовая проверка перерисовки приглашения в VM, описанная в [процедуре](run012/tl11/recovery/README-RU.md). 13/13 локальных тестов. Далее новая репетиция на копиях штатного диска с проверкой нового кадра. Ноутбук и исходный образ остаются без изменений. Установка HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:36:01+05:00 · Полный прогон Linux прошёл, нативная №7 запущена

Проверены [изменения 8e278d84](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8e278d846fb32f959e8388840f5d824227809122) на обеих [зафиксированных версиях](run012/tl11/trees.txt). Полный 05-LINUX.sh full завершился с кодом 0. [Выдержка](run012/tl11/evidence/linux-81-full.txt) включает программное сравнение четырёх видеокодеков. Выполнение на Intel не подтверждено.

- [Linux №17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248993299/job/161575591855) на ff032266a5c4db0c817e1331ae5bc8996f706c0b проверяет все четыре профиля.
- [OpenIndiana №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) на e97fa251ed8081ab628eb98e92a61dd110886005, попытка 1. [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699771) работает, [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699191) ожидает. Предыдущая №6 подтверждена отдельно. Других нативных запусков нет.
- [Возврат №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248434400/job/161573802529) ещё выполняется. Следующий шаг — сверить результаты, соответствие исходников и фактические вызовы в нативных ELF. [MASTER SNAPSHOT](run012/tl11/evidence/master-openindiana-7-RU.md) содержит порядок проверки после перезапуска среды. Ноутбук остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:34:03+05:00 · CHECK-3 · Однократная регистрация владельца и два отказа без BEGIN

На [3d96607a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/3d96607a9349823354da763154033ca46e940894) восстановлены A0 94e5a0a0f1025391c4472618874600f55892bc6e и A1 bccbc209dc7930d7bc4a69f5530c51aba0e7f268. Обе контрольные суммы деревьев совпали с результатом до смены среды. Воспроизведено нарушение в private.c, случай 34. При потере поколения в конце регистрации оставались c->owner и c->i915. Теперь регистрация однократная, оба указателя устанавливаются после заключительной сверки. Заимствованная таблица остаётся только в LinuxKPI на срок вызова. Разделены чтение, проверка и подтверждение. Пропущенное подтверждение блокирует ACTIVE.

[Результаты](run012/tl11/evidence/controller-81.txt). По 81 сценарию A0/A1. Реальный i915n_check3_cancel до BEGIN из ACTIVE и GEM вернул -EIO, сохранил состояние HELD, страницы и ссылки. 12 объектов GCC 14. В обеих Paired headless вызов reserve по адресу 0x6c6c внутри i915_driver_probe. Шесть обязательных импортов NPE и шесть проверок удаления прошли. 9/9 тестов зависимостей прошли. Локально 9/10 тестов KVM, создание сокета AF_UNIX для QMP запрещено средой. Полный тест входит в Actions.

[Репетиция №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248434400/job/161573802529) выполняется, попытка 1 на 3d96607a, родитель b15a66ba. [OpenIndiana №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) полностью завершена. Далее полный Linux, обновлённая матрица и единственная нативная квалификация этих деревьев. Риск физического запуска остаётся. Нужны поставщик аппаратных подтверждений, приватный клиент Iris и безопасная связь END с зарезервированным remove. Защита Gen12 сохранена. Оборудование не трогали.

## GPU-RUN012 · TL11 · 2026-12-28T12:30:17+05:00 · Уточнённая проверка ABI №6 и исправление распознавания штатной консоли

На [47234779](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/47234779c518bf7f3558b39c3607b15597c11ba3) повторено чтение четырёх исходных архивов [№6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718). В Paired совпали ещё 11 структур NPE, в том числе npe_audit 584 байта и npe_retire 512 байт. Проверяются точный набор владельцев SDK, два импорта npe и четыре rootnex. В Stock структуры NPE запрещены. 20/20 тестов package прошли. Пересобранный отчёт с проверяющим коммитом 47234779 прошёл verify, SHA-256 451b8449d95a5c5689910a6a1d2e768f0b9a169dadda41041e4eb7dc3ca94c62. Статический результат №6 подтверждён.

После [отказа №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52169020086) сверен make-console-login-xml в c893, строки 135 и 186. Предыдущий шаблон отбрасывал штатные имена терминалов console и vtN после имени машины. Добавлены обе формы, проверка всего экрана во втором масштабе и счётчики наблюдений. Строки с предыдущим входом и panic отклоняются. Локально 11/11 тестов возврата и 3/3 теста CHECK-3. Далее отдельная репетиция на копиях диска, подтверждение одноразовой регистрации, пересборка Linux и OpenIndiana после кода. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:28:25+05:00 · OpenIndiana №6 прошла в обоих профилях, проверены четыре архива

Восстановлена [50c94fc8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/50c94fc82d7ee1c17a57a8040547ff797354aa63) после смены рабочей среды. [№6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718), попытка 1, запрос a0220c12855c9b8c9b31c96e8d788678055d69b2 на 3f283abf. [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989726) и [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989934) завершились успешно. На профиль один запуск проверки KVM и один запуск гостя с API 12. Повторов нет.

[Идентификаторы и SHA-256 всех четырёх архивов](run012/tl11/evidence/oi-6-target.json) проверены по GitHub. Размеры и CRC совпали. package/review.py build и verify на 78c4d1dc подтвердили статическую квалификацию по составу, символам, провайдерам, зависимостям, ELF, релокациям и CTF. SHA-256 аналитического архива 88c947382f614733a7a4d1a6dee413f51c77d703cc1285f87d9745902a541c19. Совмещать профили нельзя. dev_info Paired 1304 байта, Stock 720 байт. Установка HOLD. Сборка не содержит изменений ec41a0ef.

Дальше восстановить локальные правки после 50c94fc8, проверить одноразовое подтверждение CHECK-3 после последней сверки, STOP до BEGIN, 11 дополнительных структур NPE и шесть обязательных импортов. После изменения фильтра штатной строки console login повторить изолированную репетицию возврата. Затем квалифицировать обновлённый драйвер отдельной сборкой.

## GPU-RUN012 · TL11 · 2026-12-28T01:52:48+05:00 · Контрольная точка после Linux №16 и отказа репетиции №4

На [78c4d1dc](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/78c4d1dcfca7c5311ff7f791bdac3dc02fdf1c10) сверены [Linux №16](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52168987431/job/161319358229) и [возврат №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52169020086/job/161319459268), по одной попытке. [Linux](run012/tl11/evidence/linux-16.txt) прошёл на ec41a0ef. У архива 17999641538 совпали SHA-256 и CRC. Локально совпали 3372 контрольные суммы входов, в том числе profile.json. В четырёх вариантах 2212 записей об объектах, 28 карт и 28 отчётов nm. В обоих Paired headless есть импорт lkpi_npe_probe_owner. Для проверки вызова в OpenIndiana нужны новые ELF.

[Репетиция №4](run012/tl11/evidence/return-4.json) остановилась на контрольной загрузке. Архив 17998614925, SHA-256 1037cd00f47e77ba60d1764aef388a04e7aff42ce5e44b99b3c8c55da3f44312. За 125 секунд OVMF и SeaBIOS показали признаки ОС, загрузчика и ядра. Последняя строка login не подтверждена. Исходный диск не изменился. Для отличия ошибки распознавания от незавершённой загрузки нужны дополнительные наблюдения. CHECK-1A+ не повторять.

[OpenIndiana №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) на a0220c12 остаётся единственной нативной сборкой. Paired прошёл, Stock ещё выполняется. Следующий шаг — проверить отказ последней сверки владельца, сохранение ссылок при STOP до BEGIN, сверить частные импорты и вложенные структуры CTF. Путь END из процесса не владеет remove. Запуск на Chuwi остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:46:13+05:00 · Локальная интеграция прошла, запущены Linux №16 и репетиция возврата №4

Драйвер [ec41a0ef55dad6cc25852243666ab9ebbec1c347](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/ec41a0ef55dad6cc25852243666ab9ebbec1c347), A0 f4b922d1, A1 e2afbbce. [Локальный прогон](run012/tl11/evidence/controller-full-linux.txt) 05-LINUX.sh full с проверенными входами TL10 завершён, exit 0. Пройдены контроли памяти, GEM, teardown, CHECK-3, Iris, iHD, GL_FRONT и программное декодирование. В 32 контрольных кадрах llvmpipe после исправления нет ошибочных пикселей. Результат ограничен Linux.

- [Linux №16](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52168987431/job/161319358229), попытка 1, запрос a2fcdf12bb382e9ff6c4332f9a30f564608f5e02, дерево 008b59df67b2405e2995ed9975f2410f570a4fef, родитель ec41a0ef. Начато воспроизведение матрицы компиляции C и частичной линковки.
- [Репетиция №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52169020086/job/161319459268), попытка 1, запрос 7e3086d30249739f87e3054a9fde28254d524d3d, дерево 91736b07e737dcc7b56a2e97d407157e763ee139, родитель a2fcdf12. Отдельная проверка распознавания фаз OVMF на одноразовых дисках без сборки и загрузки i915n.
- [OpenIndiana №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718), попытка 1, исходный запрос a0220c12. Paired прошёл, Stock 161294989934 выполняет шаг 7. Другого нативного запуска нет. Следующий шаг — сверить результаты заданий и их артефакты, после окончания №6 квалифицировать обновлённый драйвер. Проверка загрузки и исполнения на ноутбуке остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:44:27+05:00 · Интеграция владельца CHECK-3 и проверка частных страниц

На базе [8d74daa7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8d74daa770b5b7b5e7bf2968f39a00d9b9c740b4) подключены controller.diff и collect.diff в обе стороны stage.py. Итоговые деревья A0 f4b922d12f395f214347cd4c171dcd35bc740f09 и A1 e2afbbceb055015f83b345e181d91d00299620da. Gate 7b2d6fe2 и DDI a11e5592 не изменились. Частная регистрация headless теперь вызывает reserve и сохраняет проверенную копию таблицы. Новые символы согласованы в нативном и Linux-профилях. В проверке частных страниц убрано требование несуществующей обычной DMA-привязки. Остаются обязательными текущий владелец, три совпадения kmap и SG, стабильность до и после чтения, состояние резервации и fence.

[Linux, GCC 14, стенды и результаты](run012/tl11/evidence/controller-79.txt). Первичная компиляция выявила обязательный pgoff_t, первый тест чтения выявил барьер после STOP на 96-м блоке. Оба исправления проверены. Выборочная матрица lkpi_pci, i915_driver, i915_gem_execbuffer прошла 20/20 ELF и depfile. В обеих paired headless вызов reserve находится внутри i915_driver_probe. На каждое дерево прошли 79 проверок регистрации и остановки, 6144 изменения контрольных слов, потеря каждой из трёх страниц. Проверки упаковки 18/18. Новая сверка частных поставщиков и CTF прошла на четырёх архивах №3 и паре Paired №6. Восстановление 38 тестов, модель c893 проверила 65536 сценариев с отключённым LeakSanitizer из-за несовместимости с ptrace. ASan и UBSan включены. В записях загрузки отсекаются Last login и panic, требуется QMP running. Требуется новая репетиция OVMF. CHECK-1A+ и его архив не менялись.

[№6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) на a0220c12. Paired 161294989726 успешно завершён и отдельно проверен. Stock 161294989934 собирается. Далее завершить локальный integrate.sh full, Linux-матрицу и отдельную репетицию возврата. После Stock проверить полную №6 и выполнить единственную нативную квалификацию нового кода. Остаются поставщик пяти функций владельца и наблюдения двигателя, действующая сессия Iris и независимые аппаратные подтверждения остановки. Gen12 guard сохранён. Установка и запуск на Chuwi остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:38:06+05:00 · №6 Paired · нативная сборка и статическая проверка прошли

[Paired 161294989726](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989726) завершён успешно в попытке 1 на a0220c12855c9b8c9b31c96e8d788678055d69b2, родитель 3f283abf. [Stock 161294989934](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989934) начал подготовку VM. Повтора не запрашивали. В журнале Paired по одному разрешённому старту preflight и гостя с KVM API 12, две справочные команды. Проверены размер, SHA-256 и CRC архивов [evidence 17999575863](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/artifacts/17999575863) и [native 17998947435](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/artifacts/17998947435). Их суммы и параметры [сохранены в протоколе](run012/tl11/evidence/oi-6-paired.txt).

Выполнена команда package/review.py check-profile --profile paired на [59127eb8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/59127eb8bef7a5daea7a1ade0a70b4ad5c885cfc). Для A0 и A1 проверены по 14 ролей ELF, 1844 импорта модулей, 70 импортов консоли, 21 частное определение SDK и размещение 12 структур DDI. dev_info 1304 байта, drm_device 8528 байт. Пять внешних компонентов ОС не включены в SDK. Это проверка статической совместимости с парным ядром. Свежие изменения CHECK-3 и STOP не входят в №6. Дальше совместить патчи, испытать полученные деревья Linux и дождаться Stock, затем проверить четыре архива одной попытки. Загрузка на Chuwi остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:35:52+05:00 · WIP · Резервирование CHECK-3, подтверждение STOP и адресат Present

База [2bb73d60](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2bb73d60a5ce71f215d1a5567c4d0cc9211bbffd) с проверками CTF и RELA. [Нативная №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) на a0220c12, попытка 1, Paired 161294989726 продолжает сборку в госте, Stock 161294989934 ожидает. Архивов ещё нет. Последний полный успех №3, последний отказ №5. Сохранены незаконченные изменения после прерывания сессии.

В [kernel/controller.diff](run012/tl11/kernel/controller.diff) подготовлен вызов i915n_check3_reserve из регистрации headless с проверкой поколения и копией пяти функций. Изолированные проверки частной регистрации и выборочная компиляция Linux прошли у исполнителя. Нужно подключить патч в stage.py, обновить карты ABI, провести общую проверку. Поставщика фактов исполнения и реального клиента ещё нет.

В [iommu/collect.diff](run012/tl11/iommu/collect.diff) добавлена сверка перед put и перед возвратом DDI. До изменения расширенный тест аварийно завершался на A0. На обоих деревьях отдельно прошли 73 сценария контролируемого probe и удаления, включая 17 дополнительных отказов после remove, освобождения блокировки и завершения DRM. См. [прогон Linux](run012/tl11/evidence/collect-73.txt). Для совмещения двух изменений требуется пересчитать итоговые A0/A1 и хеш файла PCI. В media зафиксированы контекст и адресат Present, проверен отказ на смену владельца и повторный вход. Пройдены четыре программных контроля H.264, HEVC, VP9 и AV1 по 12 кадров. Аппаратных подтверждений нет.

Далее объединить оба патча, сверить освобождение и частный доступ к страницам, повторить интеграцию и проверить №6. Не повторять CHECK-0 или CHECK-1A+. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:22:27+05:00 · Восстановлены проверки CTF, RELA и частных связей DRM

Продолжается TL11 с [ddc6343f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/ddc6343f91f58669646c63fed0beb48faacbb9c4) по поручению владельца. Разрешены повторные изолированные сборки по одной. [№6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718), попытка 1, a0220c12 на 3f283abf. Paired 161294989726 на шаге 7, Stock 161294989934 ожидает. Архивов ещё нет. Последний отказ №5. Снимок d1238e15 подтверждён по 200 суммам и 179 исходным файлам, изменения mapfile уже включены в 49c50637 и дополнены в 1e34292. Базовый пакет TL10 проверен. CHECK-0 и CHECK-1A+ сохраняют силу.

Восстановлены из незавершённой рабочей копии TL11 [проверки модуля и CTF](run012/tl11/package/README-RU.md) и [протокол](run012/tl11/package/elf-ctf-52129015514.txt). На Linux заново пройдены python3 -IB package/test_review.py -v (15/15), build и verify для четырёх оригинальных архивов [№3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514), попытка 1, запрос 98a370a2, review-head ddc6343f. Контрольная сумма повторно созданного пакета 587976552a7f7087233970e18580d46f89777205a244f8bc56f65c9e23aad71a. Эта проверка не относится к №6.

Следующая работа касается отсутствия вызова i915n_check3_reserve из частной регистрации, конфликта учёта частных DDI-страниц с обычным dma_sync_sg и повторной проверки полномочий после remove. Проверить обе части №6 и соответствие профилей их исходному SHA. Генерация запроса пока не требуется. Gen12 guard сохранён. Установка и CHECK-3 на ноутбуке остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T00:46:13+05:00 · Запуск №6 · Paired прошёл проверку KVM, Stock в очереди

[Нативная сборка №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) запрошена для обоих профилей на ветке agent/oi-intel-n150-gpu. Run 52161415718, попытка 1, [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989726) и [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989934). Единственное изменение в запросе a0220c12855c9b8c9b31c96e8d788678055d69b2 — gpu-n150/run012/tl11/ci/request.txt. Дерево 17f9e6028a8d3133820e9d7e60c632ed107cb04f. Родитель [3f283abf9c1f10d747e2bfed6e5698bad76b7a85](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/3f283abf9c1f10d747e2bfed6e5698bad76b7a85) добавляет проверку KVM в подготовленный index.js после установки зависимостей. Проверка при каждом старте QEMU из addbf3c9 сохранена. Деревья A0 0291eeb3 и A1 edff82b9, включая исправление GEM 4ad66d69.

[№5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864) завершилась с ошибкой. [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/job/161292409070) повторил исход Paired. У обоих API KVM 12 и QMP PASS на предварительной проверке, после чего отказ в fs.accessSync до старта гостя, EACCES на /dev/kvm. У обоих прежняя версия index.js 282c3237… и только первая запись о старте QEMU для предварительной проверки. [Stock evidence](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/artifacts/17996174888) хранится до 2027-01-26T19:41:44Z, SHA-256 e4d0b715df5db3994df2e0c909e4a50b664097e31e5667d2aeb7f54be2c3a766, проверено 22 файла CRC. Архивов native в №5 нет. Последний полный успех №3.

В Paired №6 прошли проверка входов, подготовка образа и шаг Validate KVM after staging and check each VM launch. С 00:45:36 +05 идёт этап Build full private UTS SDK, Rust and C modules in OpenIndiana. Немедленного отказа предыдущей попытки на момент записи не наблюдается. Stock ожидает. Это промежуточный статус. Успех гостевой компиляции и путь повторного старта по тайм-ауту ещё не подтверждены. После завершения сверить KVM по qemu-guard.jsonl, итог обеих job и четыре архива одной попытки через [пакет проверки](run012/tl11/package/README-RU.md). На физической машине ничего не запускалось. CHECK-3 и установка остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T00:41:19+05:00 · OpenIndiana №5 · повторная проверка в загрузчике после установки зависимостей

Запрос на [OpenIndiana №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864), Run 52160610864, попытка 1, ветка agent/oi-intel-n150-gpu. [Исправление KVM](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/addbf3c9fc4736affebae508fca00b9515fe765d) опубликовано в addbf3c9fc4736affebae508fca00b9515fe765d. Запрос dbfa540856969e2dc6e50bf8adf08f261a6a678a изменил только gpu-n150/run012/tl11/ci/request.txt, дерево 89bb1bd7a0869257239fc01c883916a87e60edb5. Исходники с GEM 4ad66d69, A0 0291eeb3 и A1 edff82b9. Других активных запусков этой сборки перед отправкой не было.

[Paired 161292408709](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/job/161292408709) прошёл проверку скриптов, включая полный тест KVM с сокетом QMP на Linux-раннере. [Stock 161292409070](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/job/161292409070) получил отдельный раннер после Paired. Независимо на Linux прошли 10 тестов упаковки. В проверке с имитацией устройства воспроизведены 5 записей qemu-guard.jsonl из №4 Stock. Проверка устройства сработала 3 раза, включая повторную попытку, без изменения решения для двух справочных вызовов. Исполнение гостевой ОС этой имитацией не подтверждается.

В №5 предварительный запуск QEMU с KVM удался. Следом при подготовке зависимостей [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/job/161292408709) остановился в 00:38:40 +05 на fs.accessSync с EACCES для /dev/kvm. В [архиве](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/artifacts/17996491671) SHA-256 9fa262a2c4db99fb07a97c80d0bffb46d430c09d055a6cef302ad555deceea44 до 2027-01-26T19:38:41Z проверены 22 файла CRC. В журнале только один старт QEMU на шаге preflight, API 12. Загрузки гостя в Paired не было. Stock на момент публикации in_progress .

Доработка [prepare.py](ci/prepare.py) только для A1-TL11 выполняет ту же проверку API и доступности KVM внутри подготовленного действия после установки его зависимостей, перед сохранённым fs.accessSync. Перед каждым запуском гостя остаётся отдельный контроль. Получен и проверен index.js vmactions b0669479 с исходным SHA-256 24b08cfb… и прежним выходом 282c3237… как в №4 и №5. Новый выход сверяется по 51932372c11c69e659881b8b7bb27e8b3ce61a8e96baf6573a23b642be54b91e. Проверено 5 сценариев Node на исходном действии (python3 -IB gpu-n150/run012/tl11/ci/test_launcher.py <путь к закреплённому vmactions>) и 35 тестов test_a01_contracts.py. Исходный тайм-аут загрузки №4 отдельно не воспроизведён. Последний полный успех №3. Требуются оба профиля новой попытки, группа concurrency исключает одновременное выполнение. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T00:34:44+05:00 · KVM перед каждым запуском QEMU в нативной сборке

По поручению владельца исправлена подготовка GitHub Actions для следующего запуска обеих конфигураций на базе 53b75889. Последний полный успех — [№3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514). [№4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) на ef12d9f0, запрос 45b72c63, попытка 1, завершилась с ошибкой. [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089/job/161263009001) прошёл, [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089/job/161263009500) не дошёл до компиляции в госте. При первом запуске после 180 секунд не обнаружен сетевой ответ гостя. При втором старте с моделью qemu64 QEMU сообщил KVM Permission denied и вернул код 1. Причина первого тайм-аута не установлена. Архив Stock evidence проверен по SHA-256 и CRC 22 файлов. Оба старта видны в qemu-guard.jsonl.

В oi-intel-n150-tl11.yml проверка QMP перенесена после подготовки образа. В [kvm_preflight.py](ci/kvm_preflight.py) для TL11 включена повторная проверка устройства, доступа пользователя раннера и API 12 перед каждым реальным стартом, включая повтор AnyVM. При необходимости используется та же индивидуальная ACL раннера, запуск QEMU остаётся непривилегированным. Проверка свидетельств обязательна для каждого старта. Режим TCG запрещён.

Локально runtime.sh прошёл для paired и stock. Из 10 тестов KVM 9 прошли на Linux, включая имитацию потери доступа. Для 10-го нужен сокет AF_UNIX, недоступный здесь. Его сохранённый тест выполнит раннер, локальной проверки KVM на устройстве нет. Тесты object_dep_pairs 9/9. Следующий шаг — отдельный запрос TL11 на одной ревизии для обоих профилей с исправлением GEM 4ad66d69. Для приёмки нужны четыре архива одной попытки. Испытания Chuwi и запуск i915n остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T00:03:36+05:00 · Chuwi · получена метка штатной среды CHECK-1A+

По фотографии владельца с физического Chuwi MiniBook X N150 принят исходный снимок [CHECK-1A+](run012/tl11/recovery/preflight/00-START-RU.md) из db9ff665. Первая попытка не открыла ZIP, повторная команда python3 -I -B OI-N150-FIRST-PREFLIGHT-RU.zip завершила чтение и выдала метку. Метку и фото сохраняет владелец, в журнале нет данных его учётной записи. CHECK-0 и CHECK-1A+ повторять сейчас не нужно.

На экране корень ZFS и bootfs совпали. N и R согласованы, T не показана. Вне дерева BE 4 записи ZFS, особых монтирований 3. Сводка отметила /etc, /export/home, /home и /var. EFI 64 бита, файл loader64.efi читается, эталон c893 совпал по 7 из 7 файлов. ROTFB #12 совпал на диске, vgatext загружен, i915n отсутствует в modinfo. Данных о zfs-bootonce этой загрузки нет. Активный EFI, BootNext и состояние меток пула остаются неизвестными.

Отметка «ZFS, ?» означает неопределённый режим монтирования корня. Локально на коде того же ZIP проверены 4 набора опций. При отсутствии обоих явных флагов ro и rw либо при наличии обоих утилита выводит «?». Выдача метки в этих случаях не подтверждает режим и возможность отката. На фото исходные опции не видны. При последующем сравнении использовать исходную версию ZIP.

Статус физического исполнения и отката — HOLD. Программа не запускала GPU. В [нативной №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) на момент сверки paired собирается, stock ожидает. Далее нужна интеграция действующего владельца с CHECK-3, нативная проверка согласованной версии и независимая проверка возврата на машине. Изменены только журналы.

## GPU-RUN012 · TL11 · 2026-12-27T23:56:57+05:00 · Три возврата VM подтверждены, CHECK-1A+ и разбор результата

[Возврат VM №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52155363601) PASS. Запрос 008a6f94, база bdd62d7c. Проверены SHA-256 и обе записи архива 17993568534. Все 8 запусков QEMU/OVMF со штатной OpenIndiana подтверждены. После остановок до Loader, в Loader и при старте ядра отдельные чистые диски дошли до входа за 23,43, 23,44 и 23,80 с. Повторный холодный старт 23,13 с. Исходный qcow2 не изменился. Это разные временные диски и переменные прошивки без сети и проброса GPU. Реальный откат BE и работа физической прошивки Chuwi не проверены.

[CHECK-1A+ и план возврата](run012/tl11/recovery/preflight/00-START-RU.md). Пакет OI-N150-FIRST-PREFLIGHT-RU.zip, 29 808 байт, SHA-256 d2a77c5ee29ebb0b7a11a47e3c1a0f2e55c55cd81db1add8f26a47388127b841. Внутри 19 контрольных сумм. Две локальные упаковки идентичны. На Linux прошли 11 проверок CHECK-1A, 12 проверок базовой среды и сравнения, 4 группы разбора CHECK-3. Отдельно проверены повреждение, лишний и пропущенный файл. Сохранённый результат llvmpipe классифицирован CONTROL_ONLY. На ноутбуке ничего не выполнялось.

После 4ad66d69 в развёрнутых A0 и A1 найдены объявление и определение i915n_check3_reserve без вызывающего кода. В Linux №15 символ определён в четырёх paired, в stock отсутствует. Профиль OpenIndiana №4 на ef12d9f0 не покрывает исправление. Далее нужен действующий владелец, сквозной вызов из клиентского пути, независимые IDLE и DRAIN, согласованный нативный профиль, квалификация возврата на Chuwi со штатной графикой. Установочный комплект для физического CHECK-3 пока отсутствует. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T23:51:30+05:00 · Linux №15 завершён, два возврата OVMF, повтор для фазы ядра

[Linux №15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52154149541) PASS. Проверены SHA-256 и CRC 87 файлов архива 17993708931, входы a32d6cd9 и 4ad66d69. В описях stock и paired по 546 и 560 объектов, всего 2212 записей, 28 пар map/nm. Локальный integrate.sh full прошёл на деревьях A0 0291eeb3 и A1 edff82b9, включая регрессии рабочего стола и четыре программных контроля кодеков. Настоящего исполнения на GPU здесь нет.

[Репетиция №2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52154727537) FAIL. Контроль и возвраты после раннего прерывания и остановки в Loader дошли до приглашения входа OpenIndiana с OVMF. Наблюдатель экрана прервал третью фазу по тайм-ауту OCR. Ограничены потоки распознавания, пропуски считаются отдельно и не могут дать положительный результат. 5 тестов прошли. Следом отдельный запрос повторной проверки VM. Ноутбук и загрузка GPU остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T23:44:10+05:00 · Повтор репетиции после ошибки старта KVM

[Проверка возврата №1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52153716462) завершилась с ошибкой. Образ 9cb3d531 сверился, но после предварительного теста KVM процесс QEMU потерял доступ к устройству виртуализации до входа в загрузчик. Запуск гостя не подтверждён. Проверка готовности KVM перенесена к началу испытаний, добавлена повторная проверка от имени пользователя временного раннера. Исключено чтение пустой строки как JSON. 4 локальных проверки пройдены. Следом отдельный запрос recovery/lab/request.txt и сверка журнала возврата. Это испытание штатного образа в виртуальной машине.

Исправление GEM 4ad66d69 отправлено на [Linux №15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52154149541), запрос a32d6cd9, попытка 1, job 161271790595 в работе. На Linux локально прошли A0/A1, включая проверки поздних изменений, отмены и освобождения ресурсов. Полная интеграция продолжается. Запуск на Chuwi остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T23:40:43+05:00 · GEM и независимая проверка трёх страниц

База 9eaae1a0. Перенесены пять сверенных файлов рабочего исправления Coding Agent. Порядок проверки владельца и окончательной сверки GEM исправлен, наблюдение повторно проверяется до публикации результата. Тест расширен на каждую из трёх страниц. На ac4c30b9 исходная проверка не проходила на обеих ревизиях. После правок на A0 0291eeb3 и A1 edff82b9 прошли 9 сценариев на вариант, consumed.sh и words.sh. [Протокол](run012/tl11/evidence/tl-gem-18.txt). Linux full ещё выполняется. Следом сверить матрицу Linux и заново квалифицировать этот код в OI. №4 собирает более раннюю ревизию.

[Независимый возврат в VM](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52153716462) запущен отдельно на 40b6e11b, запрос 9eaae1a0, попытка 1, job 161270384529. Статус на момент записи — in_progress. Для первого реального задания отсутствуют действующее назначение владельца CHECK-3 и подтверждение аппаратной остановки. Запуск на Chuwi остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T23:37:45+05:00 · Проверка независимого возврата в KVM

База ac4c30b9. В [стенде](run012/tl11/recovery/lab/) добавлена репетиция прерванной загрузки штатного образа OpenIndiana из №3. Отдельная запись для каждого старта, чистая копия диска, без сети гостя и проброса устройств. 4 локальных теста прошли. Проверка на runner ещё не проводилась. Модель загрузчика на RAM повторена, в 19 из 21 прерывания ключ разовой загрузки сохранялся. Считать bootonce гарантом возврата нельзя. В №4 paired в работе, stock ожидает. Проверка драйвера и запуск на Chuwi остаются HOLD. Следующий шаг — отдельный запрос recovery/lab/request.txt и проверка evidence/return.json. Правки GEM в параллельной работе здесь не менялись.

## GPU-RUN012 · TL11 · 2026-12-27T23:24:43+05:00 · Статическая приёмка OpenIndiana №3

[OpenIndiana №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) завершилась успешно на 185465e3. Для stock и paired проверены A0 и A1, все четыре ZIP, повторная сборка и проверка аналитического архива. [Linux №14](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52147626942) на 58debd76 прошёл сверку отчётов по 2212 объектам и 28 парам map/nm. [OpenIndiana №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) на ef12d9f0 ещё выполняется. Обе нативные ревизии предшествуют i_ddi_npe_view_v1.

Обновлены только результаты приёмки и четыре журнала. Исходники и запросы CI без изменений. [Протокол и SHA-256](run012/tl11/evidence/tl-review-oi3-linux14.md). Последняя задача от 22:59 остаётся открытой. Из корня репозитория проверить `git log -3 --oneline` и статус №4. Сохранить результат повторной проверки GEM на A0/A1 и пройти нативную квалификацию исправленного кандидата. Не дублировать активный запуск. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T22:59:27+05:00 · Локальная интеграция Gate и Linux №14

Драйвер 58debd76bf90ba6b1d7fa26c31ac6f4512a44b17, ветка agent/oi-intel-n150-gpu. [Linux №14](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52147626942) attempt 1, запрос 29e089d08ea66601e3e63ee032836d88007fb8ab, job 161250883191 SUCCESS. Артефакт 17991631092 ожидает сверки. Stock №3 на шаге 6, №4 ожидает. [Marco №6](run012/tl11/evidence/desktop-6.txt) SHA подтверждён, Xvfb 120/120 и два раза 72/72. Перепроверены 2D, 3D и четыре кодека после исправления EGLImage. Исправлена проверка параметров ld, владельцев SDK и соответствия view_v1 исходному коммиту. Пакетные тесты 10 групп PASS.

[Проверки Gate](run012/tl11/evidence/joined-58de.txt) на Linux. 116 пар ELF/depfile, совместная цепочка консоли с PCI и тремя страницами для A0/A1. Три подмены адресов перед возвратом оставляют память удержанной. Проверка 65536 вариантов ранней загрузки в памяти показывает риск повторного bootonce. Восстановлены и проверены изменения recovery из предыдущей сессии.

WIP. Новый тест first/followup/check.sh воспроизвёл изменение второй страницы внутри valid после сверки. Требуется переставить проверку владельца, повторно сверить состояние после observe, пересчитать trees.txt и повторить A0/A1. Полная предыдущая интеграция ещё продолжается. Не активировать i915n.

## GPU-RUN012 · TL11 · 2026-12-27T22:45:58+05:00 · GEM. Сравнение каждой страницы у владельца

WIP. База 3b7e3bdf1b3d49d269cfcb4ae4a8da8e13b2ecd8. [Marco №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52146078145) запрос 0cd8517c82b98c603093cec29837b90d8b199d2d, попытка 1, job 161245906773 SUCCESS. Артефакт 17991100774, серверный SHA-256 9f67c82b0a19bf6ae5e3976304dfcfa4dc5a5d2a832fee2e914abd3beb0660b2. Локальная сверка впереди.

Восстановлены восемь незаписанных файлов. На их основе [i915](run012/tl11/kernel/i915n_binding.inc) сверяет каждый элемент SG с wired DDI через LinuxKPI и новый символ rootnex i_ddi_npe_view_v1. Раздельные проверки IOVA, KVA, физических адресов и владельца. После отсоединения перед чтением или очисткой добавлена проверка HAT. Добавлены отказы при замене каждой из трёх страниц. Строгий stage и полный Linux запущены. Следом проверить A0 и A1, совместный тест iommu/chain.sh, новый SDK и нативную очередь. Создатель i915-представления всё ещё нужен. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T22:35:05+05:00 · Продолжение с 9007d438. Частный демонтаж и вывод кадров

Основа 9007d438b8fde24999a2cee49cd1a1d0f9ec4539, решение владельца от 27 декабря сохраняет TL11, автономные тесты и изолированные сборки. Физический запуск HOLD. При восстановлении совпали 200 сумм, 179 исходных файлов и база d1238e15. Четыре файла recovered уже вошли в 49c5063. [OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514), попытка 1, paired 161207420167 и два ZIP повторно проверены package/review.py по контракту 185465e3. Stock 161207419852 на шаге 6. [№4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) без jobs. Не дублировать.

[Локальные протоколы](run012/tl11/evidence/resume-9007.txt). При занятом частном DRM Rust возвращает EBUSY, drvdata теперь сохраняется. Запись RING_HWSTAM перенесена до возврата PTE при действующем forcewake. A0 и A1 по 72 отказа, 12 мутаций, 31 проверка PTE и 25 VMA. Перепроверены 40 пар ELF/depfile. Исправлены проверки вложений FBO, повтор после пропуска кадра Marco и запоздалый показ после ожидания GL. Воспроизведение через kernel/poststop.sh, kernel/teardown.sh, desktop2/check.sh, render/check.sh и media/check.sh. Тесты CPU и RAM. Следом отдельный запрос Marco, интеграция сравнения трёх страниц GEM и повтор полной сборки. Предыдущий Linux full остановился без финальной строки после npe.c. Результат не засчитывается.

## GPU-RUN012 · TL11 · 2026-12-27T22:12:51+05:00 · Нативный paired №3 подтверждён локально

[OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/job/161207420167), исходный 185465e367c63f598e2e082e552f24b62d3c905a, запрос 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7. [Независимая сверка двух ZIP](run012/tl11/evidence/oi-3-paired.txt) прошла. A0 и A1 по 14 ролей ELF, 1835 импортов модулей, 70 консоли, 20 определений SDK. Исправление framebuffer.h подтверждено в paired. За пределами пакета остаются пять компонентов ОС. Stock в работе, №4 ожидает.

В [проверке комплекта](run012/tl11/package/README-RU.md) теперь сверяются обе копии mapfile, флаги линковки, заголовки и манифесты SDK. [Результаты](run012/tl11/evidence/package-repeat.txt) содержат 4 отклонённые подмены на stock №2 и 8 групп тестов. Подсчёт экспортов в host_providers.py выполняется из контракта. Полный Linux повтор 460e3ce84a8f3be79fa2023b3ce7c490cfcbe931 запущен из чистой копии. В тесте на этом коде воспроизведено принятие изменённого физического адреса второй страницы при сохранённых IOVA и reservation. Следом сверить все три страницы у владельца, проверить отказ до эмиссии и повторить квалификацию нового кода. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T22:10:42+05:00 · Проверка последней ссылки на i915 GEM

Основа f24d25dfee69fba77d1b3fd3bf5a867170cf60c9, добавлен счётчик объектов i915 до последнего RCU. До освобождения GGTT допускается ровно один scratch, после — ноль. [Два варианта A0/A1 и 11 регрессий](run012/tl11/evidence/private-objects.txt), 71 отказ при демонтаже на ревизию. Изменённые единицы скомпилированы для stock и paired, headless и display. A0 5c99483665fc9bc2d3c3b73fd6a572edd180ade2, A1 c83aa6e1a7129ee5a7c7df3d6b6691257d9e7528. Смешанный прогон старого d7fe481 с изменённым poststop.c остановился на проверке private_objects. Полный повтор проводится из отдельной копии. В случае прерывания взять этот коммит целиком.

[OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/job/161207420167) paired SUCCESS, артефакты 17989455250 и 17988158563 ожидают проверки. Stock 161207419852 выполняется. №4 в очереди. Новое независимое ревью пакета выявило неполную сверку mapfile и двух манифестов. Следом повторить package/review.py на №3 по его контракту, закрепить идентичность страниц NPE и i915. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T21:56:05+05:00 · Проверены Linux №13 и освобождение VMA

Код d7fe481c9915df725f0541532244f642ca3d30d2. [Linux №13](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140358217) attempt 1, job 161227640341 SUCCESS, запрос ef12d9f0d52aaf68403a12bfa5a60c2cc35324ee. [Артефакт 17988820972](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140358217/artifacts/17988820972) SHA-256 c857853fb0fdf14e738e41e991ffa6a8b030cb0680c0c814cb1d1d519d094909 совпал. Сверены входные SHA, 2212 записей об объектах, 28 пар карт и таблиц символов в [четырёх вариантах](run012/tl11/evidence/linux-13.txt). В артефакте манифесты и отчёты, сами ELF проверял runner.

[Локальные протоколы](run012/tl11/evidence/local-d7fe481.txt) содержат A0/A1, 44 сценария жизненного цикла, 6144 искажённых слова на ревизию и 116 заново собранных объектов. Включён `bash run012/tl11/kernel/teardown.sh "$out/A0"`, затем A1. На ревизию пройдены 24 отказа PTE и 25 отказов VMA на стенде. Следом проверяется дополнительный контроль последнего отсоединения.

[OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) paired 161207420167 выполняется, stock 161207419852 в очереди. [OI №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) запрос 45b72c637896e3fe6e888f6f724f1182fb4c7fd0, исходный ef12d9f0d52aaf68403a12bfa5a60c2cc35324ee, очередь за №3. Не дублировать. Нужна проверка каждого профиля через package/review.py. HOLD до реального общего GEM, подтверждения остановки и отдельного решения владельца.

## GPU-RUN012 · TL11 · 2026-12-27T21:49:15+05:00 · Проверка фактического адреса записи перед BB_START и демонтаж GT

Ветка agent/oi-intel-n150-gpu, база 1e34292eb34f39c07aa6aa94cca61a421fc4aeef. Включены [привязка GEM](run012/tl11/kernel/i915n_binding.inc), [проверка VMA](run012/tl11/kernel/i915n_guard.inc), kernel/preemit.diff и kernel/teardown.diff. Обе ревизии восстановлены с обратным применением. A0 48cd2eaeeeae05c91b279b88fd0fe4b04330f207, A1 8d70394984b8b5afb07801e0433330e45866266e. Включение teardown устранило отсутствие объявления i915n_ggtt_restore. Во время параллельной правки GT предыдущая версия не приняла новую проверку класса движка и разошлась с деревом A0. Идёт повтор с новыми хешами.

На Linux воспроизведён ложный успех при отзыве в visit (134 до правки), исправлена проверка в lkpi_npe_submit, сверяется поколение после чтения результата. Стенд отклонил 21 позднюю подмену и повтор перед эмиссией. Внесены исправления GL и VPP, [проверка stock №2](run012/tl11/package/stock-52122133553.txt). Для повтора после stage.py выполнить `bash gpu-n150/run012/tl11/first/followup/check.sh "$out/A0"`, затем A1, интеграцию и обе матрицы. OI №3 run 52129015514 на момент запроса paired собирался, stock в очереди. Следующий кандидат на отдельную квалификацию.

HOLD. Связь реальных страниц Gate с типизированным представлением i915 ещё не создаётся. Обычный shmem без общей резервации отвергается. Нужен закрытый клиент и реализация проверки байтов команд, создатель владельца, служебные страницы GT в домене и подтверждение источников IDLE/DRAIN. Публичный путь и Gen12 guard сохранены.

## GPU-RUN012 · TL11 · 2026-12-27T21:40:24+05:00 · GEM в период посещения, проверки GT и результаты Marco

[Marco №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52138809726) attempt 1, job 161222634239 PASS. Код da1f2793934b6a50296e7644d3957a20f8a79825, запрос 6cf9adaddf54280c68e3f8aff25cf3973b53d7fb, [артефакт 17988310452](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52138809726/artifacts/17988310452) проверен e86eb55d1b8d4450fabdfec27fb921a9a8d8daa9b1d5c844f2bf48bd03557994, до 26.01.2027. [Журнал](run012/tl11/evidence/present-5.txt) содержит 120/120 и два прогона 72/72. Xvfb и CPU. OI №3 52129015514 по-прежнему paired step 6, stock queued. Не дублировать.

WIP. [LinuxKPI](run012/tl11/iommu/current.diff) выдаёт подлинную резервацию и IOVA только в синхронном вызове того же потока. Подготовлена проверка импорта в paired headless, потребитель ещё в работе. A0 74ba606005c130c579426e27da1990a87af287bb, A1 c02231f0967d63f1125de408252e5415d4e42ed2. Дополнены остановка движков, диагностика PM и контроль после forcewake. Воспроизведено принятие сброса одного движка, после правки прошли 65 отказов на стенде. Отдельный kernel/teardown.diff — черновик, не включён в stage. Усилены проверка зависимостей ELF, идентичность renderbuffer и инициализация GLES.

Продолжение — подключить lkpi_npe_gem_current к BIND и проверке запроса перед emit_bb_start, сверить дерево и пересобрать paired/stock. Воспроизведение `bash gpu-n150/run012/tl11/iommu/chain.sh "$run" "$run/isolation" "$console" "$out"`. Контроллер с настоящим оборудованием не опробован. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T21:36:45+05:00 · Видео после перемотки и проверка Present

База 49c506372182e23eb64b28582074ddd26ef743d7. В [media](run012/tl11/media) добавлен отсев кадров до целевого PTS перед VPP, проверены 25 программных перемоток на четырёх кодеках, ошибка синхронизации, EOF. В [marco](run012/tl11/marco) исправлен приём неизвестного режима CompleteNotify, добавлена проверка с декодированием H.264, прокруткой, перемещением и изменением размеров. Проверка с Xvfb требует отдельного запроса Marco для нового кода. Локально Xvfb отсутствует. Проверка Intel, аппаратного VPP и физической панели остаётся открытой.

Дальше проверить `git log -1 -- gpu-n150/run012/tl11/marco/request.txt`, сверить jobs OI №3 и запросить только новую проверку Marco. Новый драйвер с проверкой частного GEM и остановки ещё в работе. Последний опубликованный код ядра 8562d3a223a997d377174eaa26acc34f51e47178. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T21:33:38+05:00 · Повтор ABI и восстановление четырёх файлов

Ветка agent/oi-intel-n150-gpu, база b9be0cad1333439bf65959887b6ed48f7741b740, драйвер 8562d3a223a997d377174eaa26acc34f51e47178. Владелец подтвердил продолжение TL11, локальные и изолированные сборки, публикацию. Физический запуск HOLD. Сверено 200/200 SHA-256 и 179/179 файлов Git. Патч e01ea4c5e58fd3d2decbba20458f12027e10b64f4fe9411642a08c8cce41fd2c интегрирован после проверки в обоих направлениях. [Повтор на Linux](run012/tl11/evidence/resume-maps.txt) прошёл 244 отрицательных случая и четыре частичных линковки на архивных объектах. На первом запуске был неверный каталог paired, исправлен вход. Восстановлены A0/A1, Gate, DDI из TL10.

[OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) attempt 1 для 185465e367c63f598e2e082e552f24b62d3c905a через 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7. Stock 161207419852 queued, paired 161207420167 собирает модули, архивов ещё нет. Linux №12 PASS не повторять. Дальше сверить обе jobs и артефакты, выполнить `python3 -IB gpu-n150/run012/tl11/stage.py "$work/candidate" "$out"`. Развязаны GEM у посетителя и объект shmem в CHECK-3. Следующий шаг — связать конкретную резервацию, IOVA, VMA и поколение до эмиссии, проверить остановку и границы возврата ресурсов.

## GPU-RUN012 · TL11 · 2026-12-27T21:19:44+05:00 · Передача после частной регистрации DRM

Ветка `agent/oi-intel-n150-gpu`. Код `8562d3a223a997d377174eaa26acc34f51e47178`, запрос Linux `d1238e1511c5e516381eedde1383f32ddeae0f1a`. [Поручение](run012/tl11/handoff-8562d3a2/00-PROMPT-RU.txt) · [Состояние и следующий шаг](run012/tl11/handoff-8562d3a2/02-STATE-RU.md) · [SHA, задачи и артефакты](run012/tl11/handoff-8562d3a2/evidence/ci.json).

[Linux №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52134181923) PASS, job 161207808615, 2212/2212 пар ELF и depfile в A0/A1 stock и paired. [OpenIndiana №2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52122133553) stock PASS, paired FAIL на sys/framebuffer.h при сборке vgatext.o. [OpenIndiana №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) проверяет исправление 185465e3. На момент записи native (stock) 161207419852 queued, native (paired) 161207420167 in_progress. №3 предшествует коду 8562d3a2.

На чистом d1238e15 [integrate.sh full](run012/tl11/handoff-8562d3a2/evidence/linux-full.txt) завершился с кодом 0. Пройдены стендовые проверки GEM, IRQ/MSI, пяти функций CHECK-3 и программное декодирование четырёх форматов. [Восстановленные изменения](run012/tl11/handoff-8562d3a2/recovered/TL11-lkpi-maps.patch) сохранены отдельным патчем, без изменения исходников в ветке. Проверены прямое и обратное применение, 244 отрицательных сценария mapfile и 4 частичные линковки на сохранённых объектах. Валидация paired на нативном кандидате ещё нужна.

Сохранены незакоммиченные правки ci/linkage.py, iommu/linked.sh, linux/README-RU.md и evidence/lkpi-maps.log. Новая проверка сверяет обе копии карт экспортов и импортов и аргументы ld. Восстановлен тест recheck_maps.py. Сам драйвер остаётся на 8562d3a2.

Из корня свежего checkout выполни `python3 -IB gpu-n150/run012/tl11/handoff-8562d3a2/04-VERIFY.py .`. Проверь обе задачи №3, затем сравни и интегрируй патч. Старый запрос Linux уже исполнен. Свяжи частный GEM и проверенный GPU-адрес с одной отправкой и конкретным fence. Заверши остановку GT, MMIO и GGTT. До доказательства IDLE, DRAIN, сохранения консоли и возврата BE физический запуск остаётся HOLD. Новый CI этим коммитом не запускался.

## GPU-RUN012 · TL11 · 2026-12-27T20:59:41+05:00 · Частная регистрация и проверка эпохи до и после CLAIM

База 38df5b629796d3e1ec77e323455056b913e0c3c4. Предыдущий Linux #11 52132980910 job 161203941795 PASS 2212/2212. SHA256 архива 8765eaf34824da95aa906e5ec3b4ab9bac115618382d7ea02bbcefc88490bedc. Native #2 52122133553 stock работает, #3 52129015514 в очереди.

Деревья A0 5f07aaca1c0061c7407b81994c395ded51b40955 и A1 9fff174b3a595c9575fc8ea264001df07a8f60f3. Выделена частная регистрация без sysfs и пользовательских узлов. Повторно проверяются поколение, роль, выдача MASTER и исходный DRM. Конфигурация GuC в штатном профиле и защита Gen12 сохранены. По 8 отказов до GT, 16 при регистрации, контроль публичного пути и отзыва, повтор 12 + 41 сценария на стенде, контроль FMA и 20 затронутых TU. См. evidence/private-registration.log.

Первая открытая задача — привязать реального единственного держателя частного GEM с подтверждённым адресом к проверяемому заданию. До появления контроллера и физической проверки IDLE и DRAIN запрещено считать регистрацию и полный демонтаж успешными. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса повторной проверки обоих профилей. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T20:56:10+05:00 · Завершение IRQ и MSI после UNBIND

База 5f1037bb6f62947137685ad636ac0cfb3d81252b, Linux #11 52132980910. Деревья A0 ea2ecea8628376874573228dd712504071ae275c, A1 dee01de4761e20e5057667f0e4232dbb8fa56665. Реализованы lkpi_npe_unbinding, строгое снятие IRQ/MSI и закрытие drm_dev_enter через SRCU. Во время создания GEM могла измениться консоль. Добавлены повторная проверка полномочий перед visit и три отрицательные проверки. На каждом варианте 12 probe, 41 сценарий жизненного цикла, 3 режима IRQ и 48 отказов, шесть намеренных дефектов отклонены. Аппаратура моделировалась. Linux 20 затронутых TU и частичные линки прошли. См. evidence/poststop.log.

В полном прогоне adc3ff81 проверка FMA остановилась на старом идентификаторе lkpi_pci.c. Повтор с правильным cb9c8cab продолжился. На новом срезе идентификатор 50323999, отдельный прогон FMA на A0/A1 прошёл. Включено в интеграцию и CI. Native #2 52122133553, очередь #3 52129015514. Открыта регистрация частного экземпляра без sysfs и открытых minor, далее завершение GT/MMIO/GGTT. После снятия IRQ по-прежнему EOPNOTSUPP с удержанием drvdata. Следующая команда bash "$v/integrate.sh" "$base" "$ten" "$out" "$inputs" full с новым out. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T20:49:45+05:00 · Закрытие частного входа при отмене

База 199ba57324f189f17d4cddef0ff25cb9347877db. A0 9cb01bf4f9e8115880570a219e117c60a1341e8e, A1 513476896d1f6cb934297e5a9e2a30c444918dee. Отдельная атомарная отсечка на входе в submit и непосредственно перед visit закрывает путь из watchdog даже до CPU revoke. Проверка поколения до остановки отличает ошибку EIO от временно занятого резерва. Из remove повторно войти в visit нельзя. Стенд с ASan и UBSan прошёл 12 probe и 38 сценариев на каждом варианте, включая отмену до первого visit, возврат EBUSY до SEAL, неверное поколение, гонку инициализации объекта. Первую попытку со stdbuf прервал конфликт порядка загрузки ASan, повтор без stdbuf прошёл. Компиляция 16 затронутых TU и отдельные тесты STOP прошли. См. evidence/cutoff.log.

Начат полный локальный повтор с новой версией LinuxKPI. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса повторной проверки обоих профилей. Native #2 52122133553 stock работает, #3 52129015514 в очереди. Открыт подтверждённый переход UNBIND к освобождению IRQ и MSI. При потере идентичности или при незавершённом демонтаже память остаётся закреплённой. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T20:46:09+05:00 · Прямой STOP в NPE, повтор аудита GuC, Marco #4

База 0a49a38a4c61c6101178972ca0277d2a4e54d396. A0 6798d5b56afb964066f1bb277876683415ed84f3, A1 a36a59267fa4d0c12cd3db5f7032dea67382a978. В CHECK-3 удалён ввод готовых флагов STOP из таблицы владельца. Поколения QUIESCE и DRAIN получаются внутри LinuxKPI. Приём требует CONSUMED, чтения COMMAND и UNBIND. Добавлены два контроля remove и перенос ошибок через void callback, повтор EBUSY до SEAL. Исправлены доступность прототипа, ошибочный нулевой статус после отзыва CPU, оставшееся состояние RUNNING, поздние G2H и занятые порты EXECLISTS. Две узкие пересборки по 8 ELF, на вариант по 60 отказов HALT, 34 сценария планировщика, 12 probe и 34 сценария жизненного цикла с тестовым драйвером. См. evidence/quiesce.log.

Marco #4 52132199678 job 161201456738 PASS, архив 17985445605. На Xvfb 120 Complete и 120 Idle, 36 RGB, тест FFmpeg 36 синхронизаций и 33 передачи, аппаратная часть VA моделируется. См. evidence/marco-52132199678.log. Native #2 работает, #3 ожидает.

Первая открытая задача после повторного аудита — прекращение новых обращений LKPI при независимой отмене до remove и различение неверного поколения от EBUSY. Затем общий демонтаж с IRQ и drvdata, получение физических подтверждений от панели и DMA. Команда bash "$v/iommu/chain.sh" "$run" "$run/isolation" "$run/console-repeat" "$run/chain-repeat" из iommu/README-RU.md. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T20:43:20+05:00 · Управление очередью видеокадров по времени звука

На c276604b93b89abeea8f8de3f5b3367877d3f21d исправлена передача в VPP кадров с уже истёкшим интервалом показа. При наличии внешних аудиочасов декодер удерживает одну ссылку AVFrame и сравнивает время с PTS следующего синхронизированного кадра. Обновлены счётчики n150_screen, клиенты пересобираются вместе с заголовком. Последний кадр отправляется в VPP. Контроль с опережением звука на 120 мс раньше передавал 36 кадров, теперь 33 из 36, ровно с индекса 3. Проверены VFR и EOF, ошибки часов и освобождение ссылок. Прошли четыре CPU-эталона по 12 кадров с PTS и цветом. В проверке H.264 с дорожкой PCM и смещением на 10 часов использованы реальные FFmpeg и AVFrame, часы и VA моделировались. Доказательство в evidence/avsync.log.

Первый незавершённый шаг — повтор на Xvfb с Ubuntu и контроль выбора кадров. Команда git rev-parse HEAD > gpu-n150/run012/tl11/marco/request.txt и коммит запроса. Для Intel по-прежнему требуются VCS, действительные аудиочасы, подтверждение декодирования и вывода. Нативный прогон 52122133553 и очередь 52129015514 сохраняются.

## GPU-RUN012 · TL11 · 2026-12-27T20:41:06+05:00 · Повтор full и Linux #10, замечания проверки остановки

На 7a5ec39b0500ef817cafc9f7d2e61b78e6b5254b (код 0952dd82d8dfbde0099b340186cc795d5bda9916) Linux #10 52131091776 job 161197899093 завершил stock и paired, 2212 ELF с зависимостями. SHA256 архива e86e35cb4c4d0be724ec30c8d8603ad721752ed3cca01798943c4af0a19f5622. См. evidence/linux-52131091776.log. Native #2 stock 161176743768 выполняется, #3 52129015514 в очереди.

Полный локальный прогон 805874e6 завершён. На A0 и A1 повторены 7 × 12, 8 откатов, пять отказов, связки Gate и NPE, владелец, Rust DRM и стендовые операции GEM. Дополнительно выполнены console.sh, chain.sh и rust.sh, см. evidence/regression-805874e6.log. Реальной графики Intel на стендах нет.

Аудит нашёл несогласованное состояние RUNNING после сброса GuC, неучтённое позднее событие G2H и непроверенные порты EXECLISTS. Исправления и прямой вызов LinuxKPI для двух раздельных подтверждений готовятся. При первой узкой сборке выявлен прототип, доступный только с LKPI_NPE_RETIRE. Для повторной проверки используется также IMMU_NPE_RETIRE. Первая незавершённая задача — проверить переход в STOP при удержанной PCI-резервации, затем повторить интеграцию. Команда из корня bash gpu-n150/run012/tl11/kernel/halt.sh "$view/work/A0" и аналогично для A1. Загрузка на Chuwi остаётся закрытой.

## GPU-RUN012 · TL11 · 2026-12-27T20:34:21+05:00 · Вспомогательный GuC и Linux #9

На 324221a33f15a025f5517a0f933410d2f6e25594 (код 805874e6df33897792505a27f9a7ffc81239a3be) Linux #9 52130174771 job 161194919566 завершил оба профиля, 2212 ELF с файлами зависимостей. SHA256 архива 3d87cba091ad1f143ca8df00915bb9aea540cd93a0ac29d17c3fff20947566ba. См. evidence/linux-52130174771.log.

Новый срез A0 e65a9c73ff83cee44cdb86a18842208dbc968879 и A1 ae860a520ff3137688657cf4fc0ab2924c9ee1ff добавляет контроль очередей, работ и прерываний, закрытие CT, сброс домена вспомогательного GuC и повторную проверку MIA. Только headless, не применяется при активных HuC, GuC submission или GuC RC. В evidence/aux.log результаты 20 затронутых TU и по 50 отказов STOP, 34 сценария планировщика на вариант, регистры в RAM. Реальный владелец, IDLE и DRAIN до выдачи разрешения на демонтаж всё ещё необходимы.

Native #2 stock job 161176743768 работает. Запрос #3 52129015514 ожидает. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса повторной сборки. Первая открытая задача — связать подтверждения от держателя устройства с CHECK-3. HOLD для загрузки.

## GPU-RUN012 · TL11 · 2026-12-27T20:27:10+05:00 · Управляемая остановка командных процессоров в CHECK-3

База d90586cb54b818a207c27dfb4f37a5e359f1e378. Деревья A0 d7cf39512ae77bff9cc78b4d5e495f86aa86f920, A1 77c9ce6ca8e0a8658b65b4b61ebda88c32aadea6. Добавлены проверка зарезервированного потока, закрытие IRQ, удержание PM/forcewake, обход всех движков, STOP_RING, две сверки состояния и вызов отмены из remove. Сбой первой сборки из-за недостающего gt/intel_engine_regs.h устранён. Повторены 12 затронутых TU и частичные линки, на каждом варианте 3 движка, повтор без записи, 36 отказов, отзыв CPU и контроль GEM. См. evidence/halt.log. На стенде используются регистры в RAM. Реальный backend панели, исполнение команд и остановка работающего GuC не доказаны. Отзыв общего GT и GGTT запрещён до полного подтверждения.

Native #2 stock 161176743768 выполняется, #3 52129015514 в очереди. Начата полная локальная интеграция текущего среза. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса. Первая открытая задача — повтор квалификации этой версии и передача от владельца при удержанном GT. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T20:24:58+05:00 · Linux #8 PASS и контроль поставщиков DRM на обеих системах

База 86faeae39f8489a575e15815067d7993e1781807. Linux #8 52128836227 job 161190629922 PASS, 2212 ELF с зависимостями, исходники 18bf6ee48cc6241b23621e5a4cb909d3ca537b0b. Артефакт 17984470190 SHA256 8ef9dcf9e7f180e2bb6869d2b1b77cdfabff80ebd0fe94a199834d5fc04e15e8. Повтор integrate.sh full для ff52328a с пятым WAIT прошёл. Завершена локальная сборка 82add503 C и Rust и частичные линки обоих профилей с проверкой 05-ABI. См. evidence/regression-ff52328a.log.

В ci/linkage.py, linux/drm_abi.py, linux/matrix.py и iommu/linked.sh добавлены проверки импортов, типов, видимости и однозначного поставщика новых функций. Срез Rust 8232a79d / ae578458 и узкая C-сборка для четырёх вариантов прошли, 604 отрицательных проверки строк, 16 профилей, 12 модификаций ELF. Контроль старых 12 нативных модулей stock #1 отклонил оба drm_core без drm_illumos_npe_register. Уточнена диагностика C, в лог попадает первая ошибка. Проверка host_console извлекает флаги из Makefile. См. evidence/drm-abi.log.

Native #2 stock выполняется, #3 52129015514 в очереди. Следующая команда gh run view 52122133553 --repo Cadiocto/WhateverXe-MiniBook-X-N150. Первая открытая задача — проверка остановки командных процессоров и обработка ошибок сопряжения с владельцем. Установка HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T20:20:10+05:00 · Изоляция приватной регистрации в Rust DRM и нативный запрос №3

HEAD 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7. Native #3 52129015514 запрошен для 185465e367c63f598e2e082e552f24b62d3c905a в очередь после #2. В составе #3 есть исправление vgatext, контроль всех диапазонов CHECK-3 и scheduler.diff. Проверены обе частичные описи #2 (56 и 59 файлов), нативные 16 определений и 5 импортов. Связка с исправленным vgatext.o на Linux проходит 69 проверок наличия и 69 отказов при удалении поставщика. См. evidence/paired-52122133553-abi.log.

Вызов прежней библиотеки на DDI в памяти выявил регистрацию очередей и SyncCore под major консоли. В новых A0 8232a79d70a2006e0c19e6eda77c15622a1330ad и A1 ae578458667407a5d6f6300ed598f538a67164ac исправлены разделение регистрации, запрет обычных DMA, mmap и публикации при частном владении. Два обычных и два парных архива собраны, выполнены 4 частичных линковки, 10 исполнений C ABI настоящей libdrm_module.a, повторено на копии из stage.py. Работают контроли обычного card0/renderD128 и обработки последнего put частного объекта 12288 байт. См. evidence/private-rust.log. Эта новая версия Rust появилась после заказа #3 и требует отдельной нативной проверки.

Следующая команда bash "$v/iommu/rust.sh" "$next/integration" "$next/stock/rust" "$next/rust-exec". Первая открытая задача — связать подтверждённую остановку движков с резервированием до отзыва. Установка HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T20:18:06+05:00 · Парный Makefile vgatext и повторная подготовка SDK

HEAD 15cbeec8102fb9a73da1e7b9cfb723e5d665d3bf, код 18bf6ee48cc6241b23621e5a4cb909d3ca537b0b. Linux #8 52128836227 job 161190629922 начался. Native #2 52122133553 stock выполняется после отказа paired. На наборе флагов из лога vgatext, адаптированном для компилятора Linux, получена та же первая ошибка, что и у OpenIndiana. В приватном профиле VGATEXT_FLAGS_yes теперь включает путь i86pc. Для stock пути без изменений. На тех же входах vgatext.o собирается после исправления. Новый native/prepare.py контролирует путь в реальном Makefile, присутствие framebuffer.h в c893 и обратную применимость. Парный профиль с деревьями ad647742 / 0d837af3, 7e4ca3d5 проверен. См. evidence/vgatext-rebuild.log.

Далее git rev-parse HEAD > gpu-n150/run012/tl11/ci/request.txt и коммит запроса #3 в очередь единственной VM. Первая открытая задача — нативный парный SDK и проверка приватной связки. Реальные GT и работа на панели пока не подтверждены. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T20:16:26+05:00 · Контроль всех VMA CHECK-3 и остановка очередей после CSB

База ff52328a25b68e6c06009c40b5acdb96ab805761, новые A0 ad6477420935ff89b20c99c29a90cdef82655094 и A1 0d837af39957642f00b1c532c6260d665f61a474. Запрос Iris из собранной приватной Mesa повторён с размерами 9 объектов и длиной 768 байт. В обоих вариантах проверены диапазоны всех привязок в общей VM, 16 отказов по изменениям VMA, 27 отказов при приёме, чтение GEM и остановка. Конечный проверяющий в тесте обязан отказать в отправке. Программный путь не подтверждает исполнение GPU.

В планировщике GT, execlists и GuC CT устранена работа после STOP. По 19 сценариев на базовом и 34 на исправленном варианте. При позднем tasklet чтений CSB 2 → 0, reset 1 → 0, извлечений 1 → 0. Повторены 56 ELF и пар зависимостей по четырём комбинациям. См. evidence/scheduler.log. Задержанные ссылки сохраняются до полного подтверждения остановки.

Native #2 52122133553 на b4876b8d1536c88f8b9be91641c031ce67f3b259 paired job 161176744066 FAIL в vgatext.o, нет sys/framebuffer.h из i86pc. См. evidence/paired-52122133553.log, артефакт 17983742345. Stock job 161176743768 начался. Следующая задача — исправить путь include парного vgatext в сборке и проверить без ручной подстановки. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса. HOLD на установку.

## GPU-RUN012 · TL11 · 2026-12-27T20:08:12+05:00 · Раздельный DRAIN на VT-d и операции владельца после probe

База 0d8db89f16f4834fc8c15cfd907296cfbc4934cf, Linux #7 52126960601 job 161184631779 PASS 2212/2212 для 48bc8cdcb2cd56434040dbb11d7d267dce9f3131. Артефакт 17983143185 SHA256 fde8f98478b195138c6109fe5d461548c91b7d47ee29a9b021b332ddd4ab74f0. Независимый повтор desktop2 40 кадров, 9 отказов и прежние 12 кадров PASS на CPU.

Gate 7e4ca3d5cac929b93661fbbb394a06741b722ea0. Отдельная пара DR+DW и WAIT после REVOKE, собственный адрес №5, контроль дескрипторов и повторное чтение при CONSUMED. Десять новых отказов на каждом A0/A1 удержали память. Сохранены обязательные независимые наблюдения GT, шины и рабочего вывода. Добавлены lkpi_npe_submit и lkpi_npe_shutdown, разрешение CLAIM только после проверки частной регистрации DRM, сохранение ссылок при неопределённом исходе remove. 20 сценариев жизненного цикла с заменой драйвера на стенде, 17 STOP и 4 частичных линковки с Rust прошли. См. evidence/drain-7e4ca3d5.log.

Текущие A0 26fc7012413ac4f451c92b8dfb2bbbcd358888cf, A1 d8ffc007c23c0a7253f8242742f9e5e9b7993c33. Идёт bash "$v/integrate.sh" "$base" "$ten" "$next/full" "$inputs" full на отдельной копии. Native #2 52122133553 paired собирается. Следующая задача — повторная сборка с закрытием поздних очередей GT и GuC. Штатный запрет Gen12 сохранён. HOLD, ускорение и физическая работа не подтверждены.

## GPU-RUN012 · TL11 · 2026-12-27T20:01:08+05:00 · Частный probe, регистрация Rust DRM и прокрутка вместе с 3D

База 583b60d93e831345fd34b5fce0dfb839072b1df3. Новые A0 7540264e0be68f5cafea671a19e5a8149bc7b8e0 и A1 73bb6fde12e79ca993c45af86668c5e8c2de66a8. После DDI резервированный поток может вызвать lkpi_npe_probe с проверкой dev_ops, BDF, удержанием модуля и сохранением vgatext. Для этого пути Rust принимает частный DevInfo без minors и замены владельца узла. Проверены 12 сценариев с двойником драйвера на каждом, 16 C объектов, 4 Rust-архива и 4 частичные линковки PCI/DRM/Rust. См. evidence/probe.log. Нет автоматического CLAIM. Ограничение Gen12 сохранено.

В desktop2 реализованы перенос неизменённых пикселей при прокрутке, обновление двух буферов разного возраста и совместный вывод 3D через общий EGL-контекст, включая поворот. Проверка 40 кадров, 92160000 пикселей, две отмены и 9 отрицательных случаев на llvmpipe. Повтор основного теста подтвердил результат. Это функциональный контроль на CPU, скорости аппаратного вывода и MATE он не измеряет.

Native #2 52122133553 продолжает сборку paired. Первая открытая задача — привязка зарезервированного probe к активному владельцу и остановке. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса. Установка HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T19:52:35+05:00 · Linux #6 и полная проверка DDI на фиксированной копии

На HEAD 1df9ddbd55b3fb8d6c4da206f32d81feb788d94d завершена проверка предыдущего среза 82add50395aff03db0bb7d6bd7532a15ecda3299. Полный integrate.sh full прошёл из отдельной копии от восстановления A0/A1 до рабочего стола и видео. Включено 84 сценария на каждом, проверены отмена и чтение GEM. Остаток прежнего 55c8f303 из git archive тоже завершился успешно. Linux #6 dbf6e88aa1db7a1171707b3e678e9b302ba28e1f run 52124508852 job 161176816364 PASS 546+560 в каждом из двух профилей. Артефакт 17982381380 SHA256 ec66155aa9753a37224bc8ccd3a2ca1d42b1bbc09b2615b0487ddb785568593d. См. evidence/integration-4b83acfa.log и evidence/linux-52124508852.log.

Идёт новая локальная сборка C и Rust при CARGO_BUILD_JOBS=1, после неё bash "$v/../tl10/verify-links.sh" "$next/stock" "$next/paired" "$next/integration/tests". Native #2 52122133553 paired собирается в VM. Первая открытая задача — отдельное подтверждение DR и DW после отзыва, устранение гонок поздней работы GT. Инженерный статус HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T19:45:03+05:00 · Native #1 stock PASS, защита от повторного STOP

HEAD dbf6e88aa1db7a1171707b3e678e9b302ba28e1f. Linux #6 52124508852 job 161176816364 выполняется для 82add50395aff03db0bb7d6bd7532a15ecda3299. На повторе старого 55c8f303 после PASS TL09 смешались версии теста owner и PCI. Получен record undeclared. Прогон оставшихся шагов возобновлён из git archive 55c8f303. Для 82add503 запущена полная проверка в зафиксированной копии.

Нативный #1 52116929092 на 216aa468ff48071682b843b93c755c9e0ddf7547, stock 161152601678 PASS в VM OpenIndiana. Артефакты 17981923415 и 17981349166 проверены, 344 и 2413 файлов. 12 модулей ELF64, A0 536/536 и A1 550/550, варианты 158/292 и 165/299. Парный профиль #1 FAIL на inline. Нативный #2 52122133553 на b4876b8d1536c88f8b9be91641c031ce67f3b259 стартовал, paired 161176744066, stock 161176743768. Новый package/review.py проверяет оба профиля одной попытки. 3 группы прошли. Выпуск #1 отвергнут. Подробности и SHA в evidence/stock-52116929092.log.

Повторён дефект в пяти сценариях позднего отказа PCI. Исправлен повтор уже потреблённого STOP, если проверка после возврата владельца не прошла. При невалидном результате ссылки остаются закреплены. EBUSY до потребления допускает повтор. До и после на A0/A1 с UBSan в evidence/consumed.log. Деревья 9a27fbd270f56d49c792c7660c951abf538d7349 и 60e520d4e92f2307c52f87af8cbba41fc3e6b2b1. Следующая команда gh run view 52122133553 --repo Cadiocto/WhateverXe-MiniBook-X-N150. Первая открытая задача — парный профиль, затем дополнительный контроль DRAIN и позднего tasklet. HOLD до проверки полного аппаратного пути.

## GPU-RUN012 · TL11 · 2026-12-27T19:41:15+05:00 · Частный DMA через DDI, LinuxKPI и резервирование GEM

База f406606ae1218e496efc2fac6a22802261b3b677. Gate 4b83acfa3d219ae8c4d6ba980c0e29a9a485ca5c, A0 d5af757da63e121e4fbd5f87a8a75161ab003233 и A1 61e387992a377de261f47d92b6950febad0c962e. Gate выделяет три страницы через root_devinfo, проверяет каждый PFN, строит собственную XLATE, допускает однократное освобождение после CONSUMED. LinuxKPI проверяет CLAIM и закрытие ввода-вывода, передаёт объект через lkpi_drm_private_init, держит ссылку до проверки fence и токена. vgatext требует точного состояния PCI_COMMAND при DRAIN.

Прямой и обратный патч, 84 сценария на каждом, FMA, 39/48 бит, 18 проверок DDI и 11 активного пути на каждом, 5 импортов и 9 точек входа PASS. См. evidence/ddi-4b83acfa.log. Это связанный стенд в памяти, DRM, регистры и источники завершения в нём имитируются. Начата полная повторная проверка в отдельной копии. Native 52116929092 stock выполняется, 52122133553 ждёт VM. Первая открытая задача — связать удержание модуля и probe без потери vgatext. Аудит выявил возможный повтор STOP при ошибке проверки PCI после успеха поставщика. Исправление проверяется отдельно. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса. HOLD, ускорение не доказано.

## GPU-RUN012 · TL11 · 2026-12-27T19:40:09+05:00 · Проверка 3D, глубины и вывода на повёрнутую панель

HEAD bb7ec391ef1d3a6736348e05ae96eb714765a953. В render/ вошли рабочая GLES-сцена, отдельный расчёт видимости, контроль очереди, поворота и MSAA. Линковка с приватными libEGL и libGLESv2 успешна. В двух запусках на llvmpipe прошли 12 кадров по 2304000 пикселей, четыре отсчёта MSAA, перекрытия, альфа и девять отказов. Расширенный перебор всех 64 положений во временном клиенте дал 147456000 совпавших пикселей. См. evidence/scene.log. Реальные Iris, DRI3 и панель остаются открытыми.

Native #1 52116929092 stock выполняется, #2 52122133553 ждёт VM. На отдельной копии начат повтор полной интеграции DDI → LinuxKPI, текущая точка — передача активного GEM. Следующая проверка bash "$v/render/check.sh" "$work/desktop-actual/tl11" "$mesa" "$headers/usr/include" "$work/render-next" "$build". Установка и загрузка HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T19:35:51+05:00 · Linux #5 PASS, отмена CHECK-3 и возврат при зависании

HEAD 3c32c4c45e3377c440badc3129e28d03d4f7429f, код 55c8f3033bab42f54c360d16c15652b40ec2091b. Linux #5 52123000156 job 161172009954 PASS, 2212/2212. Артефакт 17981831165 SHA256 aeb42824d1f8cec1b785ee91b7dfe7dc5a8d3e496189847ef5368a14a03c0a86. Связанные RAM-проверки с актуальными 8afe07c4/41f023ff и 591b9ea7 прошли на обоих, включая 84 отказа и 39/48 бит до STOP. Полный интеграционный прогон 689d4906 завершён, повтор для 55c8f303 выполняется.

Теперь владелец закрывает допуск до попытки занять блокировку CHECK-3. При конкуренции возвращается EBUSY. Отсутствие BEGIN, зависшая ссылка и подмена итогового поколения не подтверждают STOP. Новые A0 19a6e878a777b64bb0266381743d586950d66e9d и A1 dd4a29996cf0bc98f658cc4a4e32875a459a9d04 прошли повторную сборку 16 затронутых TU и проверки отмены, чтения GEM, irq_work и допуска фактического запроса Iris на no-op.

В recovery/ добавлены независимый план возврата и 65536 комбинаций потери состояния Loader на исходниках c893. В 9920 пробный выбор повторился, в 10880 возник при второй загрузке, все 4096 чистых вариантов с выбором в памяти вернулись к исходному. Проверка загрузчика с имитацией меток, без EFI и реальных дисков. Команда python3 -IB gpu-n150/run012/tl11/recovery/check.py ../gate.

Native #1 stock ещё выполняется, #2 52122133553 ждёт VM. Первая открытая задача — парный SDK и подтверждённое владение DMA до реального GT. Следующая команда gh run view 52116929092 --repo Cadiocto/WhateverXe-MiniBook-X-N150. HOLD на установку.

## GPU-RUN012 · TL11 · 2026-12-27T19:29:06+05:00 · Два уровня адресации VT-d, повторный XPresent и VPP

HEAD ed71c7b6af6c961cf7a35ad34b67fd806a83cb29, код 22e4cba6101c7a173e1ca63da2eab564373a148b. Marco #3 52122670681 job 161170939508 прошёл. В Xvfb 120 Complete и 120 Idle без пропусков, 2304000 совпавших пикселей. Два окна с 36 кадрами RGB по PTS 25 fps, 72 Copy Complete и 72 Idle. До события второго окна p50/p95/p99 32499/39681/39684 мкс. Это протокольный тест, аппаратные задержки неизвестны. В n150_video_process проверены порядок sync и export, 1 успех и 15 симулированных ошибок VPP. Контроли CPU для четырёх форматов пройдены повторно.

Новая Gate 591b9ea79bf5f96f083cffbc28728047b444609c поддерживает 39 и 48 бит с проверкой допустимой ширины, точной глубины дерева и неизменности активной поверхности. Варианты A0 8afe07c4962e43f51c4e24df2459e4cc499c8b7a и A1 41f023ff3da123b2ffbc6649dbf3b77bc1be7db2 вместо создания массива fence под блокировками объекта и сеанса вызывают dma_resv_test_signaled под успешно захваченным резервированием. Для обоих повторены контроль GEM, irq_work и приём запроса приватной Mesa. 24 затронутых TU и частичные линки прошли. Проверки Gate, vgatext и LinuxKPI для 39/48 бит и отказов см. evidence/isolation-591b9ea7.log.

Native #1 stock ещё работает, native #2 52122133553 ждёт своей очереди, это срез 8fbae6f5. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса. Для активного выделения на стороне владельца не закрыт конфликт обычного ddi_dma_alloc_handle с карантином UNITY. Работоспособность устройства и ускорение не доказаны.

## GPU-RUN012 · TL11 · 2026-12-27T19:25:57+05:00 · Linux #4 PASS, реальный запрос Iris на no-op и аудит проигрывателя

HEAD b4876b8d1536c88f8b9be91641c031ce67f3b259, код a80451c280b60562dc2b240663feac080a4a6f50. Linux #4 52121804884 job 161168176015 PASS 2212/2212. Артефакт 17981182982 SHA256 deaadb02102f9310567154e5cee16993434ee5111c767707dfa8225d36430025. На 656b25d0/e2990a42/8fbae6f5 повторно прошли 84 сценария на каждом A0/A1, 8 откатов, сбои IDLE/QI/DRAIN, профиль XLATE, связанный vgatext до STOP. Локально завершена исходная база 715b38bb, 2212 C, 4 Rust, verify-links.sh и исправленный 05-ABI.sh. На 1a01a1f завершён прогон по частям с повтором CPU-композиции после тайм-аута. Актуальные следы в gpu-n150/run012/tl11/evidence.

Из одного дерева собраны частные libgallium-26.2.7.so, libEGL, libGLESv2 и libgbm. Вариант клиента с прямой зависимостью и 17 сценариями прошёл. В тесте без устройства реальная Mesa сформировала один EXECBUFFER2 (768 байт, 9 BO, контекст 1, цель 14, сигнал 3). Извлечённый код i915 на обоих вариантах принял этот формат, отказал на повторе и смене доступа. В no-op намеренно нет исполнения и свидетельств JOB/STOP. В media исправлены ожидание единственного буфера, PTS и опора на часы звука, добавлены проверки цветовых меток и crop. Измерений VCS, частоты кадров и плавности на 46D4 нет.

Native #1 stock ещё выполняется, #2 52122133553 pending по общему ограничению одной VM. Команда gh run view 52122133553 --repo Cadiocto/WhateverXe-MiniBook-X-N150. Следующая работа — исключить выделение под блокировкой при сверке GEM, проверить 39/48-битные таблицы и связать владеющий памятью путь с аппаратным GT. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T19:21:50+05:00 · Повторная нативная сборка i86pc/amd64

HEAD 00e8c5131ed28694d6f4dd76925ece8c92ea0804, код 4a14dae9f1624d202af347a2cd10cd808e74b6a1. Linux #4 52121804884 job 161168176015 запущен. Для 656b25d0/e2990a42 собраны и частично слинкованы 24 затронутых TU из точных деревьев, после исправления пути временного каталога A1. Прежняя проверка ошибочно определяла имя временной копии как A0, проверку количества не ослабляли. Обе сборочные копии прошли локальный runtime.sh, в том числе 5 отказов по архитектуре, составу и SHA. После проверки ELF теперь отдельно фиксируется манифест TARGET.json для восьми поставщиков и 12 модулей i86pc/amd64. Не применять в i86xpv.

Native #1 52116929092 ещё выполняется в VM на этапе stock. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/ci/request.txt и коммит только этого файла. Второй запрос ставится в общую очередь oi-intel-n150-gpu-native, отмена #1 отключена, одновременно работает одна VM. Первая незакрытая нативная задача — проверить исправление ошибки inline и добиться чистой сборки paired. Повторный запуск RAM для нового Gate и частная связка Mesa продолжаются. HOLD до доказанной аппаратной остановки и восстановления вывода.

## GPU-RUN012 · TL11 · 2026-12-27T19:18:51+05:00 · Linux #3 PASS, PCI_COMMAND при старте, проверка GEM и STOP

HEAD 6c643204c8e69878da9ed5b0b091327eaefedfdd, код 1b86ff5d5a7bba2e587a7e339c7e9638c881441b. Linux #3 52120871552 job 161165192456 прошёл, 2212 из 2212 пар объект и depfile, четыре комплекта частичных линковок и карт. Артефакт 17980203464 SHA256 a5244b93f22d47e092556b9df93c7bb4ef1bf678d5952cf84495fedc247622dd. Это не нативный релиз. Native #1 52116929092 stock в VM, paired завершился ошибкой inline, исправление подготовлено.

Новая ревизия A0 656b25d08ae5067b3df8959bc4d499e846140bde, A1 e2990a42a0202d44286262ed4860cb7d0c4946b6, gate 8fbae6f5607ccf9b534ddbd4c6fc5f3700c15d91. Проверены исходные деревья и обратное применение. Для точного случая холодного старта vgatext на c893 сохраняет исходный MEM-only при инициализации PCI. Не снимает уже включённый MASTER. На каждом A0/A1 пройдены 59 отказов до и 14 после публикации, а также связанная передача до dormant и STOP. Аппаратной активности нет.

В signal_irq_work исправлена обработка очереди после STOP. Добавлены сверка содержимого 12 КиБ закреплённого GEM до и после задания и закрытие доступа при сбое синхронизации SG в парном LinuxKPI. Для каждой версии отдельная проверка отклонила 6144 одиночных порчи и остановки на 96 границах. Не доказаны аппаратный источник записи, независимые IDLE и DRAIN или безопасный возврат GT. HOLD. Следующая команда git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса для пересборки этих деревьев. Далее проверить gh run view 52116929092 --repo Cadiocto/WhateverXe-MiniBook-X-N150 и запустить последовательный native #2.

## GPU-RUN012 · TL11 · 2026-12-27T19:11:32+05:00 · Повторная компиляция после аудита и совместимость UAPI

HEAD 42167f69077a785683a06f9853c9bf2e5400417f, код 9a20d756d937467618514493313c368536c11c62. На итоговых a83a5b68/07cac4cb заново собраны 16 объектов LinuxKPI и i915, проверены depfiles и частичные линки A0/A1. Оба порядка GLsync и fence прошли отдельно. На Linux #2 52120504603 job 161164034440 чистая подготовка прошла, окружение ubuntu-24.04 не предоставило linux/bits.h для drm_mode.h. Добавлены только формулы масок для старого UAPI в тесте с проверкой диапазонов. Повтор с принудительным выбором этой ветви прошёл на обоих вариантах. Добавлена проверка host_console.py. Сценарии компиляции C стали независимыми от отказа тестового клиента после успешной подготовки.

В параллельных локальных сборках истекло 30 секунд у запуска CPU-теста исходной композиции. Увеличен только предел ожидания процесса дифференциального теста. Проверка повторена с исходной композиции, ограничение 100 мс CHECK-3 не менялось. Stock A0 Linux собран, A1 в работе. Native stock #1 52116929092 в VM. Далее git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и коммит запроса. Для native #2 использовать отдельный ci/request.txt после завершения #1. Проверить signal_irq_work и запрет освобождения до доказанной остановки.

## GPU-RUN012 · TL11 · 2026-12-27T19:08:14+05:00 · Повторный аудит Mesa и RCS, передача vgatext до STOP

HEAD 1c0a7ba3e0741633cdaa1e9a0a48804c5fb673da, код 42cec8e4f300a0b22d130d615fba34a904276f3a. Linux #1 52120160963 job 161162932799 остановился при подготовке A1 до компиляции. Добавлена зависимость /usr/gnu/bin/ln, которую требует stage_pair.py. Повторить git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и отправить только этот запрос. Native #1 52116929092 stock в VM, paired #2 требует обновлённых исходников и проверок vgatext/gfx_private.

Отдельный аудит выявил ранний GLsync при неустановленном бите DMA fence и загрузку системных EGL/GLES вместо частной Mesa. Стандартный worker получает только удерживаемый timeline и проверяет фактическое завершение. До retire и независимого наблюдения результат не засчитывается. Путь full проверяет происхождение библиотек в загруженном процессе. Новые A0 a83a5b68b30c5b24fb061997dafac100703d99e4 и A1 07cac4cb9442aaf168552b3cdb5923169f0b64a0 обратимы, повторены оба порядка сигнала. Вариант full ещё собирается.

В RAM отработал единый путь vgatext, NPE, VT-d, LinuxKPI, dormant, STOP на обоих вариантах. На каждом подтверждены 3072 неизменных слова и 9 отрицательных маршрутов. Действительная передача структуры только при успехе. HOLD до решения PCI_COMMAND при старте c893, аппаратных IDLE/DRAIN, рабочего пути ACTIVE/LIVE и полной остановки.

## GPU-RUN012 · TL11 · 2026-12-27T19:05:25+05:00 · Marco #2 PASS, видеотракт PRIME, частичная линковка и повторная проверка IMMU

HEAD ea50e5637cd98c9bfadf694c951480e9e7209c09, код 689d49061ec80ef13ed954e7ae714061730822c9. Actions 52119545054, job 161160959900. Скомпилированы две конфигурации реального Marco, подтверждены все три XPresent импорта. Стенд Xvfb 1.2 вернул 120 Complete и 120 Idle, 0 skips, 0 gaps, совпали 2304000 пикселей. Физических flips нет. В media/ добавлены VA-API с явным iHD, VPP, PRIME 2, EGLImage и синхронизация X Present. Linux подтвердил сборку, 48 контрольных декодированных кадров с PTS на CPU и 48 сравнений цвета, отказы и проверки форматов. Ускорение и плавность на 46D4 ещё не измерялись.

Локальный paired 715b38bb пересобран, 1106 из 1106 C, проверки импортов и частичная линковка прошли. Текущие 689d4906 A1 LinuxKPI + i915, 8 пар ELF и depfiles прошли. Проверены обе стороны -Winline на c893 и ASan/UBSan A0/A1 для 4f0df1da. Независимый повтор проверки отказов CHECK-3 прошёл на A0/A1. Открыты связи с частными EGL/GLES и владельцем устройства, остановка для всего GT. Доказательства в gpu-n150/run012/tl11/evidence/. Native #1 52116929092 stock выполняется после отказа paired. HOLD, следующий шаг git rev-parse HEAD > gpu-n150/run012/tl11/linux/request.txt и отправка только этого файла для новой полной сборки C. Проверить gh run view 52116929092 --repo Cadiocto/WhateverXe-MiniBook-X-N150 и запустить native #2.

## GPU-RUN012 · TL11 · 2026-12-27T19:00:06+05:00 · Отказ native #1, повторная проверка RCS и закрытие окна передачи

HEAD f17f14381ddd4a2aba5c0a10b4233180fdda9efe, код 61dfe63f254a7e0a07cd6c67200ab06046305caf. Нативный paired #1 52116929092 job 161152601873 остановился на immu_dvma.o до сборки DRM. Шесть -Werror=inline в immu_audit_context_locked, исправлено объявление без ослабления флагов. Логи см. evidence/paired-52116929092.log. Stock 161152601678 запущен. Для второго запуска после завершения первого выполнить git rev-parse HEAD > gpu-n150/run012/tl11/ci/request.txt и отправить только request.txt. Новый gate 4f0df1da71378d6167cce0e8def445d961e392ef перепроверяет владение при активации и кадр при DRAIN.

A0 834760e3f58883b9e4b2074ccb9336c0da80566f, A1 295b1ee40c788317a6871c880799d799959789a2. Подключены изменения execbuffer и syncobj с обратной проверкой патча. Отказ до подачи, ссылка на timeline, повторный вход и точный fence проверены извлечёнными функциями под UBSan на обоих деревьях, включая 25 отказов каждого. Все четыре архива Rust базы 715b38bb собраны локально. Полные проверки новой ревизии запущены через integrate.sh full.

Marco #1 52119089100 job 161159538144. Xvfb проверил 2304000 пикселей, сборка не подтвердила символ XPresentFreeInput. Вложенный каталог теперь имеет собственный индекс Git и проверку изменённого исходника. Сверка файла с локальной сборкой прошла побайтно. Далее git rev-parse HEAD > gpu-n150/run012/tl11/marco/request.txt и отдельная отправка этого файла. HOLD до нативной линковки, интеграции владельца в работающий GT и подтверждения независимой остановки и возврата.

## GPU-RUN012 · TL11 · 2026-12-27T18:54:45+05:00 · Владелец vgatext, приватный Iris и Marco

Проверенный предыдущий коммит 1a01a1fe04dd1c5ab1dad6f30f6430ba4dde3689. После исправления STOP и EAGAIN собрано 12 из 12 изменённых TU i915 на A0/A1 headless/display с парными флагами. Отдельно собран код консоли vgatext из c893, 30 программных отказов, удержание при неоднозначной публикации и проверка 2250 PTE. Консоль проверена отдельно от IMMU. Добавлены overlay полного native Gate, проверки владельцев символов и изменения приватной Mesa. Ни один этап не даёт разрешения на запуск GPU.

Исправлен Marco 1.28.1, коммит 59275bd6d149c0c186346fea7ef83d6de61281c4. Раньше CompleteNotify разрешал следующий кадр без учёта IdleNotify, окна и номера кадра. Обе версии compositor-xrender.c с Present и без него скомпилированы в Linux. Пройдены перестановки событий в marco/present.c. Xvfb локально не может открыть AF_UNIX, errno 1. См. gpu-n150/run012/tl11/evidence/marco-kernel.log. Следующий шаг git rev-parse HEAD > gpu-n150/run012/tl11/marco/request.txt и коммит только этого файла без skip, для независимого Xvfb на Actions.

Запущена полная повторная проверка 1a01a1f по resume/03. На базе 715b38bb A0 paired 546/546, остальные сборки идут. CI 52116929092, attempt 1, paired 161152601873 в OpenIndiana, stock 161152601678 ожидает. Далее сверять gh run view 52116929092 --repo Cadiocto/WhateverXe-MiniBook-X-N150. Контроль GPU, IDLE/DRAIN, полная отдача памяти, проверка физического возврата и аппаратная графика остаются открыты.

## GPU-RUN012 · TL11 · 2026-12-27T18:46:45+05:00 · Изолированный XLATE и связь CHECK-3 с i915

Вход b9db01c093a192e9b075970b8803212505dab8d3. Добавлены iommu/gate.diff и kernel/exec.diff, общий ABI, пять провайдеров процесса и патч Mesa 26.2.7. stage.py в обе стороны проверил A0 dc4d9944, A1 7f79791e и Gate 73070cf7. Полные SHA и результаты в gpu-n150/run012/tl11/evidence. Для обоих вариантов RAM-проверка UNITY → XLATE → закрытый буфер → STOP прошла с 39 отказами до публикации, 11 после и четырьмя поздними изменениями. Проверены 17 случаев транспорта и положительная линковка пяти first_* на Linux. До правки первого STOP скомпилированы 6 объектов A1. Повтор идёт. Реальный владелец, проверка аппаратного задания, независимые IDLE и DRAIN, завершение GT/GuC/GGTT и Chuwi остаются открыты. См. kernel/README-RU.md.

В общем прогоне на исходном кандидате подтверждены по 84 изменения и 17 сценариев PCI для каждого варианта, затем rc=124 на first/drift.sh, before WIDE. Воспроизведено FIRST_DEADLINE при 630437009 нс под нагрузкой llvmpipe. Изолирован программный тест корректности. Клиент квалификации сохранил 100 мс, точная граница отклонена, объект сверен. Повтор first/check.sh на Linux успешен. Сборка исходных stock и paired идёт. [CI №1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52116929092) на 216aa468ff48071682b843b93c755c9e0ddf7547, attempt 1, job 161152601873 прошёл KVM и подготовку, в VM, stock 161152601678 ожидает. Этого нового кода в №1 нет.

Далее из корня по resume/03 выполнить bash "$v/integrate.sh" "$base" "$ten" "$next/integration" "$inputs" full для новых деревьев. Сверить gh run view 52116929092 --repo Cadiocto/WhateverXe-MiniBook-X-N150 перед новым запуском.

## GPU-RUN012 · TL11 · 2026-12-27T18:39:50+05:00 · Запрос TL11 №1 и контроль рабочего стола

Подготовка 13bd62a1acd63d44d6aa1831e95e16164de8d03a, запрос 216aa468ff48071682b843b93c755c9e0ddf7547, дерево 3aae63386a3a5fc45932fc65fc792c4bc485f452. [Actions №1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52116929092) attempt 1 принят в очередь. Первая открытая проверка CI — gh run view 52116929092 --repo Cadiocto/WhateverXe-MiniBook-X-N150. Не дублировать. Изменения ядра после запроса в эту сборку не входят.

Linux, исходники 715b38bb. Отдельная команда bash "$v/desktop/check.sh" "$view" "$run/desktop-actual" прошла на проверенных деревьях TL11. Результат в gpu-n150/run012/tl11/evidence/desktop-715b38b.log. llvmpipe 32 кадра без ошибочных пикселей, 13 и 22 теста, четыре потока CPU по 12 кадров NV12. Это эталон, аппаратный результат пока отсутствует. Общий прогон и сборка stock идут параллельно. Далее сверить stop.log, завершить paired и ABI. Консоль, XLATE, остановка, CHECK-3 и Chuwi остаются открыты.

## GPU-RUN012 · TL11 · 2026-12-27T18:38:45+05:00 · Подготовка первой нативной сборки TL11

Код 715b38bb57d08a5d1dc170ecdfd2d223a1397fab, исправления тестов c13606018d00735957e14911de22d53f06f1b27c. По Makefile.files c893 поставщик immu_dvma и immu_qinv — drv/rootnex. Уточнены зависимости и профиль проверки. Добавлена отдельная сборка .github/workflows/oi-intel-n150-tl11.yml, только по изменению tl11/ci/request.txt в рабочей ветке. Локально проверено восстановление paired от TL05 до TL11 и наложение 18 файлов на полный c893. В Linux продолжаются integrate.sh full, desktop с проверкой view и bash "$v/../tl09/build.sh" "$view" "$run/stock" "$inputs/cargo.tar.gz" с CARGO_BUILD_JOBS=1.

Первый незавершённый шаг — из корня git rev-parse HEAD > gpu-n150/run012/tl11/ci/request.txt и отдельный коммит только этого файла без skip. До публикации запроса run ID отсутствует. Изолированная OpenIndiana, без GPU и установки. HOLD для Chuwi, требуются собственный XLATE, контроль остановки и путь CHECK-3.

## GPU-RUN012 · TL11 · 2026-12-27T18:36:15+05:00 · 84 сценария на каждом варианте

На коде 715b38bb57d08a5d1dc170ecdfd2d223a1397fab, после d0afc06c9c4e8b34128efdd3e17ff0a762fb3f2f, bash "$v/owner/check.sh" "$repo" "$run/integration" "$run/early-84" завершился с кодом 0. На A0 и A1 по 7 × 12 повреждений, 8 откатов, 5 отказов, 4 вызова обёртки и один цикл в памяти, 3072 слова, единственное изменение от CPU. Журнал gpu-n150/run012/tl11/evidence/owner-715b38b.log. Изменения в retire на 8 расписаниях каждого варианта прошли в общем прогоне до этапа PCI.

Исправлены входы desktop в integrate.sh. Новая проверка desktop/verify.py отвергла устаревшие исходники TL09 и приняла A0, A1 и DDI из TL11. В resume/05-ABI.sh исправлено отсутствие gate/ в двух путях. Снимок ZIP сохранён без изменений. Требуется контроль на полной паре. Продолжается integrate.sh full, первая незавершённая команда tail -n 40 "$run/run.log". Затем bash "$v/desktop/check.sh" "$run/integration/view" "$run/desktop-current" и сборки по 03. Нет нового CI и аппаратного допуска. Открыты консоль, XLATE, остановка GT/GuC, DRAIN и CHECK-3.

## GPU-RUN012 · TL11 · 2026-12-27T18:32:53+05:00 · Восстановление и запуск проверки

Вход 24cb13fb103e8987396fb20db76010e73194f0ef, дерево 529a3a7edfdd877d69151b776cd4af290515f846, код 715b38bb57d08a5d1dc170ecdfd2d223a1397fab. Снимок TL11 из этой ветки 314e4e57d19b4cdbcf6842838814ed7f7dd470518f05de262687efe9f095b7ad, 45/45, инструкции совпали. Внешний TL10-REVIEW-TL11 fda752409a642732d005f15532b077059e01ac2f09b909ab85d731fb6b2c7699 и вложенный c241f303ea657d02d327cba76361d33bb429c5e5cfb36f5cdaff4dec0233ffce сверены. Получен полный illumos-gate c893fd03ad8b8be59f62b9f3a1573835ff5b1b67.

На Linux x86_64 запущен bash "$snap/04-RESUME.sh" "$repo" "$input" "$run" по resume/03-RESTORE-RU.md, Cargo 1. Первая открытая проверка — 7 × 12 в integrate.sh full. Проверить tail -n 40 "$run/run.log". Owner разрешил программные сборки и новый изолированный CI. На двух входных SHA push runs отсутствуют. TL05 51994898521 не повторять. Открыты XLATE, консоль, GT, DRAIN, отдача памяти, CHECK-3 и нативная сборка. Chuwi HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T18:09:52+05:00 · Передача разработки

Последние изменения драйвера находятся в 715b38bb57d08a5d1dc170ecdfd2d223a1397fab. Снимок для возобновления опубликован в gpu-n150/qualification/OI-N150-GPU-RUN012-TL11-RESUME-RU.zip, SHA-256 314e4e57d19b4cdbcf6842838814ed7f7dd470518f05de262687efe9f095b7ad. Исходники кандидата этим сохранением не менялись. В gpu-n150/run012/tl11/resume/ находятся поручение, условия и команды для продолжения без архива.

На 715b38bb последняя запись подтверждает 63 сценария на вариант до расширения. Сначала сверить более новые результаты. Далее из актуального Git выполнить bash "$v/integrate.sh" "$base" "$ten" "$next/integration" "$inputs" full по 03-RESTORE-RU.md, подтвердить 7 × 12 случаев на A0 и A1, проверить desktop с новым view, пересобрать C и Rust после правки LinuxKPI, проверить lkpi_npe_dormant и i_ddi_npe_buffer_v1. Продолжить до реальной работы Iris, 2D, 3D, MATE и iHD. Аппаратное исполнение не подтверждено.

## GPU-RUN012 · TL11 · 2026-12-27T17:57:05+05:00

После 6972bec добавлены закрытый буфер Gate 3+3 страницы, lkpi_npe_dormant и отказ повторного использования после терминальной выдачи. Положительный обмен в RAM прошёл A0/A1, 8 откатов, 63 повреждения, 5 отказов и 4 случая через приватную обёртку на вариант. Расширенные 84 проверки и сводный прогон в работе. На Linux исправлены границы SSBO, потеря исходной ошибки CHECK-3, импорт syncobj и PRIME и GL_NONE при повороте. У llvmpipe 0 ошибок на 32 кадрах, FFmpeg CPU 4×12 кадров. Первый Rust A1-private прерван SIGKILL при zerocopy. После удаления временных копий успешны все 4 Rust и исходный stock, после изменения LKPI нужна повторная компиляция. Следом bash integrate.sh BASE TL10 NEW INPUTS full, сверка новой пары и чистое восстановление. Без CI. У c893 нет владельца изолированного XLATE и двух аппаратных источников. Пять first_* не связаны. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T17:50:54+05:00

После 74ed6c7 повторён TL10 full, независимые 16, RAM recovery и 11 тестов CHECK-1A. На A0/A1 c893 dvma_alloc и настоящие PDE_set_one/PTE_set_one воспроизводят отказ SEAL даже после полной очистки листа (owner/check.sh с before, аллокаторы в RAM). Сохранены A0/A1 i915 и 8 расписаний STOP на вариант. Под ASan/UBSan после закрытия из callback больше нет возврата места ring, put или unpin в этих случаях. Дальше — учёт принадлежащей Gate таблицы и повтор полной сборки. Промежуточный набор, gate.diff в разработке. HOLD. Без CI и оборудования.

## GPU-RUN012 · TL11 · 2026-12-27T17:46:34+05:00

Владелец и TL разрешили локальную разработку, Git fast-forward и испытания Linux. Вход aafd6d806c2f9111efc094bd095830c1d1004002, пакет fda752409a642732d005f15532b077059e01ac2f09b909ab85d731fb6b2c7699 и вложенный c241f303ea657d02d327cba76361d33bb429c5e5cfb36f5cdaff4dec0233ffce. Проверены 18/18 и 3450/3450, восстановлены исходники и Rust. Из run012/tl11 команда bash check.sh "$INPUT" "$NEW" повторила 16 случаев TL10 побайтно. В c893 обычный unmap_dvmaseg освобождает DVMA, но очищает PTE только в DEBUG и не удаляет промежуточные таблицы. Проверяю путь выдачи одного собственного буфера с сохранением запрета неизвестного корня. Последний CI TL05 51994898521 attempt 1, предыдущий отказ 51984179693. Новых CI нет. CHECK-1A отложен. HOLD, без VM, нативной сборки и аппаратных действий.

## GPU-RUN012 · TL11 · 2026-12-27T17:29:24+05:00

Тимлид принял TL10 на уровне Linux. По решению владельца разработка продолжается до рабочего драйвера с 2D, 3D, MATE и видео. Вход для агента — gpu-n150/run012/tl11/README-RU.md и 01-AGENT-RU.md. Исходники и тесты брать из актуальной ветки. Зависимости получить самостоятельно. Перенос больших архивов владельцем не требуется. CHECK-0 принят. Действия на Chuwi отложены.

Добавлена точечная проверка в оперативной памяти. Из корня рабочей копии Linux выполнить bash gpu-n150/run012/tl11/check.sh "$INPUT" "$NEW_DIRECTORY" по README-RU.md. На каждом из трёх форматов входа результаты совпали с независимым прогоном. В A0 и A1 суммарно 4 чистых контроля, 6 отказов −16 и 6 отказов −5 на имитации изменения корня после передачи. Проверена остановка при неизвестной сумме и занятом каталоге. Реальное отображение буфера не проверялось.

## GPU-RUN012 · TL10 · 2026-12-27T17:00:22+05:00

После 590d6444c7d9c3186b957f6fb3c5d45bd9bdc800 при проверке окончательного ZIP отключилась среда Linux. Выгрузка вернула HTTP 502. Предварительная упаковка 6380717a6b2ee6aaf3551e1cf7515ae95dcdeb9b ранее прошла чистый прогон. Получение итогового ZIP и SHA не подтверждено. Код драйвера остался в 6380717. Сводка 16 разделов и резервная сборка комплекта сохранены в gpu-n150/run012/tl10/RESULTS-RU.md и package.sh. Для проверки только в Linux из tl10 предусмотрено bash package.sh "$TASK10_ZIP" "$TL09_RESULTS_ZIP" "$GATE_C893" "$NEW". Нужны полная копия Git и локальные входы. После отключения этот скрипт не запускался. Последний запуск Actions 51994898521, новых запросов нет. CHECK-1 и аппаратный доступ HOLD.

## GPU-RUN012 · TL10 · 2026-12-27T16:52:25+05:00

Итог TL10, 27.12.2026 · исходный код 6380717a6b2ee6aaf3551e1cf7515ae95dcdeb9b, дерево d9eb11745aecd5d3f5f3b909e35decef7316af8f, ветка agent/oi-intel-n150-gpu. Восстановление из промежуточного ZIP в чистом каталоге Linux x86-64 с проверкой 216 позиций, двух bundle, преобразований TL07–TL10, журналов и Rust e8e4541ff прошло. Команды bash restore.sh "$NEW", bash toolchain.sh "$NEW/rust", bash verify.sh "$NEW" quick. Повторены CHECK-1, программный CHECK-3, 60 сценариев выдачи и отказов на каждом A0/A1, 36 STOP, потеря владельца GEM и частичный unmap. Контроль с llvmpipe не подтверждает 46D4. Сборка stock и paired на Linux по 1106 C и всего четыре Rust. TL10 нативно не собиралась. Последняя успешная CI TL05 51994898521 attempt 1, предыдущая ошибка 51984179693 attempt 1, состояние входов не изменено. Последняя версия рецепта и границы в gpu-n150/run012/tl10/README-RU.md. Первая предлагаемая операция после согласования владельцем только чтение состава EFI Loader, bootfs, меток и общих монтирований. Возврат без сети не доказан, c893 bootonce при ошибке записи может повториться. Нужны действующий владелец консоли и эксклюзивный XLATE, поставщики независимых IDLE и DRAIN, завершение ACTIVE/LIVE и полный SDK. CHECK-0 принят. CHECK-1 физически не выполнен. CHECK-2, CHECK-3 HOLD. CI, REPLAY, RUN013, установка и подключение не выполнялись.

## GPU-RUN012 · TL10 · 2026-12-27T16:49:56+05:00

TL10 · проверил ошибки в b6d99990c4fbe874c2d29264247d5c8149e29443. При изменении корня во время чтения или перед CONSUMED три ложных допуска. В одном отказе стояла ранняя метка DRAIN. Проверка привязки и пустого корня теперь повторяется в каждой фазе, DRAIN публикуется только после живой проверки блокировки. Итоговый срез Gate 15556d2c473c5f14c04c66e71a2742301573b7be, A0 4a09de2cdd492ca6c5162f2742d4a4aa599b7125, A1 73c772f1ecd2ce11f83e189a019b65c2c656e4f9. Сравнение трёх коммитов bash platform/history.sh "$BASE" "$NEW" из tl10 прошло после добавления зависимостей stage_pair. Полный Linux, 60 сценариев на каждом дереве, 36 STOP, GEM, 8 пар символов и программный CHECK-3 прошли. Следующий шаг bash restore.sh и bash verify.sh с режимом quick из автономного архива. SDK Gate и фактические источники событий открыты. HOLD, CI и запуск не разрешены.

## GPU-RUN012 · TL10 · 2026-12-27T16:45:12+05:00

TL10 · после 909eb30049dcad22eeece48e74ceb77104314220 воспроизвёл приём старых IDLE и DRAIN в текущем поколении. В Gate ec6a995 требуется новый номер после отдельного чтения уже в фазе SEAL либо после QI. По 56 сценариев RAM прошли на A0/A1. Проверены 1106 C без расширений и 1106 C с парными заголовками, четыре Rust и восемь проверок разрешения символов ld -r. Изменённый immu_dvma.c пересобран во всех профилях. Программный контроль CHECK-3 21,526454 мс, executor=0 stop=0. В run012/tl10 добавлены native/prepare.py, native/modules.sh и bash verify-links.sh "$STOCK" "$PAIR" "$TESTS". Рецепт SunOS только подготовлен, нет полного SDK с поставщиками, CI и физического старта. Далее чистое восстановление и повтор. HOLD.

## GPU-RUN012 · TL10 · 2026-12-27T16:38:52+05:00

TL10 · контроль от 55c3fbe88789319418cf4f2e89680440dfbd6e4d. Тогда выдача принимала 4 непригодных состояния корня XLATE, текущий Gate проверяет пустой аппаратный и программный корень, BDF и временные ссылки без переполнения. Первая регрессия ACTIVE возвращала EBUSY вместо EOPNOTSUPP при пустом включённом CT. Теперь проверяется очередь и открытие канала, пустой CT по-прежнему не доказывает IDLE. В стенде историческая константа DEVMAP_ACCESS=1 исправлена из DDI на 0 в отдельном профиле, вход PROT отклонён. Команда bash tl10/check.sh "$BASE" "$NEW" "$INPUTS" full из run012 прошла. 36/36 TL08, на A0/A1 по 54 случая NPE, fork/trim, 20 тестов рабочего стола и программный CHECK-3. Linux, не OpenIndiana. Продолжается пересборка обеих матриц, проверка карты символов и подготовка отдельного SDK. HOLD, без CI, без подключения.

## GPU-RUN012 · TL10 · 2026-12-27T16:33:50+05:00

TL10 · промежуточный код после 19b9c7f54e1db6907ae525073b80d8681cd4cedb. i_ddi_npe_offer_v1 и npe_display_transfer выдают поколение и замораживают два BAR после DS_READY. LinuxKPI получил пассивный этап и отдельное принятие. Раздельные чтения IDLE и DRAIN. Потребители и обратный вызов консоли в штатной ОС пока отсутствуют. На A0 и A1 по 50 сценариев RAM без прямой записи гранта и событий. Ошибки компиляции servicing_interrupt и DDI_PROP_FAILURE исправлены, имя двоичного теста отделено от каталога. GuC, IRQ, delayed disable, reset и уничтожение контекстов закрыты при STOP, в стенде число поздних reset и освобождений упало с 2+2 до 0+0. Начал bash gpu-n150/run012/tl10/check.sh "$BASE" "$NEW" "$INPUTS" full и локальный build.sh TL09 с новым work. Полная компиляция пока не подтверждена. Штатный UNITY остаётся отказом. Никаких CI или аппаратных операций, HOLD.

## GPU-RUN012 · TL10 · 2026-12-27T16:29:53+05:00

TL10 · проверил CHECK-1 и CHECK-3 после 494c06381d147c1d080bdf7fce3816326640526c. В 28 исходниках c893 подтверждена потеря статуса записи bootonce. На стенде воспроизведён повтор при частичной записи. Выбор currdev в памяти требует отдельной проверки фактической EFI, загрузчика и изоляции. Шесть групп сравнения BE прошли. Проверка GLES 3.1 приняла программный контроль, отклонила старые данные и 100 мс. Реального поставщика подтверждения исполнения нет. Команды bash recovery/check.sh с архивом c893 и bash first/check.sh с новым каталогом из run012/tl10. Gate после включения sys/disp.h собран в частном профиле, выдача ещё на проверке. После STOP у GuC остаются два вызова reset и два release, исправляю. HOLD, без CI, загрузки, изменений запроса и системы.

## GPU-RUN012 · TL10 · 2026-12-27T16:24:43+05:00

TL10 · исходный отказ воспроизведён. bash gpu-n150/run012/tl10/platform/before.sh "$BASE" "$NEW" на A0/A1 без записи nr_offer не публикует BAR и не получает ссылок. DS_ATTACHED ставится в devcfg после attach_node, DDI_POST внутри attach не даёт DS_READY. Проектирую отдельную синхронную выдачу владельцем NPE после DS_READY с блокировкой повторного входа. На проверке BE выявлена потеря статуса записи bootonce. Источник дополнительно проверяется. HOLD, без CI или операций на ноутбуке.

## GPU-RUN012 · TL10 · 2026-12-27T16:22:15+05:00

Решение владельца и TL от 27.12.2026. По CHECK-0 совпали версия ядра и 5 файлов, 16 BE, N=R, vgatext присутствует, i915n не загружен. Возврат не проверен. TL09 на e6f939f526f16ba18bf3378639f7bfdcc16fa185 принят на Linux. TL10 разрешает подготовку CHECK-1 и исходников. 28/28, bundle fsck и entry.py A0/A1 прошли. 46D4 есть в общем списке, отсутствует в 183 ID узла, независимый veto attach сохранён. Далее воспроизвести отсутствие издателя NPE по run012/tl09/platform/offer.c, проверить BE без загрузки. Последний CI 51994898521 TL05 attempt 1, новых запусков нет. HOLD, без изменения BE, CI, RUN013, VM и аппаратных действий.

## GPU-RUN012 · TL09 · 2026-12-27T15:43:25+05:00

Итог повторной квалификации TL09 из автономного комплекта. Коммит исходников 907435f415b550303e3acd4d2bca3bf4ff3087a8, тесты 8d6dd1bdfffc36675a85ed548fa8c4ecf01130eb. После SIGKILL прогон CARGO_BUILD_JOBS=1 bash verify.sh "$OUT" full на чистых каталогах тестов и сборки завершён с кодом 0. Повторно подтверждены 36/36 TL08, четыре варианта Rust DRM, 546 + 560 объектов C, 4 штатных и 4 частных связи на Linux, FMA, Gate, программная графика и синхронизация. SHA-256 всех 1106 объектов C совпали с первым каталогом. Архивы Rust включают абсолютные пути, их побайтовое равенство между каталогами не заявляется. Нативно принят только TL05 RETRY-21. Статус TL09 — исходники для независимого ревью и будущей квалификации сборки, аппаратный HOLD. Нет подтверждённых передачи консоли, исключительного домена, IDLE и DRAIN. Контрольные деревья и условия в gpu-n150/run012/tl09/README-RU.md и trees.txt. RETRY-22, REPLAY, RUN013, установка и запуск не выполнялись.

## GPU-RUN012 · TL09 · 2026-12-27T15:39:30+05:00

Повтор из ZIP в новом каталоге, после 8d6dd1bdfffc36675a85ed548fa8c4ecf01130eb. Обе истории Git, все четыре дерева, 39 файлов и все 36 сценариев STOP совпали. При дополнительной пересборке из ZIP rustc получил SIGKILL на zerocopy для частного A1. Прямых данных о причине сигнала нет. Временные копии ранее проверенных сборок очищены, исходные данные сохранены. Повтор CARGO_BUILD_JOBS=1 bash verify.sh "$OUT" full прошёл стадию интеграции, повтор компиляции ещё идёт. В упаковке ограничен параллелизм Cargo и сокращена память под распаковку toolchain. Исходники кандидата 907435f415b550303e3acd4d2bca3bf4ff3087a8 без изменений. HOLD. CI не запрашивался.

## GPU-RUN012 · TL09 · 2026-12-27T15:33:25+05:00

Итог исходников TL09 — 907435f415b550303e3acd4d2bca3bf4ff3087a8. После него добавлена регрессия FMA именно на lkpi_pci.c 311485151dd6972f2979f744c26df27c71330f63, без изменения драйвера. A0 и A1 не допустили новых submission или unbind после ошибки (0/18), между двумя вызовами FMA (0/12). В чистом восстановлении обе истории Git, diff деревьев, TL07 и 36/36 TL08, Rust ioctl ABI и исходные проверки графики прошли. На кандидате пройдены полная матрица Linux, 36/36 STOP, 4 частичных связи штатного и 4 частного C/Rust с проверкой поставщиков. Для повтора в пакете предусмотрены bash restore.sh "$OUT" и bash verify.sh "$OUT" full. Проверки Gate, AS, IRQ и DMA используют RAM. Аппаратные IDLE и DRAIN отсутствуют, штатный UNITY закрыт, издателя nr_offer и подтверждённой передачи консоли нет. Защиты сохранены. Кандидат для проверки компиляции и ABI после отдельного решения. Нативно принят только TL05. Аппаратный этап HOLD, RUN013 запрещён, без новых CI.

## GPU-RUN012 · TL09 · 2026-12-27T15:31:04+05:00

Продолжение от edc1c59cca1751711a25558f892e840c713027b9. Контрольная точка исходников TL09. Перепроверка явного DMAR при выдаче и после DRAIN отклонила по 4+4 изменения на A0/A1. Передача BAR теперь включает 20 отказов на вариант. Частный Rust npe-revoke связывает индекс GEM с проверкой AS в Gate. До изменения у родителя и копии было 0 попыток отзыва, теперь 2, при отказе одной стороны вторая отрабатывает. STOP после EBUSY может повторить только обход CPU, первичный результат сохраняется. Восстановлены и проверены в обе стороны деревья из run012/tl09/trees.txt. Linux GCC 1106/1106, Rust штатный и частный A0/A1, 4 связи частного потребителя ld -r прошли. Исправлены отсутствующее ограничение GemObject в стенде и путь к объединённому объекту в join.sh. Реальный HAT и физический DRAIN не подтверждены. Команды повторения в gpu-n150/run012/tl09/README-RU.md. HOLD. Запрос не менялся, последний запуск RETRY-21 относится к TL05.

## GPU-RUN012 · TL09 · 2026-12-27T15:23:20+05:00

WIP после cd001874. В LinuxKPI перед освобождением coherent backing теперь завершается DMA handle. До исправления 10 из 22 случаев теряли память на отказе, после 22 из 22 прошли на A0/A1. GT сохранил ссылки retire и watchdog при STOP, исправлена ошибка UBSan в конце списка. Проверены поздний таймер и STOP внутри обработчика. В Gate добавлена частная функция отзыва под AS writer с проверкой softlock и геометрии, 16 отказов в RAM. После лишней зависимости kmem_alloc тест выделил функции из sunddi.i. LSan недоступен под ptrace, ASan/UBSan включены. Интеграция Rust продолжается. HOLD, CI и устройство не запускались.

## GPU-RUN012 · TL09 · 2026-12-27T15:00:46+05:00

TL09 · Кандидат исходников на независимую проверку. Публикация кода 0ceb5fffe2ad5e9a8054389624435ffc34af41a4 подтверждена. Итоговые деревья в gpu-n150/run012/tl09/trees.txt. Проверка build.sh на Linux завершена — C 546/546 и 560/560, два Rust drm-module, шесть ld -r и четыре разрешения символа на реальном i915_driver.o. Проверены частные поставщики, включая driver.o. Восстановление из промежуточного ZIP с нуля и повтор check.sh на вложенном rustc прошли, сохранены 36/36 TL08. EGL llvmpipe, Iris и iHD проверены программно. Xvfb отказал при создании транспортных сокетов. Реальный MATE, выдача изображения, GPU и декодирование не подтверждены. Состояние P0 и состав нативной проверки — gpu-n150/run012/tl09/README-RU.md. Первая граница — NPE не выдаёт защищённый образ консоли и частный домен вместо UNITY. Нет независимых IDLE/DRAIN, безусловный отзыв живых PTE не реализован. Локальный повтор из архива — bash restore.sh "$OUT" и bash verify.sh "$OUT" full. Последний успешный Actions 51994898521 для TL05, новых запросов нет. HOLD, RUN013 запрещён.

## GPU-RUN012 · TL09 · 2026-12-27T14:58:23+05:00

TL09, экспериментальная передача BAR в A0/A1 и Gate. Восстановление — python3 -IB "$V/stage.py" "$BASE/dev" "$NEW". В platform/offer.sh на Linux после реального декодирования и двух чтений PCI прошли 18 отказов и одно подтверждение на вариант. Предложение владельца моделируется, nr_grant и lp_grant устанавливает рабочий код. Стоковый UNITY закрыт. Пройдены четыре дополнительных профиля Gate, повтор TL08 и ACTIVE/LIVE. Ошибки стенда с NULL и объявлением bo исправлены. В buffers.py воспроизведены и устранены некорректное закрытие Iris BO, отказ CREATE, дубли iHD, нулевая длина и публикация после ошибки PRIME. Попытка объединить два отдельных модуля одним ld -r дала дубли _init/_info/_fini. Исправлен тест границы — потребитель i915_driver.o с Rust, модули отдельно. Повтор A0 прошёл, A1 проверяется. Команды и состав будущей нативной проверки — gpu-n150/run012/tl09/README-RU.md. HOLD. Источник предложения, IDLE/DRAIN, общий отзыв PTE и аппаратный вывод не доказаны. Последняя проверенная публикация 12d74c688da6f9269f4f5d56281b2970f051decb. Внешние прерывания между ранними точками дали интервалы более 10 минут. Активных CI нет.

## GPU-RUN012 · TL09 · 2026-12-27T14:49:59+05:00

Проверен удалённый 56274f85. Интегрирован парный ABI drm_illumos_gem_revoke_mappings. На Linux прошли A0/A1 C 546+560 объектов, шесть ld -r и два cargo build --frozen, повтор TL08 36/36. В gem/test.py после STOP поздние fault и dup теперь возвращают EIO. При отказе unload ссылки переживают split до последнего unmap. Общий отзыв живых PTE открыт. В отдельной копии графического стека устранены 2303999 неверных пикселей при остаточном scissor и маске цвета. В каждом из четырёх вариантов осталось 0 несовпадений, llvmpipe. Повторно проверены Iris и iHD. Исправлена обработка пустого каталога отдельного pci_strings.h в stage.py, прямое и обратное применение подтверждено. Аппаратные IDLE и DRAIN отсутствуют, P0 открыт. Далее проверка границы NPE и BAR, автономная сдача. CI не запрашивался.

## GPU-RUN012 · TL09 · 2026-12-27T13:50:05+05:00

Возобновлено после прерывания. HEAD 82073b4e69840b532f01e15eeea7ca02041c394d подтверждён повторно. В A0 и A1 до исправления повторный допуск и погашение квитанции пропустили по четыре изменения других SID и корневых записей. В Gate расширена проверка до всего массива, 8 отказов после исправления в каждом варианте. Ранее отсутствующая декларация отзыва GEM остановила интеграцию. Для старого ABI оставлен отказ. Новый ABI ещё в работе. На Linux проверены исходные 36 сценариев TL08 и новый путь i915n_stop_active, включая повторную отправку CT и MMIO, сохранение ошибки и удержание кольца. Воспроизведение — bash gpu-n150/run012/tl09/active/check.sh "$root". Следующий этап — PTE и выдача владельца. HOLD, аппаратных подтверждений нет, RETRY-21 остаётся последним запуском.

## GPU-RUN012 · TL09 · 2026-12-27T13:31:08+05:00

Владелец разрешил локальную разработку и публикацию исходников с [skip ci] без CI. База a90e49d8f765da0041acb3e506ee020a9d01d70d, архив TL09 и удалённое дерево совпали. Восстановлены TL05 и TL07. На Linux повторены 36 из 36 сценариев TL08, PCI и Gate, iHD, llvmpipe и 27 тестов. Исходный check-render.sh прервался из-за отсутствия rustc. После подготовки в отдельном каталоге rustc 1.97.0-nightly e8e4541ff повтор прошёл вместе с обоими ioctl и проверками ABI 16/24/32. Команды из входного комплекта — bash check-baseline.sh, check-userspace.sh и check-render.sh с корнем восстановления. Далее проверка выдачи владения без записи указателя из теста. P0 открыт, HOLD. Последний успешный запуск RETRY-21 на TL05, предыдущий отказ RETRY-20. Активных запусков нет. Доступ к устройству и новый запрос запрещены.

## GPU-RUN012 · RETRY-21 · 27.12.2026 01:01:23 +05 · нативная пара TL05 принята для сборки и линковки

**PASS для изолированной A0/A1. P0 открыт, аппаратный запуск HOLD.** [GitHub Actions №21](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51994898521/job/160761373813) завершился успешно. Единственный push запроса [477cbc97338d841771d9aa0455634d36dab746f0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/477cbc97338d841771d9aa0455634d36dab746f0), единственный родитель c5ae5e22c06a551b9cc24819cc2b01667f86a6ee, ветка agent/oi-intel-n150-gpu, .github/workflows/oi-intel-n150-gpu-a0-a1.yml. Один запуск, run_attempt 1, поле запроса attempt 22. Все 16 шагов успешны. Начало 00:09:47, завершение 01:01:23 +05, всего 51 мин 36 с. Запрос израсходован, отмен и повторов нет. Последний неуспех — [RETRY-20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693) на A0-independent-gate. Для последующих экспериментальных деревьев TL06 и TL07 и стенда TL08 этот запуск не является нативной приёмкой.

| Артефакт Actions | Байт | Проверено файлов | SHA-256 |
|---|---:|---:|---|
| [evidence 17933170277](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51994898521/artifacts/17933170277) | 8028435 | 347 | ee15a718f57cfee8f0e43455f0856aaa8c7fbc1cb8f82c2a514505939f3f2f57 |
| [outputs 17931959157](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51994898521/artifacts/17931959157) | 212473572 | 2408 | 62d28861309ed5123131bdde30ea55968cd826069c71571c0fbac50a2d224ff6 |

Оба ZIP скачаны и проверены по размеру, SHA-256 API и всем записям манифестов. GitHub указывает срок хранения до 26.03.2027 19:09:47 UTC. Сверка через `gh run view 51994898521 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. Автономный комплект OI-N150-GPU-RUN012-RETRY-21-RESULTS-RU.zip хранит оригиналы, Git bundle и проверяющие программы. Из его корня на Linux запустить `bash verify.sh "$(mktemp -d)/review"`. При получении файлов через gh run download распакованные файлы не равнозначны исходным ZIP для проверки внешних хешей.

OpenIndiana Hipster 2026.10 amd64, гостевое ядро illumos-b566148705, общий non-DEBUG SDK c893fd03ad8b8be59f62b9f3a1573835ff5b1b67, 1844 записи. GCC 14.3.0-oi-4, Rust nightly-2026-04-16, onbld 23356, dmake, /usr/bin/ld. Единственный рабочий гость на KVM, 4 CPU и 8192 МиБ, TCG и проброса GPU нет. QMP использовался при предварительной проверке. Рабочий запуск проверен по команде QEMU, журналу и совпадению хеша исполняемого файла до и после. Списки пакетов совпали. Только сборка Gate UTS в частный proto. Модули не установлены и не загружены.

Сверены 1579 файлов A0, 1594 файла A1 и 164 файла DDI с режимами. Исправление инспектора be6e374 проверено реальной сборкой. Шесть ELF A0 и все 536 файлов .o совпали с RETRY-20 байт в байт. Проверка A0 прошла до старта A1. Приняты 12 KMOD, 12 карт линковки, два архива Rust, 536 + 550 пар .o/.d. Объекты i915n headless/display — 158/292 в A0 и 165/299 в A1. В каждом варианте A1 присутствуют семь объектов ADL-N и 17 функций, в A0 они отсутствуют. Нет неразрешённых сильных импортов. LinuxKPI 0x4e150005, 748/748, шесть обязательных импортов PCI при семи функциях SDK. Проверены 81 значение DDI между C и Rust, 12 структур CTF и 446 смещений полей. Независимая локальная проверка прошла. Повтор инспектора воспроизвёл все 38 файлов отчёта.

Дополнительный локальный анализатор сначала отклонил отличавшуюся от предыдущих запусков строку CPU. Проверена явная маска отключения AVX-512, профиль ускорителя и набор устройств не менялись. В локальном анализаторе разрешены только две точные строки CPU, проведены 20 тестов. При повторении инспектора локальные процессы дважды прерывались SIGKILL. После разделения по времени и исключения лишних копий больших файлов повтор прошёл. Изменений CI, повторного запуска или правок артефактов не было.

Следующий шаг — отдельно продолжить P0 по gpu-n150/run012/tl08/README-RU.md. Сохранить отказ при UNITY до доказанного владения доменом, подтверждений IDLE и DRAIN и отзыва действующих PTE. Целевой runtime ABI, передача консоли, остановка работающих GT и GuC, аппаратные 2D, 3D и VA-API не проверялись. Запреты attach и Gen12, ROTFB, USB, AX101 и тачпад без изменений. Действующих разрешений на следующий запуск нет.

## GPU-RUN012 · RETRY-21 · 27.12.2026 00:09:47 +05 · одна изолированная сборка

Владелец дал прямой GO на одну нативную сборку A0/A1 в изолированной OpenIndiana с двумя публичными артефактами GitHub Actions. Доступ к Chuwi и запуск на оборудовании исключены. [Запуск 51994898521](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51994898521/job/160761373813) начался по единственному push в agent/oi-intel-n150-gpu, job 160761373813, workflow .github/workflows/oi-intel-n150-gpu-a0-a1.yml, run_attempt 1. Одноразовое разрешение использовано. При восстановлении только наблюдать. Не повторять запрос и не запускать rerun.

Проверенный HEAD c5ae5e22c06a551b9cc24819cc2b01667f86a6ee, последняя версия проверок b5219d38046345fd43d89ea47bf06eea7d48c73d. Запрос [477cbc97338d841771d9aa0455634d36dab746f0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/477cbc97338d841771d9aa0455634d36dab746f0) добавляет только gpu-n150/ci/requests/run012-a01-retry-21.json с номером attempt 22. Старый request.json, нативные входы TL05 и ограничения сохранены. Экспериментальные деревья TL06–TL08 в сборку не входят.

Первые восемь шагов прошли, включая проверку происхождения запроса, KVM preflight и подготовку обоих деревьев. С 00:13:45 +05 выполняется этап 9 в единственной гостевой среде OpenIndiana 202610-build amd64, задано 4 CPU и 8192 МиБ. Итоговый KVM, результат раздельных A0 и A1 и оба артефакта будут проверены по завершении. Последняя успешная пара — RETRY-19, предыдущий отказ — RETRY-20 (51984179693, A0-independent-gate). P0 открыт. Установка и загрузка драйвера, probe, attach и GPU passthrough не разрешены. Статус можно получить командой `gh run view 51994898521 --repo Cadiocto/WhateverXe-MiniBook-X-N150`.

## GPU-RUN012 · TL08 · 27.12.2026 00:04 +0500 · проверка остановки завершена на стенде, P0 открыт

Ветка agent/oi-intel-n150-gpu. Последний коммит с тестами [b5219d38046345fd43d89ea47bf06eea7d48c73d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b5219d38046345fd43d89ea47bf06eea7d48c73d), первая сквозная проверка [25e28e2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/25e28e2266601732a15ac12263328f3c135b0954). База f4d4d0bc4ed726760180ca2ab66e2b1ecc370863. Изменены тесты и описание в gpu-n150/run012/tl08. Деревья драйвера TL07, нативная пара TL05, workflow и запросы при этом не менялись. Проверено восстановление из автономного комплекта без сети. С чистого дерева на Linux вновь пройдены аудит неизменённых архивов RETRY-20, применение и откат дельт, PCI, Gate, Iris, iHD, программные проверки графики, 27 тестов адаптеров и 61 тест инфраструктуры CI.

На каждом из A0 и A1 проверены 17 сценариев частного интерфейса и один без него, всего 36. Порядок и методика в [описании TL08](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/blob/b5219d38046345fd43d89ea47bf06eea7d48c73d/gpu-n150/run012/tl08/README-RU.md). Использован настоящий код LinuxKPI PCI, DMA, Gate и допуска i915n в одном процессе. События IDLE и DRAIN имитирует только стенд. При их отсутствии новый доступ закрыт, привязки сохранены. Для ACTIVE и LIVE i915n_retain сохраняет владельца, IRQ, MMIO и ссылки на запрос и scratch. Это проверенный отказ до остановки GT. Доказательств успешного завершения DMA на устройстве нет.

[RETRY-20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/job/160727328673) остаётся последней нативной попыткой. Запрос 5a3c09ccf487c377e24ef48e7b5847ee1285cbf3, workflow oi-intel-n150-gpu-a0-a1.yml, run_attempt 1, результат FAIL на A0-independent-gate, код 1. Все шесть модулей A0 скомпилированы. A1 не начата. Последняя успешная пара — [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Хеши, сроки хранения и ссылки на артефакты 17928502267 и 17929110629 приведены в записи TL07 за 26.12.2026 23:48 +05. Проверка исправленного инспектора прошла локально. Активных запусков нет. Запрос RETRY-21 не создан. Для отдельной нативной сборки TL05 требуется новое прямое разрешение владельца.

Далее в отдельной копии проследить выдачу исключительного владения NPE и переход от UNITY при сохранении framebuffer. До появления независимого подтверждения IDLE и DRAIN, отзыва действующих PTE и сверки ABI остаётся HOLD. Команда из корня автономного комплекта — `bash verify.sh "$(mktemp -d)/review"`. Установка, attach, проверка 2D, 3D и VA-API на Chuwi не выполнялись. Gen12, ROTFB, USB, AX101 и тачпад без изменений.

## GPU-RUN012 · TL07 · 26.12.2026 23:48 +0500 · RETRY-20 не прошёл, проверка PCI исправлена

Последний коммит с кодом [c33800db5001cd3ad4ac46aaa68220dba104c72c](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/c33800db5001cd3ad4ac46aaa68220dba104c72c). Ветка agent/oi-intel-n150-gpu. [RETRY-20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/job/160727328673) завершился с ошибкой. Шесть модулей A0 собраны, независимая проверка внутри гостя вернула 1. До A1 выполнение не дошло. Последняя успешная нативная пара — [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Активных запусков нет. Одноразовый GO для RETRY-20 использован. RETRY-21 только подготовлен, требуется отдельное решение владельца. P0 открыт, запуск на Chuwi остаётся на HOLD.

- b1965f7586aa2d995351004194744c51a9c12eff сохраняет раздельные дельты TL06 от проверенных исходников TL05 и Gate c893.
- a1611b5b62b086d2bb0551815cb86cad8f97f98e закрывает допуск с первой ошибки FMA, исправляет порядок cap9 в Unified и согласованность VCS/VECS, добавляет локальные проверки Iris, Present, SSBO и поворота.
- be6e374e4436d59a370e70fef455bf72cb86bcc7 исправляет проверки PCI в госте и на хосте. Сохранены нативные исходники TL05 и их pins. Шаблон следующего запроса не является разрешением.
- c33800db5001cd3ad4ac46aaa68220dba104c72c добавляет проверку слота и слова завершения перед выдачей последней квитанции, восстановление TL07 и проверку исходного отказа CI без повторного запуска.

В TL05 проверка возможности отзыва на c893 возвращает отказ до удержания ссылки. Сборка обоих исходников при -O0 сохраняет вызов mod_hold_dev_by_devi, при -O2 устраняет недостижимый вызов. Старый инспектор требует семь импортов. Ошибка повторена на неизменённых lkpi_pci.o и linuxkpi из A0. Исправление be6e374e4436d59a370e70fef455bf72cb86bcc7 выделяет строгий профиль только для двух проверенных манифестов TL05. В нём обязательны все семь поставщиков SDK, шесть фактических импортов и четыре определения PCI в каждом ELF. Лишний hold и частные импорты NPE запрещены. Прежняя проверка остаётся для TL04. Локальный повтор на A0 прошёл, смесь TL04 и TL05 отклонена. Поддержка активной аренды этим не подтверждена.

Точка входа — gpu-n150/run012/tl07/README-RU.md. Из корня проекта восстановить отдельные исходники командой `python3 -IB gpu-n150/run012/tl07/stage.py "$PAIR" "$GATE" "$DEV"`. Проверка собранной A0 описана в gpu-n150/run012/tl07/audit/README-RU.md. Статус последней попытки доступен через `gh run view 51984179693 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. Следующая нативная проверка относится только к TL05 и исправленному инспектору.

До допуска устройства остаются переход от UNITY к отдельному домену с доказанной эксклюзивностью, выдача аренды при сохранении framebuffer, независимые подтверждения остановки GT, firmware и дисплея и завершения DMA, отзыв существующих PTE и проверка ABI целевого ядра. Пока выдачи lp_grant и nr_grant нет. Первым блокируется путь публикации BAR. Не подменять аппаратные события стендовыми. Сохранены запрет attach для всех ID, Gen12, aliases, ROTFB, USB, AX101 и тачпад. Нативные 2D, 3D и VA-API не подтверждены.

## GPU-RUN012 · TL05 · 26.12.2026 · Кандидат RETRY-20, нативная проверка ожидается

Поверх TL04 интегрированы девять локальных дельт. Изменены владение частными BO, lifetime VMA и TLB, сохранение DMA и IRQ при ошибках, запрет запасной страницы при ошибочном cookie. В TL05 LinuxKPI повторно проверяет состояние перед удалением обработчика после disable. При STOP i915 проверяет приём новых фрагментов map, dup и split. A1 дополнительно проверяет глобальный карантин DMA вокруг callback.

ABI LinuxKPI 0x4e150005, DRM facade 2.2. A1 использует уточнённые vtype_t и cc_caller_id для c893. Для обоих вариантов проверяются три метода Rust, десять интерфейсов LinuxKPI и источник bindings.rs через Cargo. Проверка аргумента linuxkpi_check выявляет старый drm_kms без импорта rbtree. Адаптирован стенд запрета bus master без имитации успешного отзыва. Старые ветви теста сохранены для TL04.

## GPU-RUN012 · TL04 · 26.12.2026 · RETRY-19 PASS · P0 открыт

Ветка agent/oi-intel-n150-gpu. После базы `904b19899cdbf4bd166b5916a706d626cb3da1b9` опубликован коммит кода `3843fe15cc7544198c26b7e3c0d73719e2c993e2` с точным деревом `f6a2af8c4fa03e785845c1cb08c0142d84e8f9a7`. Отдельный коммит запроса `092dc261ba8c84e33a1a3b4c5104996d3d9d21c5` запустил [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Задание 160573794723 завершилось успешно, 16/16 шагов. В запросе attempt 20, GitHub run_attempt 1. Разовый допуск исчерпан. Повтор и REPLAY запрещены.

По сравнению с RETRY-18 сохранены SDK, четыре поставщика символов, A0 drm_core и A0 drm_module.a. В drm_helpers и drm_kms отличается только порядок записей RELA при одинаковом составе. В LinuxKPI добавлены 24 экспорта, два импорта из DRM. В обоих i915n вместо ioremap используются lkpi_drmm_ioremap, lkpi_ggtt_ioremap и lkpi_ggtt_iounmap. В A1 изменены drm_core и Rust-архив. A0 использует vendor, A1 использует проверенную отдельную DDI с локальным config и четырьмя удалениями source только в сборочной копии. Проверены семь изменённых исходников Rust A0 и восемь A1.

Блокер P0 — в c893 нет подтверждаемого независимого отзыва DMA для всех requester ID при удерживаемой GGTT scratch и сохранении владельцев при отказе. При ошибке TLB требуется исключить преждевременное освобождение VMA и private BO. Локальная серия рассматривается отдельно, в эту сборку не входит. Установка, загрузка, probe, attach и испытания не проводились. Gen12 guard, запрет attach для всех ID, aliases, ROTFB и восстановление сохранены. Published HOLD. RUN013 закрыт.

## GPU-RUN012 · TL04 · 26.12.2026 · кандидат до отдельного RETRY-19

На базе `904b19899cdbf4bd166b5916a706d626cb3da1b9` принята нативная сборка TL03 [RETRY-18](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044). Восстановление исходных артефактов и проверка 2742 записей, 12 ELF, двух Rust-архивов и 914 объектов i915n успешны. Подтверждена ABI-метка LinuxKPI `0x4e150004`. Первый отказ внешнего инспектора в drm_helpers воспроизведён. Корректная последовательность prologue с `mov %rsp,%rbp` перед call теперь распознаётся с проверкой релокаций. Исправление инспектора локальное. Проверены 18 отрицательных случаев. Гость b566148705, целевой SDK c893, ABI ядра ноутбука остаётся открытым.

Серия 0008–0013 + 0015 общая. A1 добавляет 0001–0007, временный inventory, 0014 и 0016. Закрыты три ошибки владения слотом GGTT и отказ чистого generic detach без PCI grant. На A1 добавлена передача владения DDI через into_raw и удержание SysMem. Отдельная копия DDI e82e75d4 с изменением dma.rs и отдельный A1 lock с четырьмя удалёнными строками source. Штатный vendor и A0 сохранены. Новые символы BAR должны попасть в mapfile LinuxKPI и оба i915n. Ранее загруженных модулей эта серия не предполагает.

P0 открыт. При живой scratch SG снятие Bus Master требует нулевого числа DMA-удержаний раньше освобождения scratch. Нужна остановка при удержанной памяти с независимым подтверждением в Gate. При ошибке invalidate TLB фактические тела функций на стенде продвигают seqno и доходят до освобождения объекта. У private BO i915 нет гарантии через Rust BackingLease. Следующая работа — исправить отказ VMA и TLB до путей освобождения и реализовать запрет новых операций, удержание владельцев и безопасный отказ при отсутствии доказанного drain. Эксперименты TLB и NPE/IMMU из комплекта ревью исключены из этой сборки. Attach заблокирован для всех ID, Gen12 guard и aliases сохранены.

## GPU-RUN012 · TL03 · 26.12.2026 14:31 +05 · RETRY-18 завершён

Ветка `agent/oi-intel-n150-gpu`. От `9da6063ea3a0c4751b9ab913ebb4d6794202e122` опубликован [код TL03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/a91864c3498df091b5e528d294f37b82efbd73f5) `a91864c3498df091b5e528d294f37b82efbd73f5`, дерево `6b7f73c5c289a7110400f9d2dc1aba608ad6affd`. Отдельный [запрос](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/7d8633372ff6b278a4a1dc95f85e37c07ef73e3d) `7d8633372ff6b278a4a1dc95f85e37c07ef73e3d` добавил только `gpu-n150/ci/requests/run012-a01-retry-18.json`, attempt 19. [Run 51923223044](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044) · [job 160535191774](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/job/160535191774) · push · run_attempt 1 · 16/16 success. Время с 13:41:23 до 14:22:23 +05. Единственный GO на CI израсходован.

Серия 0008–0013 общая. A1 дополнительно включает 0001–0007, инвентарь ADL-N и 0014 с проверкой резерва GEM. Исходный `gpu-n150/ci/request.json` остался без изменений. После сборки обновлены только четыре журнала.

Отдельная локальная разработка P0 не входит в RETRY-18. Испытана доработка освобождения BAR, GGTT и DRM с подтверждением финального Rust put, удержания SysMem и бюджета GEM при отказе unbind, обработки ошибок fence, shmem, VMA и stolen. На Linux собраны 546 и 560 объектных файлов. Сценарии с отказами DDI проверялись на стенде. В отключённом варианте Gate проверена блокировка до очистки DMA. Для дисплея c893 выбирает UNITY, а обычный unbind не доказывает независимого завершения транзакций. Владение GPU, изоляция DMA и передача консоли остаются открытыми.

Статус PASS относится к CI. При передаче TL отдельно проверить окончание `checks/verify18.py` по исходным ZIP в пустом каталоге, включая ABI потребителей, SDK, dep-info и ELF. Во время чтения локального результата оборвалась связь со средой. Для восстановления проверить `git fetch origin refs/heads/agent/oi-intel-n150-gpu` и `git log -3 --oneline FETCH_HEAD`. Новую сборку не запускать. Установка, загрузка, probe/attach, аппаратная проверка и REPLAY не выполнялись. Target runtime ABI UNVERIFIED, Published HOLD, RUN013 PROHIBITED. Все защиты, ROTFB и резервное восстановление сохранены.

## GPU-RUN012 · TL03 · 26.12.2026 13:16 +05 · подготовка к отдельной сборке

`gpu-n150/patches/0013-lkpi-pci-dma-irq-abi.patch` применяется последним общим для A0 и A1. `0014-gem-reservation-commit.patch` применяется только к A1 после инвентаря. Сохранять единый комплект LinuxKPI ABI `0x4e150004U`, смешивание с ABI 3 недопустимо. Изменены `gpu-n150/ci`, тест PCI, описание серии и фильтр push в `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`. Старые запросы и REPLAY сохранены.

Хост Linux. Строгий INPUTS_ONLY и полный reverse прошли. A0 `0307958b34f7c01ca257a639857ec86caa6ccba8` и A1 `09eccf6e160e8f6af8c1fd5d3857419c601fdf5b` совпали с индексами локальной разработки TL02 по всем 3173 файлам. После нормализации абсолютного пути исходников совпали SHA-256 всех 546 + 560 объектов GCC. 61 проверка скриптов и 3 Cargo check на Linux успешны, включая отдельный SysMem. Это подготовка входов. Нативная совместимость нового состава не проверена.

При конфликте вставки в GEM оставалось списание до 4096 байт и двух сегментов в проверенном случае. Патч 0014 переносит фиксацию после успешной вставки, резервирует бюджет через checked_add и CAS. Обновлены проверки входов 0013/0014, Rust dep-info для ffi/illumos.rs и семейства символов LinuxKPI. Тест PCI учитывает отказ закрытия DMA. Защитный запрет attach сохраняется.

## GPU-RUN012 · TL02 · 2026-12-26T12:20:46+05:00 · RETRY-17 завершён

Ветка `agent/oi-intel-n150-gpu`. Код [8069851bf12415c2fe21fdbe1b6195ff06b23b70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8069851bf12415c2fe21fdbe1b6195ff06b23b70), дерево `9ad4b9cc6794e0e635296bd07ee838747e8ac3b3`. Следующий коммит [26c5c2a31dda211a051213b788ab37f0d7fe5890](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/26c5c2a31dda211a051213b788ab37f0d7fe5890) добавил только `gpu-n150/ci/requests/run012-a01-retry-17.json` (attempt 18). [Run 51907555212](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212), run_attempt 1, [job 160485069122](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/job/160485069122) **SUCCESS**. Отказов в RETRY-17 нет. Одноразовый GO исчерпан.

В изолированной OpenIndiana A0 → A1 успешно прошли сборку и линковку drm_core с Rust, linuxkpi, drm_helpers, drm_kms и i915n headless/display. A0 дал 158/292 объекта i915n и 0 функций ADL-N, A1 дал 165/299 и по 7 объектов с 17 функциями ADL-N. В 914 объектах и четырёх i915n отсутствует ссылка на lkpi_pci_attach. В обоих linuxkpi есть сильное определение. Проверены 12 ELF, карты линковки, DDI-провайдеры, CTF drm_core и 2740 внутренних SHA-256 двух скачанных ZIP.

P0 открыт. У родительского NPE нет доказанного контракта удержания и отзыва с независимой изоляцией DMA для 8086:46D4. Attach закрыт. Gen12, aliases, ROTFB и консоль сохранены. C/FFI и runtime ABI целевого ядра не подтверждены. На Chuwi драйвер не устанавливался и не загружался, аппаратное ускорение, KMS/DSI и видео не испытывались. C08 BLOCKED, C13 RELRO FAIL, C15 runtime UNVERIFIED. Published HOLD, REPLAY и RUN013 запрещены.

## GPU-RUN012 · TL02 · 2026-12-26T10:56:35+05:00 · приёмка исходников и подготовка RETRY-17

Подготовлен шаблон RETRY-17 (attempt 18) без одобрений. Удалён конфликт двух триггеров при добавлении запроса, сохранены ранее использованные JSON и REPLAY. Отдельная проверка TL01 требует отсутствие ссылки на lkpi_pci_attach в i915n и наличие определения в linuxkpi. Добавлена проверка семи импортов с привязкой к unix/genunix, режимов и байтов входов до сборки, совпадения полученных файлов с исходной описью и сверка SHA-256 ELF. Разрешение импортов сохраняется по модулям. Серия и stage_pair.py TL01 не изменены.

На момент подготовки GitHub 1ccb2f9c, изменений в удалённой ветке и запуска нет. Только OFFLINE. Для публикации и одного нового запроса требуется решение владельца. P0 открыт, установка и переход к B запрещены. Published HOLD, RUN013 PROHIBITED.

## GPU-RUN012 · TL01 · 2026-12-26T10:36:03+05:00 · локально, не опубликовано

Контрольная точка передачи RUN012 TL01. База 1ccb2f9c, последний удалённый код b659cf56, на 2026-12-26 10:34:40 +05:00 активных запусков нет. Старая история №44/45 сохранена. Итоговая общая 0012 SHA-256 3a046e599c1872bc76dc1d19d3c0d3975ac9775e71dbdd74f410a3e5344b6eb9. A0 1390247b0c8127912305225443f16abed5c9492c, A1 44f0cae79e95a90a41344fe1b30bcb4b695d6789. После распаковки восстановлены Git, staged WIP и TL01, повторены обе подготовки, все 3173 файла, тесты функций, Rust, ABI и 996 TU. Сводка в gpu-n150/docs/GPU-RUN012-TL01-RU.md. P0 открыт. Без контракта c893 закрыты все новые attach i915n. Общие PCI записи без гранта запрещены. GEM review отдельно. Сборка OI, runtime и N150 не запускались. Не устанавливать. Из корня ZIP продолжить командами 00-START-RU.md, начиная с bash restore.sh "$dest" на новом пути. После приёмки TL нужен отдельный допуск на изолированный цикл нативной сборки и линковки без установки и passthrough. До него только offline, Published HOLD, RUN013 запрещён.

## GPU-RUN012 · TL01 · 2026-12-26T10:30:52+05:00 · локально, не опубликовано

Независимая сверка CTF выявила, что потребитель ранее принимал 21/21 противоречивых отчётов с перепутанными source, object, depfile, неверными типами, макросом и пропуском -MF. Усилены чтение JSON и сверка обоих argv, включая путь и типы. Теперь 0/21. Повторный запуск без четырёх pins остановлен. Повторены discovery и строгий INPUTS_ONLY на обновлённом stage_pair.py, сравнение 3173 экспортированных файлов, деревья идентичны. Восстановление проверяет зеркала из review и обратимость WIP.

## GPU-RUN012 · TL01 · 2026-12-26T10:28:29+05:00 · локально, не опубликовано

Соединил защищённый scanout и BO в scan_check_bo. Проверяются совпадение домена и поколения, предел PA, исключение обоих BAR и всей stolen, привязка всех 24 страниц к независимому преобразованию в трёх снимках при шести удержаниях. Первый интегральный прогон остановился на первом resolve. Фикстура задала PA для DMA 4096 как для 0. Исправлен расчёт тестового преобразователя. Пройдены 23+27+48+16 сценариев на A1. Снимки синтетические, повторный вход запрещён, scan_drop снимает только удержания копии. Ключи пары DRM не менялись.

## GPU-RUN012 · TL01 · 2026-12-26T10:27:01+05:00 · локально, не опубликовано

После сверки gen8_init_scratch, setup_scratch_page и TGL_CACHELEVEL снято ограничение стенда на пустые соседние записи. На Gen12 scratch допускает запись. Реализована проверка закрытой копии всех семи таблиц и 4/64 КиБ scratch на каждом этапе. 48 дополнительных сценариев ASan/UBSan прошли. Закрытая схема предполагает непрерывные интервалы и нулевое начальное заполнение. Следом связываю наблюдения BO с сохранённой областью scanout.

## GPU-RUN012 · TL01 · 2026-12-26T10:24:53+05:00 · локально, не опубликовано

На A0/A1 сопоставлены 729 фактов UAPI, проверены Rust minor, open/permit/close, 19 основных и по 15 команд i915 для headless/display. Первые 699 строк не включали compat. Добавлена вторая таблица. Заголовки libdrm 2.4.134 и c893 показывают четыре расширенных на 8 байт ioctl синхронизации, возврат исходного хвоста и отказ при усечении проверены отдельно. Семантика новых полей и реальный ioctl открыты. Независимый обратный и прямой git apply TL01 на чистой копии восстановил d82c70b5 и ce14c9f0. Далее повтор всей цепочки из пакета.

## GPU-RUN012 · TL01 · 2026-12-26T10:21:05+05:00 · локально, не опубликовано

После первой распаковки копия tl сохранила устаревшие stat индекса. git update-index --refresh перед git apply устранил отказ, повторены восстановление Git, discovery, strict, все стенды, 996 TU из ZIP. Затем объединены тела LinuxKPI PCI, i915_pci, GT и GEM в одном бинарном стенде с подменой владельца только в тестовом конструкторе. Подтверждены 17 сценариев на режим и дерево. Получены libdrm 2.4.134 с SHA ac5e74d1, перехожу к сверке ABI маршрутизации.

## GPU-RUN012 · TL01 · 2026-12-26T10:16:46+05:00 · локально, не опубликовано

Независимый повтор на обоих экспортах прошёл после завершения интеграции реальных early/late/release. 23 контрольных и 25 новых сценариев GT на режим, проверки финального put и двухпоточный ioctl. Пройдено сравнение C и Rust с facade_layout.illumos.out, 41 размер и 277 смещений. Firmware: на c893 16/16 коротких чтений выглядят успешными, в отдельной дельте 0/16. J02 повторно подтвердил C13 FAIL в двух DDX. Git HEAD 1ccb2f9c, активных запусков нет. Ошибка GitHub API с экранированной веткой устранена прямым путём и сверена ls-remote.

## GPU-RUN012 · TL01 · 2026-12-26T10:15:08+05:00 · локально, не опубликовано

0012 v2 3a046e59, 21 путь. Новый discovery, независимая сверка и строгая пара 1390247b и 44f0cae7 прошли все 3173 файла. Полнофайловая проверка 996 TU без ошибок. Первый общий прогон прерван внутри обновляемого теста GT, в подменах не было тел early_probe, late_release и release. Результат не засчитан. Проверяю также layout C/Rust.

## GPU-RUN012 · TL01 · 2026-12-26T10:13:51+05:00 · локально, не опубликовано

На v1 воспроизведён ложный успех pci_enable_device при 0xffff. Проверены исправления отказа по декодеру, безопасного завершения при смене COMMAND до первой записи и адресной арифметики scatterlist. Второе ревью GT добавило блокировку ioctl через SRCU, разделение shrinker и PM, контроль повторного retire и маскирование IRQ при timeout с подтверждённым владельцем. Новый путь intel_gt_requests.c требует нового discovery.

## GPU-RUN012 · TL01 · 2026-12-26T10:12:21+05:00 · локально, не опубликовано

Подготовлен отдельный пассивный разбор одной страницы BO без команд. Прошли 27 случаев с кодировщиками PDE/PTE из A1. Проверяет четыре уровня, домен, временной предел, инвалидацию снимка при ошибке, адреса, отрицательный контроль, fence/IRQ, сравнение 1024 слов. Успешное сравнение не освобождает память. Узкий профиль пока отвергает scratch-соседей реального PPGTT.

## GPU-RUN012 · TL01 · 2026-12-26T10:11:03+05:00 · локально, не опубликовано

На Linux nightly-2026-04-16 повторены четыре сочетания Rust A1, review/0008 и отдельной CAS-доработки, обычный и инструментированный варианты. После двух гонок вставки исходный учёт оставляет 8192 байт и 4 сегмента, review/0008 возвращает нули. Предельный искусственный reserve переполняет временное значение, CAS это исключает. Обе дельты только review. Проверены 82 перехода Git в обе стороны, 16 ZIP, J01/J02 softpipe и точное media.json. C08 открыт из-за неполноты исходного набора.

## GPU-RUN012 · TL01 · 2026-12-26T10:10:36+05:00 · локально, не опубликовано

На A1 реализованы две отдельные стадии проверки scanout, с явной идентичностью Chuwi, без включения регистраций. 23 сценария host прошли поверх исходников из экспорта. Наблюдавшиеся reg 1/2/3 использованы без фиксированных PA в коде. Модельный кадр 2250 страниц. Подтверждение домена, epoch и обратный порядок 6 удержаний обязательны. Сохранённые свойства не доказывают реального mapping.

## GPU-RUN012 · TL01 · 2026-12-26T10:08:46+05:00 · локально, не опубликовано

После устранения скрытия pfn макросом стенда TL01 принимает десять ошибочных наборов DMA, актуальный код отвергает все десять и отвязывает каждый из восьми ошибочных полных bind. Контракты 33+1+5, Present и медиа 4 пройдены. Далее составной путь NPE → stolen → проверка защищённого scanout.

## GPU-RUN012 · TL01 · 2026-12-26T10:07:39+05:00 · локально, не опубликовано

Перенесены проверки PCI на фактические тела 34 функций и структуру 0012 с pthreads. Исправлены конфликт имени id в макросе и unused dip подмены. Прошли ASan/UBSan, восемь конкурентов, FMA, удержание при ошибке release и повтор отказа без второго devres. Отдельно N02 распакован статически, media.json совпал.

## GPU-RUN012 · TL01 · 2026-12-26T10:05:52+05:00 · локально, не опубликовано

На пробном составе 0012 22ed5a62 строгий INPUTS_ONLY совпал с discovery. Host GCC syntax прошёл 41+158+292 и 41+165+299 единиц компиляции, предупреждения сохранены. Повторно доступны точные N02 и J02, после первой ошибки определения пути восстановлены из MASTER. Проверяю старые ELF без исполнения и модель DDI.

## GPU-RUN012 · TL01 · 2026-12-26T10:05:02+05:00 · локально, не опубликовано

Первая интеграция GT и контрактов на 20 путях 0012. Строгий запуск при пустых pins остановлен. Отдельная пересборка индекса и сравнение всех файлов discovery подтверждают 23 и 42 изменения, возврат к 5b76c9ff, 14 зеркал и 3 негативных контроля. Пробные корни 30844b8e и 79dd3261, начаты строгая локальная сверка и проверка TU.

## GPU-RUN012 · TL01 · 2026-12-26T10:01:53+05:00 · локально, не опубликовано

На контрольной версии вновь подтверждён разрыв сигнатуры intel_pci_set_io_decode, строка 335. Исправлен вызов, возврат ссылки VGA, отказ до writes при неизвестном decode, запрещены изменения MCHBAR. DMA проверяет перенос адреса, полноту cookies, маску и длину при сохранении более строгого порога c893 rootnex. На целых TU host GCC -fsyntax-only без ошибки.

## GPU-RUN012 · TL01 · 2026-12-26T10:00:20+05:00 · локально, не опубликовано

Восстановлены закрытый ранний допуск, две декларации private, межпоточное резервирование узла до конструктора, явный владелец, пред- и постконтроль FMA и общая проверка записи COMMAND. Ранний отказ сохраняет исходный MASTER. Новый источник гранта для c893 не создавался. Подтверждена Linux nightly 2026-04-16, получены заголовки c893. Следом проверяю код на полном наборе TU.

## GPU-RUN012 · TL01 · 2026-12-26T09:57:58+05:00 · локально, не опубликовано

После смены среды временная копия предыдущего сеанса и её локальные checkpoints недоступны. Сохранилась история работы. Новый ZIP идентичен 04e112a3… 277/277 и baseline 258/258. На неизменном 1ccb2f9c и f65a9df3 восстановлены полные checkout, TL01 и дельта журналов. Контроль 12/14 → 2/14 → 0/14 совпал с host.log, ce14c9f0… подтверждено повторно. Восстанавливаем незавершённые изменения, прежние pins и временные результаты не подставляем. В предыдущем сеансе были отказы TLS, stat-кеша Git, LSan, ошибка вызова intel_pci_set_io_decode, учёт GEM 8192 байт и 4 сегмента, неверные cookie, раннее освобождение GT, незавершённая v3. Далее проверка на итоговых байтах.

## GPU-RUN012 · TL01 · 26.12.2026 · 03:00 UTC+05:00 · локальный кандидат

- i915_driver.c, lkpi_pci.c, i915_illumos.c в совокупной дельте 48d4220a584ca1ff4957dd2fb5737a867260e580b9ebe5ee424f79a77e2c46e3 к состоянию после 0011. Исправлены сохранение ошибок при очистке, отрицательный возврат на двух путях с ошибочным +1, удержание при уже активном claim в проверенной последовательности и парность уничтожения lp_cmd_lock.
- Для внешнего attach добавлен отсев по свойствам и существующим группам ID до консоли и LKPI. Поддержка 46D4 не включена. Guard и aliases неизменны. Остались P0 по владению, гонкам, времени жизни и порядку остановки. Изменения пока переданы только в пакете TL01.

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
