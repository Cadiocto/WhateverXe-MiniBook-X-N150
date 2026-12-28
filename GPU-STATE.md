## GPU-RUN012 · TL13 · 2026-12-28T23:54:34+05:00 · Рабочая очередь DDI, исходное открытие и проверка Paired №12

На b79ac82 добавлены vgatext_npe_service, диспетчеризация в отдельную очередь, чтение и отзыв. Компиляция с c893 и матрица двух читателей прошли, подробности tl13/evidence/worker.txt. Реальная регистрация владельца и аппаратное завершение отсутствуют. Исходные ZIP Paired №12 прошли статическую проверку 20 ELF, обе ветви в блоке отказа выбирают ENODEV до private_prepare. См. tl13/evidence/paired12.json. Stock №12 выполняется. Следующий запрос Linux на текущем составе, затем новая нативная пара только после завершения №12. HOLD.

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

Тимлид восстановил состояние после 17057c57. [OpenIndiana №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965) прошла целиком, Paired 161766076490 и Stock 161766076965. На Linux сверены четыре ZIP, повторена проверка двух профилей, клиентов и 40 ELF. [Решение и состояние](gpu-n150/run012/tl13/02-STATE-RU.md), [оригиналы и суммы](gpu-n150/run012/tl13/evidence/run11.json). Статика принята. Физическое испытание, установка и RUN013 остаются на HOLD. Новый запрос CI не отправлялся.

[Задание TL13](gpu-n150/run012/tl13/01-AGENT-RU.md) в рамках RUN012. Начать с `python3 -IB gpu-n150/run012/tl13/coverage.py` из корня Git и воспроизводящего теста. Стенд использует 2 объекта и 64 байта, Mesa на CPU дала 9 объектов и 768 байт. В параллельной работе нужны поддержка Gen12, владелец, IDLE и DRAIN, ответ в исходное открытие, независимый возврат и графический стек. Не повторять №11 без изменения входов.

Источник запроса f7736daf, review-head d95889f5, исходники исправления 6131e98e. Оба Paired headless при достижении проверки поколения отклоняют Gen12 до private_prepare. На Chuwi действий не было.

## GPU-RUN012 · TL12 · 2026-12-28T19:46:23+05:00 · Paired №11 PASS · устранение ошибки DDI подтверждено нативными объектами

На [d95889f5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/d95889f5dbb63419363d461a96750e6948e04fa0) проверен [Paired №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965/job/161766076490). [Архивы](gpu-n150/run012/tl12/evidence/paired-11.txt) 18057924002 и 18057869028 приняты для одного профиля. В lkpi_npe_receipt_v1 обе релокации теперь указывают на bcmp. Сверены 20 исходников клиента, 16+14 испытаний в VM, по 1842 импорта модулей и 12 общих структур DDI для A0 и A1. В ELF консоли подтверждены 8 вызовов. По одному вызову сохранения результата в каждой паре headless (объект и модуль), ни одного в display. Дальше [Stock №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965/job/161766076965), затем статическая приёмка всех четырёх архивов 52306499965/1 с фиксированным review-head d95889f5. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T18:38:04+05:00 · Новая изолированная OpenIndiana №11 после исправления DDI

Запущена [№11, попытка 1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965) на [f7736daf](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/f7736daf4cb38e95ff26b3ae130e4a4591bbbb12), родитель [67fbeadb](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/67fbeadb7e1d05df6aef5de75ee737006966f1e4). [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965/job/161766076490) выполняется, [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965/job/161766076965) в очереди. Исправленные деревья A0 51002348 и A1 9e056a23. Предыдущая попытка завершена. Далее проверить первые архивы через check-profile и после успеха обоих заданий выполнить [полную перекрёстную проверку](gpu-n150/run012/tl12/recheck.sh). При отказе исследовать исходные журналы. Аппаратное исполнение на Chuwi и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T18:37:13+05:00 · Проверен Stock №10, завершён разбор попытки

На [6cda6a5d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6cda6a5dd87e23d46475325f7e8908f0793f5a68) завершены проверки [Stock №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512290). В [архивах 18055680214 и 18053749427](gpu-n150/run012/tl12/evidence/stock-10.txt) подтверждены сборка Stock и статическая проверка клиента. Попытка 52291378633/1 завершилась ошибкой Paired при линковке LinuxKPI. Исправление 6131e98e проверено локально и в Linux №19. Следующий шаг — нативная проверка изменённых A0 и A1 в обоих профилях одной новой попытки, без заимствований из №10. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T17:54:29+05:00 · Linux №19 и повтор 6131e98e · проверены все 28 наборов импортов

На [fe4133df](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/fe4133dfc7bce9c1cbf1257ed0759548d0b42385) [Linux №19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52298343176/job/161738682728) прошёл. В [архиве 18050792801](gpu-n150/run012/tl12/evidence/linux-19.txt) сверены 3376 входов и 2212 записей об объектах. Сопоставлены [все 28 групп](gpu-n150/run012/tl12/evidence/abi-delta.txt) с №17. Единственное новое имя импорта lkpi_npe_snapshot_v1 относится к обоим Paired headless и обеспечивается LinuxKPI. На [6131e98e](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6131e98efdb87ef33e4b1f4675405343ff5e5dc3) [полная локальная проверка](gpu-n150/run012/tl12/evidence/linux-6131e98e.txt) успешна, совпали протоколы 41 проверки владельца, 19 вариантов GEM и поставщиков консоли. Ждём окончания Stock №10, после проверки его результатов нужен один новый нативный запрос. Аппаратное исполнение и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T17:48:14+05:00 · Paired №10 · SDK и DRM Core прошли, устранён импорт memcmp в LinuxKPI

На [175b98e2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/175b98e2e381fba7c37125dfb81fda39eb6dce28) [Paired №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512789) прошёл клиент, UTS, ABI и сборку DRM Core. В нативном vgatext подтверждены восемь вызовов. [Первая ошибка](gpu-n150/run012/tl12/evidence/paired-10.txt) A0-linuxkpi-all — неразрешённый импорт memcmp. Найдены две релокации в lkpi_npe_receipt_v1. Вариант ядра использует bcmp из штатной DDI. [Проверены](gpu-n150/run012/tl12/stop/compare_import.sh) A0 и A1, остальные 83 импорта совпали, обе матрицы по 14 сценариев прошли. Исправлена проверка импортов Linux, прежний результат №18 закономерно отвергается по новому критерию. Деревья 51002348 и 9e056a23 подготовлены, оба профиля прошли native/prepare.

Далее повторить полную проверку Linux и отдельно проверить [Stock №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512290). Нативный повтор только после окончания текущей попытки. Физический запуск и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T17:06:53+05:00 · Повторная нативная проверка №10 после исправления vgatext

На [175b98e2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/175b98e2e381fba7c37125dfb81fda39eb6dce28) с родителем [353f95d9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/353f95d9eae17899eebb2f351f134cc16a948af1) запущена [сборка 52291378633/1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633). [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512789) выполняется, [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52291378633/job/161715512290) в очереди. Законченная №9 проверена до запроса. В Stock №9 отсутствуют приватные вызовы в vgatext и восьми проверенных ELF. Дальше проверить обе пары артефактов только №10 через [recheck.sh](gpu-n150/run012/tl12/recheck.sh). При отказе разобрать первую ошибку по исходным логам. [Сводка](gpu-n150/run012/tl12/MASTER-SNAPSHOT-RU.md) обновлена. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T17:05:49+05:00 · Stock №9 проверен отдельно, исправленные входы готовы для следующей пары

На [295caca8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/295caca81cd3e7843acfcacd689a408afbf3d3e3) проверен [Stock №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668105487). [Артефакты](gpu-n150/run012/tl12/evidence/stock-9.txt) 18047044052 и 18049235173 прошли проверку отдельного профиля. Нативный клиент совпал с [Paired №9](gpu-n150/run012/tl12/evidence/paired-9.txt). Вся попытка 52277154308/1 завершилась неудачно из-за Smatch. Для повторной квалификации нужен новый отдельный запуск с [d36e65e0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/d36e65e089fbd29e442a769507e72f34d7c6ff1d). Результат Stock №9 не переносится в следующую сборку. Затем проверить четыре архива одной новой попытки. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T16:09:03+05:00 · Кандидат d36e65e0 после Smatch · полная проверка Linux и MASTER SNAPSHOT

На [d36e65e0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/d36e65e089fbd29e442a769507e72f34d7c6ff1d) повторён [полный изолированный прогон](gpu-n150/run012/tl12/evidence/linux-d36e65e0.txt) с чистого checkout. Результаты всех выбранных групп совпали с №9. В собранном на Linux vgatext восемь проверяемых вызовов для Paired, ноль для Stock. Обновлена [сводка по 16 пунктам](gpu-n150/run012/tl12/MASTER-SNAPSHOT-RU.md). В момент записи [Stock №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668105487) выполняется, повторное задание не запущено. Дальше закончить разбор Stock, проверить статус всей №9, запустить отдельную нативную квалификацию исправленных входов. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T16:04:20+05:00 · Paired №9 · клиент прошёл, исправлены пять отказов Smatch в vgatext

На [34a8ec70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/34a8ec70f7b1d72d6e7a88fd867ace3d4aaeef7f) [Paired №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668104886) дошёл до shared-target-sdk. [Архивы](gpu-n150/run012/tl12/evidence/paired-9.txt) 18044096585 и 18044197318 проверены. Клиент прошёл, 16+14, DSO d63d48b0…, без встроенного пути. Первая ошибка — Smatch illumos_kernel не распознал __atomic_load_n и __atomic_store_n в vgatext. Модули в этом профиле не собраны.

Сохранён [переход на атомарные операции Gate с барьерами](gpu-n150/run012/tl12/owner/owner.diff). Собран Smatch из c893, [повтор](gpu-n150/run012/tl12/evidence/smatch.txt) показал 5 ошибок до изменения и 0 после. Подготовка обоих профилей, 41 проверка на каждое дерево, 2250 подмен PTE и 77/31 импортов прошли. Верификатор не ослаблялся. Далее завершить проверку [Stock №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668105487), по окончании №9 запустить одну новую пару с исправлением. Установка, физический запуск и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:57:13+05:00 · Подтверждена роль второй записываемой страницы Iris в программной модели

На [0e2208c3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/0e2208c3b89335682d10061e4c35a77326d803ee) проверено восстановление Git из приращения от 51811de7, SHA и дерево совпали. [Изолированное наблюдение №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52279534690/job/161676094781) на b9aa7744 завершилось успешно. [Архив 18043267034](gpu-n150/run012/tl12/evidence/iris-3.json) принят. Снимок EXECBUFFER2 до и после наблюдения совпадает побайтно с №2. [Назначение объекта 8](gpu-n150/run012/tl12/iris/RESOURCES-RU.md) подтверждено ссылками fine-fence. Объект 3 относится к данным. Выявлены все 15 пропусков в изменённых протоколах. Эти сведения не подтверждают фактических записей GPU. Далее дождаться Paired №9, проверить его пару evidence/native, затем проверить Stock и обе конфигурации вместе. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:53:17+05:00 · Регрессия Linux на входах №9 и команды независимого воспроизведения

На [b9aa7744](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b9aa7744332c67367f441bda19250ee266c7aaf9) выполняется [отдельное наблюдение Mesa №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52279534690/job/161676094781) с обязательным побайтным сравнением записи до и после. На [чистой копии запроса №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/34a8ec70f7b1d72d6e7a88fd867ace3d4aaeef7f) [полная проверка Linux](gpu-n150/run012/tl12/evidence/linux-full9.txt) прошла. На обоих деревьях повторены 41 случай владельца, 19 вариантов GEM, 14 проверок доставки и сравнение с №7. Подтверждены 2250 подмен PTE. Локальный клиент 16+14, проверка имён зависимостей и отказ со встроенным путём прошли.

Сохранены [команды повторения](gpu-n150/run012/tl12/REPLAY-RU.md) и [проверка нативной пары](gpu-n150/run012/tl12/recheck.sh), локально повторены 32 теста инструментов. Следующий шаг — сверить оригиналы нативной №9 и результат наблюдателя Iris. Никаких действий на ноутбуке, RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:50:32+05:00 · Измерен набор объектов Iris в тесте Mesa

На [06345677](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/06345677bfe827762af9de374ad3a74cde1bf021) проверен архив 18042013532 [Iris №2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52278269259), контрольная сумма записи совпала с №1. [Измерено](gpu-n150/run012/tl12/evidence/iris-2.json) 725 страниц, девять объектов. Помимо 12 КиБ данных, WRITE запрошен ещё для одной страницы. Для различения объектов собрана дополнительная проверка ссылок в отдельной копии Mesa на CPU. Далее сравнить побайтно записи до и после наблюдения и проверить принадлежность второй страницы.

[Сводка ABI](gpu-n150/run012/tl12/static_summary.py) проверена на принятой №7 отдельно. Paired №9 выполняется. Для повторного прогона Linux на 34a8ec70 исправлен PATH после отсутствия rustc, используется закреплённый Rust 1.97.0-nightly. Запуск на Chuwi и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:45:39+05:00 · Проверен отказ на 46D4, приняты регрессии Mesa и контрольных протоколов

На [f9ed514a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/f9ed514a85daab891403c8fef3aa7848abf34446) [инвентаризация Iris №2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52278269259/job/161671863465) собирает данные без GPU. Локально повторена [проверка функции n150_iris_check3_v1](gpu-n150/run012/tl12/iris/mesa/RESULTS.txt), 27 подмен полей, отдельный syncobj с прежним номером и баланс ссылок. Обе версии shim собраны. [Репетиция №13](gpu-n150/run012/tl12/return/return-13-check.txt) прошла обе проверки. При повторе Tesseract отвергнуты курсор и история, [94 изменённых протокола](gpu-n150/run012/tl12/return/test_rehearsal.py) отклонены.

В [исходниках A0 и A1](gpu-n150/run012/tl12/evidence/guard.txt) воспроизведено решение i915_driver_probe_reserved на 20 значениях поколения. При достижении этой проверки 46D4 получает -ENODEV до i915n_private_prepare. Защита сохранена. Дальше сверить результаты нативной №9 и опись девяти объектов Iris. Запуск на Chuwi и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:42:21+05:00 · OVMF прошёл восемь этапов, частная Mesa сформировала запрос в CPU shim

На [fe5dd77c](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/fe5dd77cbc4bc2453ca75e499d1d8cb7c94b717c) завершена [репетиция №13](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277311165/job/161668628942). Оба рецензента подтвердили [OVMF_STOCK_ONLY](gpu-n150/run012/tl12/evidence/return-13-accepted.json), 8/8. [Отчёт](gpu-n150/run012/tl12/evidence/return-13.json) содержит пять холодных запусков, включая возврат после остановки до загрузчика, в загрузчике и после старта ядра. Каждая пара снята с живой VM до OCR с промежутком 480–486 мс. Диск не изменился. Кандидата и GPU в VM нет. Доказательств восстановления Chuwi нет.

На [60a8c337](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/60a8c3375cff2d37d0405741bf472a2f0ec61047) принята [сборка Iris №1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52276989479/job/161667573535). [Протокол](gpu-n150/run012/tl12/evidence/iris-1.txt) подтверждает сборку Mesa 26.2.7 и один EXECBUFFER2 в CPU shim с 9 объектами, сигналом и 768 байтами. Проверена привязка всех 9 диапазонов на A0 и A1. JOB и выпуск команды отклонены как требуется. Добавлен [разбор размеров и прав всех объектов](gpu-n150/run012/tl12/iris/inventory.py), включая отказы по размеру, флагам и пересечению. Пройдены два локальных теста, далее получить отдельный обезличенный перечень из изолированной Mesa. Нативная №9 выполняется. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:36:25+05:00 · Оба отказа №8 воспроизведены. Запущена нативная проверка №9

[Оба профиля №8](gpu-n150/run012/tl12/evidence/failure8.txt) завершились с идентичным SHA клиента и отказом RPATH/RUNPATH. Проверены оригинальные четыре архива, первичная ошибка подтверждена отдельно на Paired и Stock. После исправления 4a18e3d0 и окончания №8 запущена [сборка №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308) на [34a8ec70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/34a8ec70f7b1d72d6e7a88fd867ace3d4aaeef7f), [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668104886) и [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52277154308/job/161668105487). Отдельно выполняется [тест Iris №1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52276989479/job/161667573535) на [60a8c337](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/60a8c3375cff2d37d0405741bf472a2f0ec61047) без GPU.

Для OVMF добавлена съёмка первого PS1 параллельно распознаванию предыдущего кадра. Обязательны два полных растровых совпадения и живая VM, обработка паники сохраняется. Повторены 21 тест лаборатории. Следующий шаг — наблюдение №13 после изменения стратегии съёмки и приёмка архивов №9. Физические действия и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:34:16+05:00 · Репетиция №12 · только SeaBIOS, подготовка отдельной проверки Iris

На [4a18e3d0](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/4a18e3d0038f5dd463efc49898d7f5e2b4d824f4) сверена [серия №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52275658667/job/161663142167). Артефакт 18043245360, SHA-256 968781cab1dd2d7915efe246cb080eefe1a4cb4bafebcf5e632da6f9ec9e27be. [Данные](gpu-n150/run012/tl12/evidence/return-12.json) подтверждают восемь фаз SeaBIOS, 5 пар консоли. OVMF получил лишь одно подтверждение, 34 пропуска по ширине, штатный диск неизменен. return_review отклонил uefi_path. Далее отделить обнаружение первого кадра от задержки предыдущего распознавания. Физический возврат HOLD.

Подготовлена отдельная проверка привязки приватного Mesa Iris 26.2.7 к клиенту в Linux без GPU. Локально отсутствует полный комплект средств Meson, Ninja и LLVM. Изолированная проверка предназначена для сборки и повторения формата запроса через штатный CPU shim. Она не исполняет команд на Intel и не меняет нативный профиль. Проверен синтаксис сценариев. Далее отдельный запрос и анализ его результата.

## GPU-RUN012 · TL12 · 2026-12-28T15:29:32+05:00 · Исправлена компоновка DSO клиента, отрицательный контроль оставлен

На [4357085d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/4357085dcff5dcca5c757de95a12dbc14bf4895a) воспроизведён отказ на исходном ELF Paired №8 a84f0cd82f98c59f4495da4ba9a91d7b2312e3a4e196a982f2813954c5bc0545. [Разделены GCC и ld](gpu-n150/run012/tl12/client/build.sh). В Linux принята чистая DSO, отвергнута копия с тем же встроенным путём. Синтетические проверки 16+14 пройдены. Запрет RPATH/RUNPATH не менялся. Для испытания в OpenIndiana нужен следующий запуск после завершения Stock №8 и разбора его архива.

Проверен [распознаватель с реальным Tesseract](gpu-n150/run012/tl12/return/pair-real-ocr.txt), обе правильные пары приняты и все 12 ложных отвергнуты. [Репетиция №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52275658667/job/161663142167) выполняется. Дальше сверить два независимых кадра на каждом холодном старте и все периоды прерывания. Физический запуск HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:27:42+05:00 · Linux №18 принят локально, OpenIndiana №8 остановилась на проверке клиента

На [7383cd0f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/7383cd0f97e8c1b6fdb137cabe2229ea7a5ab1de) запущена [репетиция №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52275658667). Полный прогон в [чистой копии №8](gpu-n150/run012/tl12/evidence/linux-full8.txt) успешен. Проверены [описи Linux №18](gpu-n150/run012/tl12/evidence/linux-18.txt), 3376 входов и 2212 записей об объектах. На Linux повторены [DRI3 и графика](gpu-n150/run012/tl12/desktop/RESULTS.txt), 49 кадров Canvas, 12 кадров 3D с MSAA, 48 кадров четырёх кодеков на CPU. См. [учёт ресурсов](gpu-n150/run012/tl12/iris/RESOURCES-RU.md) и [сравнение 14 сценариев](gpu-n150/run012/tl12/evidence/stop-comparison.txt).

В [Paired №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274230505/job/161658404421) на 68073691 DSO собрана, ABI 224/240 и 16+14 проверок успешны. Затем client/review.py отклонил RPATH и RUNPATH /usr/gcc/14/lib/amd64. Evidence 18042740247, Native 18041781819, оба SHA-256 сверены. Stock ещё в работе. Далее проверить окончание Stock, разделить компиляцию GCC и линковку DSO системным ld с сохранением строгой проверки. Запускать новый запрос только после завершения №8 и проверки исправления. HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:25:46+05:00 · Два независимых снимка QMP до распознавания

На [a7ee5022](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/a7ee5022fadaecc1cf44a4b92d0cb6f332a8da38) проверена задержка обработки снимков. В №11 один положительный полный кадр в каждом контроле. Два прохода распознавания могли занять всё оставшееся окно. Отделены съёмка и OCR, до разбора первого кадра берётся второй отдельный снимок через 450–3000 мс при подтверждённой работе VM. Не учитываются один курсор, прошлое приглашение, одно наблюдение или история входов. Локально пройдены 20 тестов лаборатории и 4 проверки протокола. Далее изолированное наблюдение №12 без драйвера, GPU, ввода и сети. До его приёмки независимый возврат HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:22:42+05:00 · Кандидат №8 в OpenIndiana и полный путь отмены от владельца

На [36f1feb3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/36f1feb315e8962e770bbff05bc40b7f2e9d896a) подготовлен нативный клиент. Запущены [Linux №18](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274100512/job/161657969459) на [bd9dc270](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/bd9dc270d4664506265665306f76bd07439753b9) и [OpenIndiana №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274230505) на [68073691](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/68073691930c0f694ef62f1b8da4a0d74c92038b), [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274230505/job/161658404421) и [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52274230505/job/161658404044) последовательно. Полный локальный прогон прошёл. В отдельной чистой копии №8 идёт контрольное воспроизведение. По [77 импортов Paired и 31 Stock](gpu-n150/run012/tl12/evidence/console-link.txt) сверены предварительно на Linux с провайдерами №7.

Добавлены [три соединённых испытания](gpu-n150/run012/tl12/owner/README-RU.md) через общий канал консоли и LinuxKPI. По 41 проверке A0 и A1. Пройдены 6 старых и 2 новых теста [статических мест вызова](gpu-n150/run012/tl12/qualify.py). Нативные архивы пока не проверены. [Репетиция №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52273564700/job/161656209270), артефакт 18041772422, SHA-256 3e7cd462a709668b24f38b35fb4ee067c921e0b34307b94bea7b2c66659403ad, [отказ](gpu-n150/run012/tl12/evidence/return-11.json). В обоих контролях лишь один подтверждённый кадр. Все 69 пропусков относятся к ширине. Далее проверить задержку OCR до второго снимка и результаты CI. Физический запуск HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:16:04+05:00 · Клиент CHECK-3 для изолированной OpenIndiana и контроль снятия драйвера

На [557fd55d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/557fd55d08fa4ba1ee7128d1133ced5f2dd61e9d) добавлена [сборка клиента](gpu-n150/run012/tl12/client/README-RU.md) в обоих гостях. Локально пройдены Linux ELF, 16 синтетических сценариев, 14 проверок ответа, отказ без частного контекста и GCC 14 с заголовками c893 и Mesa 21.3.9. Проверка 12 объектов A0/A1 обоих профилей и [частичная проверка импорта](gpu-n150/run012/tl12/evidence/partial-link.txt) пройдены. Гостевая сборка и совместимость ноутбука пока не проверены.

Полный локальный прогон остановился в старой выборке poststop из-за отсутствия новой функции i915n_snapshot_stop. Теперь выборка включает её и явно моделирует отсутствие подписчика. Повторено по 72 отрицательных сценария для каждого дерева. Дальше завершить полный прогон и квалификацию нового кандидата. Физический запуск HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:14:14+05:00 · Однократная выдача отмены и проверка владельца A0/A1

На [65583b46](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/65583b4614c45bec2488269a576f0b51ad5676fa) начата [репетиция №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52273564700). На Linux прошли [две серии A0/A1](gpu-n150/run012/tl12/evidence/owner-linux.txt) по 85 проверок и 38 дополнительных сценариев vgatext на дерево. Для отмены через BEGIN, EBUSY и удаление получен один ответ с тем же поколением, повтор отклонён. Изменение поколения отклонено, при GT timeout и потере TLB сохраняется HELD. Все 3072 слова в отмене неизменны. Пройдено [14 проверок доставки](gpu-n150/run012/tl12/evidence/stop-linux.txt), включая 128 повторов с двумя читателями. Исправлен результат гонки для уже выданного ответа.

Проверены [19 сценариев Iris](gpu-n150/run012/tl12/evidence/iris-linux.txt) на каждом дереве до и после. В контрольном случае при пяти возвратах больше нет заимствованных ссылок, отмена при недостоверном завершении ничего не освобождает. Реальные функции клиента, ioctl и учёта, модель платформы и исполнения. В отдельной серии vgatext моделируются также таймер и выдача. До аппаратного допуска нужны доверенная служба с независимым транспортом, фактическое подтверждение домена, памяти, наблюдения RCS и возврата. Далее завершить локальный прогон, проверить нативный клиент и оба профиля. HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:12:58+05:00 · Контроль №10 · остановка подтверждения консоли, причина пропусков

На [2a9e7dca](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2a9e7dca2c9dcb6b8f41f4c96b2f5e3e4064ee8a) [репетиция №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52271012157/job/161647759736) завершилась отказом. [Протокол](gpu-n150/run012/tl12/evidence/return-10.json) из артефакта 18041760184, SHA-256 8790c6fd13908b88db1883944eaae207c98550bf5cad8044fa004eb3f8f16f0d. QMP running, OVMF 125,05 с, одно полное приглашение, 20 пропусков по ширине, последняя полоса 14×28. Основной контроль SeaBIOS успешен, ещё 62 пропуска в трёх возвратах. Все 82 причины учтены. Исходный диск неизменен. Гипотеза о №9 остаётся гипотезой.

Добавлен более частый пассивный опрос в переходном интервале и проверка QMP уже при первом полном кадре. По-прежнему нужны два независимых подтверждения. Пройдены 19 тестов, отдельная проверка не принимает узкую полосу за приглашение. Далее отдельный запрос №11 на штатном образе без драйвера, сети и GPU. Физический запуск и RUN013 HOLD.

## GPU-RUN012 · TL12 · 2026-12-28T15:05:56+05:00 · WIP · передача STOP через LinuxKPI и отзыв ссылок Iris

На [2a9e7dca](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2a9e7dca2c9dcb6b8f41f4c96b2f5e3e4064ee8a) запущена [контрольная VM №10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52271012157/job/161647759736), пока без результата. В RAM проверены [EFI/ZFS](gpu-n150/run012/tl12/return/efi-zfs-ram.txt) и три теста валидатора. Независимый возврат остаётся HOLD.

Добавлены [одноразовый ответ](gpu-n150/run012/tl12/stop/receipt.h), [сохранение в remove](gpu-n150/run012/tl12/stop/route.diff) и [сброс заимствованных ссылок](gpu-n150/run012/tl12/iris/release.diff). Исправлено объявление структуры stage до прототипа LinuxKPI. Обратимая подготовка A0/A1 и прежние 85 сценариев на каждом дереве пройдены в RAM. Проверка приёма клиентом ещё впереди. Дальше соединить тест отмены с выдачей ответа, закончить испытание Iris, которое пока не собрано из-за незавершённых вызовов, проверить импорты и нативный клиент. Защиты и HOLD сохранены.

## GPU-RUN012 · TL12 · 2026-12-28T14:57:20+05:00 · Восстановление №7 и подтверждённая потеря STOP

Решение тимлида [51811de7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/51811de77af694fed7e62904f6aafc65c64b679e) получено fast-forward. Владелец поручил TL12 в RUN012. SHA-256 задания 5a1b700c9193551c8204a492b5414cd7dfe417b1a2f3093e52d639ca09e2b545. 25/25, прочитаны 00–03. [Нативная №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) и Linux №17 приняты в границах сборки, репетиция №9 остановлена до возврата. Повтор CI с тем же кодом, CHECK-0 и CHECK-1A+ не нужен. Разрешены содержательные проверки в изолированных VM, по одной нативной сборке. Физические действия и RUN013 остаются HOLD.

На Linux восстановлены [четыре дерева](gpu-n150/run012/tl12/evidence/base7.txt), исходные 85 проверок по каждому варианту совпали с протоколом тимлида. Новый [тест](gpu-n150/run012/tl12/stop/before.sh) подтвердил [отказ](gpu-n150/run012/tl12/evidence/before.txt) для A0 и A1. После END с EBUSY и снятия в remove внутренний STOP_OK есть, повторный END получает EPERM. Клиенту требуется отдельный однократный ответ после завершения remove. Это отмена без вычисления.

Проверено [изменение диагностики возврата](gpu-n150/run012/tl12/return/README-RU.md). 17 локальных проверок наблюдения, 882 изображения, 936 пар, предыдущие решения не изменены. Далее отдельное наблюдение OVMF без ввода клавиш и реализация передачи результата по [14 критериям](gpu-n150/run012/tl12/stop/cases.tsv).

## GPU-RUN012 · TL11 · 2026-12-28T14:40:24+05:00 · Решение тимлида по №7 · сборка принята, аппаратный запуск HOLD

Независимая приёмка [OpenIndiana №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) на базе 0c696c5f. Paired и Stock приняты по нативной сборке и статике. Установка и испытание Chuwi остаются на HOLD. Входной ZIP 8c508dd9… проверен, 16/16. Из четырёх оригинальных артефактов попытки 1 повторно получен побайтно тот же внутренний архив 51c248e3… и [отчёт вызовов](gpu-n150/run012/tl11/evidence/oi-7-calls.json). На Linux воспроизведены [сценарии A0/A1](gpu-n150/run012/tl11/evidence/controller-85.txt) в памяти с готовыми входами Gate.

Проверка 40 ELF через GNU binutils подтвердила прямой вызов reserve только в Paired headless A0 и A1. На обоих путях проверка поколения отклоняет Gen12 до private_prepare. При [репетиции №9](gpu-n150/run012/tl11/evidence/return-9.json) не получено подтверждение текущей консоли в контрольной VM. До проверки возврата не дошли. Нужны владелец, изолированный контекст Iris и страницы, независимые IDLE и DRAIN, однократное подтверждение STOP после remove и проверка восстановления. Сохранить защиты. Повторять №7 без изменений и CHECK-1A+ не нужно. Действий на ноутбуке и новых запросов CI нет.

Следующий приоритет разработки в RUN012 — воспроизводимый сквозной тест выдачи результата после remove. Параллельно классифицировать отказ наблюдения консоли в изоляции. См. [исходную контрольную точку](gpu-n150/run012/tl11/evidence/master-after-oi-7-RU.md).

## GPU-RUN012 · TL11 · 2026-12-28T14:28:29+05:00 · Комплект проверки №7 сохранён для независимой приёмки

На [bb5fb7e5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/bb5fb7e5407d3cddb03ee29f94aeef8aa121a2b7) собран OI-N150-TL11-7-REVIEW-RU.zip, 26 492 727 байт, SHA-256 8c508dd9abc31e9e9a52b7404b01b3c8170f329728eed54a3b671b8dd210801d. Отдельная распаковка прошла 16/16 по SHA256SUMS.txt. Вложенный архив [№7, попытка 1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) повторно прошёл verify. Вложенные test_image.py и test_calls.py пройдены. Включены 16 пунктов отчёта, результаты A0/A1, описание [контрольной точки](gpu-n150/run012/tl11/evidence/master-after-oi-7-RU.md) и отдельно обозначенный отказ репетиции возврата №9. Материалы предназначены для независимой приёмки. Решения лида ещё нет.

Нативная сборка PASS, физический тест HOLD. Восстановление штатной системы не доказано. Дальше подключить доверенного владельца консоли, однократное подтверждение после remove, реальный контекст Iris и независимый STOP с полным учётом страниц. Сохранить отказ Gen12 и удержание при неопределённости. На ноутбуке действий не было. Новый запрос CI не отправлялся.

## GPU-RUN012 · TL11 · 2026-12-28T14:27:01+05:00 · OpenIndiana №7 SUCCESS · Paired и Stock прошли одну попытку

На [bbf1676a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/bbf1676ac6f5e7ed258255279f47093d705b8537) проверена [сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280), попытка 1, e97fa251, родитель ff032266. [Paired 161575699771](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699771) и [Stock 161575699191](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699191) завершились успешно. [Архивы и SHA-256](gpu-n150/run012/tl11/evidence/oi-7-target.json) 18033599404, 18034442377, 18038725894, 18038620509. Проверены обе пары и единый набор. [Stock](gpu-n150/run012/tl11/evidence/oi-7-stock.txt) содержит по 1808 импортов модулей. В каждом профиле испытаны 8 поставщиков и 12 модулей двух вариантов. Все 12 структур DDI согласованы внутри профиля. dev_info имеет разные размеры, 1304 и 720. Объединение профилей запрещено.

[Вызовы](gpu-n150/run012/tl11/evidence/oi-7-calls.json) подтверждены до и после линковки только в Paired headless A0 и A1. [Два идентичных архива проверки](gpu-n150/run012/tl11/evidence/oi-7-verify.txt) на review-head 69dbc348, SHA-256 51c248e3cdf53a81cf898a3702a08a3ce128a569c54b6dcb646e957e109870c6. Дальше передать материалы лиду и продолжать по [MASTER SNAPSHOT](gpu-n150/run012/tl11/evidence/master-after-oi-7-RU.md) с доверенного владельца и доставки результата после remove. Загрузка на Chuwi HOLD. Физических действий нет.

## GPU-RUN012 · TL11 · 2026-12-28T13:32:36+05:00 · Paired №7 PASS, в обоих модулях подтверждён вызов reserve

На [69dbc348](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/69dbc34833fd0f1cd16687f4f8963e8014f8c808) сверены [Paired 161575699771](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699771) и [результаты](gpu-n150/run012/tl11/evidence/oi-7-paired.txt) попытки 1. Запрос e97fa251, код 8e278d84. Архивы 18033599404 и 18034442377 прошли SHA-256, распаковку и повторный статический анализ. KVM API 12 подтверждён на двух этапах. Для каждого варианта A0 и A1 проверены 14 ELF, 1841 импорт модулей, 70 импортов консоли, 21 приватное определение SDK и 12 структур DDI. dev_info 1304 байта, drm_device 8528 байт.

В Paired headless обеих версий прямой вызов из i915n_private_register после линковки сохранился. В display его нет. Перед private_prepare сохранён отказ для Gen12. Среди проверенных модулей нет межмодульного импорта vgatext_npe_transfer, lkpi_npe_probe_check3, lkpi_npe_submit и lkpi_npe_shutdown. Для [Stock 161575699191](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699191) началась сборка. Дождаться результата этой же попытки, проверить Stock, затем собрать, проверить и передать единый архив экспертизы. До независимой проверки владельца, контекста Iris, отзыва памяти и возврата — HOLD для Chuwi.

## GPU-RUN012 · TL11 · 2026-12-28T13:20:34+05:00 · Повторена полная проверка Linux и проверена репетиция №9

На [60895f98](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/60895f98ce5c83b65043191dbb4cc4203991a43e) из нового каталога завершён [05-LINUX.sh full](gpu-n150/run012/tl11/evidence/linux-60895f98.txt). Повтор отдельного стенда подтвердил побайтово [85 случаев](gpu-n150/run012/tl11/evidence/controller-85.txt) в каждом варианте. Пройдены 30 проверок package, 18 проверок lab, 27 локальных проверок preflight на искусственных входах. Скрипту теста CHECK-1A требуется запуск из его каталога. Повтор на ноутбуке не выполнялся. Видео проверено программно по 12 кадров H.264, HEVC, VP9 и AV1. [Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) продолжает Paired 161575699771 на e97fa251, Stock 161575699191 ожидает. Далее сверить нативные модули каждого профиля.

[Отдельная репетиция №9](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52254524367/job/161593362009), попытка 1, родитель 3eec256c. SHA-256 18034620182 — 0390ba5ca931a2c8f6e02413253832ab1161727495bdb1cc54d2d4cea15f91dc. [Результат](gpu-n150/run012/tl11/evidence/return-9.json) не подтвердил готовность сеанса. В OVMF видны признаки оболочки, но 21 кадр не дал распознаваемой полосы. На SeaBIOS есть также признак диагностического сообщения. Базовый диск не изменился. Полноцветного сопоставления недостаточно. Та же репетиция не будет повторена без воспроизводимого исправления. Требуется независимая проверка состояния консоли, сохранён HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T13:12:39+05:00 · Воспроизведён отказ проверки цветной консоли

На [890f2b10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/890f2b105ffbf19b4448053c9e24e8ad97a2b71c) после отказа [репетиции №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52253084971) проверена локальная причина. Ранее достаточно было одного цветного элемента в любом месте снимка для отказа растровой сверки, а порог яркости мог скрыть тусклую строку. Реальные пиксели репетиции не сохранялись, поэтому это подтверждённый дефект проверяющего, но причина отказа №8 ещё не установлена. Сравнение теперь учитывает отличие от цвета фона по любому каналу. Добавлены шрифты c893. [Тесты](gpu-n150/run012/tl11/recovery/lab/test_fonts.py) прошли 882/882 и 15/15 проверок наблюдения. Отдельно увеличенная последняя строка пригодна только для диагностики.

Далее проверить исправление в отдельной серии на копиях штатного образа. [Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) в процессе. Входы e97fa251 неизменны, второго запроса нет. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T13:10:29+05:00 · Проверен повтор STOP в remove для A0 и A1

На [64b7ca25](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/64b7ca25a9f51aba325843441b46d99c8ff8c662) дважды проверено [по 85 случаев](gpu-n150/run012/tl11/evidence/controller-85.txt) с ASan и UBSan. Протоколы совпали побайтово. Реальные BEGIN, диспетчер END, check3_stop, cancel и LinuxKPI соединены на стенде. При обычном END вне remove возвращается EBUSY. Повтор из зарезервированного callback при моделируемой остановке GT один раз освобождает ссылку. Повторный END получает EPERM. Потеря поколения, тайм-аут GT или потеря TLB оставляют HELD. Нужен отдельный получатель подтверждения после remove. Клиенту успех не доставлен.

[Анализатор вызовов](gpu-n150/run012/tl11/package/calls.py) проверяет и слинкованную .text. 6/6 тестов прошли. В восьми модулях №6 ожидаемо отсутствует вызов reserve. [Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) в процессе, попытка 1 на e97fa251, Paired 161575699771, Stock 161575699191. Далее сравнить вызовы до и после линковки на №7. Состав драйвера с момента запроса не менялся.

В отдельной [репетиции №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52253084971/job/161588709657) на bc0897d7 проверен [протокол](gpu-n150/run012/tl11/evidence/return-8.json), архив 18032723325, SHA-256 268c9ffd41bfa2c8f3d5dd928fc39648baef63bb28b4cbe8061ebfcb4eb3eed3. В последней строке OVMF оба масштаба распознают только признак оболочки. Полного совпадения нет. Исходный диск неизменен. Далее проверить нормализацию цвета и полную нижнюю строку с учётом синтаксиса PS1. Повтор без обоснованного изменения не запускать. Ноутбук HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T13:07:05+05:00 · Проверка 29 внешних функций SDK и 379 отложенных ссылок

На [bc0897d7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/bc0897d76999a2c7f6474084d2a01170ddf2565b) запущена [репетиция возврата №8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52253084971/job/161588709657), попытка 1, родитель 880e893e. 14 локальных проверок наблюдения и 4 группы проверок отчёта прошли. [Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) в процессе, попытка 1, e97fa251. Ждать Paired, затем Stock. Дубликатов нет.

[Сверка ОС](gpu-n150/run012/tl11/package/README-RU.md) теперь учитывает импорты вне восьми файлов SDK. На четырёх наборах №6 проверены 377 SDT и 2 SMAP, отложенные kobj.c c893. Исходники 27 функций pcie и 2 acpica найдены в закреплённом дереве Gate. Оба профиля отклонили по 29 подстановок функции в другой модуль. Следующий шаг — повтор на №7. Подтверждения внешних ELF целевой ОС по-прежнему нет. Семь совпадений CHECK-1A+ касаются файлов загрузчика. Chuwi HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T13:02:40+05:00 · Контроль №7 возврата остановлен, добавлена проверка шрифтов консоли

На [e0a28e51](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/e0a28e51c04fbb79107647dc409430c1628e7b18) сверена отдельная [репетиция №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52251184763/job/161582599369), попытка 1 на 3d2fc03d. SHA-256 18033350004 — 0d438f78d3119ad98fab08f4bc76e1ba0870ecb2ae8f646759d4f44642ca054e. [Протокол](gpu-n150/run012/tl11/evidence/return-7.json) подтверждает ядро и ОС, но два масштаба OCR не обнаружили терминал на последней строке. Исходный диск остался неизменным. Добавлена [сверка](gpu-n150/run012/tl11/recovery/lab/console_pixels.py) с точной растровой строкой из 18 шрифтов c893. Локально 324 проверки, включая другой символ, продолжение строки и следующую строку. Сохраняются только категории. Нужны два последовательных кадра без сбоев и подтверждение QMP. Далее проверить на чистой копии в отдельной репетиции после сверки формы штатного приглашения.

[Нативная сборка №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280), попытка 1 на e97fa251, по-прежнему на шаге 7 Paired 161575699771, Stock 161575699191 ожидает. Далее проверить оба архива каждого профиля в этой попытке. Новых нативных запросов нет. Для Chuwi HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:54:26+05:00 · Регрессия с диагностикой прошла на 3d2fc03d

На [3d2fc03d](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/3d2fc03db59ad20b18edeb4af3cc55e7f14ca4a3), дерево 79a47cf736c42d9fb699b9990f76f23954f89492, полный локальный прогон из проверенного TL10 повторно прошёл с отдельным сборщиком диагностики. [Протокол](gpu-n150/run012/tl11/evidence/linux-3d2fc03.txt). Для исходных комплектов A0 94e5a0a0 и A1 bccbc209 входы сборки ядра не менялись после [нативной №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280). Paired 161575699771 на шаге 7, Stock 161575699191 ожидает. Повторов нет.

Отдельная [репетиция возврата №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52251184763/job/161582599369) на 3d2fc03d, попытка 1, родитель f9dc291f. Добавлена [сверка артефакта](gpu-n150/run012/tl11/package/return_review.py). Локально 4 группы тестов, включая отказы по каждому из восьми запусков. Отчёты №3 без QMP и №4–6 без завершённой серии отклонены. Далее сверить артефакт реальной репетиции, не смешивать её данные с нативной проверкой драйвера. Запуск на Chuwi HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:49:37+05:00 · Уточнены зависимости c893 и режим основной консоли образа v2.1.6

На [670ec1cd](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/670ec1cd553046b6e4dbb09ce0355e8d8bbe4213) получен [протокол №6 возврата](gpu-n150/run012/tl11/evidence/return-6.json), попытка 1 [161578297717](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249839113/job/161578297717). SHA-256 18032580651 — 21dec4d4177d1eafb2c0030dd52b7b9723c1f72e6cf348d012f8de4bbe99252d. Оба масштаба отклонили строку выше последней. Нажатия не было. Проверен [vm_finalize.sh](https://github.com/anyvm-org/openindiana-builder/blob/c850fa35740e602b313901afceadc24385cd1574/hooks/vm_finalize.sh), Git blob 32a3e4d7. Образ сам открывает сеанс на консоли. Убран код нажатия клавиш. Добавлена пассивная проверка двух последовательных полных снимков терминала и QMP. Локально 13/13. Далее повторить отдельную репетицию на чистых копиях диска.

[Сравнение с деревом ОС](gpu-n150/run012/tl11/package/README-RU.md) испытано на двух копиях SDK №6. Восемь поставщиков каждого профиля распознаны. Отклонены 16 смешений и по пять искажений или подмен файлов каждого профиля. Уточнение к предыдущим журналам — среди пяти внешних имён DT_NEEDED четыре отдельных модуля. Запись dtracestubs пропускается загрузчиком c893. Актуальная [нативная №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) на e97fa251 ещё выполняется. Дальше повторить сравнение образов на №7, проверить вызовы и подготовить материалы лиду. Установка HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:45:14+05:00 · Сбор диагностических данных CHECK-3 без изменения ABI драйвера

На [92c9c701](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/92c9c7011c8909e378dc96ab970adff45ff805e0) подготовлен отдельный [пользовательский сборщик](gpu-n150/run012/tl11/first/README-RU.md). Используются точные байты пяти принятых ответов и единственная копия 3072 слов из отображения. После закрытия сессии проверяются поколение, контекст, GEM, задача, fence, срок и STOP. Несогласованные данные не получают полного комплекта. Ошибки поставщика, операции и очистки разделены.

[Локальные результаты](gpu-n150/run012/tl11/evidence/capture-host.txt). 17 сценариев транспорта и 16 сценариев сохранения прошли, при отсутствии контекста отказ до ioctl. Базовая библиотека совпала побайтово с предыдущей. Изменения относятся только к отдельной программе Linux. Проверка её компиляции в OpenIndiana ещё нужна. Деревья ядра и модулей не изменились.

[Нативная №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) на e97fa251, попытка 1, Paired 161575699771 в VM, Stock 161575699191 ожидает. [Репетиция №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249839113/job/161578297717) на 92c9c701 выполняется отдельно, попытка 1, родитель bfafedf3. Далее сверить протокол загрузки, подготовить сравнение образа ОС с обоими профилями и проверить фактические вызовы в архивах №7. Итог для ноутбука HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:40:05+05:00 · Linux №17 прошёл, установлено положение приглашения в репетиции №5

На [b0815b0f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b0815b0f05b00801a79aa86ab5a05e885ec7226c) сверены [Linux №17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248993299/job/161575591855) и [архив 18031691956](gpu-n150/run012/tl11/evidence/linux-17.txt). 3372 входа совпали побайтово с локальным развёртыванием. Сверены состав 2212 записей объектов, 28 карт и 28 отчётов nm. В новых локальных объектах обеих Paired headless есть прямой вызов reserve из i915_driver_probe. Новый [анализатор](gpu-n150/run012/tl11/package/calls.py) отличает определение от вызова. 5/5 тестов прошли. На [№6](gpu-n150/run012/tl11/evidence/oi-6-calls.json) вызова ещё нет. [№7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) выполняется, попытка 1, e97fa251, Paired 161575699771, Stock 161575699191. Потребуется проверить вызовы на нативных объектах №7.

[Репетиция №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248434400/job/161573802529) завершилась ошибкой контрольного входа. SHA-256 архива 18031076963 719eae7772bbf4e78bf0fa4cf3e495daa8380909f295d5e61420acba854e5554. [Возврат](gpu-n150/run012/tl11/evidence/return-5.json) зафиксировал по 21 кадру earlier-login для обеих прошивок. Старая строка не подтверждает текущий вход. Подготовлена разовая проверка перерисовки приглашения в VM, описанная в [процедуре](gpu-n150/run012/tl11/recovery/README-RU.md). 13/13 локальных тестов. Далее новая репетиция на копиях штатного диска с проверкой нового кадра. Ноутбук и исходный образ остаются без изменений. Установка HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:36:01+05:00 · Полный прогон Linux прошёл, нативная №7 запущена

Проверены [изменения 8e278d84](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8e278d846fb32f959e8388840f5d824227809122) на обеих [зафиксированных версиях](gpu-n150/run012/tl11/trees.txt). Полный 05-LINUX.sh full завершился с кодом 0. [Выдержка](gpu-n150/run012/tl11/evidence/linux-81-full.txt) включает программное сравнение четырёх видеокодеков. Выполнение на Intel не подтверждено.

- [Linux №17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248993299/job/161575591855) на ff032266a5c4db0c817e1331ae5bc8996f706c0b проверяет все четыре профиля.
- [OpenIndiana №7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280) на e97fa251ed8081ab628eb98e92a61dd110886005, попытка 1. [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699771) работает, [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52249025280/job/161575699191) ожидает. Предыдущая №6 подтверждена отдельно. Других нативных запусков нет.
- [Возврат №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248434400/job/161573802529) ещё выполняется. Следующий шаг — сверить результаты, соответствие исходников и фактические вызовы в нативных ELF. [MASTER SNAPSHOT](gpu-n150/run012/tl11/evidence/master-openindiana-7-RU.md) содержит порядок проверки после перезапуска среды. Ноутбук остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:34:03+05:00 · CHECK-3 · Однократная регистрация владельца и два отказа без BEGIN

На [3d96607a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/3d96607a9349823354da763154033ca46e940894) восстановлены A0 94e5a0a0f1025391c4472618874600f55892bc6e и A1 bccbc209dc7930d7bc4a69f5530c51aba0e7f268. Обе контрольные суммы деревьев совпали с результатом до смены среды. Воспроизведено нарушение в private.c, случай 34. При потере поколения в конце регистрации оставались c->owner и c->i915. Теперь регистрация однократная, оба указателя устанавливаются после заключительной сверки. Заимствованная таблица остаётся только в LinuxKPI на срок вызова. Разделены чтение, проверка и подтверждение. Пропущенное подтверждение блокирует ACTIVE.

[Результаты](gpu-n150/run012/tl11/evidence/controller-81.txt). По 81 сценарию A0/A1. Реальный i915n_check3_cancel до BEGIN из ACTIVE и GEM вернул -EIO, сохранил состояние HELD, страницы и ссылки. 12 объектов GCC 14. В обеих Paired headless вызов reserve по адресу 0x6c6c внутри i915_driver_probe. Шесть обязательных импортов NPE и шесть проверок удаления прошли. 9/9 тестов зависимостей прошли. Локально 9/10 тестов KVM, создание сокета AF_UNIX для QMP запрещено средой. Полный тест входит в Actions.

[Репетиция №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52248434400/job/161573802529) выполняется, попытка 1 на 3d96607a, родитель b15a66ba. [OpenIndiana №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) полностью завершена. Далее полный Linux, обновлённая матрица и единственная нативная квалификация этих деревьев. Риск физического запуска остаётся. Нужны поставщик аппаратных подтверждений, приватный клиент Iris и безопасная связь END с зарезервированным remove. Защита Gen12 сохранена. Оборудование не трогали.

## GPU-RUN012 · TL11 · 2026-12-28T12:30:17+05:00 · Уточнённая проверка ABI №6 и исправление распознавания штатной консоли

На [47234779](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/47234779c518bf7f3558b39c3607b15597c11ba3) повторено чтение четырёх исходных архивов [№6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718). В Paired совпали ещё 11 структур NPE, в том числе npe_audit 584 байта и npe_retire 512 байт. Проверяются точный набор владельцев SDK, два импорта npe и четыре rootnex. В Stock структуры NPE запрещены. 20/20 тестов package прошли. Пересобранный отчёт с проверяющим коммитом 47234779 прошёл verify, SHA-256 451b8449d95a5c5689910a6a1d2e768f0b9a169dadda41041e4eb7dc3ca94c62. Статический результат №6 подтверждён.

После [отказа №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52169020086) сверен make-console-login-xml в c893, строки 135 и 186. Предыдущий шаблон отбрасывал штатные имена терминалов console и vtN после имени машины. Добавлены обе формы, проверка всего экрана во втором масштабе и счётчики наблюдений. Строки с предыдущим входом и panic отклоняются. Локально 11/11 тестов возврата и 3/3 теста CHECK-3. Далее отдельная репетиция на копиях диска, подтверждение одноразовой регистрации, пересборка Linux и OpenIndiana после кода. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T12:28:25+05:00 · OpenIndiana №6 прошла в обоих профилях, проверены четыре архива

Восстановлена [50c94fc8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/50c94fc82d7ee1c17a57a8040547ff797354aa63) после смены рабочей среды. [№6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718), попытка 1, запрос a0220c12855c9b8c9b31c96e8d788678055d69b2 на 3f283abf. [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989726) и [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989934) завершились успешно. На профиль один запуск проверки KVM и один запуск гостя с API 12. Повторов нет.

[Идентификаторы и SHA-256 всех четырёх архивов](gpu-n150/run012/tl11/evidence/oi-6-target.json) проверены по GitHub. Размеры и CRC совпали. package/review.py build и verify на 78c4d1dc подтвердили статическую квалификацию по составу, символам, провайдерам, зависимостям, ELF, релокациям и CTF. SHA-256 аналитического архива 88c947382f614733a7a4d1a6dee413f51c77d703cc1285f87d9745902a541c19. Совмещать профили нельзя. dev_info Paired 1304 байта, Stock 720 байт. Установка HOLD. Сборка не содержит изменений ec41a0ef.

Дальше восстановить локальные правки после 50c94fc8, проверить одноразовое подтверждение CHECK-3 после последней сверки, STOP до BEGIN, 11 дополнительных структур NPE и шесть обязательных импортов. После изменения фильтра штатной строки console login повторить изолированную репетицию возврата. Затем квалифицировать обновлённый драйвер отдельной сборкой.

## GPU-RUN012 · TL11 · 2026-12-28T01:52:48+05:00 · Контрольная точка после Linux №16 и отказа репетиции №4

На [78c4d1dc](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/78c4d1dcfca7c5311ff7f791bdac3dc02fdf1c10) сверены [Linux №16](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52168987431/job/161319358229) и [возврат №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52169020086/job/161319459268), по одной попытке. [Linux](gpu-n150/run012/tl11/evidence/linux-16.txt) прошёл на ec41a0ef. У архива 17999641538 совпали SHA-256 и CRC. Локально совпали 3372 контрольные суммы входов, в том числе profile.json. В четырёх вариантах 2212 записей об объектах, 28 карт и 28 отчётов nm. В обоих Paired headless есть импорт lkpi_npe_probe_owner. Для проверки вызова в OpenIndiana нужны новые ELF.

[Репетиция №4](gpu-n150/run012/tl11/evidence/return-4.json) остановилась на контрольной загрузке. Архив 17998614925, SHA-256 1037cd00f47e77ba60d1764aef388a04e7aff42ce5e44b99b3c8c55da3f44312. За 125 секунд OVMF и SeaBIOS показали признаки ОС, загрузчика и ядра. Последняя строка login не подтверждена. Исходный диск не изменился. Для отличия ошибки распознавания от незавершённой загрузки нужны дополнительные наблюдения. CHECK-1A+ не повторять.

[OpenIndiana №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) на a0220c12 остаётся единственной нативной сборкой. Paired прошёл, Stock ещё выполняется. Следующий шаг — проверить отказ последней сверки владельца, сохранение ссылок при STOP до BEGIN, сверить частные импорты и вложенные структуры CTF. Путь END из процесса не владеет remove. Запуск на Chuwi остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:46:13+05:00 · Локальная интеграция прошла, запущены Linux №16 и репетиция возврата №4

Драйвер [ec41a0ef55dad6cc25852243666ab9ebbec1c347](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/ec41a0ef55dad6cc25852243666ab9ebbec1c347), A0 f4b922d1, A1 e2afbbce. [Локальный прогон](gpu-n150/run012/tl11/evidence/controller-full-linux.txt) 05-LINUX.sh full с проверенными входами TL10 завершён, exit 0. Пройдены контроли памяти, GEM, teardown, CHECK-3, Iris, iHD, GL_FRONT и программное декодирование. В 32 контрольных кадрах llvmpipe после исправления нет ошибочных пикселей. Результат ограничен Linux.

- [Linux №16](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52168987431/job/161319358229), попытка 1, запрос a2fcdf12bb382e9ff6c4332f9a30f564608f5e02, дерево 008b59df67b2405e2995ed9975f2410f570a4fef, родитель ec41a0ef. Начато воспроизведение матрицы компиляции C и частичной линковки.
- [Репетиция №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52169020086/job/161319459268), попытка 1, запрос 7e3086d30249739f87e3054a9fde28254d524d3d, дерево 91736b07e737dcc7b56a2e97d407157e763ee139, родитель a2fcdf12. Отдельная проверка распознавания фаз OVMF на одноразовых дисках без сборки и загрузки i915n.
- [OpenIndiana №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718), попытка 1, исходный запрос a0220c12. Paired прошёл, Stock 161294989934 выполняет шаг 7. Другого нативного запуска нет. Следующий шаг — сверить результаты заданий и их артефакты, после окончания №6 квалифицировать обновлённый драйвер. Проверка загрузки и исполнения на ноутбуке остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:44:27+05:00 · Интеграция владельца CHECK-3 и проверка частных страниц

На базе [8d74daa7](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8d74daa770b5b7b5e7bf2968f39a00d9b9c740b4) подключены controller.diff и collect.diff в обе стороны stage.py. Итоговые деревья A0 f4b922d12f395f214347cd4c171dcd35bc740f09 и A1 e2afbbceb055015f83b345e181d91d00299620da. Gate 7b2d6fe2 и DDI a11e5592 не изменились. Частная регистрация headless теперь вызывает reserve и сохраняет проверенную копию таблицы. Новые символы согласованы в нативном и Linux-профилях. В проверке частных страниц убрано требование несуществующей обычной DMA-привязки. Остаются обязательными текущий владелец, три совпадения kmap и SG, стабильность до и после чтения, состояние резервации и fence.

[Linux, GCC 14, стенды и результаты](gpu-n150/run012/tl11/evidence/controller-79.txt). Первичная компиляция выявила обязательный pgoff_t, первый тест чтения выявил барьер после STOP на 96-м блоке. Оба исправления проверены. Выборочная матрица lkpi_pci, i915_driver, i915_gem_execbuffer прошла 20/20 ELF и depfile. В обеих paired headless вызов reserve находится внутри i915_driver_probe. На каждое дерево прошли 79 проверок регистрации и остановки, 6144 изменения контрольных слов, потеря каждой из трёх страниц. Проверки упаковки 18/18. Новая сверка частных поставщиков и CTF прошла на четырёх архивах №3 и паре Paired №6. Восстановление 38 тестов, модель c893 проверила 65536 сценариев с отключённым LeakSanitizer из-за несовместимости с ptrace. ASan и UBSan включены. В записях загрузки отсекаются Last login и panic, требуется QMP running. Требуется новая репетиция OVMF. CHECK-1A+ и его архив не менялись.

[№6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) на a0220c12. Paired 161294989726 успешно завершён и отдельно проверен. Stock 161294989934 собирается. Далее завершить локальный integrate.sh full, Linux-матрицу и отдельную репетицию возврата. После Stock проверить полную №6 и выполнить единственную нативную квалификацию нового кода. Остаются поставщик пяти функций владельца и наблюдения двигателя, действующая сессия Iris и независимые аппаратные подтверждения остановки. Gen12 guard сохранён. Установка и запуск на Chuwi остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:38:06+05:00 · №6 Paired · нативная сборка и статическая проверка прошли

[Paired 161294989726](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989726) завершён успешно в попытке 1 на a0220c12855c9b8c9b31c96e8d788678055d69b2, родитель 3f283abf. [Stock 161294989934](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989934) начал подготовку VM. Повтора не запрашивали. В журнале Paired по одному разрешённому старту preflight и гостя с KVM API 12, две справочные команды. Проверены размер, SHA-256 и CRC архивов [evidence 17999575863](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/artifacts/17999575863) и [native 17998947435](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/artifacts/17998947435). Их суммы и параметры [сохранены в протоколе](gpu-n150/run012/tl11/evidence/oi-6-paired.txt).

Выполнена команда package/review.py check-profile --profile paired на [59127eb8](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/59127eb8bef7a5daea7a1ade0a70b4ad5c885cfc). Для A0 и A1 проверены по 14 ролей ELF, 1844 импорта модулей, 70 импортов консоли, 21 частное определение SDK и размещение 12 структур DDI. dev_info 1304 байта, drm_device 8528 байт. Пять внешних компонентов ОС не включены в SDK. Это проверка статической совместимости с парным ядром. Свежие изменения CHECK-3 и STOP не входят в №6. Дальше совместить патчи, испытать полученные деревья Linux и дождаться Stock, затем проверить четыре архива одной попытки. Загрузка на Chuwi остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:35:52+05:00 · WIP · Резервирование CHECK-3, подтверждение STOP и адресат Present

База [2bb73d60](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2bb73d60a5ce71f215d1a5567c4d0cc9211bbffd) с проверками CTF и RELA. [Нативная №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) на a0220c12, попытка 1, Paired 161294989726 продолжает сборку в госте, Stock 161294989934 ожидает. Архивов ещё нет. Последний полный успех №3, последний отказ №5. Сохранены незаконченные изменения после прерывания сессии.

В [kernel/controller.diff](gpu-n150/run012/tl11/kernel/controller.diff) подготовлен вызов i915n_check3_reserve из регистрации headless с проверкой поколения и копией пяти функций. Изолированные проверки частной регистрации и выборочная компиляция Linux прошли у исполнителя. Нужно подключить патч в stage.py, обновить карты ABI, провести общую проверку. Поставщика фактов исполнения и реального клиента ещё нет.

В [iommu/collect.diff](gpu-n150/run012/tl11/iommu/collect.diff) добавлена сверка перед put и перед возвратом DDI. До изменения расширенный тест аварийно завершался на A0. На обоих деревьях отдельно прошли 73 сценария контролируемого probe и удаления, включая 17 дополнительных отказов после remove, освобождения блокировки и завершения DRM. См. [прогон Linux](gpu-n150/run012/tl11/evidence/collect-73.txt). Для совмещения двух изменений требуется пересчитать итоговые A0/A1 и хеш файла PCI. В media зафиксированы контекст и адресат Present, проверен отказ на смену владельца и повторный вход. Пройдены четыре программных контроля H.264, HEVC, VP9 и AV1 по 12 кадров. Аппаратных подтверждений нет.

Далее объединить оба патча, сверить освобождение и частный доступ к страницам, повторить интеграцию и проверить №6. Не повторять CHECK-0 или CHECK-1A+. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T01:22:27+05:00 · Восстановлены проверки CTF, RELA и частных связей DRM

Продолжается TL11 с [ddc6343f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/ddc6343f91f58669646c63fed0beb48faacbb9c4) по поручению владельца. Разрешены повторные изолированные сборки по одной. [№6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718), попытка 1, a0220c12 на 3f283abf. Paired 161294989726 на шаге 7, Stock 161294989934 ожидает. Архивов ещё нет. Последний отказ №5. Снимок d1238e15 подтверждён по 200 суммам и 179 исходным файлам, изменения mapfile уже включены в 49c50637 и дополнены в 1e34292. Базовый пакет TL10 проверен. CHECK-0 и CHECK-1A+ сохраняют силу.

Восстановлены из незавершённой рабочей копии TL11 [проверки модуля и CTF](gpu-n150/run012/tl11/package/README-RU.md) и [протокол](gpu-n150/run012/tl11/package/elf-ctf-52129015514.txt). На Linux заново пройдены python3 -IB package/test_review.py -v (15/15), build и verify для четырёх оригинальных архивов [№3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514), попытка 1, запрос 98a370a2, review-head ddc6343f. Контрольная сумма повторно созданного пакета 587976552a7f7087233970e18580d46f89777205a244f8bc56f65c9e23aad71a. Эта проверка не относится к №6.

Следующая работа касается отсутствия вызова i915n_check3_reserve из частной регистрации, конфликта учёта частных DDI-страниц с обычным dma_sync_sg и повторной проверки полномочий после remove. Проверить обе части №6 и соответствие профилей их исходному SHA. Генерация запроса пока не требуется. Gen12 guard сохранён. Установка и CHECK-3 на ноутбуке остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T00:46:13+05:00 · Запуск №6 · Paired прошёл проверку KVM, Stock в очереди

[Нативная сборка №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718) запрошена для обоих профилей на ветке agent/oi-intel-n150-gpu. Run 52161415718, попытка 1, [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989726) и [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52161415718/job/161294989934). Единственное изменение в запросе a0220c12855c9b8c9b31c96e8d788678055d69b2 — gpu-n150/run012/tl11/ci/request.txt. Дерево 17f9e6028a8d3133820e9d7e60c632ed107cb04f. Родитель [3f283abf9c1f10d747e2bfed6e5698bad76b7a85](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/3f283abf9c1f10d747e2bfed6e5698bad76b7a85) добавляет проверку KVM в подготовленный index.js после установки зависимостей. Проверка при каждом старте QEMU из addbf3c9 сохранена. Деревья A0 0291eeb3 и A1 edff82b9, включая исправление GEM 4ad66d69.

[№5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864) завершилась с ошибкой. [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/job/161292409070) повторил исход Paired. У обоих API KVM 12 и QMP PASS на предварительной проверке, после чего отказ в fs.accessSync до старта гостя, EACCES на /dev/kvm. У обоих прежняя версия index.js 282c3237… и только первая запись о старте QEMU для предварительной проверки. [Stock evidence](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/artifacts/17996174888) хранится до 2027-01-26T19:41:44Z, SHA-256 e4d0b715df5db3994df2e0c909e4a50b664097e31e5667d2aeb7f54be2c3a766, проверено 22 файла CRC. Архивов native в №5 нет. Последний полный успех №3.

В Paired №6 прошли проверка входов, подготовка образа и шаг Validate KVM after staging and check each VM launch. С 00:45:36 +05 идёт этап Build full private UTS SDK, Rust and C modules in OpenIndiana. Немедленного отказа предыдущей попытки на момент записи не наблюдается. Stock ожидает. Это промежуточный статус. Успех гостевой компиляции и путь повторного старта по тайм-ауту ещё не подтверждены. После завершения сверить KVM по qemu-guard.jsonl, итог обеих job и четыре архива одной попытки через [пакет проверки](gpu-n150/run012/tl11/package/README-RU.md). На физической машине ничего не запускалось. CHECK-3 и установка остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T00:41:19+05:00 · OpenIndiana №5 · повторная проверка в загрузчике после установки зависимостей

Запрос на [OpenIndiana №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864), Run 52160610864, попытка 1, ветка agent/oi-intel-n150-gpu. [Исправление KVM](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/addbf3c9fc4736affebae508fca00b9515fe765d) опубликовано в addbf3c9fc4736affebae508fca00b9515fe765d. Запрос dbfa540856969e2dc6e50bf8adf08f261a6a678a изменил только gpu-n150/run012/tl11/ci/request.txt, дерево 89bb1bd7a0869257239fc01c883916a87e60edb5. Исходники с GEM 4ad66d69, A0 0291eeb3 и A1 edff82b9. Других активных запусков этой сборки перед отправкой не было.

[Paired 161292408709](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/job/161292408709) прошёл проверку скриптов, включая полный тест KVM с сокетом QMP на Linux-раннере. [Stock 161292409070](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/job/161292409070) получил отдельный раннер после Paired. Независимо на Linux прошли 10 тестов упаковки. В проверке с имитацией устройства воспроизведены 5 записей qemu-guard.jsonl из №4 Stock. Проверка устройства сработала 3 раза, включая повторную попытку, без изменения решения для двух справочных вызовов. Исполнение гостевой ОС этой имитацией не подтверждается.

В №5 предварительный запуск QEMU с KVM удался. Следом при подготовке зависимостей [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/job/161292408709) остановился в 00:38:40 +05 на fs.accessSync с EACCES для /dev/kvm. В [архиве](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52160610864/artifacts/17996491671) SHA-256 9fa262a2c4db99fb07a97c80d0bffb46d430c09d055a6cef302ad555deceea44 до 2027-01-26T19:38:41Z проверены 22 файла CRC. В журнале только один старт QEMU на шаге preflight, API 12. Загрузки гостя в Paired не было. Stock на момент публикации in_progress .

Доработка [prepare.py](gpu-n150/ci/prepare.py) только для A1-TL11 выполняет ту же проверку API и доступности KVM внутри подготовленного действия после установки его зависимостей, перед сохранённым fs.accessSync. Перед каждым запуском гостя остаётся отдельный контроль. Получен и проверен index.js vmactions b0669479 с исходным SHA-256 24b08cfb… и прежним выходом 282c3237… как в №4 и №5. Новый выход сверяется по 51932372c11c69e659881b8b7bb27e8b3ce61a8e96baf6573a23b642be54b91e. Проверено 5 сценариев Node на исходном действии (python3 -IB gpu-n150/run012/tl11/ci/test_launcher.py <путь к закреплённому vmactions>) и 35 тестов test_a01_contracts.py. Исходный тайм-аут загрузки №4 отдельно не воспроизведён. Последний полный успех №3. Требуются оба профиля новой попытки, группа concurrency исключает одновременное выполнение. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T00:34:44+05:00 · KVM перед каждым запуском QEMU в нативной сборке

По поручению владельца исправлена подготовка GitHub Actions для следующего запуска обеих конфигураций на базе 53b75889. Последний полный успех — [№3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514). [№4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) на ef12d9f0, запрос 45b72c63, попытка 1, завершилась с ошибкой. [Paired](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089/job/161263009001) прошёл, [Stock](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089/job/161263009500) не дошёл до компиляции в госте. При первом запуске после 180 секунд не обнаружен сетевой ответ гостя. При втором старте с моделью qemu64 QEMU сообщил KVM Permission denied и вернул код 1. Причина первого тайм-аута не установлена. Архив Stock evidence проверен по SHA-256 и CRC 22 файлов. Оба старта видны в qemu-guard.jsonl.

В oi-intel-n150-tl11.yml проверка QMP перенесена после подготовки образа. В [kvm_preflight.py](gpu-n150/ci/kvm_preflight.py) для TL11 включена повторная проверка устройства, доступа пользователя раннера и API 12 перед каждым реальным стартом, включая повтор AnyVM. При необходимости используется та же индивидуальная ACL раннера, запуск QEMU остаётся непривилегированным. Проверка свидетельств обязательна для каждого старта. Режим TCG запрещён.

Локально runtime.sh прошёл для paired и stock. Из 10 тестов KVM 9 прошли на Linux, включая имитацию потери доступа. Для 10-го нужен сокет AF_UNIX, недоступный здесь. Его сохранённый тест выполнит раннер, локальной проверки KVM на устройстве нет. Тесты object_dep_pairs 9/9. Следующий шаг — отдельный запрос TL11 на одной ревизии для обоих профилей с исправлением GEM 4ad66d69. Для приёмки нужны четыре архива одной попытки. Испытания Chuwi и запуск i915n остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-28T00:03:36+05:00 · Chuwi · получена метка штатной среды CHECK-1A+

По фотографии владельца с физического Chuwi MiniBook X N150 принят исходный снимок [CHECK-1A+](gpu-n150/run012/tl11/recovery/preflight/00-START-RU.md) из db9ff665. Первая попытка не открыла ZIP, повторная команда python3 -I -B OI-N150-FIRST-PREFLIGHT-RU.zip завершила чтение и выдала метку. Метку и фото сохраняет владелец, в журнале нет данных его учётной записи. CHECK-0 и CHECK-1A+ повторять сейчас не нужно.

На экране корень ZFS и bootfs совпали. N и R согласованы, T не показана. Вне дерева BE 4 записи ZFS, особых монтирований 3. Сводка отметила /etc, /export/home, /home и /var. EFI 64 бита, файл loader64.efi читается, эталон c893 совпал по 7 из 7 файлов. ROTFB #12 совпал на диске, vgatext загружен, i915n отсутствует в modinfo. Данных о zfs-bootonce этой загрузки нет. Активный EFI, BootNext и состояние меток пула остаются неизвестными.

Отметка «ZFS, ?» означает неопределённый режим монтирования корня. Локально на коде того же ZIP проверены 4 набора опций. При отсутствии обоих явных флагов ro и rw либо при наличии обоих утилита выводит «?». Выдача метки в этих случаях не подтверждает режим и возможность отката. На фото исходные опции не видны. При последующем сравнении использовать исходную версию ZIP.

Статус физического исполнения и отката — HOLD. Программа не запускала GPU. В [нативной №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) на момент сверки paired собирается, stock ожидает. Далее нужна интеграция действующего владельца с CHECK-3, нативная проверка согласованной версии и независимая проверка возврата на машине. Изменены только журналы.

## GPU-RUN012 · TL11 · 2026-12-27T23:56:57+05:00 · Три возврата VM подтверждены, CHECK-1A+ и разбор результата

[Возврат VM №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52155363601) PASS. Запрос 008a6f94, база bdd62d7c. Проверены SHA-256 и обе записи архива 17993568534. Все 8 запусков QEMU/OVMF со штатной OpenIndiana подтверждены. После остановок до Loader, в Loader и при старте ядра отдельные чистые диски дошли до входа за 23,43, 23,44 и 23,80 с. Повторный холодный старт 23,13 с. Исходный qcow2 не изменился. Это разные временные диски и переменные прошивки без сети и проброса GPU. Реальный откат BE и работа физической прошивки Chuwi не проверены.

[CHECK-1A+ и план возврата](gpu-n150/run012/tl11/recovery/preflight/00-START-RU.md). Пакет OI-N150-FIRST-PREFLIGHT-RU.zip, 29 808 байт, SHA-256 d2a77c5ee29ebb0b7a11a47e3c1a0f2e55c55cd81db1add8f26a47388127b841. Внутри 19 контрольных сумм. Две локальные упаковки идентичны. На Linux прошли 11 проверок CHECK-1A, 12 проверок базовой среды и сравнения, 4 группы разбора CHECK-3. Отдельно проверены повреждение, лишний и пропущенный файл. Сохранённый результат llvmpipe классифицирован CONTROL_ONLY. На ноутбуке ничего не выполнялось.

После 4ad66d69 в развёрнутых A0 и A1 найдены объявление и определение i915n_check3_reserve без вызывающего кода. В Linux №15 символ определён в четырёх paired, в stock отсутствует. Профиль OpenIndiana №4 на ef12d9f0 не покрывает исправление. Далее нужен действующий владелец, сквозной вызов из клиентского пути, независимые IDLE и DRAIN, согласованный нативный профиль, квалификация возврата на Chuwi со штатной графикой. Установочный комплект для физического CHECK-3 пока отсутствует. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T23:51:30+05:00 · Linux №15 завершён, два возврата OVMF, повтор для фазы ядра

[Linux №15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52154149541) PASS. Проверены SHA-256 и CRC 87 файлов архива 17993708931, входы a32d6cd9 и 4ad66d69. В описях stock и paired по 546 и 560 объектов, всего 2212 записей, 28 пар map/nm. Локальный integrate.sh full прошёл на деревьях A0 0291eeb3 и A1 edff82b9, включая регрессии рабочего стола и четыре программных контроля кодеков. Настоящего исполнения на GPU здесь нет.

[Репетиция №2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52154727537) FAIL. Контроль и возвраты после раннего прерывания и остановки в Loader дошли до приглашения входа OpenIndiana с OVMF. Наблюдатель экрана прервал третью фазу по тайм-ауту OCR. Ограничены потоки распознавания, пропуски считаются отдельно и не могут дать положительный результат. 5 тестов прошли. Следом отдельный запрос повторной проверки VM. Ноутбук и загрузка GPU остаются HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T23:44:10+05:00 · Повтор репетиции после ошибки старта KVM

[Проверка возврата №1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52153716462) завершилась с ошибкой. Образ 9cb3d531 сверился, но после предварительного теста KVM процесс QEMU потерял доступ к устройству виртуализации до входа в загрузчик. Запуск гостя не подтверждён. Проверка готовности KVM перенесена к началу испытаний, добавлена повторная проверка от имени пользователя временного раннера. Исключено чтение пустой строки как JSON. 4 локальных проверки пройдены. Следом отдельный запрос recovery/lab/request.txt и сверка журнала возврата. Это испытание штатного образа в виртуальной машине.

Исправление GEM 4ad66d69 отправлено на [Linux №15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52154149541), запрос a32d6cd9, попытка 1, job 161271790595 в работе. На Linux локально прошли A0/A1, включая проверки поздних изменений, отмены и освобождения ресурсов. Полная интеграция продолжается. Запуск на Chuwi остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T23:40:43+05:00 · GEM и независимая проверка трёх страниц

База 9eaae1a0. Перенесены пять сверенных файлов рабочего исправления Coding Agent. Порядок проверки владельца и окончательной сверки GEM исправлен, наблюдение повторно проверяется до публикации результата. Тест расширен на каждую из трёх страниц. На ac4c30b9 исходная проверка не проходила на обеих ревизиях. После правок на A0 0291eeb3 и A1 edff82b9 прошли 9 сценариев на вариант, consumed.sh и words.sh. [Протокол](gpu-n150/run012/tl11/evidence/tl-gem-18.txt). Linux full ещё выполняется. Следом сверить матрицу Linux и заново квалифицировать этот код в OI. №4 собирает более раннюю ревизию.

[Независимый возврат в VM](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52153716462) запущен отдельно на 40b6e11b, запрос 9eaae1a0, попытка 1, job 161270384529. Статус на момент записи — in_progress. Для первого реального задания отсутствуют действующее назначение владельца CHECK-3 и подтверждение аппаратной остановки. Запуск на Chuwi остаётся HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T23:37:45+05:00 · Проверка независимого возврата в KVM

База ac4c30b9. В [стенде](gpu-n150/run012/tl11/recovery/lab/) добавлена репетиция прерванной загрузки штатного образа OpenIndiana из №3. Отдельная запись для каждого старта, чистая копия диска, без сети гостя и проброса устройств. 4 локальных теста прошли. Проверка на runner ещё не проводилась. Модель загрузчика на RAM повторена, в 19 из 21 прерывания ключ разовой загрузки сохранялся. Считать bootonce гарантом возврата нельзя. В №4 paired в работе, stock ожидает. Проверка драйвера и запуск на Chuwi остаются HOLD. Следующий шаг — отдельный запрос recovery/lab/request.txt и проверка evidence/return.json. Правки GEM в параллельной работе здесь не менялись.

## GPU-RUN012 · TL11 · 2026-12-27T23:24:43+05:00 · Статическая приёмка OpenIndiana №3

[OpenIndiana №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) завершилась успешно на 185465e3. Для stock и paired проверены A0 и A1, все четыре ZIP, повторная сборка и проверка аналитического архива. [Linux №14](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52147626942) на 58debd76 прошёл сверку отчётов по 2212 объектам и 28 парам map/nm. [OpenIndiana №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) на ef12d9f0 ещё выполняется. Обе нативные ревизии предшествуют i_ddi_npe_view_v1.

Состояние драйвера 58debd76 и незавершённая работа на 06809bf0 сохранены. [Протокол и SHA-256](gpu-n150/run012/tl11/evidence/tl-review-oi3-linux14.md). Последняя задача от 22:59 остаётся открытой. Из корня репозитория проверить `git log -3 --oneline` и статус №4. Сохранить результат повторной проверки GEM на A0/A1 и пройти нативную квалификацию исправленного кандидата. Не дублировать активный запуск. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T22:59:27+05:00 · Локальная интеграция Gate и Linux №14

Драйвер 58debd76bf90ba6b1d7fa26c31ac6f4512a44b17, ветка agent/oi-intel-n150-gpu. [Linux №14](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52147626942) attempt 1, запрос 29e089d08ea66601e3e63ee032836d88007fb8ab, job 161250883191 SUCCESS. Артефакт 17991631092 ожидает сверки. Stock №3 на шаге 6, №4 ожидает. [Marco №6](gpu-n150/run012/tl11/evidence/desktop-6.txt) SHA подтверждён, Xvfb 120/120 и два раза 72/72. Перепроверены 2D, 3D и четыре кодека после исправления EGLImage. Исправлена проверка параметров ld, владельцев SDK и соответствия view_v1 исходному коммиту. Пакетные тесты 10 групп PASS.

[Проверки Gate](gpu-n150/run012/tl11/evidence/joined-58de.txt) на Linux. 116 пар ELF/depfile, совместная цепочка консоли с PCI и тремя страницами для A0/A1. Три подмены адресов перед возвратом оставляют память удержанной. Проверка 65536 вариантов ранней загрузки в памяти показывает риск повторного bootonce. Восстановлены и проверены изменения recovery из предыдущей сессии.

WIP. Новый тест first/followup/check.sh воспроизвёл изменение второй страницы внутри valid после сверки. Требуется переставить проверку владельца, повторно сверить состояние после observe, пересчитать trees.txt и повторить A0/A1. Полная предыдущая интеграция ещё продолжается. Не активировать i915n.

## GPU-RUN012 · TL11 · 2026-12-27T22:45:58+05:00 · GEM. Сравнение каждой страницы у владельца

WIP. База 3b7e3bdf1b3d49d269cfcb4ae4a8da8e13b2ecd8. [Marco №6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52146078145) запрос 0cd8517c82b98c603093cec29837b90d8b199d2d, попытка 1, job 161245906773 SUCCESS. Артефакт 17991100774, серверный SHA-256 9f67c82b0a19bf6ae5e3976304dfcfa4dc5a5d2a832fee2e914abd3beb0660b2. Локальная сверка впереди.

Восстановлены восемь незаписанных файлов. На их основе [i915](gpu-n150/run012/tl11/kernel/i915n_binding.inc) сверяет каждый элемент SG с wired DDI через LinuxKPI и новый символ rootnex i_ddi_npe_view_v1. Раздельные проверки IOVA, KVA, физических адресов и владельца. После отсоединения перед чтением или очисткой добавлена проверка HAT. Добавлены отказы при замене каждой из трёх страниц. Строгий stage и полный Linux запущены. Следом проверить A0 и A1, совместный тест iommu/chain.sh, новый SDK и нативную очередь. Создатель i915-представления всё ещё нужен. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T22:35:05+05:00 · Продолжение с 9007d438. Частный демонтаж и вывод кадров

Основа 9007d438b8fde24999a2cee49cd1a1d0f9ec4539, решение владельца от 27 декабря сохраняет TL11, автономные тесты и изолированные сборки. Физический запуск HOLD. При восстановлении совпали 200 сумм, 179 исходных файлов и база d1238e15. Четыре файла recovered уже вошли в 49c5063. [OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514), попытка 1, paired 161207420167 и два ZIP повторно проверены package/review.py по контракту 185465e3. Stock 161207419852 на шаге 6. [№4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) без jobs. Не дублировать.

[Локальные протоколы](gpu-n150/run012/tl11/evidence/resume-9007.txt). При занятом частном DRM Rust возвращает EBUSY, drvdata теперь сохраняется. Запись RING_HWSTAM перенесена до возврата PTE при действующем forcewake. A0 и A1 по 72 отказа, 12 мутаций, 31 проверка PTE и 25 VMA. Перепроверены 40 пар ELF/depfile. Исправлены проверки вложений FBO, повтор после пропуска кадра Marco и запоздалый показ после ожидания GL. Воспроизведение через kernel/poststop.sh, kernel/teardown.sh, desktop2/check.sh, render/check.sh и media/check.sh. Тесты CPU и RAM. Следом отдельный запрос Marco, интеграция сравнения трёх страниц GEM и повтор полной сборки. Предыдущий Linux full остановился без финальной строки после npe.c. Результат не засчитывается.

## GPU-RUN012 · TL11 · 2026-12-27T22:12:51+05:00 · Нативный paired №3 подтверждён локально

[OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/job/161207420167), исходный 185465e367c63f598e2e082e552f24b62d3c905a, запрос 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7. [Независимая сверка двух ZIP](gpu-n150/run012/tl11/evidence/oi-3-paired.txt) прошла. A0 и A1 по 14 ролей ELF, 1835 импортов модулей, 70 консоли, 20 определений SDK. Исправление framebuffer.h подтверждено в paired. За пределами пакета остаются пять компонентов ОС. Stock в работе, №4 ожидает.

В [проверке комплекта](gpu-n150/run012/tl11/package/README-RU.md) теперь сверяются обе копии mapfile, флаги линковки, заголовки и манифесты SDK. [Результаты](gpu-n150/run012/tl11/evidence/package-repeat.txt) содержат 4 отклонённые подмены на stock №2 и 8 групп тестов. Подсчёт экспортов в host_providers.py выполняется из контракта. Полный Linux повтор 460e3ce84a8f3be79fa2023b3ce7c490cfcbe931 запущен из чистой копии. В тесте на этом коде воспроизведено принятие изменённого физического адреса второй страницы при сохранённых IOVA и reservation. Следом сверить все три страницы у владельца, проверить отказ до эмиссии и повторить квалификацию нового кода. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T22:10:42+05:00 · Проверка последней ссылки на i915 GEM

Основа f24d25dfee69fba77d1b3fd3bf5a867170cf60c9, добавлен счётчик объектов i915 до последнего RCU. До освобождения GGTT допускается ровно один scratch, после — ноль. [Два варианта A0/A1 и 11 регрессий](gpu-n150/run012/tl11/evidence/private-objects.txt), 71 отказ при демонтаже на ревизию. Изменённые единицы скомпилированы для stock и paired, headless и display. A0 5c99483665fc9bc2d3c3b73fd6a572edd180ade2, A1 c83aa6e1a7129ee5a7c7df3d6b6691257d9e7528. Смешанный прогон старого d7fe481 с изменённым poststop.c остановился на проверке private_objects. Полный повтор проводится из отдельной копии. В случае прерывания взять этот коммит целиком.

[OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514/job/161207420167) paired SUCCESS, артефакты 17989455250 и 17988158563 ожидают проверки. Stock 161207419852 выполняется. №4 в очереди. Новое независимое ревью пакета выявило неполную сверку mapfile и двух манифестов. Следом повторить package/review.py на №3 по его контракту, закрепить идентичность страниц NPE и i915. Физический запуск HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T21:56:05+05:00 · Проверены Linux №13 и освобождение VMA

Код d7fe481c9915df725f0541532244f642ca3d30d2. [Linux №13](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140358217) attempt 1, job 161227640341 SUCCESS, запрос ef12d9f0d52aaf68403a12bfa5a60c2cc35324ee. [Артефакт 17988820972](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140358217/artifacts/17988820972) SHA-256 c857853fb0fdf14e738e41e991ffa6a8b030cb0680c0c814cb1d1d519d094909 совпал. Сверены входные SHA, 2212 записей об объектах, 28 пар карт и таблиц символов в [четырёх вариантах](gpu-n150/run012/tl11/evidence/linux-13.txt). В артефакте манифесты и отчёты, сами ELF проверял runner.

[Локальные протоколы](gpu-n150/run012/tl11/evidence/local-d7fe481.txt) содержат A0/A1, 44 сценария жизненного цикла, 6144 искажённых слова на ревизию и 116 заново собранных объектов. Включён `bash gpu-n150/run012/tl11/kernel/teardown.sh "$out/A0"`, затем A1. На ревизию пройдены 24 отказа PTE и 25 отказов VMA на стенде. Следом проверяется дополнительный контроль последнего отсоединения.

[OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) paired 161207420167 выполняется, stock 161207419852 в очереди. [OI №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089) запрос 45b72c637896e3fe6e888f6f724f1182fb4c7fd0, исходный ef12d9f0d52aaf68403a12bfa5a60c2cc35324ee, очередь за №3. Не дублировать. Нужна проверка каждого профиля через package/review.py. HOLD до реального общего GEM, подтверждения остановки и отдельного решения владельца.

## GPU-RUN012 · TL11 · 2026-12-27T21:49:15+05:00 · Проверка фактического адреса записи перед BB_START и демонтаж GT

Ветка agent/oi-intel-n150-gpu, база 1e34292eb34f39c07aa6aa94cca61a421fc4aeef. Включены [привязка GEM](gpu-n150/run012/tl11/kernel/i915n_binding.inc), [проверка VMA](gpu-n150/run012/tl11/kernel/i915n_guard.inc), kernel/preemit.diff и kernel/teardown.diff. Обе ревизии восстановлены с обратным применением. A0 48cd2eaeeeae05c91b279b88fd0fe4b04330f207, A1 8d70394984b8b5afb07801e0433330e45866266e. Включение teardown устранило отсутствие объявления i915n_ggtt_restore. Во время параллельной правки GT предыдущая версия не приняла новую проверку класса движка и разошлась с деревом A0. Идёт повтор с новыми хешами.

На Linux воспроизведён ложный успех при отзыве в visit (134 до правки), исправлена проверка в lkpi_npe_submit, сверяется поколение после чтения результата. Стенд отклонил 21 позднюю подмену и повтор перед эмиссией. Внесены исправления GL и VPP, [проверка stock №2](gpu-n150/run012/tl11/package/stock-52122133553.txt). Для повтора после stage.py выполнить `bash gpu-n150/run012/tl11/first/followup/check.sh "$out/A0"`, затем A1, интеграцию и обе матрицы. OI №3 run 52129015514 на момент запроса paired собирался, stock в очереди. Следующий кандидат на отдельную квалификацию.

HOLD. Связь реальных страниц Gate с типизированным представлением i915 ещё не создаётся. Обычный shmem без общей резервации отвергается. Нужен закрытый клиент и реализация проверки байтов команд, создатель владельца, служебные страницы GT в домене и подтверждение источников IDLE/DRAIN. Публичный путь и Gen12 guard сохранены.

## GPU-RUN012 · TL11 · 2026-12-27T21:40:24+05:00 · GEM в период посещения, проверки GT и результаты Marco

[Marco №5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52138809726) attempt 1, job 161222634239 PASS. Код da1f2793934b6a50296e7644d3957a20f8a79825, запрос 6cf9adaddf54280c68e3f8aff25cf3973b53d7fb, [артефакт 17988310452](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52138809726/artifacts/17988310452) проверен e86eb55d1b8d4450fabdfec27fb921a9a8d8daa9b1d5c844f2bf48bd03557994, до 26.01.2027. [Журнал](gpu-n150/run012/tl11/evidence/present-5.txt) содержит 120/120 и два прогона 72/72. Xvfb и CPU. OI №3 52129015514 по-прежнему paired step 6, stock queued. Не дублировать.

WIP. [LinuxKPI](gpu-n150/run012/tl11/iommu/current.diff) выдаёт подлинную резервацию и IOVA только в синхронном вызове того же потока. Подготовлена проверка импорта в paired headless, потребитель ещё в работе. A0 74ba606005c130c579426e27da1990a87af287bb, A1 c02231f0967d63f1125de408252e5415d4e42ed2. Дополнены остановка движков, диагностика PM и контроль после forcewake. Воспроизведено принятие сброса одного движка, после правки прошли 65 отказов на стенде. Отдельный kernel/teardown.diff — черновик, не включён в stage. Усилены проверка зависимостей ELF, идентичность renderbuffer и инициализация GLES.

Продолжение — подключить lkpi_npe_gem_current к BIND и проверке запроса перед emit_bb_start, сверить дерево и пересобрать paired/stock. Воспроизведение `bash gpu-n150/run012/tl11/iommu/chain.sh "$run" "$run/isolation" "$console" "$out"`. Контроллер с настоящим оборудованием не опробован. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T21:36:45+05:00 · Видео после перемотки и проверка Present

База 49c506372182e23eb64b28582074ddd26ef743d7. В [media](gpu-n150/run012/tl11/media) добавлен отсев кадров до целевого PTS перед VPP, проверены 25 программных перемоток на четырёх кодеках, ошибка синхронизации, EOF. В [marco](gpu-n150/run012/tl11/marco) исправлен приём неизвестного режима CompleteNotify, добавлена проверка с декодированием H.264, прокруткой, перемещением и изменением размеров. Проверка с Xvfb требует отдельного запроса Marco для нового кода. Локально Xvfb отсутствует. Проверка Intel, аппаратного VPP и физической панели остаётся открытой.

Дальше проверить `git log -1 -- gpu-n150/run012/tl11/marco/request.txt`, сверить jobs OI №3 и запросить только новую проверку Marco. Новый драйвер с проверкой частного GEM и остановки ещё в работе. Последний опубликованный код ядра 8562d3a223a997d377174eaa26acc34f51e47178. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T21:33:38+05:00 · Повтор ABI и восстановление четырёх файлов

Ветка agent/oi-intel-n150-gpu, база b9be0cad1333439bf65959887b6ed48f7741b740, драйвер 8562d3a223a997d377174eaa26acc34f51e47178. Владелец подтвердил продолжение TL11, локальные и изолированные сборки, публикацию. Физический запуск HOLD. Сверено 200/200 SHA-256 и 179/179 файлов Git. Патч e01ea4c5e58fd3d2decbba20458f12027e10b64f4fe9411642a08c8cce41fd2c интегрирован после проверки в обоих направлениях. [Повтор на Linux](gpu-n150/run012/tl11/evidence/resume-maps.txt) прошёл 244 отрицательных случая и четыре частичных линковки на архивных объектах. На первом запуске был неверный каталог paired, исправлен вход. Восстановлены A0/A1, Gate, DDI из TL10.

[OI №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) attempt 1 для 185465e367c63f598e2e082e552f24b62d3c905a через 98a370a2cc025f9fd0d9e2ac6d1f3b24a0607df7. Stock 161207419852 queued, paired 161207420167 собирает модули, архивов ещё нет. Linux №12 PASS не повторять. Дальше сверить обе jobs и артефакты, выполнить `python3 -IB gpu-n150/run012/tl11/stage.py "$work/candidate" "$out"`. Развязаны GEM у посетителя и объект shmem в CHECK-3. Следующий шаг — связать конкретную резервацию, IOVA, VMA и поколение до эмиссии, проверить остановку и границы возврата ресурсов.

## GPU-RUN012 · TL11 · 2026-12-27T21:19:44+05:00 · Передача после частной регистрации DRM

Ветка `agent/oi-intel-n150-gpu`. Код `8562d3a223a997d377174eaa26acc34f51e47178`, запрос Linux `d1238e1511c5e516381eedde1383f32ddeae0f1a`. [Поручение](gpu-n150/run012/tl11/handoff-8562d3a2/00-PROMPT-RU.txt) · [Состояние и следующий шаг](gpu-n150/run012/tl11/handoff-8562d3a2/02-STATE-RU.md) · [SHA, задачи и артефакты](gpu-n150/run012/tl11/handoff-8562d3a2/evidence/ci.json).

[Linux №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52134181923) PASS, job 161207808615, 2212/2212 пар ELF и depfile в A0/A1 stock и paired. [OpenIndiana №2](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52122133553) stock PASS, paired FAIL на sys/framebuffer.h при сборке vgatext.o. [OpenIndiana №3](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52129015514) проверяет исправление 185465e3. На момент записи native (stock) 161207419852 queued, native (paired) 161207420167 in_progress. №3 предшествует коду 8562d3a2.

На чистом d1238e15 [integrate.sh full](gpu-n150/run012/tl11/handoff-8562d3a2/evidence/linux-full.txt) завершился с кодом 0. Пройдены стендовые проверки GEM, IRQ/MSI, пяти функций CHECK-3 и программное декодирование четырёх форматов. [Восстановленные изменения](gpu-n150/run012/tl11/handoff-8562d3a2/recovered/TL11-lkpi-maps.patch) сохранены отдельным патчем, без изменения исходников в ветке. Проверены прямое и обратное применение, 244 отрицательных сценария mapfile и 4 частичные линковки на сохранённых объектах. Валидация paired на нативном кандидате ещё нужна.

Работа над кодом TL11 продолжается. Полный комплект для восстановления доступен в [инструкции](gpu-n150/run012/tl11/handoff-8562d3a2/03-RESTORE-RU.md). Папка передачи и четыре журнала — единственные изменения этого коммита. Аппаратные 2D, 3D, композиция MATE, поворот и VA-API требуют подтверждения на 46D4.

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

Владелец разрешил локальную разработку и использование GitHub Actions для необходимых сборок и недоступных локально проверок, включая изолированную OpenIndiana. Прежний запрет CI в ранних поручениях заменён. Доступ к физическому Chuwi отдельно не выдавался. Не запускать повторно старый RETRY-21.

На 715b38bb последняя запись подтверждает 63 сценария на вариант до расширения. Сначала сверить более новые результаты. Далее из актуального Git выполнить bash "$v/integrate.sh" "$base" "$ten" "$next/integration" "$inputs" full по 03-RESTORE-RU.md, подтвердить 7 × 12 случаев на A0 и A1, проверить desktop с новым view, пересобрать C и Rust после правки LinuxKPI, проверить lkpi_npe_dormant и i_ddi_npe_buffer_v1. Продолжить до реальной работы Iris, 2D, 3D, MATE и iHD. Аппаратное исполнение не подтверждено.

В архиве 46 файлов, при проверке распаковки совпали 45 контрольных сумм и сам манифест сумм. Новые вспомогательные 04-RESUME.sh и 05-ABI.sh подготовлены, но не исполнялись в сессии передачи. Последняя проверенная нативная сборка — TL05, Actions 51994898521 attempt 1, success. На момент подготовки новых запусков нет.

## GPU-RUN012 · TL11 · 2026-12-27T17:57:05+05:00

После 6972bec добавлены закрытый буфер Gate 3+3 страницы, lkpi_npe_dormant и отказ повторного использования после терминальной выдачи. Положительный обмен в RAM прошёл A0/A1, 8 откатов, 63 повреждения, 5 отказов и 4 случая через приватную обёртку на вариант. Расширенные 84 проверки и сводный прогон в работе. На Linux исправлены границы SSBO, потеря исходной ошибки CHECK-3, импорт syncobj и PRIME и GL_NONE при повороте. У llvmpipe 0 ошибок на 32 кадрах, FFmpeg CPU 4×12 кадров. Первый Rust A1-private прерван SIGKILL при zerocopy. После удаления временных копий успешны все 4 Rust и исходный stock, после изменения LKPI нужна повторная компиляция. Следом bash integrate.sh BASE TL10 NEW INPUTS full, сверка новой пары и чистое восстановление. Без CI. У c893 нет владельца изолированного XLATE и двух аппаратных источников. Пять first_* не связаны. HOLD.

## GPU-RUN012 · TL11 · 2026-12-27T17:50:54+05:00

После 74ed6c7 повторён TL10 full, независимые 16, RAM recovery и 11 тестов CHECK-1A. На A0/A1 c893 dvma_alloc и настоящие PDE_set_one/PTE_set_one воспроизводят отказ SEAL даже после полной очистки листа (owner/check.sh с before, аллокаторы в RAM). Сохранены A0/A1 i915 и 8 расписаний STOP на вариант. Под ASan/UBSan после закрытия из callback больше нет возврата места ring, put или unpin в этих случаях. Дальше — учёт принадлежащей Gate таблицы и повтор полной сборки. Промежуточный набор, gate.diff в разработке. HOLD. Без CI и оборудования.

## GPU-RUN012 · TL11 · 2026-12-27T17:46:34+05:00

Владелец и TL разрешили локальную разработку, Git fast-forward и испытания Linux. Вход aafd6d806c2f9111efc094bd095830c1d1004002, пакет fda752409a642732d005f15532b077059e01ac2f09b909ab85d731fb6b2c7699 и вложенный c241f303ea657d02d327cba76361d33bb429c5e5cfb36f5cdaff4dec0233ffce. Проверены 18/18 и 3450/3450, восстановлены исходники и Rust. Из run012/tl11 команда bash check.sh "$INPUT" "$NEW" повторила 16 случаев TL10 побайтно. В c893 обычный unmap_dvmaseg освобождает DVMA, но очищает PTE только в DEBUG и не удаляет промежуточные таблицы. Проверяю путь выдачи одного собственного буфера с сохранением запрета неизвестного корня. Последний CI TL05 51994898521 attempt 1, предыдущий отказ 51984179693. Новых CI нет. CHECK-1A отложен. HOLD, без VM, нативной сборки и аппаратных действий.

## GPU-RUN012 · TL11 · 2026-12-27T17:29:24+05:00

Тимлид принял TL10 на уровне Linux. По решению владельца разработка продолжается до рабочего драйвера с 2D, 3D, MATE и видео. Вход для агента — gpu-n150/run012/tl11/README-RU.md и 01-AGENT-RU.md. Исходники и тесты брать из актуальной ветки. Зависимости получить самостоятельно. Перенос больших архивов владельцем не требуется. CHECK-0 принят. Действия на Chuwi отложены.

После прежнего HTTP 502 восстановление TL10 повторено на 53dc2838736bd5347e20c5e1ff2eef53453fbb9f. Код драйвера 6380717a6b2ee6aaf3551e1cf7515ae95dcdeb9b не менялся. Новый архив результатов TL10 SHA-256 c241f303ea657d02d327cba76361d33bb429c5e5cfb36f5cdaff4dec0233ffce. Проверены 3450 записей, Git, чистое восстановление и повтор локальных интеграционных испытаний. Linux x86-64, stock и paired по 546 A0 и 560 A1, четыре сборки Rust и восемь проверок частичной линковки. В заголовках остались предупреждения GCC об атрибуте cmn_err. CHECK-3 с llvmpipe дал 0 расхождений, executor=0. Обе версии сохраняют запрет attach для 46D4.

Добавлена точечная проверка в оперативной памяти. Из корня рабочей копии Linux выполнить bash gpu-n150/run012/tl11/check.sh "$INPUT" "$NEW_DIRECTORY" по README-RU.md. На каждом из трёх форматов входа результаты совпали с независимым прогоном. В A0 и A1 суммарно 4 чистых контроля, 6 отказов −16 и 6 отказов −5 на имитации изменения корня после передачи. Проверена остановка при неизвестной сумме и занятом каталоге. Реальное отображение буфера не проверялось.

Далее реализовать и проверить путь собственного буфера до безопасного освобождения. Открыты консоль, XLATE, независимые IDLE и DRAIN, остановка GT и GuC, GGTT и пять поставщиков CHECK-3. Последняя нативная сборка TL05 RETRY-21, Actions 51994898521 attempt 1. Новых запросов нет. Нативная квалификация требует отдельного GO. Физический возврат не проверен. CHECK-2, аппаратный CHECK-3 и RUN013 закрыты.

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

## GPU-RUN012 · TL08 · 27.12.2026 00:02 +0500 · удержание устройства при ACTIVE и LIVE

На базе 25e28e2266601732a15ac12263328f3c135b0954 в gpu-n150/run012/tl08/stop добавлены два сценария для i915n_retain. В обоих случаях реальные функции запрещают новые команды и начало освобождения. Сохранены ссылки на scratch и запрос, флаги IRQ и MMIO, исходная ошибка. Отключение прерываний в тесте приводило бы к аварийному завершению. Это подтверждает защитное удержание при отказе. Успешная остановка активного GT отсутствует. На A0 и A1 по 17 сценариев с расширением и по одному без него. Порядок запуска описан в gpu-n150/run012/tl08/README-RU.md. Компоновку полного i915_driver.c для теста ограничили по первой недопустимой операции IRQ. Рабочие исходники и нативные входы не менялись.

Новых отправок запроса CI нет. RETRY-20 (51984179693) остаётся FAIL, RETRY-21 ожидает отдельного GO, аппаратная проверка HOLD. Далее повторить проверку из чистого комплекта.

## GPU-RUN012 · TL08 · 26.12.2026 23:59 +0500 · совместная проверка PCI, DMA и Gate

База f4d4d0bc4ed726760180ca2ab66e2b1ecc370863. В gpu-n150/run012/tl08 добавлен сквозной тест на деревьях TL07. Команды и границы приведены в [описании](gpu-n150/run012/tl08/README-RU.md). На каждом варианте прошли 15 сценариев при частном интерфейсе и один контроль без него. В качестве входа используются две активные записи DMA и одна посторонняя. Прежняя проверка PCI подставляла ответ Gate. Теперь настоящий код PCI, DMA, Gate и допуска i915n проверяется в одном процессе. Домен, устройство и события остаются моделями. До первой инвалидации обязательно IDLE, до начала освобождения обязательно DRAIN. Для работающего GT в i915n_retain сохраняется отказ. Сборка теста сначала остановилась на лишних ссылках таблиц i915. Повтор с параметром из теста TL07 прошёл для A0 и A1.

Проверка в Linux, без нового запуска OpenIndiana или доступа к ноутбуку. Последняя успешная пара RETRY-19, последняя попытка RETRY-20 (51984179693) завершилась на проверке A0, A1 не начата. RETRY-21 не отправлен. Подробные ссылки и SHA в следующей записи. P0, Gen12 и ROTFB без изменений. Следующий разрешённый шаг — автономное повторение из проверенного Git bundle.

## GPU-RUN012 · TL07 · 26.12.2026 23:48 +0500 · RETRY-20 не прошёл, проверка PCI исправлена

Последний коммит с кодом [c33800db5001cd3ad4ac46aaa68220dba104c72c](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/c33800db5001cd3ad4ac46aaa68220dba104c72c). Ветка agent/oi-intel-n150-gpu. [RETRY-20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/job/160727328673) завершился с ошибкой. Шесть модулей A0 собраны, независимая проверка внутри гостя вернула 1. До A1 выполнение не дошло. Последняя успешная нативная пара — [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Активных запусков нет. Одноразовый GO для RETRY-20 использован. RETRY-21 только подготовлен, требуется отдельное решение владельца. P0 открыт, запуск на Chuwi остаётся на HOLD.

Запуск 51984179693, job 160727328673, workflow .github/workflows/oi-intel-n150-gpu-a0-a1.yml, push, run_attempt 1. Начало 26.12.2026 22:41:18 +05, завершение 23:34:37 +05. Исходники 14566e58bdc62d8632711f46fe8ac5f9f674f5e7, запрос 5a3c09ccf487c377e24ef48e7b5847ee1285cbf3, attempt 21. Первый отказ в inspect_a0_guest.py на шаге A0-independent-gate. Контрольная строка — `linuxkpi: missing or non-strong import mod_hold_dev_by_devi`. Остальные пять проверок этого этапа прошли. Все 19 последующих замечаний сборщика выходных файлов относятся к отсутствующей A1. Preflight QMP подтвердил KVM. Одна команда гостя с 4 CPU и 8192 МиБ, без проброса GPU. Итоговый шаг проверки бинарника QEMU и парный инспектор workflow пропущены.

Отдельно на неизменённых архивах сверены 1579 исходников A0, 1844 строки SDK c893, 81 значение DDI, 12 раскладок CTF одного drm_core, 536 пар объектных файлов и зависимостей, 6 карт ld, 12 членов DRM-архива и 8 путей Rust. В шести ELF нет неразрешённых сильных импортов. Разрешены 748 из 748 функций карты LinuxKPI, метка 0x4e150005. i915n headless содержит 158 TU, display 292 TU, соответственно 318 и 354 импорта LinuxKPI. В обоих нет attach и объектов ADL-N. Это контроль A0. Нативного сопоставления A0 с A1 нет.

| Архив | Байт | Файлов в манифесте | SHA-256 | Хранение до UTC |
|---|---:|---:|---|---|
| [evidence 17928502267](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/artifacts/17928502267) | 4527847 | 209 | a4809431fe2d6108d7373d36f2960749fc4b1f5fe61a054e3e5ca5b47bd59c0d | 2027-03-26 |
| [outputs 17929110629](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/artifacts/17929110629) | 110370423 | 1218 | 44c8b14b10c8b7e806a5e41be770d890bd76961facb55878236083b0ebcb5d23 | 2027-03-26 |

В TL05 проверка возможности отзыва на c893 возвращает отказ до удержания ссылки. Сборка обоих исходников при -O0 сохраняет вызов mod_hold_dev_by_devi, при -O2 устраняет недостижимый вызов. Старый инспектор требует семь импортов. Ошибка повторена на неизменённых lkpi_pci.o и linuxkpi из A0. Исправление be6e374e4436d59a370e70fef455bf72cb86bcc7 выделяет строгий профиль только для двух проверенных манифестов TL05. В нём обязательны все семь поставщиков SDK, шесть фактических импортов и четыре определения PCI в каждом ELF. Лишний hold и частные импорты NPE запрещены. Прежняя проверка остаётся для TL04. Локальный повтор на A0 прошёл, смесь TL04 и TL05 отклонена. Поддержка активной аренды этим не подтверждена.

На Linux с GCC и Rust nightly-2026-04-16 повторены 546 + 560 компиляций C и обе сборки Rust. Для каждого варианта PCI после ошибки FMA неправильные допуски уменьшились с 18 до 0 и с 12 до 0 между проверками. В памяти отклонены 8 несогласованных состояний при входе и 13 перед завершением на каждом варианте. Пройдены 27 тестов адаптеров и 61 тест управления CI. В отдельной группе KVM локально 5/6, создание AF_UNIX запрещено средой. В Actions до запуска гостя прошли 6/6 тех же проверок. Поворот и SSBO проверены на llvmpipe. Физических измерений нет.

Точка входа — gpu-n150/run012/tl07/README-RU.md. Из корня проекта восстановить отдельные исходники командой `python3 -IB gpu-n150/run012/tl07/stage.py "$PAIR" "$GATE" "$DEV"`. Проверка собранной A0 описана в gpu-n150/run012/tl07/audit/README-RU.md. Статус последней попытки доступен через `gh run view 51984179693 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. Следующая нативная проверка относится только к TL05 и исправленному инспектору.

До допуска устройства остаются переход от UNITY к отдельному домену с доказанной эксклюзивностью, выдача аренды при сохранении framebuffer, независимые подтверждения остановки GT, firmware и дисплея и завершения DMA, отзыв существующих PTE и проверка ABI целевого ядра. Пока выдачи lp_grant и nr_grant нет. Первым блокируется путь публикации BAR. Не подменять аппаратные события стендовыми. Сохранены запрет attach для всех ID, Gen12, aliases, ROTFB, USB, AX101 и тачпад. Нативные 2D, 3D и VA-API не подтверждены.

## GPU-RUN012 · TL07 · 26.12.2026 23:46 +05 · проверка последнего перехода VT-d

Поверх be6e374e4436d59a370e70fef455bf72cb86bcc7 добавлена отдельная экспериментальная дельта Gate и воспроизводимый аудит RETRY-20. В предыдущем TL06 последняя проверка не сверяла текущий слот и слово WAIT. Отдельный контроль в памяти на A0 и A1 до правки принял 8 изменённых состояний при входе и 13 перед завершением. Теперь все они отклонены на каждом варианте. Сохраняются ссылки и запрет повторного потребления после ошибки. Полный поиск SID остаётся на прежних шагах. В коротких проверках нет MMIO. К аппаратному запуску это не допускает.

Восстановление с нуля через gpu-n150/run012/tl07/stage.py совпало с рабочими деревьями. Заголовок pci_strings.h, отсутствовавший в раннем срезе, отдельно сверен с c893. Первый интеграционный тест остановился на прежних хешах TL06. После проверки точных деревьев TL07 тест продолжен с текущими хешами без отключения сравнения. Проверены IRQ, GGTT, devmap, BO, STOP и графические адаптеры. Инструкции — gpu-n150/run012/tl07/README-RU.md. RETRY-20 не повторялся, A1 нативно не собрана. Аппаратный статус HOLD.

## GPU-RUN012 · TL07 · 26.12.2026 23:42 +05 · исправление инспектора после RETRY-20

Нативная сборка RETRY-20 остаётся FAIL. В 0017 функция lkpi_pci_revoke_capability для штатного c893 безусловно возвращает ошибку, а вызов mod_hold_dev_by_devi находится за этой проверкой. На A0 и A1 TL05 GCC при -O0 оставляет оба импорта, при -O2 удаляет недостижимый hold и сохраняет rele. Штатный набор из семи импортов сработал на прежнем RETRY-19, на новых A0 lkpi_pci.o и linuxkpi воспроизведён тот же отказ, что в госте.

Для двух точных манифестов TL05 добавлен отдельный контроль. В обоих ELF обязательны шесть сильных импортов и четыре определения PCI. Обязательны все семь поставщиков в SDK. Запрещены hold и приватные i_ddi_npe_* в этом профиле. Смешение с прежним модулем отклонено. Повторная локальная проверка этих двух ELF проходит. Команда из корня — `bash gpu-n150/run012/tl07/verify-pci.sh "$PAIR" "$HEADERS" "$OUTPUTS"`. HEAD ранее опубликованных правок PCI и iHD — a1611b5b62b086d2bb0551815cb86cad8f97f98e.

Локально прошла 61 проверка Python. Отдельно в тестах KVM прошли 5 из 6, создание AF_UNIX запрещено средой. В CI RETRY-20 тот же неизменённый модуль прошёл 6/6. Сохранены оригинал ошибки и обе выгрузки. Подготовлен только шаблон RETRY-21 и его валидация, без отправки запроса. Для новой попытки требуется отдельный GO владельца. Состав нативной пары не меняется. P0, проверка runtime ABI и аппаратный запуск остаются открытыми.

## GPU-RUN012 · TL07 · 26.12.2026 23:38 +05 · RETRY-20 остановился после линковки A0

[Run 51984179693](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/job/160727328673) завершён с failure. Первая ошибка в A0-independent-gate, rc 1. В модуле linuxkpi и lkpi_pci.o отсутствует импорт mod_hold_dev_by_devi. Сборка шести модулей A0 завершилась. Проверка A0 не пройдена, A1 не начата. Последующий отказ сбора всех выходов из-за отсутствия A1 вторичен. Сверены две выгрузки и 209 + 1218 файлов их манифестов. Последняя успешная пара — RETRY-19. Повтора не было. Следующее действие — локально проверить профиль импорта при закрытом допуске к PCI на фактических ELF.

Отдельно от CI проверены правки поверх b1965f7586aa2d995351004194744c51a9c12eff. Из gpu-n150/run012/tl07/pci к каждой копии A0 и A1 после восстановления TL06 применяется только cfg-fma-stop.diff. На обеих копиях отказ первой проверки FMA закрывает допуск до второго вызова, ошибочных входов 0/12 вместо 12/12 и 0/18 вместо 18/18 после отказа. Локальная пересборка Linux дала 546 + 560 объектов и оба архива Rust. В RUN008 и RUN009 исправлены порядок cap9 и единый снимок VCS/VECS. Проверены 27 тестов адаптеров, программные EGL/Present, соседние слова SSBO и четыре ориентации. Нативного запуска этих изменений не было. P0 открыт, Gen12 и ROTFB сохранены.

## GPU-RUN012 · TL06 · 26.12.2026 23:09 +05 · восстановление после разрыва сессии

Владелец поручил продолжить разработку и публикацию в agent/oi-intel-n150-gpu. Прежняя ошибка UNKNOWN больше не блокирует TL05. Серверный коммит 14566e58bdc62d8632711f46fe8ac5f9f674f5e7 содержит утверждённое дерево a60dbe97b81f2a0cf0d0ffa7ea99aeba16aad023 с родителем a4cd0a07c1e3e95a00e154d79267d0fc6bedf241. Единственный следующий файл запроса в 5a3c09ccf487c377e24ef48e7b5847ee1285cbf3. [RETRY-20](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51984179693/job/160727328673) запущен 22:41 +05, попытка GitHub 1, поле attempt 21. Первые восемь шагов прошли, идёт сборка в госте. Одноразовый GO использован. Состояние проверять через `gh run view 51984179693 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. Последний принятый нативный результат на этот момент — RETRY-19.

TL06 восстановлен по SHA-256 88e53b1cc7af7212171b338115d4a3c2d93610a94b8b06103edc2cd9cc7c3eb0, совпали 218/218 файлов. В gpu-n150/run012/tl06 сохранены отдельные исходные дельты Gate, A0 и A1 и сценарий restore.py. Повторно проверены все три дерева в обе стороны и DDI. Эти изменения не входят в RETRY-20. Продолжается проверка отказов PCI, VT-d и iHD. P0 открыт, устройство и загрузка модулей остаются на HOLD. ROTFB и запрет attach сохранены.

## GPU-RUN012 · TL05 · 26.12.2026 · Кандидат RETRY-20, нативная проверка ожидается

Независимо принята нативная пара TL04 [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984) на базе кода 3843fe15cc7544198c26b7e3c0d73719e2c993e2. Контрольная точка с журналами a4cd0a07c1e3e95a00e154d79267d0fc6bedf241. Сверены два артефакта, 2749 записей, 12 KMOD, 914 объектов i915n и обе библиотеки Rust. Новые исправления TL05 в этих модулях отсутствуют.

Внесены 0017–0019 и отдельная поправка частных типов DDI для A1. Пройдены локальные INPUTS_ONLY и обратное применение, 1106 объектов C и две host-сборки Rust. Запрос RETRY-20 в изменение кода не входит. Владелец отдельно утверждает точное дерево и однократный запуск. После новой сборки обновить четыре журнала.

P0 открыт. При активном DMA отсутствуют подтверждение исключительного владения, независимый отзыв и завершение транзакций. Карантин удерживает ресурсы. Отзыв активных пользовательских отображений не доказан. Эксперимент ядра c893 в эту пару не входит. Все ID закрыты для attach, Gen12 guard сохранён. Runtime ABI не проверен. Без установки и доступа к ноутбуку. Published HOLD, RUN013 запрещён.

## GPU-RUN012 · TL04 · 26.12.2026 · RETRY-19 PASS · P0 открыт

Ветка agent/oi-intel-n150-gpu. После базы `904b19899cdbf4bd166b5916a706d626cb3da1b9` опубликован коммит кода `3843fe15cc7544198c26b7e3c0d73719e2c993e2` с точным деревом `f6a2af8c4fa03e785845c1cb08c0142d84e8f9a7`. Отдельный коммит запроса `092dc261ba8c84e33a1a3b4c5104996d3d9d21c5` запустил [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Задание 160573794723 завершилось успешно, 16/16 шагов. В запросе attempt 20, GitHub run_attempt 1. Разовый допуск исчерпан. Повтор и REPLAY запрещены.

Независимо проверены 12 ELF KMOD, 12 карт линкера и обе статики Rust. Из 1086 пар объект и зависимости к i915n относятся 914. A0 headless/display 158/292, без ADL-N. A1 165/299, по 7 объектов и 17 функций ADL-N. В i915n отсутствует lkpi_pci_attach. Для каждого варианта разрешены все 735 объявлений карты LinuxKPI и проверены 311/347 сильных импортов i915n из этого модуля. Метка LinuxKPI 0x4e150004. Подтверждены 81 запись DDI и 12 пар раскладок CTF drm_core. ABI работающего ядра на N150 остаётся непроверенной.

Блокер P0 — в c893 нет подтверждаемого независимого отзыва DMA для всех requester ID при удерживаемой GGTT scratch и сохранении владельцев при отказе. При ошибке TLB требуется исключить преждевременное освобождение VMA и private BO. Локальная серия рассматривается отдельно, в эту сборку не входит. Установка, загрузка, probe, attach и испытания не проводились. Gen12 guard, запрет attach для всех ID, aliases, ROTFB и восстановление сохранены. Published HOLD. RUN013 закрыт.

## GPU-RUN012 · TL04 · 26.12.2026 · кандидат до отдельного RETRY-19

На базе `904b19899cdbf4bd166b5916a706d626cb3da1b9` принята нативная сборка TL03 [RETRY-18](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044). Восстановление исходных артефактов и проверка 2742 записей, 12 ELF, двух Rust-архивов и 914 объектов i915n успешны. Подтверждена ABI-метка LinuxKPI `0x4e150004`. Первый отказ внешнего инспектора в drm_helpers воспроизведён. Корректная последовательность prologue с `mov %rsp,%rbp` перед call теперь распознаётся с проверкой релокаций. Исправление инспектора локальное. Проверены 18 отрицательных случаев. Гость b566148705, целевой SDK c893, ABI ядра ноутбука остаётся открытым.

Серия 0008–0013 + 0015 общая. A1 добавляет 0001–0007, временный inventory, 0014 и 0016. Закрыты три ошибки владения слотом GGTT и отказ чистого generic detach без PCI grant. На A1 добавлена передача владения DDI через into_raw и удержание SysMem. Отдельная копия DDI e82e75d4 с изменением dma.rs и отдельный A1 lock с четырьмя удалёнными строками source. Штатный vendor и A0 сохранены. Новые символы BAR должны попасть в mapfile LinuxKPI и оба i915n. Ранее загруженных модулей эта серия не предполагает.

P0 открыт. При живой scratch SG снятие Bus Master требует нулевого числа DMA-удержаний раньше освобождения scratch. Нужна остановка при удержанной памяти с независимым подтверждением в Gate. При ошибке invalidate TLB фактические тела функций на стенде продвигают seqno и доходят до освобождения объекта. У private BO i915 нет гарантии через Rust BackingLease. Следующая работа — исправить отказ VMA и TLB до путей освобождения и реализовать запрет новых операций, удержание владельцев и безопасный отказ при отсутствии доказанного drain. Эксперименты TLB и NPE/IMMU из комплекта ревью исключены из этой сборки. Attach заблокирован для всех ID, Gen12 guard и aliases сохранены.

Новая пара TL04 проверена только локально. Строгий INPUTS_ONLY, возврат к f65a9df3, 3173 файла, 1106 объектов C и две Rust staticlib на Linux с `--frozen`. Изменения C после первичной компиляции проверены повторной компиляцией затронутой единицы. В этой среде создание AF_UNIX запрещено, локальный QMP-тест завершился EPERM. Неизменённый тест обязателен на runner, на RETRY-18 он прошёл.

Отдельный request отсутствует в данном изменении. Перед новым запуском нужны прямой GO владельца, проверка удалённого родителя, полного tree и отсутствия активных запусков. На RETRY-19 будет допустим только новый `gpu-n150/ci/requests/run012-a01-retry-19.json`, attempt 20, run_attempt 1. REPLAY не менять. Установка, загрузка, probe, attach, GPU passthrough и аппаратура запрещены. Published HOLD. RUN013 запрещён.

Контрольные Git trees экспортов A0 `1a6256723001788964ec245a8fa33259c3a0e371` и A1 `f4221a628bad18849726eb3f01a955f4cb965d18`. DDI A1 `12dd3971c0c38d2902564da5b4cc2c0312486038`. Шаблон `gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-19.json` содержит только PENDING. Для восстановления получить актуальный HEAD ветки `agent/oi-intel-n150-gpu`, проверить git log, четыре журнала, фактическое состояние Actions и pins. Не переотправлять прежние запросы.

## GPU-RUN012 · TL03 · 26.12.2026 14:31 +05 · RETRY-18 завершён

Ветка `agent/oi-intel-n150-gpu`. От `9da6063ea3a0c4751b9ab913ebb4d6794202e122` опубликован [код TL03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/a91864c3498df091b5e528d294f37b82efbd73f5) `a91864c3498df091b5e528d294f37b82efbd73f5`, дерево `6b7f73c5c289a7110400f9d2dc1aba608ad6affd`. Отдельный [запрос](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/7d8633372ff6b278a4a1dc95f85e37c07ef73e3d) `7d8633372ff6b278a4a1dc95f85e37c07ef73e3d` добавил только `gpu-n150/ci/requests/run012-a01-retry-18.json`, attempt 19. [Run 51923223044](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044) · [job 160535191774](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/job/160535191774) · push · run_attempt 1 · 16/16 success. Время с 13:41:23 до 14:22:23 +05. Единственный GO на CI израсходован.

Нативная сборка и статический инспектор CI прошли для A0 и A1. В одной OpenIndiana Hipster 2026.10 amd64, ядро illumos-b566148705, KVM, 4 vCPU, 8192 МиБ, Gate c893fd03ad в private proto. Для A0 и затем A1 собраны и слинкованы drm_core с Rust, linuxkpi, drm_helpers, drm_kms, i915n headless и display. Инвентари i915n составляют 158/292 и 165/299. В каждом варианте A1 добавлены семь объектов ADL-N. LinuxKPI ABI `0x4e150004U` должен сохраняться во всём комплекте.

Оба оригинальных ZIP скачаны. Сверены размеры и SHA-256 по API запуска. Указанный GitHub срок хранения до 26.03.2027 08:41:23 UTC.

- [evidence 17903694653](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/artifacts/17903694653) · 7996128 байт · `680cc58afef0beb9c3cc03a0e97d8f675acde1bc00be4ece4d741bc415b7bbbb`
- [outputs 17903484250](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/artifacts/17903484250) · 211511607 байт · `941cf5d7526cabb3630d04b13aa615749fb70b65cb0cfd87f7e175287aa65423`

Отдельная локальная разработка P0 не входит в RETRY-18. Испытана доработка освобождения BAR, GGTT и DRM с подтверждением финального Rust put, удержания SysMem и бюджета GEM при отказе unbind, обработки ошибок fence, shmem, VMA и stolen. На Linux собраны 546 и 560 объектных файлов. Сценарии с отказами DDI проверялись на стенде. В отключённом варианте Gate проверена блокировка до очистки DMA. Для дисплея c893 выбирает UNITY, а обычный unbind не доказывает независимого завершения транзакций. Владение GPU, изоляция DMA и передача консоли остаются открытыми.

Статус PASS относится к CI. При передаче TL отдельно проверить окончание `checks/verify18.py` по исходным ZIP в пустом каталоге, включая ABI потребителей, SDK, dep-info и ELF. Во время чтения локального результата оборвалась связь со средой. Для восстановления проверить `git fetch origin refs/heads/agent/oi-intel-n150-gpu` и `git log -3 --oneline FETCH_HEAD`. Новую сборку не запускать. Установка, загрузка, probe/attach, аппаратная проверка и REPLAY не выполнялись. Target runtime ABI UNVERIFIED, Published HOLD, RUN013 PROHIBITED. Все защиты, ROTFB и резервное восстановление сохранены.

## GPU-RUN012 · TL03 · 26.12.2026 13:16 +05 · подготовка к отдельной сборке

Ветка `agent/oi-intel-n150-gpu`. На базе `9da6063ea3a0c4751b9ab913ebb4d6794202e122` проверен [RETRY-17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212) для исходного кода `8069851bf12415c2fe21fdbe1b6195ff06b23b70`. Принята нативная сборка и статическая проверка TL02. Результат ограничен предыдущей парой. Запуск RETRY-18 ещё не выполнен. Активного запроса TL03 в этом изменении нет. Установка, загрузка, attach и доступ к GPU закрыты. Published HOLD, RUN013 PROHIBITED.

`gpu-n150/patches/0013-lkpi-pci-dma-irq-abi.patch` применяется последним общим для A0 и A1. `0014-gem-reservation-commit.patch` применяется только к A1 после инвентаря. Сохранять единый комплект LinuxKPI ABI `0x4e150004U`, смешивание с ABI 3 недопустимо. Изменены `gpu-n150/ci`, тест PCI, описание серии и фильтр push в `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`. Старые запросы и REPLAY сохранены.

Хост Linux. Строгий INPUTS_ONLY и полный reverse прошли. A0 `0307958b34f7c01ca257a639857ec86caa6ccba8` и A1 `09eccf6e160e8f6af8c1fd5d3857419c601fdf5b` совпали с индексами локальной разработки TL02 по всем 3173 файлам. После нормализации абсолютного пути исходников совпали SHA-256 всех 546 + 560 объектов GCC. 61 проверка скриптов и 3 Cargo check на Linux успешны, включая отдельный SysMem. Это подготовка входов. Нативная совместимость нового состава не проверена.

P0 открыт. При закрытии BAR во время setup и при удержании отображения проверка времени жизни недостаточна. Разделить остановку новых операций и финальную проверку после освобождения DRM. В SysMem отказ unbind требует удержания памяти и учёта. В c893 `immu_unmap_dvmaseg` вызывает `dvma_unmap` только под DEBUG. Для N150 нет подтверждённого исключительного владения, независимого отзыва DMA или передачи консоли. Эксперименты BAR/DRM, GT, phys, GuC, fence, SysMem, NPE и IMMU остаются в отдельной копии. Защиты и ROTFB сохранить.

Для продолжения проверить `git fetch origin refs/heads/agent/oi-intel-n150-gpu`, `git log -3 --oneline FETCH_HEAD` и состояние Actions. Единственный следующий нативный шаг при новом явном GO владельца — отдельный запрос RETRY-18, attempt 19, run_attempt 1. Верифицировать ABI всех потребителей и исходники Rust по dep-info. При отклонениях сохранить первый отказ и продолжать локальную разработку P0.

## GPU-RUN012 · TL02 · 2026-12-26T12:20:46+05:00 · RETRY-17 завершён

Ветка `agent/oi-intel-n150-gpu`. Код [8069851bf12415c2fe21fdbe1b6195ff06b23b70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8069851bf12415c2fe21fdbe1b6195ff06b23b70), дерево `9ad4b9cc6794e0e635296bd07ee838747e8ac3b3`. Следующий коммит [26c5c2a31dda211a051213b788ab37f0d7fe5890](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/26c5c2a31dda211a051213b788ab37f0d7fe5890) добавил только `gpu-n150/ci/requests/run012-a01-retry-17.json` (attempt 18). [Run 51907555212](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212), run_attempt 1, [job 160485069122](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/job/160485069122) **SUCCESS**. Отказов в RETRY-17 нет. Одноразовый GO исчерпан.

В изолированной OpenIndiana A0 → A1 успешно прошли сборку и линковку drm_core с Rust, linuxkpi, drm_helpers, drm_kms и i915n headless/display. A0 дал 158/292 объекта i915n и 0 функций ADL-N, A1 дал 165/299 и по 7 объектов с 17 функциями ADL-N. В 914 объектах и четырёх i915n отсутствует ссылка на lkpi_pci_attach. В обоих linuxkpi есть сильное определение. Проверены 12 ELF, карты линковки, DDI-провайдеры, CTF drm_core и 2740 внутренних SHA-256 двух скачанных ZIP.

Workflow `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`, push, 26.12.2026 11:12:06–11:51:25 +05. QMP подтвердил KVM. Одна VM Hipster 2026.10 amd64 (b566148705), 4 vCPU, 8192 MiB, без passthrough. Один временный non-DEBUG SDK Gate c893fd03ad в private gate/proto/root_i386. GCC 14.3.0-oi-4, Solaris ld, Rust nightly-2026-04-16, locked. DDI map `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. Деревья A0 `1390247b0c8127912305225443f16abed5c9492c`, A1 `44f0cae79e95a90a41344fe1b30bcb4b695d6789`.

Артефакты доступны до 2027-03-26 06:12:07 UTC по сведениям GitHub. Размер в байтах и SHA-256 приведены для исходных ZIP.

- [evidence 17898055565](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/artifacts/17898055565) · 7995193 · `f59f5ce9f36f28659743ceed5eb8a2644f81dadc5a9b3d5ff729c89c4661cbfc`
- [outputs 17897567199](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/artifacts/17897567199) · 211332833 · `f1bd72b42d30a2617a421e9ebe008508d17b5cc18cd8ad963c5fcfe5a4d0a701`

Других активных запусков при сверке нет. Предыдущий нативный отказ [RETRY-15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549) на шаге 8 связан с отсутствием /usr/gnu/bin/ln, [RETRY-16](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012) прошёл. В отдельной серии подготовки [№44](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823159695) отказал на шаге 5 при наложении патча private.d/pci.txt:6 (exit 1), [№45](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823981691) прошёл. Локальный запрет AF_UNIX не помешал проверке QMP на runner. После потери временного каталога восстановлены копии, повторены скачивание и локальные проверки без запуска Actions. Часть ранних логов настройки локальных стендов утрачена.

Только в отдельном локальном пакете P0 исследованы NPE и отзыв владения, реализованы сверка BAR, удержание при ошибке DMA unbind, финальная маска IRQ, исправления GT и учёта GEM. Для кандидата LinuxKPI 0x4e150004 и его потребителей прошли хостовые проверки 996 TU, 1106 объектов с тестовыми модулями и несовместимости со старой версией. Нативно в RETRY-17 собрана версия 3 без этих дельт. Новая версия экспериментальная. Применение в системе запрещено.

P0 открыт. У родительского NPE нет доказанного контракта удержания и отзыва с независимой изоляцией DMA для 8086:46D4. Attach закрыт. Gen12, aliases, ROTFB и консоль сохранены. C/FFI и runtime ABI целевого ядра не подтверждены. На Chuwi драйвер не устанавливался и не загружался, аппаратное ускорение, KMS/DSI и видео не испытывались. C08 BLOCKED, C13 RELRO FAIL, C15 runtime UNVERIFIED. Published HOLD, REPLAY и RUN013 запрещены.

Для продолжения из корня проекта выполнить `git fetch origin refs/heads/agent/oi-intel-n150-gpu`, `git log -3 --oneline FETCH_HEAD`, `git show FETCH_HEAD:GPU-STATE.md`. Сверить Actions. Пакет OI-N150-GPU-RUN012-TL02-RESULTS-RU.zip хранит автономную копию и локальные дельты. После проверки его SHA256SUMS.txt выполнить `bash restore.sh /tmp/tl02-review` в распакованном каталоге с новым путём назначения. Продолжить локально проверку отказов PRE и удержания ресурсов до подтверждённого отзыва доступа. Для следующей нативной проверки потребуется отдельное решение владельца после ревью точной дельты. Повторять запрос RETRY-17 нельзя.

## GPU-RUN012 · TL02 · 2026-12-26T10:56:35+05:00 · приёмка исходников и подготовка RETRY-17

TL01 принят для изолированной проверки компиляции и линковки с правками TL02. 0012 входит и в A0, и в A1. Повторно подтверждены 3173 экспортированные позиции и 996 хостовых проверок синтаксиса. Драйвер отклоняет attach для всех ID. В production нет источника lp_grant. Не доказаны остановка DMA и безопасное освобождение. Утечка счётчиков Rust воспроизводится в A1. Следующий разрешаемый шаг — один отдельный RETRY-17 на общей базе 0008–0012. Хеши деревьев указаны в текущей сводке. Закрытие P0 разрабатывать параллельно в отдельной копии.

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

## GPU-RUN012 · TL01 · Локальная работа · 26.12.2026 · 03:00 UTC+05:00

- Владелец передал руководство TL и разрешил продолжать разработку локально. OFFLINE ONLY, Published HOLD, RUN013 PROHIBITED. База GitHub 1ccb2f9c034b939011d420559049db07aa4197bc, последний код b659cf561f85ed407162fbe4592a029c61b8e30c. Исходная сессия агента недоступна.
- Только в комплекте TL01 есть совокупная правка TL01-after-0011.diff к рабочей копии illumos-drm после 0011. SHA-256 48d4220a584ca1ff4957dd2fb5737a867260e580b9ebe5ee424f79a77e2c46e3. Заменяет прежнюю пробную дельту P0-A, не применяется поверх неё. В официальной серии кандидат отсутствует.
- Результат host-only на извлечённых функциях с подменёнными зависимостями. Исходный №45 нарушил 12/14 ожиданий в обоих режимах, опытная P0-A нарушила два дополнительных ожидания при искусственной подаче +1. TL01 выполнил 14/14 в каждом режиме. На фикстуре 46D4 ранний отказ предшествует вызовам консоли и LKPI. 183 ID из текущего списка сохранили порядок вызовов. Это фильтр заявленных свойств. Физическая идентичность, владение и FMA не подтверждены.
- Восстановлены пути и Git-индекс из метаданных. Для TL01 ожидаются 9/28 затронутых путей в A0/A1. Три исходника изменены относительно №45, guard и aliases сохранены. Полного строгого экспорта на этих байтах ещё нет. Новых CI, VM, build, install/load или аппаратных запусков нет. №45 остаётся DISCOVERY_ONLY, №44 остаётся исторической ошибкой, последний нативный RETRY-16 предшествует 0010/0011.
- Следующий разрешённый шаг в корне пакета TL01 — `python3 -I -B checks/verify.py`. Перенести кандидат в изолированную локальную копию после сверки, доработать P0 по NPE/FMA, раннему владению, GT/GEM и времени жизни ресурсов, затем согласовать входы пары. Ничего не отправлять в GitHub без отдельного GO.

---

## LIVE CHECKPOINT — MASTER SNAPSHOT supplement / source review 0011 · 2026-12-25T20:45:00Z

- **Current remote HEAD before this documentation commit:** 344918629f290d34568e307bdfcf3e35cdeb0990; tree `72b3cfafc53befaa209664f00c1e3d8fdbf2aa8c`. This is a documentation-only commit `[skip ci]` over code HEAD `b659cf561f85ed407162fbe4592a029c61b8e30c`, code tree `a57c1cdb0c3e11840825c2e28ea566301bcbc531`.
- Re-read and reconciled Run #43/#44/#45. #43 is strict INPUTS_ONLY for 0010 only; #44 historical FAIL (patch apply, private.d/pci.txt:6, step 5 rc=1); #45 SUCCESS is DISCOVERY_ONLY for candidate 0011 and not native qualification. No new builds, Actions, VM, replay or hardware operations were launched for this snapshot task.
- Independent static review confirms: (1) i915 primary probe errno can be overwritten by successful Bus Master/hardware cleanup; (2) positive `drv->probe()` values are accepted as DDI_SUCCESS; (3) current GT/GSC helper does not prove the prior late-suspend quiescence criterion; (4) duplicate claim can unwind DMA-capable resources before late quarantine; (5) `lkpi_pci_free()` destroys `lp_cmd_lock` twice; (6) quarantine module-hold failure logs but does not establish a driver-text hold.
- Run #45 harness: 6 unittest methods; nested 21 C scenarios/97 assertions, not additive. It does not execute full i915 probe/unwind, LKPI attach or free/destructor paths.
- Strict stage-pair remains DISCOVERY_ONLY in workflow. Code constants/tests still hold #43 A0/A1 tree/manifest pins; #45 discovered new values are not strict pins and are not to be adopted automatically, especially if 0011 changes.
- Agent-local worktree, unpublished changes and active process state remain UNKNOWN. No local cleanliness claim is made. P0 OPEN; Published HOLD; native/runtime/hardware NOT QUALIFIED.
- Full addendum: [0011 Independent P0 Review](gpu-n150/docs/GPU-RUN012-0011-INDEPENDENT-P0-REVIEW-ADDENDUM-2026-12-26-RU.md).

---

## LIVE CHECKPOINT — MASTER SNAPSHOT / Run #45 и P0-аудит · 2026-12-25T19:51:00Z

- **Verified code HEAD:** b659cf561f85ed407162fbe4592a029c61b8e30c; tree a57c1cdb0c3e11840825c2e28ea566301bcbc531. Code commit remains current. Last journal-only commit before this checkpoint: bc06193a63c84b99192ad590b92dbef335f11bfc; last code commit: b659cf56. The branch has no commits after b659cf56 as of this capture.
- **Last validated operation:** host Run #45 51823981691, attempt 1, job 160217200419, SUCCESS, **DISCOVERY_ONLY**. It applies/reverses candidate 0011 and exports A0/A1 trees; this is not strict INPUTS_ONLY and not native qualification.
- **Last accepted strict baseline remains Run #43** 51766052586, attempt 1, job 160032142998, INPUTS_ONLY PASS for 0010 only. Run #44 51823159695 / job 160214581665 is retained FAIL (step 5, patch check exit 1, private.d/pci.txt:6).
- **P0-A confirmed by static source analysis:** successful cleanup overwrites the original negative return in i915_driver_hw_probe() and i915_driver_probe(); positive probe values are accepted as success by LKPI attach. Duplicate claim can unwind resources before late quarantine.
- **P0-B unresolved:** helper GSC flush + wedge + wait_for_idle does not prove completion of i915_gem_suspend_late()/intel_gt_suspend_late() before Bus Master release. Previous teardown acceptance criterion has not been superseded.
- 0011 SHA-256: fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133. P0 remains OPEN. Runtime ABI, module load, hardware and Published remain HOLD.
- No local git worktree/status or external agent process state was available; these are UNKNOWN, not claimed clean. No source, patch, test, workflow, request or pin was changed by this documentation checkpoint.
- Full review: [GPU-RUN012 Master Snapshot](gpu-n150/docs/GPU-RUN012-MASTER-SNAPSHOT-2026-12-26-RU.md). Action identities/expiry: [ACTIONS snapshot](gpu-n150/docs/GPU-RUN012-ACTIONS-RECONCILIATION-2026-12-26.json).
- Next engineering gate after separate Owner authorization: preserve primary errno/cleanup errno separately and test actual probe/unwind flow; then settle GT late-suspend-before-MASTER-off safety criterion. No new build, CI, VM or hardware activity is authorized by this checkpoint.

---

## LIVE CHECKPOINT — OWNER RESUME DIRECTIVE · 2026-12-25T09:39:34.366Z

- **OWNER RESUME DIRECTIVE:** Project Owner cancelled the previous intention to transfer this project to another coding agent. The current Coding Agent remains the active executor and must continue the unfinished implementation on this existing branch and project. No handoff, new agent, or project restart is authorized.
- Authorized repository/branch: `Cadiocto/WhateverXe-MiniBook-X-N150` / `agent/oi-intel-n150-gpu`. Remote HEAD at the start of this continuation: `d4bca0d7234a562cd287ab21b5f9610ba04b850b`.
- The earlier 2026-12-25 “Owner stop / switching to new session/agent” checkpoint remains below unchanged as historical context. This new owner directive supersedes its transfer/stop interpretation.
- Accepted baselines remain accepted: RETRY-16 native qualification Run `51654331012` PASS; Run #37 host qualification `51681215008` PASS (61/61 existing host cases, 19/19 Bus Master standalone-model cases, 10/10 FMA candidate contract cases). Run #37 was INPUTS_ONLY; native build was NOT RUN in that run.
- Current engineering phase is implementation, beginning with LinuxKPI FMA/checked PCI config and continuing into in-wrapper PCI Bus Master ownership, i915 quiesce/release, and quarantine. These P0 items remain OPEN; hardware attach/probe remains BLOCKED.
- Pinned source references remain `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710` and `illumos/illumos-gate@c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`.
- At this checkpoint, this resume directive changes project governance/status only. No native build, DDI runtime, PCI write, DMA, GPU submission, or physical hardware operation is claimed.


## LIVE CHECKPOINT — Run #43 strict host/source-pair qualification PASS · 2026-12-25T09:55:32.923Z

- Run [#43 / 51766052586](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51766052586) **SUCCESS** on source commit `2dd089b33b26dc7dfc1f650e458d4f5b0a95ef60`. Strict `INPUTS_ONLY`; no OpenIndiana guest/native A0/A1 build was launched.
- Pinned illumos DRM checkout and illumos Gate DDI mapfile PASS. Production LinuxKPI FMA checked-config static suite **15/15 PASS**; standalone Bus Master owner regression **19/19 PASS**; QEMU/KVM host controls **6/6 PASS**; A0/A1 request/source contracts **29/29 PASS**; CTF flags validation **5/5 PASS**; partial collection **1/1**, linker capture **3/3**, Rust trace **2/2**, object dependency **9/9**, independent object inspector **4/4**, and seal **2/2** PASS.
- Production patch application and strict source-pair replay PASS. The stage script SHA-256 is `a049a4312e0cbbf0cde19c0882dc8dcf5295ada9029be9e1e9669ec3d8ccd54d`; A0 tree `16ccd96dff936c97b258690c33a2453c8400f9ed`; A1 final tree `bf86a620e7bdea3e45cdf5bca846d790825b8cd4`; manifests A0 1579 / `418ed1688597f4e917332959812ee4a21651f60347d1bc246c27b6b336f3550c`, A1 1594 / `bdb4636dcc2f90b67953d39f833671831dbee1761274257b0d7ed914923400d1`.
- Artifact [17840838308](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51766052586/artifacts/17840838308), SHA-256 `f3f1e7524bdf56c880ac5fc3a0ca078be4f100fbe9abd9516b401a0b162cee9c`. This is a host evidence package, not a native binary qualification.
- Historical host workflow failures #38–#42 remain recorded above; their isolated test-contract mismatches are corrected, and Run #43 is the first strict INPUTS_ONLY PASS with production patch 0010 and refreshed pins.
- Current phase: production LinuxKPI FMA/checked-config overlay is now host-qualified; **real in-wrapper Bus Master ownership and teardown quarantine remain P0 OPEN**. i915 hardware attach, ABI/runtime load, physical CHUWI and native OpenIndiana build remain NOT QUALIFIED.
- Next: add per-owned-device Bus Master state and a serialized, FMA-checked PCI_COMMAND API to the actual `lkpi_pdev`; route i915's unique master claim and its probe/remove unwind through checked result handling; retain devres/config/BAR/wrapper/module on quarantine.

---

## LIVE CHECKPOINT — Run #42 isolated remaining stale A0/manifest expectations · 2026-12-25T09:52:06.636Z

- Run [#42 / 51765866803](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765866803) passed pinned source preparation and all preceding host suites, then failed **1/29** A01 contract tests. The remaining assertion compared active A0 tree `16ccd96d...` with the old pre-0010 A0 tree `0cefb013...`; the same test still contained old A0/A1 manifest digests.
- The A1 final-tree assertion was already refreshed, so the exact next stale values are now updated: A0 tree `16ccd96dff936c97b258690c33a2453c8400f9ed`; A0 manifest `418ed1688597f4e917332959812ee4a21651f60347d1bc246c27b6b336f3550c` (1579 files); A1 manifest `bdb4636dcc2f90b67953d39f833671831dbee1761274257b0d7ed914923400d1` (1594 files).
- Production source and source-pair code are unchanged. Run #42 remains FAIL; corrected contract test is pending Run #43. No native build is claimed.
- Next: strict host pass, then implement Bus Master state inside the real LinuxKPI PCI wrapper.

---

## LIVE CHECKPOINT — Run #41 stale A1 tree assertion corrected · 2026-12-25T09:50:35.583Z

- Run [#41 / 51765716309](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765716309) reached the A01 contract suite after the production FMA and overlay pins were updated. The complete validation step passed through the pinned source-pair replay and all exports/reverse checks, but the A01 contract suite failed **1/29** on a single leftover expected final tree literal `49b829...` from the pre-0010 series. All other 28 A01 contract tests passed; the preceding FMA/static/host suites in the same step passed.
- This commit updates only that stale test literal to the discovered A1 tree `bf86a620e7bdea3e45cdf5bca846d790825b8cd4`. Production patch, A0/A1 pins, manifest hashes and source-pair script are unchanged.
- Run #41 is retained as FAIL, not re-labelled. The corrected test is pending strict host Run #42.
- Next: confirm strict host qualification success; then implement per-device Bus Master ownership in the real LinuxKPI PCI wrapper and checked quarantine-aware teardown.

---

## LIVE CHECKPOINT — FMA overlay A0/A1 tree and manifest pins discovered; strict replay restored · 2026-12-25T09:49:18.365Z

- Run [#40 / 51765474336](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765474336) completed the substantive host checks before failing its final receipt assertion. Pinned DRM checkout and Gate DDI mapfile passed; FMA contract tests **15/15 PASS**; Bus Master model **19/19 PASS**; QEMU/KVM controls **6/6 PASS**; A01 contracts **29/29 PASS**; CTF flags validation **5/5 PASS**; collection **1/1**, linker capture **3/3**, Rust trace **2/2**, object-dependency **9/9**, independent object-dependency inspection **4/4**, and seal **2/2** PASS.
- Source-pair replay applied all production overlays including 0010; exported A0 and A1; ran CTF argv smoke for all three targets as PASS_NON_NATIVE; checked each legacy A1 tree transition and completed reverse proof back to base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`. The final failure was only the receipt wrapper expecting 1580/1595 files. The checked patch modifies the existing `lkpi_pci.c`, so actual counts correctly remain 1579/1594. The replay itself did not report a patch/tree failure.
- Discovered exact source pins: A0 tree `16ccd96dff936c97b258690c33a2453c8400f9ed`; A1 final tree `bf86a620e7bdea3e45cdf5bca846d790825b8cd4`; A0 manifest SHA-256 `418ed1688597f4e917332959812ee4a21651f60347d1bc246c27b6b336f3550c` (1579 files); A1 manifest SHA-256 `bdb4636dcc2f90b67953d39f833671831dbee1761274257b0d7ed914923400d1` (1594 files).
- The staging script's pre-pin discovery SHA-256 was `6bec00270917eafe0c54fc9c585bfeac1e43def505afa341da6fe4e5bee39bae`; this commit updates its embedded tree/manifest pins and recalculates the new strict script hash `a049a4312e0cbbf0cde19c0882dc8dcf5295ada9029be9e1e9669ec3d8ccd54d`. The historic RETRY-16 request-template hash is retained separately and unchanged; it is not reused for the new source state.
- The one-time discovery mode is removed from the workflow. The next host run returns to strict `INPUTS_ONLY`, checks exact 0010 patch SHA, new tree and manifest pins, and the recomputed stage-pair script digest. No native guest was run; this is still host/source qualification only.
- P0 remains OPEN. Next after strict source-pair acceptance: implement the Bus Master ownership state in the real owned LinuxKPI wrapper and wire checked release/quarantine before i915 devres cleanup.

---

## LIVE CHECKPOINT — Run #39 isolated stale A0/A1 series contract assertions · 2026-12-25T09:47:23.983Z

- Run [#39 / 51765327059](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765327059) reached the A01 contract suite after the FMA test correction.
- **15/15 production FMA contract tests PASS**; pinned upstream patch application in the workflow step PASS; **6/6** QEMU/KVM host-control tests PASS. The A01 contract suite ran 29 tests: 27 PASS, 2 FAIL.
- Both failures were stale test expectations, not patch-application errors: the contract test still expected `common_patches=numbered[7:9]`, common patch names `0008/0009`, a 10-element patch/hash inventory, and 22 changed source paths. The actual production sequence now correctly has common overlays `0008/0009/0010`, 11 ordered patch/inventory inputs, and 23 A1 changed paths including the new checked LinuxKPI PCI source.
- Corrective change in this commit updates those exact contract expectations. Source patch 0010 and the staging implementation are unchanged.
- Host replay did not run because the A01 contract suite stops the workflow under `set -e`; no new tree/manifest receipt was produced. Run #39 is preserved as FAIL, not PASS; native build remains NOT RUN.
- Next: rerun the same host-only discovery workflow. It must pass the full contract set, then apply/reverse all production overlays and export A0/A1 to calculate new pinned trees/manifests.

---

## LIVE CHECKPOINT — Run #38 caught and isolated a host-test assertion defect · 2026-12-25T09:46:13.138Z

- Run [#38 / 51765128143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51765128143) failed in step `Validate YAML, exact native CTF command replay and host-only negative-control shim`.
- The pinned illumos-drm checkout and pinned illumos Gate mapfile checks both passed. The new production FMA contract suite ran 15 tests: **14 PASS, 1 ERROR**. The error was in test navigation only: it searched the patch text for the full `static void lkpi_pci_release()` declaration, which is not present in that unified-diff hunk, instead of anchoring on the exact `@@ -1242,8 +1345,9 @@` release hunk. No source compile or runtime test was reached; Bus Master tests and source-pair replay were skipped.
- Corrective test change in this commit: anchor the release-cleanup assertion on that exact diff hunk and require the added `lkpi_pci_fm_fini(lp)` call there. The production patch bytes and source-pair logic are unchanged by this correction.
- This is a preserved historical FAIL, not a qualification PASS. The corrected test is pending the next host Run #39.
- Next: verify all FMA tests pass, then let the same run proceed through the 19-case Bus Master model and discovery replay to obtain the updated A0/A1 tree and manifest hashes. Native A0/A1 remains untriggered.

---

## LIVE CHECKPOINT — FMA checked-config patch promoted to production overlay · 2026-12-25T09:45:15.910Z

- Source implementation commit: `27c87b2e18876487a6749d4361da02835cbe1535`.
- Promoted production patch: `gpu-n150/patches/0010-linuxkpi-ddi-fma-checked-pci-config.patch`; SHA-256 `6c9afa901b24463aa999b635d28f9290343bf97143eb9216641c6eca75496df9`. The review copy remains untouched as historical provenance.
- The production source-pair stage now includes 0010 as a common overlay after 0008/0009, on both A0 and A1. The host workflow was changed for a one-time `DISCOVERY_ONLY` replay to derive the new source trees and manifests; strict tree/hash pins will be restored immediately after the run. The old RETRY-16 request/template was not rewritten.
- Pinned DDI conclusions used by the implementation: `ddi_fm_init()` is a `void` function with an in/out capability mask; the child ACCCHK mask is checked; `pci_config_setup()` selects `DDI_FLAGERR_ACC` from the device capability; every central config read/write checks `ddi_check_acc_handle()` and latches a sticky fault. Owned wrapper FMA init/fini is confined to the DDI attach/detach lifecycle; foreign wrappers only observe existing FMA capability. Destructor asserts no owned FMA handle remains.
- Host regression source now targets the production patch and adds checks for the void/out-mask contract, parent capability gate, sticky fault, and exactly-once cleanup paths. These new tests are **pending Run #38**, not yet PASS.
- Host workflow Run #38 / `51765128143` is IN_PROGRESS on the source commit above. It is intentionally host-only, uses `DISCOVERY_ONLY`, and does not launch an OpenIndiana guest. No native build or runtime qualification is claimed.
- Accepted baselines are unchanged: RETRY-16 native Run `51654331012` PASS; previous Run #37 host Run `51681215008` PASS (61/61 suite, 19/19 Bus Master model, 10/10 old FMA review contract tests). The prior Run #37 does not validate production patch 0010 or the new tests.
- P0 remains OPEN: real LinuxKPI PCI_COMMAND ownership integration, checked MASTER release and quarantine lifetime, i915 quiesce/error propagation before devres release, native qualification of the new source pair, ABI/runtime load/attach, and hardware CHUWI qualification.
- Next action: inspect Run #38 jobs/logs/artifact; use its discovered A0/A1 tree/manifests and stage-pair SHA to pin strict replay, run a strict host qualification, then implement Bus Master state inside the real owned LinuxKPI wrapper.

---

## LIVE CHECKPOINT — Owner stop / independent source audit of FMA + Bus Master teardown · 2026-12-25

- Project Owner explicitly stopped the current work and requested journal publication before switching to a new session/agent. No new coding-agent handoff or implementation commit was created by this review.
- Authorized branch remains `agent/oi-intel-n150-gpu`; upstream source remains read-only at `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`; illumos-gate pin remains `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`.
- Revalidated review evidence package: all 12 manifest-listed files match their SHA-256 digests; standalone Bus Master model tests **19/19 PASS**; FMA/config patch static contract tests **10/10 PASS**. These are host/static/model results only, not native OpenIndiana build or DDI runtime qualification.
- Independently reread review patch `gpu-n150/patches/review/0010-linuxkpi-ddi-fma-checked-pci-config.patch` against pinned LinuxKPI and DDI sources. Correction to an initial review note: the extended-config all-ones branch already resets `cfg_size` to `LKPI_PCI_CFG_SIZE` (256 bytes); the earlier suspicion that it remained 4096 bytes was a misread and is withdrawn. No source change was made for that false alarm.
- Confirmed the FMA candidate is still review-only: owned wrapper negotiates ACCCHK before `pci_config_setup()`, central config accessors perform FLAGERR checks and latch `lp_cfg_fault`, and the two direct config reads in `lkpi_pci_new()` are routed through checked accessors. The patch has not been native-compiled or integrated into A1.
- Pinned i915 source audit: `i915_driver_remove()` unregisters, synchronizes RCU, calls `i915_gem_suspend()`, removes GVT/display/IRQ/HPD state, calls `i915_gem_driver_remove()`, then `i915_driver_hw_remove()`. The GEM remove path calls `i915_gem_suspend_late()` and `intel_gt_driver_remove()`; GT suspend logic waits for idle and wedges/retires requests on timeout. This source sequence is relevant but does NOT itself prove a safe Bus Master release, nor does it provide the required error propagation for the existing Linux void `pci_clear_master()/pci_disable_device()` APIs.
- The P0 acceptance requirement remains: stop submissions and prove GT/DMA quiescence; checked Bus Master clear plus readback; on any config/FMA/ownership uncertainty, keep device resources, wrapper and module lifetime pinned in quarantine; only then allow BAR/DMA/devres/config teardown. The pure-C ownership model is not yet wired to LinuxKPI.
- No native build, driver load, PCI config write, BAR/MMIO, DMA, GPU submission, attach/detach or physical CHUWI operation was performed during this review. Hardware attach/probe remains **BLOCKED**.
- Detailed review note: `gpu-n150/docs/GPU-RUN012-OWNER-STOP-SOURCE-AUDIT-2026-12-25-RU.md`.
- Next-session entry point: read this checkpoint and the linked source-audit note first; continue the same project/branch and close integration gaps without weakening VT-d, DMA, PCI ownership, or quarantine invariants.

---

## LIVE CHECKPOINT — Run #37 strict host PASS: FMA patch apply + Bus Master model + A0/A1 source replay · 2026-12-25

- Run [#37 / 51681215008](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51681215008) SUCCESS on `6dbab31ffb7f380c6b4417b53022aca77670c4b2`; strict INPUTS_ONLY, no VM/native build.
- FMA review patch: 10/10 static tests PASS; pinned-upstream `git apply --check` PASS; patch SHA-256 `6c9afa901b24463aa999b635d28f9290343bf97143eb9216641c6eca75496df9`.
- Bus Master standalone model: 19/19 GCC C99/UBSan PASS. All existing strict host groups: 61/61 PASS. Canonical 14 C/H mirror guard passed after relocating model files to `gpu-n150/p0/`.
- A0 tree/manifest 1579 / `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 tree/manifest 1594 / `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; reverse proof PASS to `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`; `INPUTS_ONLY SOURCE-PAIR RECEIPT PASS`.
- Artifact [17807122359](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51681215008/artifacts/17807122359), 154,592 bytes, SHA-256 `a8b9a1b3dc7f6844dce9812c7e36688f560a2869f4b666e92e443be42d5d530b`; local ZIP digest/size recomputed and match GitHub; 15 files. `INPUTS.json` says `native=NOT RUN`.
- Run #35 static harness failure and Run #36 C/H path guard failure are retained in history; both corrections are verified by Run #37.
- Full Run #37 report: [GPU-RUN012-RUN37-HOST-PASS-FMA-PATCH-APPLY-BUSMASTER-MODEL-2026-12-25-RU.md](gpu-n150/docs/GPU-RUN012-RUN37-HOST-PASS-FMA-PATCH-APPLY-BUSMASTER-MODEL-2026-12-25-RU.md).
- P0 remain OPEN: model not wired into LinuxKPI; FMA patch not native-compiled; i915 quiesce/release/error propagation and permanent quarantine lifetime not implemented. Hardware attach remains blocked.

---

## LIVE CHECKPOINT — Run #36 STOP C/H mirrors; isolated model relocation queued for Run #37 · 2026-12-25

- Run #36 [51680577609](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51680577609) failed closed at `STOP C/H mirrors`. Before stop: FMA review contract tests 10/10 PASS, pinned upstream `git apply --check` PASS, existing nine host test groups 61/61 PASS, A0 CTF/source preflight PASS_NON_NATIVE.
- Cause: standalone Bus Master `.c/.h` files were under `gpu-n150/memory/`, where strict source-pair replay requires exactly 14 canonical A1 C/H mirrors. This was an incorrect candidate directory, not an upstream source mismatch.
- Correction: relocate unchanged model blobs to `gpu-n150/p0/adln_busmaster_owner.c/.h`; update runner to compile from `p0/`; strict host workflow now runs model 19-case UBSan test before stage-pair replay. A1 source staging and upstream remain unchanged.
- Run #37 pending. Expect 10/10 FMA tests, pinned `git apply --check`, 19/19 Bus Master tests, then complete 14-mirror A0/A1/reverse gate. P0 remains OPEN; no native build or hardware attach.

---

## LIVE CHECKPOINT — Run #35 test-selector FAIL retained; Run #36 trigger enabled · 2026-12-25

- Failed host run: [51680180794](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51680180794), source commit `6b9ce1dc478fbe379c946df38fb7b67e837d2ca7`. Failure occurred in step 5 before `git apply --check` and source-pair replay.
- Eight of ten FMA review static tests passed. Two failed because tests searched for function labels omitted from the compact diff hunks. Test selectors were corrected in commit `397ff0b5f065125c3547d506141e7759b5c65956` using actual call strings and hunk content; source patch unchanged.
- The host workflow path filter now includes `gpu-n150/tests/**`, so future test-only corrections actually trigger strict host qualification. The next push is expected to start Run #36.
- Detailed historical record: [Run #35 test harness report](gpu-n150/docs/GPU-RUN012-LKPI-FMA-REVIEW-RUN35-TEST-HARNESS-FAIL-2026-12-25-RU.md). FMA/config and Bus Master teardown P0 remain OPEN; no native compile or physical attach/probe.

---

## LIVE CHECKPOINT — Run #35 test-selector FAIL recorded; host test selectors corrected · 2026-12-25

- Failed host run: [51680180794](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51680180794), source commit `6b9ce1dc478fbe379c946df38fb7b67e837d2ca7`. Failure occurred in step 5 before `git apply --check` and source-pair replay.
- Eight of ten new FMA/config static tests passed. Two failed because tests looked for function names not included in the unified-diff context; test selectors now use actual added call sites / ID mismatch hunk. Source review patch itself was unchanged.
- Historical Run #35 FAIL retained in [Run #35 report](gpu-n150/docs/GPU-RUN012-LKPI-FMA-REVIEW-RUN35-TEST-HARNESS-FAIL-2026-12-25-RU.md). Run #36 will validate corrected tests and pinned upstream `git apply --check`.
- FMA/config and Bus Master teardown P0 remain OPEN; no native compile or physical attach/probe. 

---

## LIVE CHECKPOINT — LinuxKPI FMA/checked-config review patch staged; host runner pending · 2026-12-25

- Parent HEAD: `faa84bd72d8018a50d30e195488e7ad0a75a8a3e`; upstream remains read-only at `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`.
- Review candidate: `gpu-n150/patches/review/0010-linuxkpi-ddi-fma-checked-pci-config.patch`, targets source blob `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`; not in A1 production patch sequence.
- Candidate adds owned-device FMA ACCCHK initialization before `pci_config_setup()`, checked FLAGERR read/write accessors with sticky error latch, replaces two direct config reads, and explicit FMA cleanup in attach/detach paths.
- Added 10 static contract tests and strict host workflow steps for test execution plus `git apply --check` against the pinned DRM checkout. Run #35 result pending; this checkpoint is NOT a P0 pass.
- Remaining integration work: Bus Master model wiring/serialization; checked claim/release and i915 quiesce-before-free; teardown quarantine of devres/BAR/DMA/config/wrapper/module lifetime; native OpenIndiana ABI/build. Hardware attach remains blocked.

---

## LIVE CHECKPOINT — Bus Master model implementation commit and reproducible host test result · 2026-12-25

- **Implementation commit:** `9367494e4549e96ff8ba30ed1ad769552b232a43` (parent `c11ff531fc804375148e83213937703214c63102`). Files are committed on `agent/oi-intel-n150-gpu`; upstream `isoriano1968/illumos-drm` remains unchanged.
- **Reproduction:** from repository root run `gpu-n150/tests/run-adln-busmaster-owner-tests.sh`. Exact compiler flags: `-std=c99 -Wall -Wextra -Werror -pedantic -fsanitize=undefined`. Output: `adln_busmaster_owner: 19/19 PASS`.
- **File SHA-256:** `gpu-n150/memory/adln_busmaster_owner.c` = `cb0b67705ea232f84ae3cc07320020e209c7701b7268f6e8b3f19988072efbc6`; `.h` = `038b697534071b8b4bf8da878330cab5bd6213179bea8f5152e7e20164d84dc6`; test = `5dc7fa33720ee629c6985a1f8428e9ea1431fd057c2ff462b4678f7f714c93b5`; runner = `1c1b0399cec8895f91d4a243ccd183bc84f4dbc19cfe17f170ea6655c717451a`.
- **Coverage:** successful claim/release and preservation of non-MASTER bits; firmware/pre-existing MASTER not adopted or cleared; foreign wrapper rejected without I/O; read/write/access-check/readback errors in claim and release; MASTER and non-MASTER readback mismatch; idempotence; permanent quarantine; already-cleared MASTER during release.
- **Boundary:** isolated pure-C ownership primitive only. It is not in A1 `tus.txt`, not wired to LinuxKPI/i915, not a native OpenIndiana build, and does not close PCI/FMA/lifetime P0. Next source change: DDI FMA initialization and central FLAGERR config-access contract; replace the two direct reads at `lkpi_pci_new()` lines 1003 and 1009; add per-instance config-fault latch and then integrate checked claim/release with i915 teardown/quarantine.

---

## LIVE CHECKPOINT — P0 Bus Master ownership model implemented; host fault injection PASS · 2026-12-25

- Parent HEAD: `c11ff531fc804375148e83213937703214c63102`; branch: `agent/oi-intel-n150-gpu`.
- Added target-independent model `gpu-n150/memory/adln_busmaster_owner.c/.h`, host regression `gpu-n150/tests/adln_busmaster_owner_test.c`, and runner `gpu-n150/tests/run-adln-busmaster-owner-tests.sh`.
- Semantics: explicit five-state ownership, pre-existing MASTER not claimed or cleared, foreign wrapper prohibited, checked read/write/access-check/readback, preserve all non-MASTER command bits, terminal quarantine on uncertain transaction, idempotent successful claim/release.
- Host validation: GCC C99, `-Wall -Wextra -Werror -pedantic -fsanitize=undefined`; **19/19 PASS**. This is the pure model only; LinuxKPI/FMA/i915 integration and native kernel build remain OPEN.
- Candidate SHA-256: C `cb0b67705ea232f84ae3cc07320020e209c7701b7268f6e8b3f19988072efbc6`; H `038b697534071b8b4bf8da878330cab5bd6213179bea8f5152e7e20164d84dc6`; test `5dc7fa33720ee629c6985a1f8428e9ea1431fd057c2ff462b4678f7f714c93b5`; runner `1c1b0399cec8895f91d4a243ccd183bc84f4dbc19cfe17f170ea6655c717451a`.
- Full model report: [GPU-RUN012-BUSMASTER-OWNER-MODEL-FAULT-INJECTION-2026-12-25-RU.md](gpu-n150/docs/GPU-RUN012-BUSMASTER-OWNER-MODEL-FAULT-INJECTION-2026-12-25-RU.md).
- P0 not yet closed: next is LinuxKPI FMA + FLAGERR integration, checked config path/two direct-read removal, i915 quiesce-before-release, and quarantine gating of devres/BAR/config/wrapper/module lifetime. No hardware access.

---

## PROJECT OWNER — COMPLETE RETRY-16 / RUN #33–#34 TECHNICAL REPORT · 2026-12-25

- Full report: [GPU-RUN012-RETRY16-FULL-OWNER-REPORT-2026-12-25-RU.md](gpu-n150/docs/GPU-RUN012-RETRY16-FULL-OWNER-REPORT-2026-12-25-RU.md)
- Accepted native baseline: Run #16 `51654331012` SUCCESS; A0 → independent A0 gate → A1; six modules each generation; 12/12 ELF inspections; unresolved symbols 0; guest exit 0. Evidence ZIP `17798652918` SHA-256 `bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc`; outputs ZIP `17797773771` SHA-256 `918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0`.
- Run #33 `51654331001`: host-only anonymous Gate blob REST endpoint HTTP 403 / curl 22. Server reason cannot be proven from missing response headers/body.
- Run #34 `51674321672`: SUCCESS; immutable Gate Git object retrieval, commit/tree/blob and file SHA verified; 61/61 host tests; artifact `17803872664`, SHA-256 `55e7fad8ab71666c4d3ba5cc46e90494bf9dfb92e50a7fcd977bddfc92e88a21`.
- Explicit non-claims: driver load/probe, runtime ABI, GPU passthrough, display, 2D/3D, Mesa, VA-API, installer and CHUWI physical tests remain NOT TESTED / UNVERIFIED.
- Remaining P0: PCI Bus Master ownership/readback; DDI FMA ACCCHK + FLAGERR; sticky checked PCI config access; two direct config-access bypasses in `lkpi_pci_new()`; probe/detach/devres/BAR/DMA/wrapper/module quarantine; i915 quiesce/release placement before GEM/engine frees; runtime ABI and subsequent DMA/IOMMU/GT lifetimes.
- Next: target-independent fault-injected Bus Master model, then LinuxKPI FMA/config integration and i915 teardown/quarantine. Hardware attach remains blocked.

---

## LIVE CHECKPOINT — Run #34 strict host PASS; Run #33 Gate HTTP 403 workaround verified · 2026-12-24T22:00:30Z

- **Branch / Run #34:** `agent/oi-intel-n150-gpu`; host run [51674321672](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51674321672), SUCCESS on source HEAD `a50f4b7d97a381174587921d5cf46f8a5caad247`. Strict `INPUTS_ONLY`, no VM/native guest launched by this run.
- **Gate DDI retrieval:** Git protocol v2 fetch succeeded for exact illumos-gate commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`; tree verified as `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`; path `usr/src/uts/common/mapfiles/ddi.mapfile` resolved to blob `532cb24737bdb839db000d7c969592e23f6b52dd`; extracted original file SHA-256 verified as `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. This confirms the Git-object replacement works in the actual Actions runner.
- **Run #33 closure:** the old anonymous REST endpoint failed HTTP 403. Its log did not record response body or rate-limit headers, so exact server reason remains unknown. The workflow now avoids this endpoint entirely; Run #34 verified immutable Git fetch + commit/tree/blob identity + file content hash. No substitute/stub introduced.
- **Regression / host tests:** `test_discovery_fetches_exact_gate_ddi_blob_from_pinned_git_object` passed. Nine test groups total **61/61 PASS**: host controls 6, A01 contracts 29, CTF validator 5, partial collection 1, linker-map 3, Rust trace 2, object/dep pairs 9, independent inspector 4, seal 2.
- **Strict source-pair replay:** `INPUTS_ONLY`, native `NOT RUN`; 10 exact tree OIDs, 22 changed paths, reverse proof to pristine base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21` PASS. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`. A0 manifest 1,579 / SHA `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 manifest 1,594 / SHA `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **CTF smoke:** drm_core/linuxkpi/drm_helpers all `PASS_NON_NATIVE`; positive/negative controls passed. Host GCC probes do not count as native build. No driver load or physical access performed.
- **Run #34 artifact:** [17803872664](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51674321672/artifacts/17803872664), 154,595 B, outer SHA-256 `55e7fad8ab71666c4d3ba5cc46e90494bf9dfb92e50a7fcd977bddfc92e88a21`, matches GitHub and local download. ZIP contains 15 files; A0/A1 source manifests independently re-counted/rehashed and exact pins match.
- **Next engineering phase:** start PCI Bus Master ownership and DDI FMA P0 source implementation and fault-injection tests on the authorized branch. No physical attach/probe until safe claim/release, read/write/readback, FMA ACCCHK/FLAGERR, direct-access audit and teardown quarantine are independently accepted. Runtime ABI remains UNVERIFIED; KMS/2D/3D/VA-API and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — Run #33 HTTP 403 isolated; host Gate DDI retrieval moved to pinned Git object · 2026-12-24T21:58:36Z

- **Branch parent:** `7d67562ce220f44892cedc8c705021560fa94d2e`. RETRY-16 native Run #16 remains SUCCESS and its immutable request/evidence are unchanged.
- **Run #33:** [51654331001](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331001), FAILURE at host workflow step 4, `Prepare the exact pinned Gate DDI mapfile`. Step 3 pinned DRM checkout passed; host validation/source-pair tests were skipped. Native Run #16 is independent and remains PASS.
- **Observed request:** log records an anonymous `curl -fsSL` request to `https://api.github.com/repos/illumos/illumos-gate/git/blobs/532cb24737bdb839db000d7c969592e23f6b52dd`; curl exit 22 / HTTP 403. The prior `git/commits/{gate_commit}` request succeeded. The failed curl captured neither HTTP headers nor response body; rate-limit headers/permissions are therefore UNKNOWN, not attributed to a specific GitHub policy. The workflow token permission is `contents: read` for the calling repository; the curl did not send an Authorization header to the external illumos repository.
- **Correction committed:** removed the cross-repository REST blob fetch, raw endpoint, JSON/base64 decode. The step now initializes a partial Git checkout, fetches the exact immutable illumos-gate commit via Git protocol v2 with `--depth=1 --filter=blob:none`, checks commit SHA, tree SHA and path blob SHA, then streams the original blob from that commit with `git show`; the final mapfile content SHA-256 remains mandatory. Expected values are commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, blob `532cb24737bdb839db000d7c969592e23f6b52dd`, file SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`.
- **Regression:** replaced the previous REST-blob test with `test_discovery_fetches_exact_gate_ddi_blob_from_pinned_git_object`; it checks exact commit/tree/blob pins, partial Git fetch, tree/blob verification, Git object extraction and content SHA, and rejects API/raw/base64 fallbacks. This is source/test change only; real Gate Git retrieval will be qualified by the automatically triggered strict host run.
- **Next:** inspect strict host Run #34. Only after its successful fetch, host tests, source replay, reverse proof, artifact SHA and A0/A1 manifests pass will the Run #33 retrieval issue be considered resolved. No native workflow is triggered by this host-only change.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN; no physical attach/probe. RETRY-16 does not change runtime ABI/hardware status.

---

## LIVE CHECKPOINT — RETRY-16 native A0/A1 compile+link acceptance PASS; runtime remains blocked · 2026-12-24T21:56:11Z

- **Authorized branch / tested source HEAD:** `agent/oi-intel-n150-gpu` / `4b744524663df3d6158b2b886872a5ccf244623b`. This is the exact immutable RETRY-16 request commit and the source revision tested by Run #16. The present publication commit advances the branch only to add this journal/report; it does not rewrite the request.
- **Immutable request:** RETRY-16 / attempt 17, commit `4b744524663df3d6158b2b886872a5ccf244623b`, parent/approved_head `da570f7be38b7c0eda4e7544109abcbe0318524a`, one changed path `gpu-n150/ci/requests/run012-a01-retry-16.json`. Request and Owner authorization validation passed.
- **Native OpenIndiana result:** [Actions Run #16 / 51654331012](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012), SUCCESS, attempt 1, 2026-12-24T19:37:52Z–20:21:55Z. Job `native-a01`; steps 1–14 all completed SUCCESS. Guest reported `guest-a01-complete`, exit 0. A0 native build PASS; independent in-guest A0 acceptance PASS; only then A1 native build PASS; final KVM-only verification PASS; independent host inspection PASS; final evidence seal PASS.
- **A0/A1 ordering:** guest timeline `A0-build-complete 20:17:46Z` → `A0-independent-gate 20:17:46Z` → `A1-build-start 20:17:48Z` → `A1-build-complete 20:20:10Z` → ADL headless/display checks return 0 → `guest-a01-complete 20:20:24Z`. No A1 started before independent A0 acceptance.
- **KVM:** `/dev/kvm`, API v12, QEMU 8.2.2; KVM preflight PASS, QMP KVM PASS, actual VM launch count 1, accelerator `KVM ONLY`, `TCG NOT USED`. This was a real KVM-accelerated OpenIndiana guest build, not a CHUWI GPU passthrough test.
- **Independent A0 gate:** `A0-independent-acceptance.json` result PASS, failures empty; source export, linker argv/maps, ELF/CTF, object/depfile inventory and Rust source-archive link trace all PASS against pinned Gate `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` / tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
- **Six KMOD/ELF outputs per generation:** `drm_core`, `linuxkpi`, `drm_helpers`, `drm_kms`, `headless`, `display`; all six A0 and all six A1 inspector records PASS. AMD64, KMOD metadata, NEEDED dependencies, _init/_info/_fini entries, instructions, strong imports and relocation validation passed. Unresolved symbols 0 for every module. `drm_core` has the expected `.SUNW_ctf` section in both A0 and A1; other modules are reported without that section. Aggregate static review PASS.
- **Native object/dependency evidence:** A0 536 objects + 536 depfiles / 536 valid pairs; A1 550 + 550 / 550 valid pairs. No empty, orphan, duplicate, missing, symlink or invalid entries. A0 headless 158 objects, display 292; A1 headless 165, display 299.
- **Linker maps:** six invocations/maps for A0 and six for A1. Both sets account for every expected linked object: drm_core 1, linuxkpi 41, drm_helpers 3, drm_kms 41, headless 158/165, display 292/299; no missing, extra, duplicate, untracked or unresolved object entries.
- **Pinned source manifests:** A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 entries, manifest SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`, 1,594 entries, manifest SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`. Both source manifests independently re-counted/re-hashed from the outputs ZIP.
- **Native module hashes:** A0 headless `772e8cb1993be8cc6faa00aa37e90be6c77d875c553195b85e5e1877acd78de4`; A0 display `d02c7561dfc32cc17579f56bc2ef8bbadd5ba170cbef87e5dd3390aae4839e07`; A1 headless `f95b5dadbd09acf344466c37e26ea3e66613496d223bbf5e91f7c48861a83067`; A1 display `7080a90cea3ee3c1b1445de8a1876ac2ac07746d715a021011fda04b2ef05dc8`. Other six-generation module hashes and ELF metadata are tabulated in the dated report.
- **Artifacts / outer integrity:** evidence artifact [17798652918](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012/artifacts/17798652918), 7,894,598 B, SHA-256 `bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc`; outputs artifact [17797773771](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012/artifacts/17797773771), 210,952,943 B, SHA-256 `918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0`. Both outer SHA-256 values match GitHub's published digest and were recomputed from downloaded ZIPs. Internal manifests: evidence 327/327 PASS; outputs 2,383/2,383 PASS.
- **Final seal / exact limitations:** seal `result=PASS`, `acceptance=PASS`, prepare/vm/KVM/inspection success, collection exit 0, guest exit 0. It explicitly states GPU hardware NOT PASSTHROUGH / NOT TESTED; driver load NOT AUTHORIZED / NOT RUN; probe/attach NOT AUTHORIZED / NOT RUN; runtime ABI UNVERIFIED; display NOT TESTED; Mesa/VA-API NOT TESTED. Therefore this is native compile/link acceptance only, not a working/runtime-qualified GPU driver.
- **Host Run #33 (separate failure):** [51654331001](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331001) failed at the Gate DDI blob retrieval step. The log shows anonymous `curl -fsSL` to `https://api.github.com/repos/illumos/illumos-gate/git/blobs/532cb24737bdb839db000d7c969592e23f6b52dd` returned HTTP 403; the previous commit metadata endpoint succeeded. The log did not record response body or HTTP headers, so it does not establish whether the rejection was rate limit, secondary abuse policy or permission policy. The native Run #16 used its independent pinned Gate preparation and completed PASS; Run #33 does not invalidate it. The REST fetch will be replaced by pinned Git-object retrieval with commit/tree/blob SHA and final file SHA-256 checks; no stub/substitute.
- **Historical failures remain:** RETRY-13 prepare failed because Python `-I` could not import sibling CTF validator; RETRY-14 prepare failed to pass DDI_MAPFILE to child environment; RETRY-15 failed because native runner lacked `/usr/gnu/bin/ln`. Host Runs #28/#29/#33 failed separately at external Gate DDI mapfile acquisition (HTTP 403 / corrupted base64 / HTTP 403). These entries are retained below as historical checkpoints, not rewritten as passes.
- **Open P0 / next stage:** PCI Bus Master ownership/claim/release/foreign MASTER preservation/readback and DDI FMA ACCCHK/FLAGERR/config-access checking/teardown quarantine remain OPEN; runtime ABI/private layout also UNVERIFIED. Next work is a dedicated fault-injected PCI/FMA ownership patch with host regression suite and native OpenIndiana compile/ABI verification. No physical attach/probe until those P0 are closed. After P0: safe load/attach/detach, DMA/IOMMU, GGTT/PPGTT, GEM/BO, submission/fences/retirement, IRQ/reset/recovery/quarantine, then KMS, hardware 2D, Mesa/OpenGL 3D, VA-API, installer/rollback and finally physical CHUWI qualification.

---

## LIVE CHECKPOINT — strict host Run #32 PASS; RETRY-15 native prepare FAIL isolated; RETRY-16 ready · 2026-12-24T19:36:55Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `17615674091de7aa4678f36ac7e296b9d8fcb3da`. No native guest job is active at this checkpoint.
- **Strict host Run #32:** [51653890422](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653890422), SUCCESS. Native workflow GNU `ln` regression passed; host workflow Gate Git Blob retrieval and source-pair gates passed.
- **Tests:** **61/61 PASS** across nine invocations: host controls 6, A01 contracts 29, CTF target tests 5, partial collection 1, linker-map 3, Rust trace 2, object/dep pairs 9, independent inspector 4, seal 2.
- **Strict source-pair:** `INPUTS_ONLY`, native `NOT RUN`; 10 tree OIDs, 22 changed paths and reverse proof to pristine base all PASS. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; A0 1,579 / SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 1,594 / SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **CTF host preflight:** drm_core 2,928 B object/151 B depfile; linuxkpi 1,000 B/327 B; drm_helpers 1,000 B/328 B. All PASS_NON_NATIVE with exact generator/argv positive/negative controls. These are not OpenIndiana native objects or KMOD acceptance.
- **Gate DDI map input:** immutable Gate commit/tree checks, blob SHA `532cb24737bdb839db000d7c969592e23f6b52dd`, base64 decode and file SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b` all passed in Run #32. `prepare_a01.py` child environment test confirms DDI_MAPFILE propagation.
- **Run #32 artifact:** `17795626786`, 154,584 B, outer SHA-256 `cc24838378ce7391e3999697e3951b5330bab76591928f74661a7fa65f2df019` matches GitHub and local download. 15 files. A0/A1 manifests independently re-counted/rehashed from extracted archive and match receipt exactly.
- **Immutable RETRY-15 / native Run #15:** request `55fa32e3609e420fa513c6f2475f998ea4b84aca`; [Run 51653126549](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549) FAILED step 8 after exact request authorization, host controls, QEMU and KVM preflight. Stage-pair passed isolated import and DDI_MAPFILE, applied both common overlays, then stopped because native runner lacked `/usr/gnu/bin/ln`. VM/A0/A1 guest build, post-VM KVM, inspection and seal skipped. Artifact `17795264303`, 15,618 B, SHA-256 `119231421a4799d710794e5dca57f569e97466a3832601e00a868ef7a62f6f51`, 27/27 inner checksums verified.
- **Fix:** native workflow now provisions `/usr/gnu/bin/ln` before `prepare_a01.py` and verifies it executable. The host test `test_native_runner_installs_gnu_ln_before_prepare_a01` asserts order and command wiring; Run #32 passed it.
- **RETRY-16 / attempt 17:** contract/template ready for `gpu-n150/ci/requests/run012-a01-retry-16.json`, ID `RUN012-A01-OWNER-GO-RETRY-16`, attempt 17. Exact pins and three Owner authorization identifiers retained. Immutable request not yet created; next request commit will add only that JSON with approved_head equal to the exact parent after this journal checkpoint.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback remain unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — native RETRY-15 failed before VM; GNU ln compatibility fix staged for RETRY-16 · 2026-12-24T19:34:32Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `55fa32e3609e420fa513c6f2475f998ea4b84aca`. Remote verification found no active native job. RETRY-15 request is immutable and will not be edited.
- **Native RETRY-15 / Run #15:** request commit `55fa32e3609e420fa513c6f2475f998ea4b84aca`; [Run 51653126549](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549) ended FAILURE at step 8 (`Verify request, pinned sources, full A0/A1 trees and VM inputs`). Steps 1–7 passed: exact request/parent and all Owner authorization checks, native control tests, QEMU install, KVM API/preflight and fail-closed TCG guard.
- **Exact failure:** pinned `gen-flags.sh` stopped with `STOP host-only runner prerequisite missing: /usr/gnu/bin/ln must point to a usable ln`. Step 8 had already verified source checkouts and Cargo lock/vendor inputs, passed the isolated Python import and the injected `DDI_MAPFILE` path; source replay applied both common CTF overlays and reported A0 common tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`. CTF generator then required `/usr/gnu/bin/ln`, which exists in strict host workflow but native workflow had not provisioned. A1 export, VM step 9, A0/A1 native build, post-VM KVM, independent inspection and seal were skipped. This is a runner preparation failure, not a native compiler result.
- **Native evidence:** artifact `17795264303`, 15,618 B, outer SHA-256 `119231421a4799d710794e5dca57f569e97466a3832601e00a868ef7a62f6f51`, downloaded and verified; all 27 inner checksum entries pass. Status: `FAIL_OR_INCOMPLETE`, prepare failure, VM skipped, acceptance NOT RUN, no driver load/attach.
- **Fix:** native workflow step 8 now creates `/usr/gnu/bin`, symlinks it to the runner's resolved `ln`, and verifies executable availability immediately before `prepare_a01.py`. This mirrors the strict host workflow's runner-local compatibility setup and does not change pinned upstream source or disable any check. New regression `test_native_runner_installs_gnu_ln_before_prepare_a01` asserts exact ordering and symlink verification.
- **Next request:** contract/template advance to RETRY-16 / attempt 17 / `gpu-n150/ci/requests/run012-a01-retry-16.json`, with unchanged strict source pins, stage_pair SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca` and all existing Owner authorization IDs. Immutable RETRY-16 request is not yet created.
- **Next gate:** commit the prepared workflow/test/contract/template change, run strict host-only qualification (60 prior host tests plus the new native workflow guard test; actual count from logs decides), verify artifact/checksums/manifests, then create an exact-parent one-file RETRY-16 request and launch exactly one native A0/A1 run.
- **Latest strict host baseline:** Run #30 [51652824234](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652824234) SUCCESS, 60/60 tests; A0/A1 trees and manifests pinned; 3 CTF host targets PASS_NON_NATIVE; exact reverse PASS. Artifact `17795436729`, 154,558 B, SHA-256 `43d06096a11812ef8a7bb661a7de970adf558dc21fb243e4dbb2f42958057243` verified.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback are unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — strict host Run #30 SUCCESS; RETRY-15 / attempt 16 ready · 2026-12-24T19:29:01Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `5a8249650367001addd2ce0f42adf1609d2cf714`. No native guest job is active at this checkpoint.
- **Strict host Run #30:** [51652824234](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652824234), SUCCESS, exact HEAD `5a8249650367001addd2ce0f42adf1609d2cf714`. Pinned Gate DDI mapfile Git Blob API retrieval passed: pinned Gate commit/tree, Git blob SHA `532cb24737bdb839db000d7c969592e23f6b52dd`, base64 decode and resulting SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b` all verified. New `stage_pair_environment(mapfile)` child environment test and Git Blob API workflow regression passed.
- **Tests:** nine unittest invocations total **59/59 PASS**: host-control 6, A01 contracts 28, CTF validator 5, collection 1, linker-map 3, Rust trace 2, object/dep 9, independent inspector 4, seal 2.
- **Strict source-pair:** `INPUTS_ONLY`, native `NOT RUN`; 10 tree OIDs, 22 changed paths, full reverse PASS to pristine base. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; A0 1,579 / SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 1,594 / SHA-256 `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **CTF smoke:** drm_core 2,928 B object/151 B depfile; linuxkpi 1,000 B/327 B; drm_helpers 1,000 B/328 B. All PASS_NON_NATIVE with positive/negative controls. No OpenIndiana native compile or KMOD status inferred.
- **Run #30 artifact:** `17795436729`, 154,558 B, SHA-256 `43d06096a11812ef8a7bb661a7de970adf558dc21fb243e4dbb2f42958057243` matches GitHub. 15 files. Extracted A0/A1 manifests independently re-counted/rehashed and match receipt; stage_pair source hash matches contract.
- **Recent historical host FAILs preserved:** Run #28 [51652390495](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652390495) stopped at raw Gate mapfile HTTP 403; Run #29 [51652658416](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652658416) fetched Git Blob JSON but an over-escaped `tr` corrupted base64. Run #30 removed the raw endpoint and unnecessary `tr`, and passed.
- **Immutable RETRY-14 / native Run #14:** request commit `33d9cfad4f16d8405dfc6009752f3946df303dfb`; [Run 51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) FAILED at prepare after QEMU/KVM PASS, A0 source export succeeded, but stage_pair lacked DDI_MAPFILE in child env. VM/A0/A1 guest build, post-VM KVM, inspection and seal skipped. Artifact `17794687651`, 15,423 B, SHA `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571`, 27/27 inner hashes verified. The exact env fix and regression passed in Run #30.
- **RETRY-15 / attempt 16:** contract/template ready for `gpu-n150/ci/requests/run012-a01-retry-15.json`, request ID `RUN012-A01-OWNER-GO-RETRY-15`, attempt 16, stage_pair SHA unchanged. Immutable request not yet created; after this journal checkpoint, it will be one-file exact-parent commit using the three existing Owner authorization IDs.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback remain unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — strict host Run #29 failed at base64 decode; whitespace-safe decoder committed for next run · 2026-12-24T19:27:15Z

- **Branch / parent:** `agent/oi-intel-n150-gpu` / `b8c09236da7608e9f31bdda28e2e602eb3833eb6`. No native guest was active.
- **Host Run #29:** [51652658416](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652658416), FAILURE at step 4, pinned Gate DDI mapfile. Exact Gate commit API metadata/tree checks passed; Git Blob API returned the expected blob SHA `532cb24737bdb839db000d7c969592e23f6b52dd` and `encoding=base64`. Decode then failed with `base64: invalid input` because the pipeline's `tr -d '\\\\n'` removed base64 characters rather than only line breaks. Test suites and source replay were skipped; no artifact was produced.
- **Correction:** removed `tr` entirely. GNU `base64 --decode` accepts the newlines in the API's wrapped base64 content, so workflow now runs `jq -r .content "$blob_json" | base64 --decode > "$mapfile"`; exact blob SHA and final DDI file SHA-256 checks remain. Added a unit assertion that the discovery workflow must not contain `tr -d` in the blob decoder.
- **Earlier native preparation state:** RETRY-14 / Run [51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) still fails at prepare because DDI_MAPFILE was not passed to child process. The `prepare_a01.py` fix is committed and will now reach host unit tests in the next run. Gate-file fetch and DDI child-env issues are separate blockers.
- **Next:** strict host Run #30 validates new unit test, Git Blob API decode and full replay. After successful run, verify the artifact and create RETRY-15 / attempt 16 one-file immutable request. No native run until strict host PASS.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN; no physical attach/probe. DMA/memory, IRQ/recovery, ABI/detach, KMS/2D/3D/VA-API, installer and physical CHUWI remain unqualified.

---

## LIVE CHECKPOINT — strict host Run #28 failed at raw Gate mapfile HTTP 403; pinned Git Blob API fix · 2026-12-24T19:26:01Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `1f4578697d8755b3e4d74ec066d6e5f5e3fabef2`. No native guest was active when the failure was diagnosed.
- **Host Run #28:** [51652390495](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51652390495), FAILURE at step 4, `Prepare the exact pinned Gate DDI mapfile`. Pinned DRM commit/tree checkout passed; the Gate commit API metadata and tree pin checks ran, but fetching the file from `raw.githubusercontent.com` returned HTTP 403. All YAML, host suites and source replay steps were skipped. No artifact was uploaded because no evidence files existed at the upload step.
- **Root cause / fix:** this is a raw GitHub content endpoint access failure, unrelated to CTF source or DDI_MAPFILE passing into native `stage_pair.py`. The host workflow now retrieves the exact pinned Git blob `532cb24737bdb839db000d7c969592e23f6b52dd` through GitHub REST `/git/blobs/{sha}`, checks the returned blob SHA and `encoding=base64`, decodes its content, then verifies Gate DDI map SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. Commit and tree metadata remain pinned to `c893fd03...` / `9d4100ed...`.
- **RETRY-14 native Run #14:** [51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) FAILURE at prepare step 8 after QEMU/KVM PASS and pinned source/Cargo staging. A0 tree/export was reproduced, then stage_pair failed closed because the verified DDI_MAPFILE path was not supplied to child environment. The corrective `prepare_a01.py` helper and regression test are in current source; they explicitly set `DDI_MAPFILE` for the child process while leaving parent environment unchanged.
- **RETRY-14 evidence:** artifact `17794687651`, 15,423 B, outer SHA-256 `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571`, verified; all 27 inner checksum entries passed. Native status was `FAIL_OR_INCOMPLETE`, prepare failure, VM skipped, acceptance NOT RUN.
- **RETRY-15/attempt 16:** contract/template already target `gpu-n150/ci/requests/run012-a01-retry-15.json` and preserve existing Owner authorizations. Host workflow fix plus new Gate blob-fetch regression test are now committed for strict Run #29. Strict suite should total 60/60 (58 prior tests + DDI environment + Git blob workflow tests). Native request remains uncreated until strict host PASS.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback are unqualified; KMS/2D/3D/VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — native RETRY-14 stopped at DDI_MAPFILE child environment; RETRY-15 fix prepared · 2026-12-24T19:24:21Z

- **Immutable RETRY-14 / native Run #14:** request commit `33d9cfad4f16d8405dfc6009752f3946df303dfb`, approved parent `767d6101dec24a2e6b8a6557a7ccd4430b61f069`; native [Run 51651813740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651813740) ended FAILURE at step 8 (prepare), before guest step 9. Steps 1–7 passed: checkout, host controls, request authorization, QEMU install and KVM-only preflight.
- **Root cause:** native `prepare_a01.py` verified the pinned Gate `ddi.mapfile` and completed Cargo vendoring. The child `stage_pair.py` invocation uses `python -I -B`; it successfully imported its sibling validator and produced A0 common-overlay tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d` plus A0 manifest 1,579 / SHA `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`. It then failed because `ctf_flags_validation` requires `DDI_MAPFILE`, but `prepare_a01.py` had not passed the already verified path into the child process environment. A1 export and full stage_pair reverse were not reached in this native prepare; no OpenIndiana guest/A0/A1 native build ran.
- **Evidence:** artifact `17794687651`, 15,423 B, outer SHA-256 `afa012cf8db8baaced1cd56f7de08d704c74378829ce923de32419ceebd76571` matches GitHub; downloaded archive contains 27 files and all 27 entries in `SHA256SUMS.txt` pass. `status.json`: `FAIL_OR_INCOMPLETE`, prepare failure, KVM preflight success, VM skipped, acceptance NOT RUN, runtime ABI UNVERIFIED, no driver load/attach.
- **Correction:** added `stage_pair_environment(mapfile, base_env=None)` to `prepare_a01.py`. It validates the mapfile is a regular non-symlink file and returns a copy of the selected environment with `DDI_MAPFILE` set to the exact resolved path. The earlier `common.verify(mapfile, EXPECTED["ddi_map_sha256"])` remains the content pin. The stage_pair subprocess now receives `env=stage_pair_environment(mapfile)`; the parent process environment is not mutated. Added a unit test for correct path injection, unrelated environment preservation, no parent mutation, and actual subprocess call wiring.
- **Retry contract:** immutable RETRY-14 remains untouched. Contract/template advance to RETRY-15 / attempt 16 / `gpu-n150/ci/requests/run012-a01-retry-15.json`; exact source pins and stage_pair SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca` remain unchanged because stage_pair source itself did not change. Native and host workflow paths include RETRY-15.
- **Next:** run strict host-only qualification with the new DDI_MAPFILE environment test; after PASS verify its full artifact, then create exact-parent one-file RETRY-15 request with the existing three Owner authorization identifiers. No native request until the strict host PASS.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback are unqualified. KMS/display, 2D/3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — strict host Run #26 PASS; RETRY-13 native prepare FAIL isolated; RETRY-14 queued · 2026-12-24T19:20:04Z

- **Branch / parent:** `agent/oi-intel-n150-gpu` / `4a6cbdf1a01044d242d2c8b4c755dd9784438de5`. No active Actions or native guest run at checkpoint time.
- **Strict host Run #26:** [51651258134](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51651258134), SUCCESS, exact HEAD `4a6cbdf1a01044d242d2c8b4c755dd9784438de5`. Regression `test_stage_pair_imports_sibling_validator_under_isolated_python` passed. Nine unittest groups total **58/58**: host control 6, A01 contracts 26, CTF target tests 5, collection 1, linker-map 3, Rust trace 2, object/dep 9, independent inspector 4, seal 2.
- **Source-pair evidence:** strict `INPUTS_ONLY`, native `NOT RUN`; 10 tree OIDs, 22 changed paths, reverse PASS to pristine base. A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; A0 1,579 / SHA `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 1,594 / SHA `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`; `stage_pair.py` SHA `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **CTF smoke:** drm_core/linuxkpi/drm_helpers all PASS_NON_NATIVE; exact generator and argv positive/negative controls. Host GCC probes are not OpenIndiana native compile or KMOD acceptance.
- **Run #26 artifact:** `17794103388`, 154,495 B, outer SHA-256 `9769dffe26ccf8e1106c5bb2c7550ab3e806a50480c62e9d27e4ac6d24dda308` matches GitHub. Downloaded archive has 15 files. A0 and A1 manifests were re-counted and rehashed locally; both match receipt and expected pins.
- **Immutable RETRY-13 / native Run #13:** request `4d186929c506774285901ccae2cf848bcd70134d`; native run [51650728722](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650728722) FAILURE at prepare step 8. Exact-parent/request Owner auth passed; QEMU install and KVM-only preflight passed. Failure: `python3 -I -B .../stage_pair.py` couldn't import sibling `ctf_flags_validation`. VM/A0/A1 build, post-VM KVM, independent inspection and seal were skipped. Artifact `17793712981`, 15,319 B, SHA-256 `8994fc3f2d253cb7eec42751e2d5fa18e7a3efe2430a9c8473bd6eed6d32db6a`; all 27 inner entries passed.
- **Fix:** current code explicitly adds `Path(__file__).resolve().parent` to `sys.path`, retaining Python `-I`; dedicated isolated-mode regression passes in Run #26. New stage_pair SHA is `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`.
- **RETRY-14 readiness:** request contract path/id/attempt and template are staged as `run012-a01-retry-14.json` / `RUN012-A01-OWNER-GO-RETRY-14` / 15 with exact source pins and unchanged Owner authorization identifiers. The immutable RETRY-14 request has not yet been created. Next commit will add only that JSON with approved_head equal to the exact current parent after this journal commit.
- **Safety:** P0 PCI Bus Master/DDI FMA remain OPEN. No physical attach/probe. DMA/IOMMU, GGTT/PPGTT, framebuffer, IRQ, reset/recovery, ABI, detach and rollback are unqualified. KMS/display, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — native RETRY-13 stopped before VM; isolated-import fix queued for RETRY-14 · 2026-12-24T19:15:42Z

- **Immutable RETRY-13:** request `4d186929c506774285901ccae2cf848bcd70134d`, approved parent `5188cdea9285ec8a11495b62ef8baef002c721cd`, only changed path `gpu-n150/ci/requests/run012-a01-retry-13.json`. All three existing Owner authorization identifiers were accepted. Exactly one native workflow run was created: [Run #13 / 51650728722](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650728722).
- **Native Run #13 result:** FAILURE at native workflow step 8, `Verify request, pinned sources, full A0/A1 trees and VM inputs`. Steps 1–7 passed: exact-parent checkout, host controls, request/authorization validation, QEMU 8.2.2 install, KVM preflight and fail-closed QEMU guard. `request-authorization.log` reports exact request/branch ancestry PASS. `kvm-preflight.json` reports `/dev/kvm`, API 12, QEMU KVM smoke PASS, QMP KVM PASS, TCG FORBIDDEN.
- **Root cause:** full `prepare_a01.py` reached its isolated `stage_pair.py` invocation `/usr/bin/python3 -I -B .../gpu-n150/ci/stage_pair.py`. The top-level `from ctf_flags_validation import ...` failed with `ModuleNotFoundError: No module named 'ctf_flags_validation'` because Python isolated mode omitted the script directory from `sys.path`. No source-pair replay was run in native preparation; no guest, A0, A1, KVM post-VM verification, independent inspection or seal ran. Do not count this as an OpenIndiana build failure or native source compile.
- **Evidence:** artifact `17793712981`, 15,319 B, outer SHA-256 `8994fc3f2d253cb7eec42751e2d5fa18e7a3efe2430a9c8473bd6eed6d32db6a` matches GitHub. All 27 entries in `SHA256SUMS.txt` were checked and passed. `status.json` says `FAIL_OR_INCOMPLETE`, acceptance NOT RUN, VM skipped, runtime ABI UNVERIFIED, display/GPU/Mesa-VAAPI NOT TESTED.
- **Corrective source change queued:** `stage_pair.py` now explicitly inserts only `Path(__file__).resolve().parent` into `sys.path` before importing its colocated validator. This keeps `python -I` and avoids removing the isolated-mode protection. Added `test_stage_pair_imports_sibling_validator_under_isolated_python`, which runs `[sys.executable, "-I", "-B", stage_pair.py, "--help"]` and requires success.
- **New request generation:** RETRY-13 is immutable and consumed by the failed attempt. Contract moves to RETRY-14 / attempt 15, path `gpu-n150/ci/requests/run012-a01-retry-14.json`; a new template is staged with existing source pins and the new `stage_pair.py` SHA-256 `77187606da2076c32014d2ffb196663508d524da299afdadcff3d31b0250adca`. The immutable RETRY-14 request has not been created.
- **Host baseline:** Run #24 [51650534284](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650534284) strict INPUTS_ONLY SUCCESS; Run #25 [51650728748](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51650728748) same strict host pass on RETRY-13 request commit. Both verified pinned trees/manifests, three CTF PASS_NON_NATIVE targets, 57/57 tests and exact reverse proof. Run #25 artifact `17794756230`, 154,461 B, outer SHA-256 `daa796065e8df0eb95e757b2515e013c89ed985f28f7d9dfe15de3bac5c8c906`, independently verified.
- **Next:** commit the isolated import regression/fix and new RETRY-14 contract/template, run strict host-only qualification, verify the artifact and exact stage_pair SHA, then create an exact-parent one-file RETRY-14 / attempt-15 request and launch exactly one native run. No native guest until strict host PASS.
- **Safety:** PCI Bus Master/DDI FMA P0 remain OPEN. No physical attach/probe. DMA, memory ownership, framebuffer, IRQ, reset/recovery, ABI/layout and detach remain unqualified. Display/KMS, 2D, Mesa/OpenGL 3D, VA-API, installer and physical CHUWI remain NOT TESTED.

---

## LIVE CHECKPOINT — Run #23 pins promoted; strict INPUTS_ONLY gate committed for verification · 2026-12-24T19:11:12Z

- **Branch parent:** `37a0680979689e7aca19f1b206e1a59cee5c3a53`; the Run #23 verified values are now promoted into source-pair and RETRY-13 contracts. No immutable request JSON was created and no native job was triggered by this commit.
- **Exact pins:** A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; A0 manifest (1,579, `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`); A1 manifest (1,594, `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`); 10-tree sequence ends at the exact A1 root; 22 changed paths.
- **stage_pair.py SHA-256:** `d22b6957abe572307aedd0be63c862b6b555c37946b3f2a10eb6ce9294d506e2`. Stored in `a01_contracts.py`, both request templates, and static tests; strict host workflow independently computes `sha256sum` and asserts it equals the contract.
- **Contract transition:** `a01_contracts.py` now identifies RETRY-13 / attempt 14 / `gpu-n150/ci/requests/run012-a01-retry-13.json`; exact tree and manifests replace old values. `prepare_a01.py` requires all three CTF target receipts with nonempty positive host objects/depfiles and negative controls, and expects exactly 22 changed paths. The immutable RETRY-12 request file and old RETRY-12 template remain unchanged.
- **Templates / triggers:** added `RUN012-A0-A1-RETRY-13.json` with exact target pins and existing authorization identifiers left pending until immutable request construction. Updated one-shot template to new source pins. Native workflow path filter includes only the new RETRY-13 immutable request path; no such request file exists yet.
- **Strict host workflow:** removed `--discover-final-tree`, expects `INPUTS_ONLY`, checks all ten tree OIDs, A0 root, exact A0/A1 manifest hashes/counts, all three CTF targets, 22 paths, and stage_pair file SHA. Artifact now includes A0/A1 exports' SHA manifests, CTF receipt, full logs and stage_pair source hash. This commit automatically queues host-only workflow; it does not start a VM.
- **Run #23 boundary remains:** host Run [51631338346](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51631338346) SUCCESS in `DISCOVERY_ONLY` mode, not strict mode and not native. Artifact `17787145429`, 154,338 B, SHA-256 `850061d0f51dcbf3bfd2b061920ad2279188e5b25732a3ca755836f96f78067c`, verified locally. Nine unittest logs total 57/57 PASS. Three target results remain PASS_NON_NATIVE only.
- **Next:** inspect the automatically triggered strict host run. On any failure, fix exact root cause and repeat. If full strict host PASS, recheck branch/contract/request path, create exact-parent one-file RETRY-13 request commit with the existing Owner authorizations, and verify exactly one native A0/A1 Actions run. No native run before strict host PASS.
- **Safety:** native RETRY-12 Run `51586046407` remains FAIL at A0 LinuxKPI. PCI Bus Master/DDI FMA P0 remains OPEN; no physical attach/probe. DMA, memory, IRQ, recovery, ABI and detach remain unqualified; KMS/2D/3D/VA-API, installer and physical CHUWI are NOT TESTED.

---

## LIVE CHECKPOINT — Run #23 discovery evidence verified; strict pinned replay is next · 2026-12-24T19:07:48Z

- **Branch / HEAD:** `agent/oi-intel-n150-gpu` / `4acdd109e836346b84648a1aaa05ce707e4bb2f2`. Remote verification found no commits after the Run #23 snapshot and no active native guest run. The current Actions inventory ends with host Run #23; native RETRY-12 remains the latest native attempt.
- **Run #23:** [51631338346](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51631338346), completed `success` at 2026-12-24T17:08:37Z. This was **host-only DISCOVERY_ONLY**: exact source replay and reverse proof succeeded, but strict normal-mode pins were not yet enforced. It is not native A0/A1 acceptance.
- **Artifact integrity:** artifact `17787145429`, 154,338 bytes; downloaded archive SHA-256 `850061d0f51dcbf3bfd2b061920ad2279188e5b25732a3ca755836f96f78067c`, matches GitHub's published digest. The ZIP contains 14 evidence files. A0 and A1 manifest files were extracted and independently rehashed: A0 1,579 rows / `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`; A1 1,594 rows / `1ec1b9d3e001b041c1e8a78e341081a2faaf9acebafeaf9af84d7ed2c601a42c`. Both match `INPUTS.json`.
- **Source trees:** pristine base `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`; common overlays 0008+0009 A0 tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`; final A1 tree `49b829033e45d0e4f57ee7e46ce5496e286ada82`; changed-path count 22. All ten tree-sequence values are in the Run #23 artifact and will be promoted into contracts. The log shows each legacy transition root recovered by temporarily reversing both common overlays, exact overlay restoration, then full A1→A0→pristine reverse proof.
- **CTF flag/argv host smoke:** `drm_core` PASS_NON_NATIVE (2,928 B object / 151 B depfile); `linuxkpi` PASS_NON_NATIVE (1,000 B / 332 B); `drm_helpers` PASS_NON_NATIVE (1,000 B / 333 B). Each positive and pristine-negative argv/control passed; negative GCC reproduction rc=1. linuxkpi and drm_helpers used the explicitly logged empty LKPI prologue stub **only for tiny host GCC output smoke**; captured original pinned target argv was not changed. No OpenIndiana compiler/ctfconvert/KMOD claim is made by this host evidence.
- **Unit tests:** nine logged unittest invocations all returned `OK`: 6 host-control + 25 A01 contracts + 5 CTF validator + 1 collection + 3 linker-map + 2 Rust trace + 9 object/dep pairs + 4 independent inspector + 2 seal = **57/57 tests PASS**. YAML parse, py_compile, shell syntax and source-pair replay also passed in the workflow.
- **Historical FAILs preserved:** native RETRY-12 request `0ec7d719207215150e549aefee73d0db1f6fe7d6`, Run `51586046407`, FAILED at aggregate A0 LinuxKPI after drm_core sub-target compiled; A1/independent A0 receipt/KVM/final seal did not run. Host Runs #14–#17 failed old patch-series guard; #18 failed stale A0 pin test; #19 failed stale single-overlay assertion; #20 failed stale extracted-validator assertion; #21 failed Ubuntu absence of illumos `sys/types.h` in host smoke; #22 failed missing required `DDI_MAPFILE`. Run #23 corrected the latter two **host-only** blockers and passed its discovery workflow. Prior failures remain historical failures.
- **Immediate next gate:** populate exact A0/A1 tree, full 10-tree sequence, 22-path delta and both manifest checksums in `stage_pair.py`, `a01_contracts.py`, tests and `prepare_a01.py`; add RETRY-13/attempt-14 template and native workflow path trigger; convert host workflow from `--discover-final-tree` to strict pinned `INPUTS_ONLY`; print exact stage_pair SHA-256. Run strict host qualification, then seal the SHA in contract/template and run strict host qualification again. No immutable RETRY-13 request/native run until that complete strict host PASS.
- **Native / P0 / graphics:** PCI Bus Master ownership/teardown and DDI FMA/access-check P0 remain OPEN. Physical attach/probe remains blocked. DMA/IOMMU, GGTT/PPGTT, framebuffer ownership, IRQ, reset/recovery, ABI/private layout and detach/rollback are not qualified. Display/KMS, hardware 2D, Mesa/OpenGL 3D, VA-API and physical CHUWI are NOT TESTED.

---

## LIVE CHECKPOINT — Run #22 exposed pinned DDI_MAPFILE dependency; exact Gate input added · 2026-12-24T17:08:09Z

- **Host Run #22:** `51630960445` on commit `047cb7b36ed9489428af4cc75f9e4206a6ab7109` — FAILURE at `drm_helpers` generator setup. YAML, pinned DRM checkout, Python syntax, host suites and source tests passed. A0 overlay tree and manifest were reproduced exactly: tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 files, SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`.
- **CTF targets:** `drm_core` PASS_NON_NATIVE (2,928 B object / 151 B depfile, negative rc=1); `linuxkpi` PASS_NON_NATIVE (1,000 B object / 332 B depfile, negative rc=1). Both use the real pinned generator and the exact recorded positive/negative argv. LinuxKPI host smoke uses the documented empty prologue shim only for GCC output generation; the original target argv remains unchanged in evidence. `drm_helpers` did not generate flags because its pinned `flags.sh` requires `DDI_MAPFILE` and the discovery workflow had not supplied it.
- **Pinned Gate verification:** confirmed via GitHub API that `illumos/illumos-gate` commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` has tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`; its `usr/src/uts/common/mapfiles/ddi.mapfile` is the required file. The next host workflow downloads only that immutable raw file, verifies the Gate commit/tree via API and checks the exact pinned SHA-256 `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. This avoids a broad Gate clone and does not fabricate a stub mapfile.
- **Run #22 artifact:** `17784759870`, 74,667 B, outer SHA-256 `21ced50271e77619bda73a0e9bd1f5128483146210382a4abd97062e0cf9d514` independently verified. Includes A0.sha256 and logs; no A1 export, final tree or reverse-proof receipt due the missing DDI_MAPFILE stop.
- **Next:** run host-only qualification with the real pinned DDI mapfile in the environment. If all three target generator/argv controls pass, continue to A1 source export and full reverse proof. A0 pins remain intermediate until one complete clean run succeeds. No RETRY-13 immutable request/native guest yet.
- **Safety:** PCI Bus Master/DDI FMA P0 remains OPEN. No physical attach/probe; no GPU runtime/graphics claims.

---

## LIVE CHECKPOINT — Run #21 host smoke blocker isolated; shim fix prepared · 2026-12-24T17:05:48Z

- **Host Run #21:** `51630543714` on commit `82fb2d0be272596c8b9cdaa4ebb9ee4af299c4b2` — FAILURE during LinuxKPI host GCC smoke. Host-control suite, A01 contract suite (25/25), new CTF target table suite (3/3), and remaining host regression suites completed PASS. YAML, pinned checkout, py_compile and shell syntax checks also passed.
- **Actual replay progress:** patch-series exact hash/order test passed for all 10 ordered entries. Clean source replay applied both overlays and exported A0: tree `0cefb013b91cc703946deb72f2cb728a4b12ad0d`, 1,579 files, manifest SHA-256 `6507ba15bcd5cc2055a44a6e537efd292ec5aa758f082cddd84416c145ba4c4b`. Artifact A0 manifest has 1,579 lines and its SHA-256 was independently verified against the job log.
- **CTF result:** `drm_core` positive/negative generator/argv controls and tiny host GCC smoke passed `PASS_NON_NATIVE` (object 2,928 B, depfile 151 B, negative compiler rc=1). LinuxKPI generator/flag output and argv contract passed far enough to reach the GCC smoke, which then stopped because host Ubuntu lacks the illumos kernel header tree required by the real `lkpi/prologue.h` (`sys/types.h` unavailable under `-nostdinc`). `drm_helpers` smoke was not reached. No A1 export, final tree, reverse-proof receipt or complete CTF JSON receipt exists yet.
- **Evidence:** artifact `17785304422`, 74,663 B, outer SHA-256 verified against GitHub: `75060dceac356bc0e2e89792c05853a1e2d18ab2ccdc3de906a621ddd03993eb`. Contains A0.sha256, host suite logs and stage-pair log; no INPUTS.json/A1 manifest because the LinuxKPI smoke failed before A1.
- **Correction:** the host-only GCC smoke now replaces only the absolute illumos LKPI prologue include with an empty host compatibility header. It leaves the original generated argv captured unmodified in the receipt, preserves all target-specific options and macro/depfile/source/object checks, and records the shim explicitly. The smoke remains `PASS_NON_NATIVE`; it is not OpenIndiana source compilation or ABI proof.
- **Pins:** A0 tree/manifest above are intermediate replay evidence only. Do not update A0/A1 contract pins until all three targets, A1 export, all transition reverse proofs, and final return-to-pristine proof complete in one clean run.
- **Next:** run host-only qualification again; investigate LinuxKPI and drm_helpers results; obtain complete CTF JSON receipt plus A1/final tree/manifests. Native RETRY-13 remains blocked.
- **Safety:** PCI Bus Master/DDI FMA P0 remains OPEN. No physical attach/probe; no GPU runtime/graphics acceleration claims.

---

## LIVE CHECKPOINT — host Run #20 stale test assertion fixed · 2026-12-24T17:03:16Z

- Run #20 `51630367452` on commit `27da5496f9e9440cfcdda766483a9b89ca8748e7`: workflow YAML, pinned DRM checkout, Python syntax checks and the host-control tests passed. A01 test suite ran 25 tests: 24 PASS, one FAIL because a static test still expected the old `generator_rel` local string to remain in `stage_pair.py`; generator ownership now lives in `ctf_flags_validation.py`. The stage-pair replay did not run; this is a stale test assertion, not a generator/source failure.
- Artifact `17786985719`, 6,561 B, downloaded; outer ZIP SHA-256 verified against GitHub: `ab3c16c9140232699b3b79a81ecc850b7cd8b836f5eccd711384c4c910f6b76d`. Archive contains only the host-control and A01 contract logs because the suite stopped at the single failing assertion; three-target generator validation and source-pair replay are not yet evidenced.
- Corrective change: the assertion now checks exact pinned `GENERATOR_REL` constant in `ctf_flags_validation.py`. No source, patch, tree, manifest, native request or P0 safety code changed.
- Next: rerun the full host-only workflow. If A01 contracts and new three-target tests pass, inspect generator argv logs and source-pair discovery; update pins only from the actual artifact. No native RETRY-13 before complete host PASS.

---

## LIVE CHECKPOINT — three-target CTF generator/argv gate implemented; host runner next · 2026-12-24T17:02:09Z

- **Branch parent:** `b8110f2e1a0018f7f7b141c5411d2a31d99a55af`; no immutable native request file is modified or created. This change only updates host qualification code, tests, workflow, and live documentation.
- **Staging model:** the existing source replay keeps patches 0001–0007 plus the A1 inventory delta as A1-only; common overlays 0008 and 0009 apply in order to pristine source before A0. The transition proof reverses both common overlays, checks the exact legacy root, reapplies them, and checks exact tree restoration. The A1-only reverse must return to common-overlay A0 and then pristine base.
- **New validation:** `ctf_flags_validation.py` runs the pinned `gen-flags.sh` for `drm_core`, `linuxkpi`, and `drm_helpers`, compares A0 vs pristine baseline outputs, captures the pinned `Makefile.uts` `COMPILE.tu` argv via recorder, validates exact basename macro, source/object/depfile positions, and exercises positive/negative host GCC controls. Host GCC results are labelled `PASS_NON_NATIVE`; native build is `NOT RUN`.
- **Helpers staging:** validation invokes the pinned `usr/src/uts/common/io/drm_helpers/prepare-sources.sh` rather than copying one file. It checks the complete four-file staged subset, no symlinks, and exact staged/source bytes.
- **Fixes/tests:** `stage_pair.py` indentation is corrected; A1 tree output records the discovered A0 tree; changed path count includes both extra files from 0009 (22 expected pending replay). `test_a01_contracts.py` checks patch ordering and exact hashes; `test_ctf_flags_validation.py` checks all three target contracts and helpers staging. Discovery workflow provisions only runner-local `/usr/gnu/bin/ln` required by the pinned generator, runs new tests and py_compile, then full no-VM replay.
- **Still pending:** no A0/A1 tree or manifest pins were inferred from old values. They remain pending discovery from clean pinned replay. The native RETRY-12 result and all earlier host FAILs remain historical FAILs.
- **Source-rule nuance:** pinned `Makefile.uts` defines `COMPILE.tu`, while the current pinned module pattern recipes include `$(COMPILE)`. The host gate validates the exact requested `COMPILE.tu` expansion as a variable contract; this does not replace or claim a native module build. The relationship between RETRY-12 observed argv and checked-in recipe expansion remains an audit item.
- **Next:** push this host-only change, inspect its exact Actions run and logs, fix failures, obtain clean tree/manifests and full source-pair reverse proof. No native RETRY-13 until full host PASS.
- **Safety:** PCI Bus Master ownership/teardown and DDI FMA/access checking remain P0 OPEN. No physical attach/probe; runtime, graphics and physical CHUWI remain unqualified.

---

## LIVE CHECKPOINT — snapshot recovery and RETRY-13 staging triage · 2026-12-24T16:46:36Z

- **Branch:** `agent/oi-intel-n150-gpu`; verified remote HEAD: `d40cca313e552aaf574fc55187f9c5350754a7fd`. The handoff snapshot `ba5167bdbf54f7f8ddb88d5dbb360ee7568c14a5` is an ancestor, not the current tip. Four commits were found after it: `e365d9f2e2522ba0ed664de63dda9af5802e21b9`, `cf2fa368b326fc904bd97ed8641cdfed21052e63`, `6aa37a7bcb3258f78cf60cb2387abed91d5a1cdc`, and `d40cca313e552aaf574fc55187f9c5350754a7fd`. No rollback was made. Last 30 commit history was inspected; the four commits are a straight first-parent chain from the snapshot.
- **Local environment:** no local repository checkout or `.git` was present; outbound GitHub DNS from the container is unavailable. No local dirty changes were discarded. GitHub API readback is the source of the remote state; exact source execution remains delegated to GitHub-hosted runners. Latest Actions inventory shows no active native guest job.
- **Native RETRY-12 remains FAILURE:** immutable request `0ec7d719207215150e549aefee73d0db1f6fe7d6`, native Run [51586046407](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51586046407), failure at `A0-linuxkpi-all`. `drm_core` compiled and produced CTF/ELF subtarget evidence, but aggregate A0 acceptance failed; A1 did not start, and independent A0 receipt, post-VM KVM check, independent host inspection, and final seal were skipped. Do not treat partial LinuxKPI objects as accepted outputs.
- **Host-only failures retained:** Runs #14 `51613509968`, #15 `51613593729`, #16 `51613775382`, and #17 `51613873857` all failed at the old patch-series gate (`STOP unexpected patch series`). Run #18 `51627112203` reached the 24-test A01 contract suite but failed because a test still pinned the old A0 tree `572a49a1f6603b0f3b3d0505800638da48401ef6`; stage-pair replay did not run. Its artifact `17784738816` (9,104 B) was downloaded and SHA-256 verified against GitHub: `469fd8d24595a4937d162e2d2683826267b073e8b27d831118a85044145cd676`; ZIP contains only two test logs, no `INPUTS.json` or exports. Run #19 `51627177984` failed in `test_stage_pair_applies_common_ctf_flags_before_a0_export` with `ValueError: substring not found` because its test still searches the old single-overlay call string `apply_common_overlay(tmp,common_patch)`. Neither run qualifies dual-overlay staging.
- **Current source review:** `stage_pair.py` now models A1-specific patches 0001–0007 plus inventory delta, and common overlays 0008+0009 before A0; reverse proof temporarily removes and restores both overlays. However A0/final tree and manifests are still pending discovery; current code currently validates generated flags/argv only for `drm_core`, not LinuxKPI and `drm_helpers`. The current test suite retains stale single-overlay assertions and must be rewritten to assert ordering, exact hashes, tree/manifest discovery, and both-overlay reverse proof. A possible malformed indentation in the current A1 final-tree branch is also being checked with runner `py_compile` before proceeding.
- **Next:** correct the host test contract and staging implementation, add real pinned `gen-flags.sh` positive/negative argv validation for `drm_core`, `linuxkpi`, and `drm_helpers`, discover new A0/A1 tree and manifest pins from a clean source-pair replay, then run the full no-VM host suite. No RETRY-13 request and no native guest until that entire host gate passes.
- **Safety remains fail-closed:** PCI Bus Master ownership/teardown and DDI FMA/access-check P0 are OPEN. Physical attach/probe remains prohibited. DMA/IOMMU, GGTT/PPGTT, framebuffer ownership, IRQ, reset/recovery, runtime ABI/private layout and detach/rollback are not qualified; display/KMS, hardware 2D, Mesa/OpenGL 3D, VA-API and physical CHUWI are NOT TESTED.

---

# OI-Intel-N150 — CURRENT LIVE STATUS · 2026-12-24T16:39:57Z

**Authorized branch:** `agent/oi-intel-n150-gpu`  
**Verified remote HEAD:** `ba5167bdbf54f7f8ddb88d5dbb360ee7568c14a5`. Runtime has no Git checkout/.git and no active dmake/GCC/Cargo/QEMU/stage_pair process. Run #12 ZIPs are downloaded and extracted under `/mnt/data`; no local changes were discarded.  
**Latest native attempt:** RETRY-12 / attempt 13; request `0ec7d719207215150e549aefee73d0db1f6fe7d6`, exact parent `81d89c819fde2572015259bff5a76fe8c6990f0f`; [Actions Run 51586046407](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51586046407), job `159439589670`. **FAILURE** at `A0-linuxkpi-all` at 2026-12-24T13:19:49Z. Steps 1–8 PASS; native drm_core compile, ctfconvert and Solaris link PASS; LinuxKPI fails because generated `BASENAME_CPPFLAG` is empty and GCC receives naked `"lkpi_cpu"` / `"lkpi_bitmap"`. A0 independent acceptance not run; A1 not started; KVM post-verification/inspection/seal skipped.  
**RETRY-12 artifacts verified locally:** evidence ID `17770613041`, 3,134,659 bytes, SHA-256 `620201e415c9502d57757a4db8a8e7ef7b32dd799334e60cc139619fad10a0ed`; internal manifest 128/128 PASS. Outputs ID `17772010254`, 64,196,385 bytes, SHA-256 `d4e38d5845147550f91f6ec7ec721b403042063916b033da7c5fde7476ffb070`; internal manifest 75/75 PASS. ZIP CRC PASS for both.  
**Native evidence preserved:** drm_facade_ctf.o 58,400 B and .d 7,860 B; ctfconvert completed; .SUNW_ctf exists in facade object and linked drm_core; CTF dump 306,388 B / 2,693 type rows; Solaris linkmap 9,249 B; drm_core ELF 17,894,384 B. LinuxKPI .o/.d files exist (lkpi_cpu 5,504/29,011 B; lkpi_bitmap 6,432/21,384 B) and are ELF64 AMD64 relocatables, but GCC returned nonzero due extra naked basename argument, so these files are NOT accepted outputs.  
**Root cause confirmed from native flags:** `linuxkpi.flags.mk` SHA-256 `d582ee64436273c7bcac0c607a8dcd1d0d3eef7d3775fe839980c38522361b9f`; `BASENAME_CPPFLAG =` and `DEPFLAGS =` both empty in generated fragment. Native command overrides DEPFLAGS on dmake CLI (`DEPFLAGS=-MD -MF`), so the actual missing variable is BASENAME_CPPFLAG. `COMPILE.tu` expands it immediately before the quoted basename, turning the basename into an independent GCC input.  
**Patch 0009 exists but is NOT integrated into staging yet:** `gpu-n150/patches/0009-linuxkpi-drm-helpers-ctf-basename-depfile-flags.patch`, blob `38b3d600c6a333003dd8ed667708a586cc59f89d`. It adds both variables to LinuxKPI and drm_helpers source fragments. However current `stage_pair.py` still enumerates only numbered patches 0001–0008, pins only one common overlay (0008), validates only `gen-flags.sh drm_core`, and its A0 tree/manifest remain old. README currently claims the two-overlay flow is already enforced; that claim is premature and must be corrected only after actual integration and replay.  
**Next actual engineering step:** integrate 0008+0009 as ordered common overlays before A0 export; add pinned generator/Makefile.uts COMPILE.tu argv positive and pristine-negative controls for LinuxKPI (and ensure drm_helpers contract is validated); update stage_pair reverse proof, exact tree/manifest pins and tests; run host discovery workflow. No native RETRY-13 until full host qualification and exact source-pair proof PASS.  
**Same-request host-only run:** [51586046325](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51586046325), 51/51 PASS; it used the old staging implementation and therefore does NOT qualify patch 0009.  
**Safety:** PCI Bus Master ownership/teardown and DDI FMA/access checking remain OPEN. Physical attach/probe prohibited. Gen12 early PCI write/console hazard, framebuffer lifecycle mismatch, runtime ABI/private layout, DMA/IOMMU, GGTT/PPGTT, IRQ, reset/recovery/quarantine and rollback remain open. Display/KMS, 2D, Mesa/OpenGL 3D, VA-API and physical CHUWI remain NOT TESTED.

---

## Historical snapshots below (preserved; not current status)

# OI-Intel-N150 — CURRENT LIVE STATUS · 2026-12-24

**Branch:** agent/oi-intel-n150-gpu  
**HEAD before this journal update:** 2b01c54e94663fba4dcc75b2fe12be27ef111705  
**Last native attempt:** RETRY-10 / Run 51434382449 — FAILURE at A0 drm_core CTF compile. Patch 0008 adds the missing BASENAME_CPPFLAG and DEPFLAGS to the original CTF flags source; the CTF TU, ctfconvert and inspection remain enabled. A1 did not start. Exact report: gpu-n150/docs/GPU-RUN012-RETRY10-CTF-FLAGS-ROOT-CAUSE-2026-12-24-RU.md.  
**Latest host-only qualification:** Run 51451262366 SUCCESS, job 158993026314. 51/51 unit tests PASS across KVM controls, A0/A1 contracts, collector, linker-map, Rust trace, object/depfile scanner, independent inspection and seal. py_compile, bash -n, readelf/objdump, exact source-pair manifests and reverse proof PASS. Artifact 17713360321 outer SHA-256 a1187eabec254c23319fdffa46b18883a13fff1e12193517fa9713671909249c matches GitHub.  
**Pinned source contract:** A0 1579 / 7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893; A1 1594 / 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b; final tree 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7; stage_pair.py SHA-256 b01c5704119f674200f8987433ec9da4aa14c22b1561d50c4612bcead5989c04.  
**Next:** create one JSON-only immutable RETRY-11 request (logical attempt 12), with approved_head equal to its exact parent, then poll its single Actions run. Require independent in-guest A0 PASS before the first A1 build command.  
**P0 safety:** PCI Bus Master ownership/teardown remains unresolved. No physical attach/probe. Driver runtime/load/attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.

---

## Historical snapshots below (preserved; not current status)

# OI-Intel-N150 — CURRENT LIVE STATUS · 2026-12-24

**Branch:** agent/oi-intel-n150-gpu  
**HEAD before this journal update:** 6628cc818b63a6c6ddcde318a4b794c0a5b1b59e  
**Last native attempt:** RETRY-10 / Run 51434382449 / job 158935265936 — FAILURE at A0 drm_core CTF compile. The bare "drm_facade_ctf" GCC argument was caused by missing BASENAME_CPPFLAG and DEPFLAGS in the original drm_core CTF flags fragment. Patch 0008 adds both; CTF source and target remain intact. Evidence/output artifact checksums passed (113/113 and 61/61 inner entries).  
**Host-only source-pair discovery:** Run 51449869179 SUCCESS, job 158988337734. Exact A0/A1 source staging, full exports, manifests and reverse application PASS. Final overlay tree is 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7. Downloaded discovery artifact outer SHA-256 matches GitHub: fb63cad1fca04e5fb550831a316df6443f930b477469c2b616d6eb3bf71f7229. Two CTF argv regression tests PASS. Discovery is host-only, native=NOT RUN.  
**Pins:** FINAL_ROOT 292fe8aa08455f31e5641fce7ca18dc7aed7b0b7; STAGE_PAIR_SHA256 b01c5704119f674200f8987433ec9da4aa14c22b1561d50c4612bcead5989c04; STAGE_PAIR_TREES length 10; A1 manifest 1594 / 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b.  
**Next:** complete full host-only A0/A1 regression suite; then issue one immutable RETRY-11 / logical attempt 12 request with exact-parent approved_head. A0 guest independent PASS receipt must precede the first A1 build command.  
**P0 safety:** PCI Bus Master ownership/teardown is unresolved. No physical attach/probe. Driver runtime/load/attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.

---

## Historical snapshots below (preserved; not current status)

# OI-Intel-N150 — CURRENT LIVE STATUS · 2026-12-24

**Branch:** agent/oi-intel-n150-gpu  
**HEAD before this journal update:** 3f719a9a06e6ec7eb644b0e77400d7faadbd4953  
**Last completed native attempt:** RETRY-10 / Run 51434382449 / job 158935265936 — FAILURE. Exact request 86a621e4bebf9f2cf1ef30c0c1e4249c7691e669; approved parent 6f1947169c5fc6bdd7f476680435b11427dec67e.  
**Failure:** A0 drm_core CTF compile received a naked "drm_facade_ctf" argument because the pinned CTF flags fragment omitted BASENAME_CPPFLAG and DEPFLAGS. Exact root cause and artifact hashes: gpu-n150/docs/GPU-RUN012-RETRY10-CTF-FLAGS-ROOT-CAUSE-2026-12-24-RU.md. A1 did not start; post-VM KVM and independent host inspection were skipped.  
**Artifacts:** evidence 17709042306 (outer digest 87304ca9...ba8b9db, inner 113/113 PASS); outputs 17709986256 (outer digest 899ae2d4...4388ab7, inner 61/61 PASS).  
**Current code change:** new source patch 0008 restores BASENAME_CPPFLAG='-DKBUILD_BASENAME=' and DEPFLAGS='-MD -MF' in the original DRM core CTF flags fragment. Local argv/patch fixture PASS; native CTF remains NOT PASS.  
**Current preparation:** patch 0008 is included last in source-pair replay; A1 manifest updated to 1594 files / 9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b. Final source tree pin is pending the dedicated host-only discovery workflow. No OpenIndiana guest is active.  
**Next:** complete exact tree discovery and reverse proof; pin FINAL_ROOT and STAGE_PAIR_SHA256; run full host controls; issue new immutable RETRY-11 / logical attempt 12; require independent in-guest A0 PASS before A1.  
**P0 safety:** PCI Bus Master ownership and teardown defect is still unresolved. No physical attach/probe. Display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.

---

## Historical snapshots below (preserved; not current status)

# GPU-RUN012 · strict A0 pre-A1 gate implementation published · 2026-12-24

**Active Run #9:** 51420503137; request commit 867f418083b807c0a9a2126585f8266f990debb1; job 158887571367. Latest poll still reports guest step 9 IN PROGRESS; no artifacts yet.

## Why another correction was required

Run #9 uses the older sequence: A0 is built, then A1, then static inspection occurs. That does not satisfy the explicit Owner requirement to accept A0 independently before starting A1. Run #9 predates this correction and will be reported as such, regardless of its eventual result.

## Strict A0-before-A1 gate published for RETRY-10

The new guest sequence is:
1. Build A0.
2. Run inspect_a0_guest.py in the OpenIndiana guest.
3. Only a zero exit from the independent gate permits build_one A1.

The gate independently checks the exact A0 source export; complete nonempty regular .o/.d pairs; 158/292 TU and object counts; absence of A1-only ADLN objects; six successful Solaris ld -m link invocations; each concrete linker argv against its module object inventory; map presence, size and SHA; six ELF64 AMD64 KMODs, expected dependencies and entry symbols; relocation type allowlist; drm_core CTF and drm_device; Rust archive/dep-info/link argv/map/final ELF linkage; and A0 negative control for gem_reservation_owner.rs. It writes A0-specific .o and .d SHA-256 manifests and A0-independent-acceptance.json even when individual checks fail.

The final host inspect_a01.py now refuses A0/A1 acceptance unless this exact guest receipt exists and is PASS. Workflow host controls compile the script and tests enforce the gate order and isolated import setup.

**Key commits:** A0 inspector 14c3a943bf45480250c80091a5c9d0ab58cc9bd1; guest order bd26f740bec6a76cd50c8679f0fa89316636d69b; host py_compile wiring 709f5c4d8fa556e80c49fe27bc836e8c3a0538d3; final host inspector 683f98d9c22dd0c1d32f8f168493285f0a29303f; manifest hashing c6ddc8274834d06ae2832e927b0dda2cb2e285dd / f7fee84bae7797028f44c23fc2e621fef1ca31d2; final regression 18f3d42e8f783fd45edeef8ff56bbeb4554af12b; detailed report gpu-n150/docs/GPU-RUN012-RETRY10-A0-PREACCEPT-GATE-RU.md.

**Gate status:** implemented and published, NOT YET EXECUTED. It requires a fresh RETRY-10 / logical attempt 11 after Run #9 finishes. Do not start a parallel guest.
---

# GPU-RUN012 · RETRY-9 guest active; strict A0-before-A1 gate added for next retry · 2026-12-24

**Active Actions Run #9:** [51420503137](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51420503137)  
**Request SHA:** `867f418083b807c0a9a2126585f8266f990debb1`; RETRY-9 / attempt 10.  
**Job:** `158887571367`.

## Current verified Run #9 state

- Host-control tests — PASS.
- Immutable request/approved parent validation — PASS.
- QEMU install — PASS.
- Actual KVM preflight — PASS.
- Full pinned source/SDK/VM input preparation — PASS.
- OpenIndiana guest step — IN PROGRESS at last poll.
- Artifacts not yet available. Guest logs endpoint temporarily returns BlobNotFound while the job remains active.

The current run uses the request-commit checkout, so its guest script does not include the new independent A0-before-A1 gate described below. Do not claim that gate ran in Run #9.

## Additional protocol defect found and corrected for the next immutable attempt

The current guest script used `build_one A0; build_one A1`, while the full A0/A1 ELF and dependency inspection ran only after the guest had completed both builds. That did not satisfy the Owner's explicit requirement for independent A0 acceptance before A1 starts.

A separate fail-closed in-guest gate has now been added:
- `gpu-n150/ci/inspect_a0_guest.py` checks the A0 source export hashes; complete nonempty regular .o/.d one-to-one pairing; reviewed headless/display TU/object counts; absence of the seven A1-only ADL-N objects; exactly six successful Solaris `ld -m` invocations; each linker's concrete object argv against the exact object inventory; nonempty maps and their SHA-256; six final ELF headers, KMOD metadata, expected NEEDED providers, entry symbols, relocation class; drm_core CTF presence/content; Rust `drm_module.a` hash and source/archive/final-link trace; and A0-only negative control for `gem_reservation_owner.rs`.
- `guest_a01.sh` now calls the inspector between `build_one A0` and `build_one A1`. Its nonzero exit stops the guest before any A1 build command.
- The script explicitly inserts its own CI directory into `sys.path`, since it is invoked using Python isolated mode `-I`.
- The host-side final `inspect_a01.py` now requires the A0 guest receipt `A0-independent-acceptance.json` with exact schema/source_set/result=PASS and includes it in the final acceptance report.
- Regression coverage checks the A0 → independent inspector → A1 order, the inspector's independent checks, isolated import path and final host-inspector requirement.
- Workflow host-controls py_compile list includes the new A0 inspector.

Published WIP/source commits for this next-attempt gate:
- `14c3a943bf45480250c80091a5c9d0ab58cc9bd1` — initial independent guest A0 inspector.
- `bd26f740bec6a76cd50c8679f0fa89316636d69b` — run gate before A1 in guest script.
- `709f5c4d8fa556e80c49fe27bc836e8c3a0538d3` — compile inspector in host controls.
- `112218b38895667cfc4452b5082be261769ac8b6` — regression for A0-before-A1 ordering and checks.
- `f0ef6c202bb480b0cb5a8d911665efa9fb4a3865` — corrected evidence output roots.
- `6dca205b120a41e30cd8139181dc4e491ca19d04` — isolated import path fix.
- `d5f8af9b11b4ba816647be6f5fdeb93bfa047914` — regression for explicit isolated import path.
- `683f98d9c22dd0c1d32f8f168493285f0a29303f` — final host inspector requires guest A0 gate.
- `04809aceffb9907cea084ffd0ae20b4371a35905` — regression for final A0 gate requirement.

This is not yet a qualified gate: it must run successfully under a fresh immutable request, and the final A0/A1 host inspection must also pass.

## Next

1. Monitor Run #9 to completion and verify its actual facade C/Rust step outputs and native A0/A1 outcome.
2. Download/checksum Run #9 artifacts before interpreting any failure.
3. Issue RETRY-10 / logical attempt 11 only after Run #9 is complete; preserve old requests and exact ancestry.
4. RETRY-10 must use the new independent A0 guest gate and require A0 PASS before A1 begins.

**Native A0/A1:** NOT YET PASS. **Driver load/attach:** NOT RUN. **Display/2D, 3D/Mesa, video decode and physical CHUWI:** NOT TESTED.
---

# GPU-RUN012 · RETRY-9 launched; source preparation running · 2026-12-24

**Current request commit:** `867f418083b807c0a9a2126585f8266f990debb1`.  
**Approved parent / `approved_head`:** `22e86782294845a7d8b14ef1576a2d79b5d94f1c`.  
**Request path:** `gpu-n150/ci/requests/run012-a01-retry-9.json`; request ID `RUN012-A01-OWNER-GO-RETRY-9`; logical attempt 10. The commit adds exactly this one file; ancestry and remote ref verified. No CI-skip marker was used.
**Actions Run #9:** [51420503137](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51420503137), job `158887571367`.

## Live Run #9 checkpoint

- Exact request checkout — PASS.
- Host-control suites, Python compilation and shell syntax — PASS (complete suite logs will be captured in the artifact).
- Request authorization / exact-parent / immutable one-shot validation — PASS.
- QEMU install — PASS.
- Runner KVM preflight — PASS.
- Pinned source, SDK and VM input preparation — IN PROGRESS.
- OpenIndiana guest — pending.

The corrected guest script now generates the native C facade fixture with the pinned FACADE_CHECK_FLAGS before Rust comparison. Regression tests enforce the fixture ordering and nonempty output. Run #9 is the first execution of this correction.

Do not launch a duplicate. Next poll job `158887571367`; when preparation passes, verify guest ONBld .23356 and that facade C → Rust checks pass. Only after these gates should A0 module dmake compile/link start.

Run #8 remains recorded as a preflight failure; do not erase it. No A0/A1 driver ELF/.o/.d exists from Run #8. Native A0/A1 remains NOT PASS; runtime, driver load/attach, RUN013, display/2D, 3D/Mesa, video decode and physical CHUWI remain NOT RUN / NOT TESTED.
---

# GPU-RUN012 · RETRY-9 armed after Run #8 facade fix · 2026-12-24

**Verified code fix commits:**
- `41ed5b3cdc15ab63797c1a54bf6970de200a2730` — generate native C facade fixture before Rust comparison.
- `19a0838939bb838fea0dcd36cdb525b466e4f476` — regression test for facade fixture ordering.
**Run #8:** 51399952849, request `d774064393133616e1478f5c00a5c140e91e859f`, failed at `facade-rust`; detailed report and artifacts are indexed below.

## RETRY-9 contract

- Request path: `gpu-n150/ci/requests/run012-a01-retry-9.json`.
- Request ID: `RUN012-A01-OWNER-GO-RETRY-9`.
- Logical attempt: 10.
- Contract constant commit: `367f736ccc0e0b13a9b7354c768178150b8f3b1d`.
- Template commit: `598926daee72996af3aa650a7191bfa8d147cf01`.
- Workflow trigger commit: `de8bb6fd5efc5526ee5062cdc1744c5f35be87dd`.
- All previous request paths remain immutable. No RETRY-9 request commit has been made yet; it must contain only the new request JSON, use the exact parent as `approved_head`, and have no CI-skip marker.

## Run #8 evidence and exact failure

Actions Run 51399952849 / job 158816395671 completed FAIL_OR_INCOMPLETE. Guest confirmed OI 2026.10 amd64, ONBld .23356, GCC 14.3.0-oi-4, GCC 10.5.0-oi-3, Solaris ld 5.11-1.1793. Gate bootstrap/setup/UTS rc=0; DDI C/Rust probe matched 81 items; UAPI matched 111 sizes, 497 offsets and 121 ioctl values. The one failure was the missing `target/check/facade-gcc.out` fixture before the Rust facade checker. A0 module compile/link did not start.

Evidence ZIP `17695690917`: SHA-256 `1354585c8e98c7c114d40c292de480844891c873e74c9c19ceb88d60953bfe23` (95/95 internal checksums pass). Outputs ZIP `17695456093`: SHA-256 `7ccf9249fa082560b23fc82e4f97a68298e96e8090cd50d5728039e200852701` (31/31 pass). Per-module .o/.d lists are empty; no driver ELF.

Reports:
- `gpu-n150/docs/GPU-RUN012-RUN8-FACADE-FIX-REPORT-RU.md`
- `gpu-n150/evidence/run012/51399952849/README.md`

## RETRY-9 next operation

Recheck remote HEAD and current Actions. If no RETRY-9 run exists, create exactly one immutable request-only commit with parent-exact approved_head and no CI-skip marker. Verify workflow run by exact SHA. Require all host controls, request validation, QEMU/KVM, source preparation, guest identity, Gate SDK and facade preflight to pass before A0 begins. After A0 compile/link, perform independent A0 acceptance before A1. Do not mark the driver build or runtime as PASS from SDK/UAPI checks.

**Milestone status:** Gate SDK build PASS in Run #8; Native A0/A1 driver build NOT PASS; driver module ELF/CTF NOT RUN; VM runtime/driver load/attach NOT RUN; display/2D, 3D/Mesa, video decode and physical CHUWI NOT TESTED.
---

# GPU-RUN012 · Run #8: OpenIndiana guest and Gate SDK PASS; facade fixture ordering fixed · 2026-12-24 (Run finished 2026-12-23 18:43:45 UTC)

**Verified source/test head:** `19a0838939bb838fea0dcd36cdb525b466e4f476`.  
**Run #8:** [51399952849](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51399952849), request commit `d774064393133616e1478f5c00a5c140e91e859f`, logical attempt 9, job `158816395671`.

## Run #8 factual result

The corrected local prepared VM action worked. Guest identity confirmed:
- OpenIndiana Hipster 2026.10, amd64, four online CPUs, 8192 MiB.
- Runtime kernel `SunOS 5.11 illumos-b566148705` (dirty build identifier; not the target Gate source pin).
- ONBld `developer/build/onbld@0.5.11-2026.0.0.23356`.
- GCC 14.3.0-oi-4 and GCC 10.5.0-oi-3.
- Solaris Link Editors 5.11-1.1793, /usr/bin/dmake and onbld ELF/CTF tool paths.

The pinned target Gate SDK was built in the guest successfully:
- gate-bootstrap rc=0;
- gate-setup rc=0;
- gate-uts rc=0.
- Gate source/target pin remained `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`, non-DEBUG.
- Native C/Rust DDI ABI probe matched 81 layout items.
- UAPI comparison passed: 111 sizes, 497 offsets and 121 ioctl numbers identical, 729 lines compared, zero differences.
- virtgpu-v1, virtgpu-v2 and UAPI Rust checks rc=0.

**Failure:** guest stopped at `facade-rust` because `target/check/facade-gcc.out` did not exist. The guest script called xtask before generating the C-produced fixture. The pinned upstream `usr/src/tools/build/check.sh` demonstrates the required order: compile `usr/src/tools/facade/facade_layout.c` with `FACADE_CHECK_FLAGS`, extract its `@@` records to `target/check/facade-gcc.out`, then run xtask `facade-check`. This was a build orchestration defect; no source ABI mismatch was reported.

A0/A1 driver module dmake compile/link did **not** start. The partial collector returned nonzero because required objects/dependencies/ELFs were absent; object and dependency inventories are empty. Independent A0/A1 ELF/CTF inspection and post-VM KVM verification were skipped. NATIVE BUILD remains NOT PASS.

## Run #8 evidence

- Evidence artifact `17695690917`, 1,204,193 bytes, SHA-256 `1354585c8e98c7c114d40c292de480844891c873e74c9c19ceb88d60953bfe23`; downloaded ZIP and all 95 internal SHA256SUMS entries verified.
- Outputs artifact `17695456093`, 8,280,666 bytes, SHA-256 `7ccf9249fa082560b23fc82e4f97a68298e96e8090cd50d5728039e200852701`; downloaded ZIP and all 31 internal SHA256SUMS entries verified.
- The outputs archive contains pinned source proofs and SDK provider binaries, but no driver .o/.d or driver ELF outputs.

## Published correction

- `41ed5b3cdc15ab63797c1a54bf6970de200a2730` — `guest_a01.sh` now generates `target/check/facade-gcc.out` using the pinned illumos `FACADE_CHECK_FLAGS` recipe before running Rust facade-check, requires the generated fixture to be nonempty, and retains the independent target-SDK facade compilation.
- `19a0838939bb838fea0dcd36cdb525b466e4f476` — regression test enforces C fixture generation → nonempty check → Rust comparison → target-SDK facade check.

The Run #8 failure report and per-run evidence index are being published in `gpu-n150/docs/` and `gpu-n150/evidence/run012/51399952849/`.

## Next one-shot attempt

Advance the request contract to RETRY-9 / logical attempt 10, add a matching immutable template and workflow path, then publish exactly one new request file with `approved_head` equal to its exact parent. The request commit must not carry a CI-skip marker. Verify the host suite, source preparation, actual guest and continue through A0 native dmake, independent A0 acceptance, then A1.

**Remaining qualification:** Native A0/A1 module build NOT RUN; ELF/CTF driver inspection NOT RUN; VM runtime/driver load/attach NOT RUN; RUN013, display/2D, 3D/Mesa, video decode and physical CHUWI NOT TESTED.
---

# GPU-RUN012 · RETRY-8 entered OpenIndiana guest step · 2026-12-23 23:00 +0500 (18:00 UTC)

**Verified remote HEAD before this checkpoint:** c58008b4cdafcd3dbd4def2aa9725334be637219.  
**Actions Run #8:** https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51399952849  
**Request commit:** d774064393133616e1478f5c00a5c140e91e859f (RETRY-8 / attempt 9)  
**Job:** 158816395671.

At the latest GitHub step poll:
- Host-control tests — PASS.
- One-shot request validation — PASS.
- QEMU install — PASS.
- KVM preflight — PASS.
- Full source/SDK/VM input preparation — PASS.
- OpenIndiana guest build step — IN PROGRESS.

This is the first attempt using the corrected local .gpu-vm launcher generated by prepare.py::machine(), which pins AnyVM builder 2.1.6. Job-log retrieval returned transient BlobNotFound while the job remains active, so the actual selected builder version and guest ONBld FMRI are not yet independently observed. Do not claim guest identity or native build PASS until guest log proves builder 2.1.6 and FMRI .23356, then reports real compiler/dmake steps.

Do not launch a duplicate RETRY-8. Continue polling the existing job. If it fails, download and verify evidence before another correction.
---

# GPU-RUN012 · Run #7 root cause corrected: stock AnyVM builder bypassed pinned 2.1.6 launcher · 2026-12-23 22:55 +0500 (17:55 UTC)

**Verified branch head before this journal update:** d774064393133616e1478f5c00a5c140e91e859f.  
**Run #7:** https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51395923925, request 22e356825f08e8f5a395ed59f68e333ccae14633, job 158802376298. Guest identity failed before any compiler/dmake invocation.

## Root cause established by a matched historical comparison

Run #7 used upstream vmactions/openindiana-vm@b066... directly. Its job log states:
- Using BUILDER_VERSION: 2.1.5;
- --builder 2.1.5;
- package snapshot from release v2.1.5;
- installed ONBld FMRI developer/build/onbld@0.5.11-2026.0.0.23349:20261101T115226Z.

The existing prepare_a01.py already calls common.machine("A1-R01"). That function in gpu-n150/ci/prepare.py builds a disposable local action at .gpu-vm from the exact vmactions commit, verifies the AnyVM v0.7.5 script and the pinned image pieces, and patches conf/202610-build.conf from stock BUILDER_VERSION 2.1.5 to pins.json value 2.1.6. However the workflow bypassed this prepared local action by invoking the stock upstream action directly.

Independent historical proof: successful A0-R06 Run 50152252293 used that prepared local .gpu-vm; its AnyVM invocation logged --builder 2.1.6. The R06 evidence captured ONBld FMRI developer/build/onbld@0.5.11-2026.0.0.23356:20261103T223658Z, GCC 14.3.0-oi-4, /usr/bin/dmake, /usr/bin/ld, and /opt/onbld/bin/i386/ctfconvert. Its decompressed guest image SHA-256 was 9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82, exactly matching Run #7's VM image SHA. R06 package snapshot file SHA-256 3d7df320ab6be7d41acaa632e2af980b312cf7b1cba3e68b53c8fce058640ee7; R06 evidence artifact ID 17162424737, ZIP SHA-256 ffa333d54678ff1d21baabf6d25e79446a0750ee140dd7b8241a958adc719697.

Therefore the .23349 package is a consequence of invoking the wrong launcher/builder snapshot, not evidence that the pinned qcow2 image should be re-pinned to a different ONBld package. Do not weaken the version gate to accept .23349.

## Corrective commits now published

- 6914c197d081c2d03c700041a2a2a4f36fbc9b12 — dedicated workflow uses the prepared local action ./.gpu-vm, with the same token: '' input used by the earlier successful workflow. The action is created during prepare_a01.py before the VM step.
- 956b33fcd766e81e0506cc3ebf3d3b4a222411ee — guest identity restores the exact known-good ONBld FMRI .23356.
- 0233580b911f46a9860460ee92e50adf66036c91 — GUEST_ONBLD_FMRI_PREFIX contract constant restores .23356.
- 4ca19c9d2f5e38aac7d382bb05b339b5ce160f6f — regression tests assert the A0/A1 workflow uses the prepared local action, prepare_a01.py creates it through common.machine("A1-R01"), prepare.py patches builder 2.1.5 → pinned 2.1.6, and the guest still requires .23356.

The source/test corrections are published; their Actions verification is pending in Run #8.

## RETRY-8 is active

Request commit d774064393133616e1478f5c00a5c140e91e859f adds exactly gpu-n150/ci/requests/run012-a01-retry-8.json, with ID RUN012-A01-OWNER-GO-RETRY-8, logical attempt 9, and approved_head=66634d6b877d49b117276215b6b5a43120d5d4f1, its exact parent. No CI-skip marker was used.

**Actions Run #8:** https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51399952849, job 158816395671. At last check, checkout, host-control tests and owner request validation PASS; QEMU install was IN PROGRESS; KVM, source preparation and guest were pending. Do not launch a duplicate.

## Run #7 artifacts

- Evidence artifact 17690420812, SHA-256 82d101059b4d7a223db424e06ca039db462726e9d167597e7738b29ad0da3fa8; ZIP SHA checked, all 36 internal entries PASS.
- Outputs artifact 17690081490, SHA-256 48896674c76b9d38c6088f75eef56982fa1e87eb93307624451c7b1ca7006995; contains only status/checksum metadata, no native ELF/object output.
- VM image SHA-256 9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82.

**Native A0/A1:** NOT RUN in Run #7. **Guest dmake/compiler/link:** NOT RUN in Run #7. Continue with Run #8 and inspect its exact guest builder version before accepting identity. All DMA/PCI/GGTT/PPGTT/retirement/quarantine/boot safety invariants remain mandatory.
---

# GPU-RUN012 · Run #7 guest identity failed on stale ONBld package pin; RETRY-8 prepared · 2026-12-23 22:50 +0500 (17:50 UTC)

**Verified remote HEAD before this journal update:** `3957ee0e923338313f18e0e730891dc7800de822`.  
**Run #7:** [51395923925](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51395923925), request `22e356825f08e8f5a395ed59f68e333ccae14633`, job `158802376298`, attempt 1.  
**Result:** FAIL_OR_INCOMPLETE in guest identity preflight; no native compiler/dmake invocation.

## Run #7 actually completed

Host and source gates:
- QEMU/KVM protocol tests 6/6 PASS.
- A0/A1 contract tests 15/15 PASS.
- Partial collector 1/1 PASS.
- Linker map 3/3 PASS.
- Rust trace 2/2 PASS.
- Object/dependency 9/9 PASS.
- Independent inspector 4/4 PASS.
- Evidence seal 2/2 PASS.
- Request ancestry/pins PASS.
- QEMU install PASS: QEMU 8.2.2, binary SHA-256 `774bfda7b6e41beece5b3abff3568b08b268e0df126eb3b301c1d533a25f2510`.
- KVM preflight PASS: `/dev/kvm` accessible, API 12, KVM-only QEMU smoke PASS, QMP `enabled=true/present=true`, TCG forbidden.
- Source/SDK input preparation PASS: exact pinned illumos-drm/gate inputs, cargo vendoring, A0/A1 stage-pair proof and archives transferred.

The real VM action was invoked. `qemu-guard.jsonl` shows the VM launcher actual argv included `-machine pc,accel=kvm` and decision `ACCEPT_KVM`. The post-VM KVM verification step was skipped because the guest command exited early; therefore record KVM runner/preflight PASS and guarded VM invocation, but do not claim the separate post-VM verification PASS.

## Exact guest blocker

The guest was OpenIndiana Hipster 2026.10 x86_64, 4 vCPU, 8192 MiB. Runtime kernel reported `illumos-336772c3cc`; target SDK source pin remains `illumos-gate@c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`.

All required executable tool paths passed the preceding `command -v` loop, including `/usr/bin/dmake`, `/usr/bin/ld`, GCC 14, GCC 10 and onbld CTF tools. The identity script then required ONBld FMRI `...23356`, while the fixed 202610 qcow2 actually has:
`developer/build/onbld@0.5.11-2026.0.0.23349:20261101T115226Z`.

That exact grep failed at phase `guest-identity`, exit 1. No SDK Gate build, Rust install in guest, UAPI/facade compilation, dmake, compiler invocation or native module link occurred. This is a guest-image package-pin mismatch, not a driver source/compiler defect. The runtime kernel differs from target source commit; runtime ABI remains UNVERIFIED.

## Preserved evidence

Evidence artifact `17690420812`: size 36,504 bytes; SHA-256 `82d101059b4d7a223db424e06ca039db462726e9d167597e7738b29ad0da3fa8`; downloaded ZIP SHA matched and all 36 internal checksum entries passed.  
Outputs artifact `17690081490`: size 1,306 bytes; SHA-256 `48896674c76b9d38c6088f75eef56982fa1e87eb93307624451c7b1ca7006995`; internal checksum passed.  
VM image SHA-256 `9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82`.  
QEMU guard logs show the preflight KVM smoke and actual VM invocation both accepted only with `accel=kvm`; no TCG invocation.

## Published correction and current next request

The guest now matches the exact ONBld package in the pinned 202610 image, records package metadata, guest kernel/release, GCC 14/GCC 10/dmake/linker versions and SHA-256 for the guest build tools. It requires `sha256sum` and retains exact tool-path and GCC version checks. The target Gate SDK remains independently pinned to source commit `c893fd03ad`; changing the image ONBld package expectation does not relax the source pin.

Current source blobs:
- `guest_a01.sh`: `c1bff0cf9d5658ab79743968792fb234b9f948f7`
- `a01_contracts.py`: `cc891218af1070eab2e1abd22e78b95cdaf897e6`
- `test_a01_contracts.py`: `05058314cb211d4bcfa12a69b291cbbd7afaeeac`
- RETRY-8 template: `95a848c33df0b156ec7c947ab04a7dbe47ca881f`
- A0/A1 workflow: `ed742149a85380a952a29a9affb93f7a117743e0`

One-shot contract is RETRY-8 / logical attempt 9. Next request-only commit must add exactly `gpu-n150/ci/requests/run012-a01-retry-8.json`, with `approved_head` equal to its exact parent, unchanged owner authorizations/source pins, and a commit message without CI-skip markers. RETRY-7 and earlier requests stay immutable.

**Qualification matrix:** host suite PASS in Run #7; request/source preparation PASS; KVM preflight PASS and guarded VM launch accepted; guest identity FAIL before build; OpenIndiana native A0/A1 NOT RUN; ELF/CTF and OI `.o/.d` NOT RUN; module load/attach NOT RUN; RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI NOT TESTED.
---

# GPU-RUN012 · RETRY-7 source preparation PASS; OpenIndiana guest build started · 2026-12-23 22:39 +0500 (17:39 UTC)

**Verified request commit:** `22e356825f08e8f5a395ed59f68e333ccae14633`.  
**Request ID:** `RUN012-A01-OWNER-GO-RETRY-7`, attempt 8.  
**Approved parent:** `5a38d8f62c9e8e75ec68454c200d7601147222e9` (exact request parent).  
**Actions Run #7:** [51395923925](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51395923925).  
**Job:** `158802376298`.

## Live verified gate results

GitHub Actions step state currently reports:
1. Checkout exact request commit — PASS.
2. Evidence initialization — PASS.
3. All host-control test suites, Python compilation, target tool checks and shell syntax — PASS (exact individual counts are pending complete job logs).
4. Owner request and immutable ancestry validation — PASS.
5. QEMU runtime installation — PASS.
6. Actual runner KVM preflight and fail-closed wrapper — PASS.
7. Verify request, pinned sources, full A0/A1 trees and VM inputs — PASS.
8. Build A0 then A1 in disposable OpenIndiana amd64 guest — **IN PROGRESS**.

The job has therefore passed source preparation and started the actual OpenIndiana guest step. This is not yet a native build PASS. The post-VM KVM verification, independent ELF/CTF/dependency inspector and evidence seal remain pending. No A0/A1 artifacts are accepted until those checks finish.

## Run evidence in progress

No final Actions artifact is available yet because the job is still running. Keep checking job `158802376298` and run `51395923925`; record the full guest build logs, compiler versions, dmake logs, .o/.d inventory, linker argv/maps, Rust trace, ELF/CTF and independent acceptance when uploaded.

## Next

Allow the already-started guest operation to complete; do not launch a duplicate. Verify actual guest used KVM without TCG fallback. Require A0 independent inspection before A1 acceptance. After Run #7 completes, update state from measured logs and artifacts. If it fails, preserve its artifact and apply a root-cause fix with a new request path; if A0/A1 pass, continue to production integration and runtime gates under the Owner's ultimate order.

**Still NOT YET QUALIFIED:** VM runtime/driver load, display/2D, 3D, Mesa/OpenGL, video decode and physical CHUWI functionality.
---

# GPU-RUN012 · RETRY-7 stale assertion correction published · 2026-12-23 22:32 +0500 (17:32 UTC)

**Verified remote HEAD before this journal checkpoint:** `5a38d8f62c9e8e75ec68454c200d7601147222e9`. Direct branch-ref lookup confirms this was the latest published commit; the latest history contains the Run #6 failure record, assertion correction, RETRY-7 constants/template/trigger and journals. No RETRY-7 request file or Actions Run #7 exists yet.

## Run #6 — verified failure

Actions Run `51394843909`, request commit `34745d2be5de0dcd3b04d6ea8d5563ee9f70cdc8`, job `158798662431`, attempt 1. KVM protocol tests 6/6 PASS; contract suite 14/15 PASS. The stage_pair normalizer positive/negative tests passed. One stale test still asserted the old direct manifest equality expression, which no longer exists because prepare_a01.py now calls stage_pair_manifests_match(...). The run stopped in host controls; QEMU/KVM request validation and VM were skipped.

Evidence artifact `17687059182`: downloaded ZIP SHA-256 `fa5f4772296a956afe3139570b40f29e561b99eab13a8b024baf1f38edfe756c`; all internal SHA256SUMS entries passed.

## Correction already published by the current branch

- Commit `33afab1c7a84955fd4ab6b6dee6f44bf6ced3e33`: replaced the obsolete assertion with `stage_pair_manifests_match(receipt.get("manifests"))`.
- Commit `bf109577eabf23a0007ac232b7afe6efaa64f54f`: advanced one-shot contract to RETRY-7 / attempt 8.
- Commit `0649e2c2f98b14ead2a76011ec7d9f3f07955489`: added RETRY-7 template.
- Commit `7c3246cf3e19e98741b6e2bcc327357724045ad0`: added RETRY-7 workflow trigger.
- Commit `5c21a7287660d969dcc363168e143faae8d77755`: published root state with these facts.
- Commit `59ca1905069247aa1825a39a8eae6568dedfd4ee`: current-state journal checkpoint.
- Commit `5a38d8f62c9e8e75ec68454c200d7601147222e9`: separate Run #6 correction report.

Verified source blob SHAs at the current HEAD:
- `a01_contracts.py`: `992136fd579e27a372ca24487a77142dcf2c32be` (RETRY-7 / attempt 8).
- `test_a01_contracts.py`: `62fbd5d235f85af879d5cbb8aacf0ea08abe040b` (current helper assertion plus JSON manifest mismatch tests).
- `prepare_a01.py`: `5be2e0eceb379c5883c6ffcdc445d17246fb106a` (uses strict normalizer).
- RETRY-7 template: `3f24b930d51d97b6ef0bf69ac912884f292490d4`.
- Workflow: `f694dea3217deb0e7d461c7a965b1525b393e86e` (retry-7 path filter).

## Next action

No new request has yet been created. Re-check remote branch HEAD before the request-only operation. Create exactly one new path `gpu-n150/ci/requests/run012-a01-retry-7.json` with request ID `RUN012-A01-OWNER-GO-RETRY-7`, attempt 8, approved_head equal to the exact parent, unchanged approved pins and explicit owner authorization values. The request commit message must contain no [skip ci] / [ci skip]. Then verify Run #7 exists for that exact SHA and inspect the complete host suites plus source preparation. Previous request files remain immutable.

**Native A0/A1:** NOT RUN. **OpenIndiana guest:** NOT RUN. **ELF/CTF:** NOT RUN. **Driver load/attach:** NOT RUN. **RUN013 and physical CHUWI:** NOT RUN / NOT TESTED.
---

# GPU-RUN012 · RETRY-6 stale assertion corrected; RETRY-7 prepared · 2026-12-23 22:31 +0500 (17:31 UTC)

**Verified source head:** 7c3246cf3e19e98741b6e2bcc327357724045ad0.

**Run #6:** 51394843909 / request 34745d2be5de0dcd3b04d6ea8d5563ee9f70cdc8. Host-control QMP suite 6/6 PASS. A01 contract tests 15 total, 14 PASS / 1 FAIL. The new JSON manifest normalizer regression passed. Only stale source-text assertion remained: test_stage_pair_runs_after_locked_vendor_and_before_checkout_removal expected direct receipt list/tuple equality, while prepare_a01.py now calls stage_pair_manifests_match(receipt.get("manifests")). Evidence artifact 17687059182, SHA-256 fa5f4772296a956afe3139570b40f29e561b99eab13a8b024baf1f38edfe756c; all internal checksums verified. QEMU/KVM/request validation and source preparation were skipped.

**Fix:** test assertion now expects the actual normalizer call and retains the sequencing checks (Cargo vendor -> stage_pair -> remove checkout). Request contract advanced to RETRY-7 / attempt 8:
- path gpu-n150/ci/requests/run012-a01-retry-7.json;
- ID RUN012-A01-OWNER-GO-RETRY-7;
- template gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-7.json;
- workflow path filter contains retry-7.

**Next:** record journals, create exactly one new request file with approved_head equal to the exact parent, and a commit subject without [skip ci] / [ci skip]. Then inspect the exact Actions run. Host test correction and manifest normalization remain NOT YET RE-EXECUTED. A0/A1 and all native/runtime/hardware stages remain NOT RUN.

**Safety/history:** RETRY-6 and all older request files remain immutable; no changes to legacy replay request/workflow, no force push/reset/rebase, no hardware operations, all platform safety invariants preserved.
---

# GPU-RUN012 · Run #6: manifest normalizer tests pass; stale source assertion failed · 2026-12-23 22:29 +0500 (17:29 UTC)

**Actions Run #6:** 51394843909; request commit 34745d2be5de0dcd3b04d6ea8d5563ee9f70cdc8; job 158798662431. Result FAIL in host controls; QEMU/KVM/request validation and source preparation were skipped.

**Host results:** QMP/KVM protocol tests 6/6 PASS. A01 contract tests ran 15 tests, 14 PASS and one FAIL. The new stage_pair JSON manifest normalizer test passed, including bad count, wrong digest, missing key, extra key and bool count rejection. The failing test was a stale static assertion in test_stage_pair_runs_after_locked_vendor_and_before_checkout_removal: it still searched for the old expression receipt.get("manifests") == STAGE_PAIR_MANIFESTS instead of the new stage_pair_manifests_match(...) call. No defect in the normalizer was shown.

**Evidence artifact:** 17687059182; size 8,546 bytes; SHA-256 fa5f4772296a956afe3139570b40f29e561b99eab13a8b024baf1f38edfe756c. Independently downloaded ZIP matched the digest; every SHA256SUMS.txt entry PASS. Run URL https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51394843909.

**Next:** replace the stale assertion with a check for stage_pair_manifests_match(receipt.get("manifests")) while preserving checks that vendor precedes staging and staging precedes checkout cleanup. Run corrected host tests under a new immutable request path RETRY-7 / attempt 8 (the RETRY-6 request is immutable). No request or source pins are edited. QEMU/KVM and VM did not run in Run #6.

KVM gate remains PASS from Run #5, but this request did not reach actual KVM. Native OpenIndiana guest, A0/A1, ELF/CTF, driver load/attach, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI remain NOT RUN.
---

# GPU-RUN012 · strict stage_pair JSON manifest normalizer; RETRY-6 armed · 2026-12-23 22:26 +0500 (17:26 UTC)

**Verified source head:** 4b87cbb20e6a73cf3981be1eeef1e633c4a90132. Branch sync check will be repeated before the request-only commit.

## Run #5 factual outcome

Actions Run 51393329976 / job 158793386053 failed in input preparation after all host controls, request validation, apt QEMU installation and real KVM preflight passed. The runner had accessible /dev/kvm, KVM API 12, KVM-only QEMU smoke PASS, and QMP enabled=true/present=true. TCG remained forbidden.

All suites passed: QMP 6/6; A01 contract 14/14; partial collector 1/1; linker map 3/3; Rust trace 2/2; object/dependency 9/9; inspector 4/4; sealing 2/2. Python compile, readelf/objdump checks and Bash syntax checks passed in the complete host-controls step.

stage_pair.py proved exact A0 and A1 inventories and a successful reverse:
- A0: 1579 files, SHA-256 7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893.
- A1: 1594 files, SHA-256 98383e0684c8213a5d175084bca3cc21dece667628683a66fc59fe924679b53d.
- Reverse tree: 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.

Failure was a Python representation mismatch: JSON receipt pairs are lists, expected pinned pairs are tuples. Exact values matched. No OpenIndiana VM or native build started.

## Fix published

- Added stage_pair_manifests_match() in a01_contracts.py. It requires the exact A0/A1 key set, a two-element list/tuple, a true integer count, lowercase 64-hex digest and exact tuple equality to pinned constants. Missing, extra, malformed or changed values fail.
- prepare_a01.py now calls the normalizer instead of comparing JSON lists directly to tuples.
- test_a01_contracts.py now tests JSON round-trip success, bad count, bad digest, missing module, unexpected module and invalid bool count.
- Next one-shot contract: RETRY-6 / attempt 7. New template and workflow path are published. RETRY-5 and prior request files remain immutable.

**Next:** run fresh RETRY-6 request commit without CI-skip marker; verify host tests and stage_pair manifest normalization. Then continue guest prep; after success start OpenIndiana VM, native A0, independent inspection, then A1.

**Artifact:** Run #5 ID 17688317958; SHA-256 7e316c5c1deda81b1f7537fb4de5d225169457d456b65ca195b4480deec0087a; internal checksum manifest verified. Run URL https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51393329976.

**Qualification:** KVM gate PASS; guest NOT RUN; A0/A1 NOT RUN; ELF/CTF NOT RUN; driver load/attach NOT RUN; RUN013, display/2D, 3D, Mesa, video decode, physical CHUWI NOT TESTED.
---

# GPU-RUN012 · Run #5 KVM PASS; stage_pair manifest type mismatch · 2026-12-23 22:23 +0500 (17:23 UTC)

**Actions Run #5:** 51393329976; request commit c4324f73b2fa80aafbcb598e4981091b2c81afed; job 158793386053. Result FAIL_OR_INCOMPLETE in source preparation step 8; guest/VM and native A0/A1 were not started.

## Completed gates

- QEMU install PASS: QEMU 8.2.2, package set from refreshed apt metadata; binary SHA-256 774bfda7b6e41beece5b3abff3568b08b268e0df126eb3b301c1d533a25f2510.
- Real KVM preflight PASS: /dev/kvm accessible; API 12; KVM-only QEMU smoke PASS; QMP query-kvm enabled=true/present=true; TCG forbidden.
- Owner request validation PASS: exact branch/request ancestry and pins; attempt 6; immutable request checks.
- Host tests PASS: QMP/KVM 6/6; A01 contracts 14/14; partial collector 1/1; linker map 3/3; Rust trace 2/2; object/dependency 9/9; inspector object/dependency 4/4; sealing 2/2. Python compile, readelf/objdump command checks and both guest shell syntax checks completed in the successful controls step.
- Pinned source stage_pair replay: A0 export 1579 files, manifest SHA-256 7d4264031055360fe46de9985c59bb24cf76eb272d040b1207e8a87b9acf4893; A1 export 1594 files, manifest SHA-256 98383e0684c8213a5d175084bca3cc21dece667628683a66fc59fe924679b53d; reverse returned tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.

## Exact source-preparation failure

prepare_a01.py failed at line 204 comparing receipt["manifests"] with STAGE_PAIR_MANIFESTS. The receipt is JSON-decoded and contains two-element lists, while the expected Python constants are tuples. Observed file counts and manifest hashes printed by stage_pair.py exactly match the expert pins; the comparison fails solely because JSON arrays do not compare equal to Python tuples. Do not alter the expected hashes/counts or weaken verification. Normalize the observed JSON arrays to tuple pairs and regression-test both exact match and altered/missing/extra values.

**Evidence artifact:** 17688317958; 27 files, 15,179 bytes, ZIP SHA-256 7e316c5c1deda81b1f7537fb4de5d225169457d456b65ca195b4480deec0087a. Every internal SHA256SUMS.txt entry verified. [Actions Run #5](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51393329976).

**Next:** add strict stage_pair manifest normalizer, use it in prepare_a01.py, add tests for JSON lists and wrong/missing/extra values. Publish fix and live journals as [skip ci], then create a fresh immutable RETRY-6 / attempt 7 request with a commit message that does NOT contain CI-skip markers. Run source preparation again; only after success may OpenIndiana guest and A0 begin.

A0/A1 build, native ELF/CTF, dependency generation on OI, driver install/load/attach, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI remain NOT RUN.

---

# GPU-RUN012 · RETRY-5 contract armed after RETRY-4 skip-ci mishap · 2026-12-23 22:16 +0500 (17:16 UTC)

**Verified remote HEAD:** 8e6ed66493d0e4294d799fd670fde4ccf2f6256e; branch compare reports exact equality and no concurrent changes.

**RETRY-4 handling:** request c05ea0961da13052d8a7239cbd576b630bebcd63 added only run012-a01-retry-4.json with approved_head 2b9eb4bab6c715549b75998c36b2a1c11855bb3a, but its commit message contained [skip ci]. GitHub commit-run lookup returned no workflow runs. The request remains immutable and is recorded as NOT TRIGGERED, not consumed by an Actions run.

**Current retry contract:** RETRY-5 / logical attempt 6:
- request path gpu-n150/ci/requests/run012-a01-retry-5.json;
- request ID RUN012-A01-OWNER-GO-RETRY-5;
- template gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-5.json;
- constants blob d0f96dc67f9d1f672cb1e1effda48ba77e9472fd;
- template blob pending exact readback;
- dedicated workflow trigger includes retry-5; workflow blob 267389580afd468760aca2d3a9cfcb3d9cd57ccf.

The Run #4 correction remains in the code: current request tests no longer load RETRY-2, test the current retry template derived from logical attempt, validate lower-case full 40-hex approved_head, assert exact approved parent and one-file immutable request commit, and exercise evidence sealing fail-closed behavior.

**Important publication rule:** the new RETRY-5 request commit MUST NOT contain [skip ci] / [ci skip] in its subject or body. Before it, refresh exact HEAD, set approved_head to that parent, and create only the request file. After push, immediately confirm an Actions run exists with head_sha equal to the request commit. Do not edit RETRY-4 or any older request.

**Host suite status:** NOT RUN after correction. The next Actions run must prove test suite results before QEMU/KVM. If tests fail, preserve artifact/logs, fix on branch, increment again with a fresh request path. Native A0/A1, guest, driver runtime, RUN013, display/2D, 3D, Mesa, video decode and physical CHUWI remain NOT RUN.

**Safety:** preserve VT-d/DMA, EFI/DMAR/RMRR, PCI ownership/lease, GGTT/PPGTT, submission/retirement, quarantine, boot and rollback. No force-push/reset/rebase and no unrelated branch modifications.
---

# GPU-RUN012 · RETRY-4 request not triggered — skip marker detected · 2026-12-23 22:15 +0500 (17:15 UTC)

**Remote HEAD:** c05ea0961da13052d8a7239cbd576b630bebcd63. Branch compare confirms exact equality with this commit.

**Finding:** request commit c05ea0961da13052d8a7239cbd576b630bebcd63 added only gpu-n150/ci/requests/run012-a01-retry-4.json, but its commit message accidentally included [skip ci]. GitHub commit workflow-run lookup for this SHA with event push returned an empty list. Therefore RETRY-4 was published but did not launch Actions. Do not label it started or consumed by the workflow. The request remains immutable and is not edited.

**Recovery:** prepare RETRY-5 / logical attempt 6 as a new immutable request path. Advance a01_contracts.py to retry-5/attempt 6, add matching RETRY-5 template, add only retry-5 to the A0/A1 workflow path filter, then update root/current-state journals. The next request-only commit must have NO [skip ci] / [ci skip] marker in its commit subject or body. approved_head must equal the exact parent HEAD; the request commit must add exactly one new request file. Check the Actions run by the exact new request commit immediately after push.

**Previous code correction remains published:** Run #4 stale RETRY-2 fixture replaced with dynamic RETRY template logic; new full SHA and one-shot ancestry assertions; sealing tests integrated. Host suite has not yet been executed after correction. Native A0/A1 and all later qualification remain NOT RUN.

**Safety and history:** no force-push/reset/rebase, no changes to consumed RETRY-3/RETRY-4 requests, no changes to legacy request.json or touchpad-standalone. Project Owner authorization continues; all hardware safety invariants remain mandatory.
---

# GPU-RUN012 · RETRY-3 fixture correction and RETRY-4 preflight · 2026-12-23 22:13 +0500 (17:13 UTC)

**Verified source checkpoint before this correction:** `9f02c7bae0116d35b829ed41f7c5e9e6673a8723`. Branch matched it exactly after the previous report. Run #4 was `51347852305`; exact failure was the stale RETRY-2 template referenced by `test_retry_uses_a_fresh_one_shot_path_and_monotonic_attempt`.

## Changes published (host checks not yet executed)

A series of fast-forward commits now advances the retry contract and tests:
- `f8daaeb6a9a5e53c07c83d32e3c7b4cd7576f74f` — `a01_contracts.py`: RETRY-4 path/ID, logical attempt 5, helper `is_full_commit_sha()`.
- `0b048a60941f5ff1030e43deab18d0b40f8ad11a` — `prepare_a01.py`: use the shared strict commit-SHA validator for `approved_head`.
- `89c788713acc046607bf25974c4f70b6fb509249` — `test_a01_contracts.py`: replace the stale RETRY-2 fixture lookup with a dynamically selected current retry template; add assertions for path, ID, attempt, pins, template placeholders, full SHA and one-shot parent/immutable-path controls.
- `cc07cb5b5884fbf7dfda3f20e05d0098e2015c71` — add `RUN012-A0-A1-RETRY-4.json` template (attempt 5; no launch approval).
- `447c7d60b1f80229eec4bb1c7fd8a4336057380e` — add the dedicated RETRY-4 request path to the A0/A1 workflow trigger.
- `dd984333cf02512cf9412257eaa4d75cccc40fde` — add `test_seal_a01.py` for incomplete-evidence fail-closed behavior and complete-gate sealing.
- `a8d718ef3bedf74db856fdd1e58168f8de4cdad9` — include sealing tests in the workflow host-control suite and `py_compile`.

Current file/blob identities:
- `a01_contracts.py`: `502e684b756250115c1415c6e2aef1782e0dc525`
- `prepare_a01.py`: `702905a06c7901f83d5723f3b01f31e3ce826d8d`
- `test_a01_contracts.py`: `ddcd15dab3ec3fef9ec3aabeb97e6c8b02f01853`
- `RETRY-4.json` template: `0d53550ebba348b222534297fb9653e63528e7eb`
- `test_seal_a01.py`: `0b27fa98b0d9061300ecd30e5b1245645c7c9df3`
- A0/A1 workflow: `44feabc95da20024d63ca6a6a73a13a45a903313`

The previous RETRY-3 request and all older request files remain unchanged. The dedicated workflow still triggers only on one-shot request paths; these code/template commits did not trigger a build.

## Verification boundary

The GitHub branch was re-read after publication and matched `a8d718ef3bedf74db856fdd1e58168f8de4cdad9`. The updated source, tests, template and workflow were fetched back by blob SHA. No unit suite has yet been reported PASS for these changes. The execution container has no repository checkout, GitHub DNS access or `/dev/kvm`; Debian is not being used as a native build substitute. The next request-only commit will make Actions execute the full host suite.

## Next action

Create exactly one new tracked file `gpu-n150/ci/requests/run012-a01-retry-4.json` with request ID `RUN012-A01-OWNER-GO-RETRY-4`, attempt 5, approved_head equal to the exact parent HEAD, owner-authorized fields and unchanged pins. Confirm it is the only file in that request commit, then inspect Actions Run #5, artifacts and logs. A0/A1 still NOT RUN.
---

# GPU-RUN012 · Live checkpoint — исправление RETRY-3 fixture и переход к RETRY-4 · 2026-12-23 22:13 +0500 (17:13 UTC)

**Проверенный исходный remote HEAD:** `61dc1cc935683d65ce582078a63930efd721d569`. Он включает предыдущие три journal-only commits после request commit `9f02c7bae0116d35b829ed41f7c5e9e6673a8723`. Ветка синхронизирована, force-push/reset/rebase не использовались.

**Текущая задача:** исправить регрессионный тест, который загружал fixture RETRY-2, хотя контракт и consumed immutable request соответствуют RETRY-3 / attempt 4.

**Подтверждённое воспроизведение:** Actions Run `51347852305`, job `158635465479`; `test_a01_contracts.py` — 10/11, единственный отказ `AssertionError: 'RUN012-A01-OWNER-GO-RETRY-2' != 'RUN012-A01-OWNER-GO-RETRY-3'`. QMP host protocol tests 6/6 PASS. QEMU, KVM, guest, A0/A1 не запускались.

**Входные файлы и SHA на исходном HEAD:**
- `gpu-n150/ci/a01_contracts.py` — `[to be recorded in fix report]`;
- `gpu-n150/ci/test_a01_contracts.py` — `[to be recorded in fix report]`;
- активный request RETRY-3 остаётся неизменным, path `gpu-n150/ci/requests/run012-a01-retry-3.json`, blob `e0f875ff5dfcb2d38909cd92c755ea261f3d500e`;
- current report Run #4: `gpu-n150/docs/GPU-RUN012-RUN4-CONTRACT-FAILURE-RU.md`.

**План операции:** (1) заменить тест на проверку активного RETRY-3 template/contract без изменения использованных request-файлов; (2) усилить проверки ID/path/attempt/pins/approved_head/one-shot parent; (3) добавить RETRY-4 template и workflow trigger path, обновить constants; (4) выполнить полный host suite и static validation; (5) опубликовать код и журналы без запуска VM; (6) добавить отдельный immutable RETRY-4 / attempt 5 request-only commit и наблюдать Actions.

**Критерии:** все host tests, py_compile, bash -n, workflow syntax/trigger checks и request ancestry checks PASS. Любой пропущенный gate остаётся NOT RUN. Native qualification не объявляется до реального OI guest и ELF/CTF evidence.

**Разрешения:** действует Project Owner MASTER ORDER от 23.12.2026. Сохраняются VT-d/DMA, EFI/DMAR/RMRR, PCI ownership, GGTT/PPGTT, submission/retirement, quarantine и boot/rollback invariants.

---

# GPU-RUN012 · Run #4 contract-fixture failure · 2026-12-23 21:05 +0500 (16:05 UTC)

**Verified remote HEAD before this journal update:** `9f02c7bae0116d35b829ed41f7c5e9e6673a8723`. GitHub compare reports the authorized branch identical to the supplied checkpoint: ahead 0, behind 0. No newer commits or competing branch changes were present at recovery.

**Actions Run #4:** [51347852305](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51347852305), request commit `9f02c7bae0116d35b829ed41f7c5e9e6673a8723`, run attempt 1, job `158635465479`. Result: FAILURE in host control step, before owner-request validation, QEMU install, KVM, source staging, OpenIndiana guest, A0 or A1.

**Exact root cause (verified from job log and downloaded artifact):** `test_a01_contracts.RequestTemplateTests.test_retry_uses_a_fresh_one_shot_path_and_monotonic_attempt` loaded stale fixture `gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-2.json`, whose `request_id` is `RUN012-A01-OWNER-GO-RETRY-2`. Current contract constants in `gpu-n150/ci/a01_contracts.py` require `REQUEST_PATH=...run012-a01-retry-3.json`, `REQUEST_ID=RUN012-A01-OWNER-GO-RETRY-3`, `REQUEST_ATTEMPT=4`. The immutable request added by commit `9f02c7bae0116d35b829ed41f7c5e9e6673a8723` matches retry-3 / attempt 4. This is a stale test-fixture mismatch, not a native compiler or driver failure.

**Observed test results:** QEMU/KVM host-control protocol suite: 6/6 PASS. A0/A1 contract suite: 10/11 PASS, 1 FAIL (the stale retry fixture). Remaining collector, linker-map, Rust-trace, object/dependency and inspector suites did not run because the host-control step stopped on the failed contract suite. No apt install, KVM preflight, QMP against QEMU, source preparation, VM, dmake, ELF/CTF or native build occurred.

**Evidence artifact:** ID `17668347917`, [Actions artifact](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51347852305); size 2,935 bytes; GitHub digest and independently downloaded ZIP SHA-256 both `b65f216f062b599f97f535757723256268b8277e00ea8690a96f1d62808aeb1b`. Internal `SHA256SUMS.txt` verification: all entries PASS. `status.json` records `FAIL_OR_INCOMPLETE`; QEMU/KVM, prepare, VM and acceptance were skipped; native outputs are missing.

**Next engineering action:** correct the contract regression test so it validates the current immutable request/template rather than hard-coding RETRY-2. Add explicit checks for `REQUEST_PATH`, `REQUEST_ID`, `REQUEST_ATTEMPT`, template pins/placeholders, full-SHA `approved_head`, one-shot request ancestry and immutability. Do not edit any consumed request file. Run every host suite, syntax/workflow validation and request validation. Publish source/test fix and this state as `[skip ci]`; then create a new immutable RETRY-4 request-only commit (attempt 5) whose `approved_head` is its exact parent, after updating the workflow path filter and contract constants. Inspect the next Actions run before proceeding. No A0/A1 or later qualification PASS is claimed.

**Project authorization:** latest Project Owner master order authorizes continued RUN012, later stages and hardware qualification, subject to all DMA/PCI/GGTT/PPGTT, boot/recovery and memory-safety invariants. No force-push, reset, workflow rerun, request edit, driver operation or hardware operation was performed during this recovery audit.

---

# GPU-RUN012 · Run #3 apt-index failure and runner package refresh · 2026-12-23

**Actions Run #3:** [51346625027](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51346625027), request commit `92ea35dd5fac9f75f44a6e63f604537b770a46cd`. All host-control tests and owner request validation passed. Failure occurred solely while installing QEMU runtime: the stale Ubuntu apt package index selected noble-updates `qemu-system-common`, `qemu-system-data`, `qemu-system-x86`, and `qemu-utils` version `1:8.2.2+ds-0ubuntu1.18`; their URLs returned HTTP 404 from security.ubuntu.com. QEMU install exit 100. KVM gate, source preparation, VM, A0 and A1 were skipped. Partial evidence artifact `17668406473`, archive SHA-256 `84bd1455a0e0e883a5922fbbeed43504940aa06cbdb43b0473f31c4c379685ed`.

**Published fix:** `20bf0d07eef361cf10e2a2b5aed9d45209a608ab`, parent `92ea35dd5fac9f75f44a6e63f604537b770a46cd`. Dedicated workflow now runs `apt-get update` with retries before package installation and passes `Acquire::Retries=3` to install. A regression asserts update precedes install. Retry-3 has its own immutable trigger path `gpu-n150/ci/requests/run012-a01-retry-3.json`, request ID `RUN012-A01-OWNER-GO-RETRY-3`, logical attempt 4. Retry-1/retry-2 and earlier requests remain unchanged. Current source tree retains one-shot semantics and requires GitHub `run_attempt=1`.

**Native qualification status:** NOT RUN. The runner has not yet reached KVM. No OpenIndiana guest boot, dmake, dependency generation, A0/A1 ELF/CTF, module install/load/attach, RUN013 or physical CHUWI qualification has occurred. Host controls were verified by Actions; no native PASS is claimed.

**Next:** record this status, publish a separate request-only retry-3 commit with `approved_head` equal to its exact parent, then verify the next Actions run. It must pass refreshed package installation and the fail-closed KVM/QMP gate before any VM starts. If runner KVM is unavailable, stop at KVM infrastructure failure rather than falling back to TCG.

# GPU-RUN012 · Second workflow failure fixed · 2026-12-23

**Actions Run #2:** [51345329824](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51345329824), retry request commit `8787a2875d2a01a05f37d06911b9f5785078eb30`. QMP host tests passed 6/6. The job then stopped because `tee` could not open `evidence/host-control-tests.log`: evidence had been initialised before `actions/checkout` with `clean: true`, so checkout deleted the directory. All later controls, request validation, QEMU, KVM, VM, A0 and A1 were skipped. Job `158626787234`. Partial artifact `17668430560`, SHA-256 `2910abb0585da7197e6a06ac668a686bf4be37f9e1e07737799b868f68182544`.

**Fix published:** `fe605d85fec6eb05d7dcdd209afb6498d6b88c2e`, parent `8787a2875d2a01a05f37d06911b9f5785078eb30`. Evidence initialisation now occurs after checkout. The host regression test asserts the order checkout → evidence initialisation → host control tests. The workflow retains three independent request triggers; old request files are immutable. Retry-2 is `gpu-n150/ci/requests/run012-a01-retry-2.json`, request ID `RUN012-A01-OWNER-GO-RETRY-2`, logical attempt 3. New Actions run must still have `run_attempt == 1`.

**Host verification after this correction:** 36/36 Python unit tests PASS locally; `py_compile`, both guest `bash -n` checks and workflow YAML/trigger-order checks PASS. The Actions retry-2 has not yet been triggered. These are host/static checks only.

**Native and hardware status:** still NOT RUN. No KVM preflight, real QEMU/QMP guest boot, OpenIndiana dmake, A0/A1 compilation, ELF/CTF inspection, module installation/load/attach, RUN013 or physical CHUWI testing has happened. Runner must pass actual KVM access and QMP checks; TCG fallback remains forbidden.

**Next:** add only the retry-2 request file in a separate commit. Its `approved_head` must be the exact parent (current reviewed code plus journal). Then inspect the new run. Do not rerun or edit prior requests.

# GPU-RUN012 · First A0/A1 workflow failure fixed · 2026-12-23

**First dedicated workflow run:** [#1 / 51343716847](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51343716847), request commit `e674924a330fd93380b383a365e4bba5b002afec`. The workflow reached host preflight tests, failed in `test_qmp_query_reads_real_protocol_exchange_and_requires_kvm`, and stopped before owner-request validation, QEMU install, KVM preflight, VM, A0 or A1. Job `158621284533`. Evidence artifact `17666709096`, uploaded archive SHA-256 `24c3deb6f6bc5da58535a2b60277f67ae5c56753e4a22e64d8710b5406da3837`. The failure was caused by `qmp_query_kvm()` closing the socket object but not its `socket.makefile()` stream; the peer therefore did not receive EOF and its test server thread stayed alive.

**Fix:** commit `9d615254a1b9da8396151294027bcc585981d120`, parent first request commit `e674924a330fd93380b383a365e4bba5b002afec`. QMP stream now closes before the socket in `finally`. Regression is covered by the real local Unix-socket QMP test. The complete local host suite now passes **36/36**; all CI Python files pass `py_compile`; both guest scripts pass `bash -n`; workflow YAML/trigger structure parses and includes an independent retry path. Scope remains host-only.

**One-shot retry design:** the first request remains immutable at `gpu-n150/ci/requests/run012-a01.json` and is recorded as consumed. The validator now expects a new file `gpu-n150/ci/requests/run012-a01-retry-1.json`, request ID `RUN012-A01-OWNER-GO-RETRY-1`, logical request attempt `2`, and a fresh `approved_head` equal to the retry request commit's only parent. The GitHub Actions run itself must still have `run_attempt == 1`; rerunning a previous run remains rejected. The workflow source commit does not trigger a VM by itself. The retry request is the only next trigger.

**Preserved invariants:** legacy `gpu-n150/ci/request.json` blob remains `e7178cc6425da1f333ecab381a3562a550268ef4`; legacy REPLAY workflow remains unchanged. No Actions Re-run, native build, OpenIndiana guest, KVM launch, RUN013, driver install/load/attach or physical CHUWI operation has occurred in this fix step. The previous failure remains in Actions history and evidence.

**Next:** publish this status, add only the new retry request file in its own commit with parent equal to the reviewed code+journal HEAD, then inspect the new run. If it passes host checks, the next gate is actual KVM; if KVM is not writable the workflow must fail before VM instead of using TCG.

# GPU-RUN012 · A0/A1 native qualification pipeline published · 2026-12-23 18:05 +0500

**Owner order accepted.** Active branch: `agent/oi-intel-n150-gpu`. Owner baseline supplied: `9bebefe0669ec758d509ce9955def8caf52d5bdd`. Actual branch at recovery start had already advanced through three owner-order journal commits to `12ca18aed641160c3749c2f8a59008b0ce043a8a`; no reset, force-push or history rewrite was used.

**Published integration commit:** `6a5dba8c7f7d151af95d81742c72aa9c9d9a293f`, parent `12ca18aed641160c3749c2f8a59008b0ce043a8a`. Added 24 files: dedicated RUN012 A0/A1 workflow; fail-closed collector; independent ELF/CTF/object/dependency inspection; paired `.o/.d` inventories and exact linker-input checks; link-map and Rust source/archive trace capture; SDK gate and guest build scripts; host regressions; review and recovery integration reports. GitHub accepted all 24 blobs with exact SHA-1 values matching the local publication manifest. Two executable guest scripts and the linker wrapper retained mode 100755.

**Input package provenance:** v3 workflow package SHA-256 `f1955f29852ea5b339caf0c69a614e96798843f3c6d7d8973c592a2b6a8c553b`; recovery ZIP `d6dbbe4b115c3720ab0ea23802d34a1a31a5f7c4163fecad420e3a6353f51efa`; incremental recovery patch `0e0d88a4157527c33e6596298d91963a4e0b4312c39331ed5c4cfc280d637c60`. Internal manifests passed 36/36 and 28/28. Recovery patch was applied only to a separate unpacked v3 staging copy; all 10 modified/new recovery files matched the recovery ZIP contents.

**Workflow repair and KVM policy:** the v3 local-action reference `./.gpu-vm` did not exist in this branch and was replaced by pinned `vmactions/openindiana-vm@b0669479e0325a25198dc7ed2a4b6089e98f91b3`. The workflow runs only on addition of `gpu-n150/ci/requests/run012-a01.json`, not on source commits; legacy `gpu-n150/ci/request.json` and the existing REPLAY workflow remain unchanged. KVM preflight requires usable `/dev/kvm`, API v12, explicit KVM QEMU launch and QMP `query-kvm` enabled/present. A PATH wrapper rejects any actual VM invocation that omits explicit KVM or requests TCG; post-VM verification requires an observed guarded VM launch and unchanged QEMU binary hash.

**Host-only verification:** 35/35 Python unit tests PASS; all CI Python modules pass `py_compile`; `gate_sdk_a01.sh` and `guest_a01.sh` pass `bash -n`; A0/A1 workflow YAML and structural checks PASS. Tests include partial collector failure, missing SDK/provider evidence, object/dependency pairing, orphan/missing/empty/symlink cases, exact linker-input inventory, QMP protocol validation, and Rust trace controls. These are host tests only and are not an OpenIndiana build result.

**Native build status: NOT RUN.** The current execution container is Debian 13 x86_64; it has no `/dev/kvm`, QEMU, OpenIndiana guest, target `dmake`, onbld ELF/CTF tools or required Rust nightly. No native compiler/linker invocation, OpenIndiana dmake dependency generation, A0/A1 ELF or CTF, VM boot, driver load/attach, RUN013 or physical CHUWI test has occurred. The workflow's actual native result remains pending the one-shot request and a runner with writable KVM.

**Known runner risk:** historical Actions evidence showed Run #63 (`50748654368`) used TCG because `/dev/kvm` existed but was not writable; Run #58 (`50674426561`) failed KVM startup with permission denied. The new workflow is deliberately fail-closed and must stop before guest build on this condition. It must not be re-labelled as a source defect or silently retried under TCG.

**Next step:** publish the current-state journal, then add a separate one-file request commit whose parent is the reviewed code+journal HEAD and whose three authorization fields match `a01_contracts.py`. That request is the sole workflow trigger. Inspect the resulting run, artifacts and logs. A0 and A1 stay sequential in one disposable OpenIndiana guest; A1 follows only after A0 evidence is independently acceptable. RUN013 and physical hardware qualification remain gated on the respective offline/native evidence and safety checks.

# GPU-RUN012 • Независимая передача · код 9a5a6ed2 · 2026-12-23 01:27 +0500

**Решение** — CONTINUE WITH CONDITIONS · OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED. Аппаратной готовности нет. Проверенный код **9a5a6ed275363b47218cc2490b08acc285790b77**, дерево 404ba523d9b7f37492024f2b6d3c30f1617198ad. Этот коммит передачи добавляет только состояние и текстовые результаты. Точный SHA состояния брать из удалённой ветки. [Технический отчёт и приоритеты](gpu-n150/docs/RUN012-EXPERT-NEXT-RU.md).

- **DONE** — от fdf2e00e94abdf35f08d9df310ad6c25f60e015b до указанного кода шесть последовательных GitHub-коммитов, 30 путей, все в GPU. На полной исходной копии восстановлены 6 деревьев из последовательных изменений, каждый Git tree совпал с удалённым. Последнее изменение C-кода драйверной заготовки 4e1be9d9a133e026a41b360d48a37abd628c0e3d, Rust только на ревью 57fdc91b9673fc55a487b48f581a11d208d76f3c. [Раздельный план A1](gpu-n150/evidence/run012/adln-plan/) предназначен исключительно для временной копии. Он не включён в сборку.
- **TEST RESULTS** — на свежей выгрузке дерева 9a5a6ed2 повторены шесть команд на Linux. Выходы 0, побайтное совпадение логов полного 0001–0007 с GCC/UBSan, apply/reverse проектов 0008–0009, таблиц исторического ELF, отрицательного контроля A1, link12 CLI и C15 по исходникам. Совпали шесть файлов плана. Никаких OI KMOD в рамках этой проверки. [Исторические свидетельства](gpu-n150/evidence/run012/expert-baseline-recheck.txt).
- **IN PROGRESS** — проверка другим специалистом 0007, 0008/0009 и плана включения семи TU. Только после ревью запросить у владельца ограниченный GO A0/A1 без установки и загрузки.
- **OPEN DEFECTS** — реальные два GemCore и FFI пока не выполнялись, C08 BLOCKED, C13 RELRO FAIL, C15 runtime ABI и private layouts UNVERIFIED. Путь до B требует доказательств владения, сохранения консоли и безопасного отката. C потребует DMA, GTT, синхронизации и восстановления. Доступ к framebuffer и пользовательский devmap не подключены.
- **HYPOTHESES** — CPUID и текущая топология не определяются по старым BAR. Возможна потеря бюджета после позднего отказа вставки backing, код условной ветви рассмотрен без утверждения о воспроизведении на железе.
- **BUILD STATUS** — новых Actions, VM и аппаратных запусков нет. Последний [успех](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50748654368) 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6, job 156600232392, attempt 1, evidence 17415209698, только регрессии. Последний [отказ](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50736390079) 85f6f3426f838a88b80304356c55848e7bdf24e5, job 156561489927, attempt 1, evidence 17411153779, отсутствовал cc в гостевой системе. История сохранена. Активных на проверке нет.
- **NEXT STEPS** — сопоставить отчёт с фактическим HEAD, подтвердить сохранение guard, aliases и изоляции. Никакого REPLAY по умолчанию. С ноутбука сейчас ничего не требуется. Будущее чтение ширины PA требует отдельного решения.
- **RECOVERY INSTRUCTIONS** — читать gpu-n150/AGENTS.md и отчёт. Из корня GPU-ветки `python3 -I -B gpu-n150/tools/check_adln_series.py "$DRM" --host --plan-dir "$NEW_DIR"`. Сравнить с evidence/run012/adln-plan. Не смешивать 0001–0007 и отдельные проекты ревью. Не откатывать историю к снимку.

<!-- historical GPU journal -->

# GPU-RUN012 • Изолированный план dmake и независимый контроль A1 · 2026-12-23 01:25 +0500

**DONE** — после 429ab3a9f6a5c21338733b3ac50ee022ca1bf408 подготовлены [решение, карта исходников, команды и условия остановки](gpu-n150/docs/RUN012-EXPERT-NEXT-RU.md). Параметр TUS действует у отдельного build.sh. Штатный dmake читает фиксированный tus.txt через tus.sh. Сформирована временная разница одного списка для будущей отдельной копии. В действующее дерево модуля и CI она не включена.

- TEST RESULTS — [полный проход](gpu-n150/evidence/run012/adln-0001-0007-complete.txt), GCC и UBSan, по 17/17 внешних функций в семи хостовых объектах и общем ELF. Проверены реальные пути всех TU и совпадение обоих списков 165/299 вместо 158/292, прямой и обратный ход. [Исторический контроль](gpu-n150/evidence/run012/adln-a1-control.txt) отклонил R10-K02 в обеих конфигурациях как A1. Сравнение новых нативных пар каталогов ещё не проверено. CPU проверен только на переданных массивах, устройства не открывались.
- IN PROGRESS / NEXT STEPS — независимое ревью 0007, проектов Rust 0008/0009 и состава A1. При положительном ревью запросить у владельца отдельное решение только по компиляции A0/A1 в VM без загрузки. Никаких новых допусков данным коммитом.
- OPEN DEFECTS / HYPOTHESES — C08, C13, ABI загруженного ядра, GEM, владение и откат, DMA и framebuffer. Даже отказ неподдерживаемому поколению в i915_driver_probe может вызвать pci_clear_master и запись PCI_COMMAND. Не использовать как пассивное чтение. Наблюдений такого события на Chuwi нет.
- BUILD STATUS — OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED. Последний run 50748654368, активных нет. CI, нативная VM и Chuwi не запускались.
- RECOVERY INSTRUCTIONS — сверить удалённый HEAD и [протокол](gpu-n150/docs/RUN012-EXPERT-NEXT-RU.md). Проверка списка и ELF на хосте доступна через `python3 -I -B gpu-n150/tools/check_adln_series.py "$DRM" --host --plan-dir "$NEW_DIR"`. Нового дампа ноутбука для этого не нужно.

<!-- historical GPU journal -->

# GPU-RUN012 • C07, C08, C12 и исторический ELF DRM · 2026-12-23 01:19 +0500

**DONE / TEST RESULTS** — последний код до проверки 57fdc91b9673fc55a487b48f581a11d208d76f3c. [Протокол и SHA-256](gpu-n150/evidence/run012/expert-baseline-recheck.txt). C07 PASS для восстановленного RUN011, включая неизменённый records11.py, 312 файлов и 26 ELF. C12 PASS для полного CLI на K02/J02 в чистой копии fdf2e00e, дерево 2fb5920235ef8072200dedc8ee73373ed075772a, 1411 файлов, exit 0, точные 4958 байт. Восстановлены подлинные данные RUN011 для C08. Производная строка RUN010, consumer и abi12 совпали, отдельная таблица заново получена. Полный verify12.py не выполнен.

- IN PROGRESS — [C15 на старой базе](gpu-n150/evidence/run012/adln-elf-baseline.txt). R10-K02 50477305481, attempt 1, job 155751484526, 62979af4781ef7416d59694345f3d2d27968e8ae, evidence 17305922164. Из таблиц символов подтверждены 142 функции и drm_debug. Для 134 имён найдены внешние именованные релокации. У drm_illumos_gem_add_backing ссылки в cdrmnull и rdrmnull, исполнения это не доказывает.
- OPEN DEFECTS / HYPOTHESES — alloc_pages в старых обоих i915n разрешался по статической таблице через linuxkpi. Для specfind и makespecvp два набора определений согласуются с заглушками unix и реализациями specfs. В загруженном ядре это не проверено. C08 BLOCKED, C13 FAIL, C15 runtime UNVERIFIED. Rust 0008/0009 вне основной серии.
- BUILD STATUS — OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED. Последний run 50748654368, активных нет. Новых CI, нативных сборок и испытаний нет.
- NEXT STEPS / RECOVERY INSTRUCTIONS — `python3 -I -B gpu-n150/tools/adln_elf_baseline.py "$E10"` с исходным ZIP 17305922164. Сохранить матрицу для сравнения с будущим чистым кандидатом. Подготовить минимальный сбор CPU и границы A0/A1.

<!-- historical GPU journal -->

# GPU-RUN012 • Rust GEM · отдельные кандидаты ревью · 2026-12-23 01:13 +0500

**DONE** — код и полная проверка серии 0001–0007 на bf8c06dfaec2e35b82bd2a877b9560686ae19c62. Уточнена граница 0001. [Разбор и протокол](gpu-n150/patches/review/README.md), два отключённых патча 0008 и 0009 только в patches/review. Штатный набор и экспорт C не изменены.

- OPEN DEFECTS / HYPOTHESES — после успешного charge_reserved поздний отказ FObj::add_backing не возвращал бюджет. Условный сценарий с конкуренцией за четвёртый слот, наблюдений на GPU нет. В предложении 0008 сначала проверяется владелец, затем успешная вставка, затем фиксация. Не объявлять окончательно исправленным до независимой проверки.
- IN PROGRESS — 0009 содержит проверку на двух реальных экземплярах GemCore с входом через DevCore. Покрывает оба направления, Reservation, SysMem, FFI и последний put. Функция недоступна снаружи, отключена, вызова нет. Требуется рецензент и в дальнейшем отдельный исполнитель в одноразовой VM с двумя null-устройствами. Ненулевые DMA-сегменты не проверены.
- TEST RESULTS — [исходники](gpu-n150/evidence/run012/adln-review-0008-0009.txt) apply и reverse на полном checkout, выход 0. На хосте нет rustc/cargo. Ни типизация, ни запуск Rust не подтверждены.
- BUILD STATUS — OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED. Последний run 50748654368, активных нет. CI, VM и Chuwi не запускались.
- NEXT STEPS / RECOVERY INSTRUCTIONS — `python3 -I -B gpu-n150/tools/check_adln_series.py "$DRM" --review` только для сверки применения. Не собирать патчи рекурсивно. Далее сверить способ измерения CPU и подготовить решение по изолированной A0/A1. C08, C13 и C15 runtime остаются открыты.

<!-- historical GPU journal -->

# GPU-RUN012 • Полный checkout 0001–0007, изолированный ELF и LinuxKPI · 2026-12-23 01:08 +0500

**DONE** — код 0007 в 4e1be9d9a133e026a41b360d48a37abd628c0e3d. Найдена полная сохранённая копия illumos-drm f65a9df3079f57a8479cd1d966bcd400e5def710. Сопоставлены с GitHub все 1579 путей, режимов, размеров и blob ID. В свежей временной копии проверены все байты до и после прямого и обратного применения. [Первичный лог](gpu-n150/evidence/run012/adln-0001-0007-complete.txt).

- TEST RESULTS — Linux x86_64 GCC 14.2.0, exit 0. 14 зеркал. Все семь TU из применённого дерева в одном ET_REL, 17 внешних определений adln_*, контроль пропуска одного TU сработал. Семь существующих наборов и отдельная сверка с неизменёнными функциями lkpi_pci.c из f65a9df3, GCC и UBSan. Архив Chuwi 17.12, DDI заменён передачей массивов, BAR0/2/4 совпали по bus, размеру, флагам и rnumber. На 29 из 30 ячеек LinuxKPI всё ещё сообщает три BAR, ADL-N отвергает неполную запись.
- IN PROGRESS / NEXT STEPS — штатно в списках 0/7, без изменения дерева проверен план TUS для отдельного build.sh, 165/299 вместо 158/292, без запуска сборки. Проверить Rust после reserve и до добавления backing, подготовить минимальное измерение CPU.
- OPEN DEFECTS / HYPOTHESES — OI ABI, достижимость и исполнение не подтверждены. Исторический прямой путь и нижняя граница 39 бит не доказывают текущую топологию и ширину. C08, C13, C15 runtime открыты.
- BUILD STATUS — OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED. Последний run 50748654368, активных нет. CI, нативная VM и Chuwi не запускались.
- RECOVERY INSTRUCTIONS — из корня проекта на Linux с чистым pinned Git-репозиторием выполнить `python3 -I -B gpu-n150/tools/check_adln_series.py "$DRM" --host --plan-dir "$NEW_DIR"`. Каталог плана должен быть новым. Вход build.sh не изменять. Списки не являются разрешением A0/A1.

<!-- historical GPU journal -->

# GPU-RUN012 • 0007 · корректность перевода адресов PCI · 2026-12-23 01:02 +0500

**DONE** — неактивный 0007 после 0006. Запись после 001e4e8b635a3a03a83ffc8b3f1b4b696827be8d. Исправлены происхождение адреса за мостом, проверка частично перекрывающихся родительских окон, прямой идентичности, предела PA и флага пути. Локальное имя current конфликтовало с одноимённым макросом LinuxKPI при его наличии. Не изменены 0001–0006, интерфейс, прямой разбор npe и вызовы i915n.

- TEST RESULTS — [до и после](gpu-n150/evidence/run012/adln-0007-before-after.txt), 7 нарушенных утверждений на прежних байтах с добавленными входами, теперь 82/82 GCC и тот же набор с UBSan. [Полный индекс](gpu-n150/evidence/run012/adln-0001-0007-index.txt), стек 0001–0007, 14 зеркал, обратный ход. Полный checkout 1579 файлов подтверждён прежним протоколом до 0006, текущая сверка использует байты затронутых файлов и идентификаторы прочих.
- IN PROGRESS / NEXT STEPS — изолированный объект из семи C-файлов, сверка с реальным кодом LinuxKPI на архивных значениях. Отдельно проверить списание бюджета после добавления backing в Rust.
- OPEN DEFECTS / HYPOTHESES — граница DDI и жизненный цикл framebuffer не проверены. Ошибку за мостом не приписывать конкретному ноутбуку. C08, C13 и C15 runtime открыты.
- BUILD STATUS — OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED. Последний run 50748654368, активных нет. Без CI, нативной сборки и аппаратных действий.
- RECOVERY INSTRUCTIONS — читать новый HEAD и gpu-n150/AGENTS.md. Исходник memory/adln_pci_ranges.c совпадает с результатом 0007. Не перезаписывать его из старого ретеста.

<!-- historical GPU journal -->

# GPU-RUN012 • Независимая сверка исходников и архивов · 2026-12-23 00:57 +0500

**Решение владельца от 23.12.2026** — независимый разбор, офлайн-исправления и запись в эту GPU-ветку. Только RUN012 OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED. Прав на CI, нативную сборку, установку, BE, probe/attach и операции с ноутбуком нет. Основа fdf2e00e94abdf35f08d9df310ad6c25f60e015b. Вход отчёта о 756 проверках соответствует 79164a38, затем 1ee784b3 и fdf2e00e.

- DONE / TEST RESULTS — [сверка](gpu-n150/evidence/run012/expert-recovery.txt). Восстановлен полный C07 с проверкой 1000 хешей и 788 Git-файлов. C12 CLI с исходными K02/J02 даёт точное совпадение 4958 байт. C15 142 функции и один глобальный символ на уровне исходников. Все шесть деревьев патчей и обратный ход подтверждены по индексу Git и затронутым файлам.
- IN PROGRESS / NEXT STEPS — изолированный путь компиляции и проверки фактической связи ADL-N с PCI-ресурсами. Не добавлять файлы в работающий probe.
- OPEN DEFECTS — C08, C13 RELRO FAIL, C15 runtime ABI и private layouts, Rust GEM с настоящими объектами, память и защита консоли. 0/7 прямых включений в обоих списках i915n.
- HYPOTHESES — адреса и путь npe от 17.12 могли измениться. Предел CPU и текущий владелец консоли неизвестны. Нельзя принимать DMA mask за MAXPHYADDR.
- BUILD STATUS — последний GPU run 50748654368 на 683b0eb9, SUCCESS, регрессии. Сейчас активных нет. Chuwi NOT TESTED.
- RECOVERY INSTRUCTIONS — сверить HEAD и последующие записи, gpu-n150/AGENTS.md, [проверку PCI](gpu-n150/docs/RUN012-CHUWI-NPE-RU.md). Не повторять REPLAY и не откатывать ветку к старому отчёту.

<!-- historical GPU journal -->

# GPU-RUN012 • Проверка сохранённых PCI-свойств Chuwi — 2026-12-22 19:04 UTC

Ветка `agent/oi-intel-n150-gpu`. Вход этой проверки 79164a38b0d83236b45f3e7455e46b56ba7e21d0. Исправление 0004 сохранено в 1ee784b34a3bb4bcd27cc4e595e7d36c3a48efab. Сейчас проверены все **0001–0006**, включая обратный ход и 14 зеркал. Неактивный 0006 разбирает фактический архив PCI Chuwi, 444/444 GCC и повтор 444/444 UBSan. [Адреса, типы BAR, путь, исходники и границы результата](gpu-n150/docs/RUN012-CHUWI-NPE-RU.md).

Разрешена только офлайн-разработка RUN012 по запросу владельца. Published HOLD. RUN013, CI, нативная сборка, загрузка, оборудование, BE и изменение рабочего окружения запрещены. CPU PA в конкретной загрузке не измерен. Далее подготовить безопасную проверку CPUID для владельца и проверить попадание кода в будущую сборку. История предыдущих проверок следует ниже.

<!-- historical GPU journal -->

# GPU-RUN012 final offline audit delta — 2026-12-22

**Latest source-code commit:** `bdfa87eeca8a791b8830a53b36e01ca29acbc436` (parent `6ce56cb52c301a2cbeefac5f278d264f0a845369`; tree `c0aef35b5d3651a3adb3a6c69d17fb0992c5e373`)
**Audit starting branch HEAD:** `4395fd50084c6b61ae8388e52818276d3dfefaa2` (parent `9a4de2126f05f0a72824d019e7cef57de124bdb9`; tree `b49c86bff884333da2f7187484cf874d1e2e575c`)
**Follow-up publication 1:** `e658444160868c355a1aa23703f8d9242c807737` (parent `4395fd50084c6b61ae8388e52818276d3dfefaa2`; tree `19a1e44006424134b6e6702c6b1128b656b7f236`)
**Follow-up publication 2:** `052d6144350c244ac059eb55f422ed6cd65ce4bb` (parent `e658444160868c355a1aa23703f8d9242c807737`; tree `51bcd773cf8f4c3e4bfeb1095160942d74df99a6`)
**Journal correction:** this final reconciliation is a fast-forward child of publication 2; final commit and tree were independently read back after publication.
**Branch:** agent/oi-intel-n150-gpu  
**Status:** source published · final six host tests NOT EXECUTED · final 0004/0005 apply validation NOT EXECUTED · FULL APPLY NOT PROVEN · framebuffer API BLOCKED · Integration BLOCKED · hardware NOT TESTED  
**Policy:** OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED

The final code commits after the accepted starting HEAD are:
- 435d8b23fb03de9295b824298be43d9636cacea9 (parent 71fd25b7e0627506d4bd8010d1ff10a9dcb80008): source transaction-order and parser hardening, plus 0004/0005 prefetchability parity.
- 8888ffbcf975b2f1589d6d6d2327337afedf4b4c (parent 435d8b2): audit README/current-state/root journal update.
- 6ce56cb52c301a2cbeefac5f278d264f0a845369 (parent 8888ffb): corrected current-state blob table and test status.
- bdfa87eeca8a791b8830a53b36e01ca29acbc436 (parent 6ce56cb): rejected config-space resource flags and restricted unknown prefetch provenance.

Final changed blobs:
- gpu-n150/memory/adln_pci_resources.c — 227911e637b81888a887910cca441d8e4eb5a41e
- gpu-n150/tests/adln_pci_resources_test.c — 33ebef641925dc0b7419ccb9fec81c02312d7beb
- gpu-n150/patches/0005-adln-pci-resources-ranges-framebuffer-preserve.patch — e13e5c5bc166d8cc3d5277a007b3b6888645711e (49,008 bytes)
- gpu-n150/docs/GPU-RUN012-CURRENT-STATE.md is updated in the follow-up journal chain; final readback blob is listed in the terminal qualification report.

Final patch 0005 parity was verified after the last source change: its six production-file bodies match six GitHub project mirrors byte-for-byte (6/6). The patch is not claimed to have passed final git apply / reverse-apply or a complete upstream worktree apply.



## Exact source and documentation lineage verified from GitHub

| Commit | Parent | Tree | Role |
|---|---|---|---|
| `46bc5b8944657231d241b8cfb84124f9067d1d67` | `85f9d01d8793519916323e235729d2a94a07d02d` | `89e74134be2063967ad1c910af4454e207b56349` | early journal checkpoint |
| `f750f687d45e4fdff2943c0ec77a7caa821f1f0c` | `46bc5b8944657231d241b8cfb84124f9067d1d67` | `86a5fa0bd0debc1e82d5bc8a14ed12c32db9a21a` | parser/ranges sources and tests |
| `2c226c7d7764c01ed8acd4b7ff840bad8bd1f476` | `f750f687d45e4fdff2943c0ec77a7caa821f1f0c` | `2a74a81aee5a672f4090e5d9c69e6709a46664a4` | framebuffer helper/tests |
| `c6048ee218363af460f4ee3352bc0350b1e2f09d` | `2c226c7d7764c01ed8acd4b7ff840bad8bd1f476` | `f78804580cdded781690ea0a63966df3c237d63d` | patch 0005 introduction |
| `9ba726ad908d66cdb906e4c417a4f654c7ea7d7c` | `c6048ee218363af460f4ee3352bc0350b1e2f09d` | `63a5aed869a6ebc88299bef13bee869912b83d68` | journal checkpoint |
| `71fd25b7e0627506d4bd8010d1ff10a9dcb80008` | `9ba726ad908d66cdb906e4c417a4f654c7ea7d7c` | `eba9d3f1313a8fbec27f0ff1616126a262b0e019` | accepted audit starting code checkpoint |
| `435d8b23fb03de9295b824298be43d9636cacea9` | `71fd25b7e0627506d4bd8010d1ff10a9dcb80008` | `f74699239d00230aee4ecf717084593c2fc059bf` | parser and framebuffer order fixes |
| `8888ffbcf975b2f1589d6d6d2327337afedf4b4c` | `435d8b23fb03de9295b824298be43d9636cacea9` | `9c10247d8dc37687f8790d1f2c8f334ca5691ed7` | audit journal |
| `6ce56cb52c301a2cbeefac5f278d264f0a845369` | `8888ffbcf975b2f1589d6d6d2327337afedf4b4c` | `cb5a7a585e88c2b1521bd414f68dba33265811ff` | journal reconciliation |
| `bdfa87eeca8a791b8830a53b36e01ca29acbc436` | `6ce56cb52c301a2cbeefac5f278d264f0a845369` | `c0aef35b5d3651a3adb3a6c69d17fb0992c5e373` | latest source-code commit |
| `9a4de2126f05f0a72824d019e7cef57de124bdb9` | `bdfa87eeca8a791b8830a53b36e01ca29acbc436` | `2cd3101f89cd0779beeb279c58d7e948ee89f577` | source checkpoint journal update |
| `4395fd50084c6b61ae8388e52818276d3dfefaa2` | `9a4de2126f05f0a72824d019e7cef57de124bdb9` | `b49c86bff884333da2f7187484cf874d1e2e575c` | branch/documentation HEAD at follow-up start |
| `e658444160868c355a1aa23703f8d9242c807737` | `4395fd50084c6b61ae8388e52818276d3dfefaa2` | `19a1e44006424134b6e6702c6b1128b656b7f236` | first follow-up publication; added source-only bundle draft and framebuffer contract |
| `052d6144350c244ac059eb55f422ed6cd65ce4bb` | `e658444160868c355a1aa23703f8d9242c807737` | `51bcd773cf8f4c3e4bfeb1095160942d74df99a6` | corrected archive/checksum and journal update; fast-forward child |


The final parser audit additionally enforces:
- PCI config identity tuples may not carry reserved, alias, prefetchable or relocation bits.
- A translation window with prefetchable=-1 is accepted only for an explicitly marked native x86 rootnex identity edge. The same unknown attribute is rejected for RANGES provenance.
These conditions have test cases in the final resource test blob, but those tests have not been executed.

Historical 83/69/151 test counts do not apply to these final blobs. GCC 14.2.0 is installed, but no local project checkout was available and local GitHub access failed DNS resolution. Final GCC C99 and UBSan suite counts / exit codes are not available: BLOCKED / NOT RUN.

gpu-n150/ci/request.json remains blob e7178cc6425da1f333ecab381a3562a550268ef4. No CI, target build, install/load, BE, probe/attach, MMIO/PTE read, device operation or hardware test was performed.

# GPU-RUN012 latest audit checkpoint — 2026-12-22

**Branch:** agent/oi-intel-n150-gpu  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Source commit:** 435d8b23fb03de9295b824298be43d9636cacea9  
**Parent:** 71fd25b7e0627506d4bd8010d1ff10a9dcb80008  
**Status:** source changes published · host regression rerun BLOCKED · integration BLOCKED · hardware NOT TESTED  
**Policy:** OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED

## Latest source-stage result

The offline source audit examined patches 0001–0005 and exact pinned API sources. The code commit corrected the production patch 0004/mirror mismatch for prefetchable, tightened PCI phys.hi parsing (reserved bits, relocation parity, I/O-prefetch rejection), and changed framebuffer prepare() to acquire the abstract mapping/power holds before PTE inspection and unwind on PTE failure. It also rejects unknown PTE flag bits and unknown hold-mask bits, and clarifies that physical_start is an independently supplied expected first CPU physical address.

This is not a qualification PASS. New host tests were added but not executed after these changes. The GCC 14.2.0 toolchain exists in the working container, but there is no project checkout there; the local attempt to reach GitHub failed DNS resolution. Historical 83/69/151 test counts refer to earlier source blobs and are not valid for this commit.

## Source commit changes

| Path | Git blob SHA-1 |
|---|---|
| gpu-n150/memory/adln_pci_resources.c | 992c7aac53fd4ff92a1772cff6c6ebd3e02366f4 |
| gpu-n150/memory/adln_pci_resources.h | 4b3e244123a462fd3fe36ffd86f70b535b2d9393 |
| gpu-n150/memory/adln_pci_ranges.c | 0e49985656a11b86016b590c3ba50d9e6dcea8bb |
| gpu-n150/memory/adln_framebuffer_preserve.c | 0487efd640675daa22732a8b327fae6988d155d4 |
| gpu-n150/memory/adln_framebuffer_preserve.h | 58db8a73dfa7cfa416cdb1dbdb4af17dd208aa55 |
| gpu-n150/tests/adln_pci_resources_test.c | 53288b5b9eab34fe38177072e0ec964409277bb7 |
| gpu-n150/tests/adln_pci_ranges_test.c | 84871e3199faf5f1ce9099e631915d37d961817b |
| gpu-n150/tests/adln_framebuffer_preserve_test.c | 5e94cfb79aaa9dac367f8db3f934b4d9029019ce |
| gpu-n150/patches/0004-adln-amd64-pa-inventory.patch | 3250e293978d1f5bb2196c640307444a17f086ab |
| gpu-n150/patches/0005-adln-pci-resources-ranges-framebuffer-preserve.patch | OBSOLETE intermediate `d44c9beaf3564160a6348f23d2ada5799d262369` (48,743 bytes); current final `e13e5c5bc166d8cc3d5277a007b3b6888645711e` (49,008 bytes) |

GitHub readback verified each blob. Production patch 0005 exact parity: six of six production files match mirrors byte-for-byte. Patch 0004's four new-file bodies match mirrors; its four update hunks bring 0002/0003 files to the current mirrored contents and the prefetch-aware inventory interface.

## Patch chain and source/API evidence

Dependency graph: 0001 is independent; 0002 creates stolen-memory primitives; 0003 depends on 0002 for the inactive LinuxKPI PCI-config adapter; 0004 depends on 0002/0003 and adds PA/BAR inventory while updating those files; 0005 depends on 0002/0004 and adds PCI resources, nexus ranges, and framebuffer preflight. The include graph has no cycle.

Pinned OpenIndiana sources reviewed: sys/pci.h (pci_regspec_t, five-cell tuple, PCI flag definitions, alias, prefetch, non-relocatable and PCI_HARDDEC_VGA); rootnex.c (DDI_MT_RNUMBER, i_ddi_rnumber_to_regspec, native non-XPV identity vs XPV translation); pcieb.c (reg tuple count and pcieb_create_ranges_prop). Pinned illumos-drm sources reviewed: i915_fb_pin.c, i915_vma.c/.h, intel_ggtt.c, i915_gem_object.h, i915_gem_stolen.c, plus LinuxKPI PCI-config declarations/implementation. No complete pinned-source build or full patch-series apply was performed.

## Framebuffer resource sequence

The previous PTE preflight → acquire holds order was unsafe because PTE callbacks could execute before runtime-PM and mapping protection. New abstract sequence: framebuffer reference → runtime-PM → stolen reservation → GGTT reservation → VMA pin → fence pin → PTE scan. Failure unwinds fence → VMA → GGTT → stolen → runtime-PM → framebuffer reference. This follows the pinned i915 requirement to power the device before GGTT/PTE access and acquire mapping/pin resources before inspection. The caller must implement the reservation callbacks as persistent ownership tokens, not arbitrary long-lived mutex holds. The actual caller, lock dependencies, PTE reader and lifetime conversion remain BLOCKED; helper is inactive.

## Remaining gates

1. Run all three final host GCC C99 suites and separate UBSan suites sequentially on these exact blobs; record compiler version, stdout/stderr, counts and exit codes.
2. Validate patch parse/stat and apply/reverse in a disposable fixture, and perform full 0001–0005 apply against a complete exact pinned upstream checkout before claiming full applicability.
3. Obtain a real N150 reg / assigned-addresses / ranges capture and an independently authenticated resource manifest; verify BDF and CPU PA-width provenance.
4. Implement a real GGTT PTE reader and caller that binds framebuffer ref, runtime-PM, stolen/GGTT ownership, VMA/fence pins, cache type, and unwind semantics to the pinned APIs.
5. Keep Rust two-GemCore/DDI test, runtime ABI/private layout, DDI/devmap cache/dup/partial unmap/suspend-resume/detach lifecycle, target build and all hardware qualification blocked.

gpu-n150/ci/request.json remains blob e7178cc6425da1f333ecab381a3562a550268ef4. No CI, target/kernel build, installation, module load/unload, BE, active caller/probe/attach, PCI/MMIO/PTE read, hardware experiment, or RUN013 was run. Preserve ROTFB Build #12, Wi-Fi AX101/Firmware API 77, Wi-Fi Tray, touchpad, USB, stock graphics/MATE, BE, macOS and unrelated project state.

---

# OI-Intel-N150 · GPU-RUN012 · CHECKPOINT 2026-12-22
**Remote source HEAD before this journal commit:** `c6048ee218363af460f4ee3352bc0350b1e2f09d`  
**Branch:** `agent/oi-intel-n150-gpu`  
**Repository:** `Cadiocto/WhateverXe-MiniBook-X-N150`  
**Status:** OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED

## Current published state

The original restoration point `85f9d01d8793519916323e235729d2a94a07d02d` has been advanced through ordinary fast-forward GitHub API commits. No reset, rebase or force update was used.

| Commit | Parent | Published content |
|---|---|---|
| `46bc5b8944657231d241b8cfb84124f9067d1d67` | `85f9d01d8793519916323e235729d2a94a07d02d` | Updated journal and initial current-state recovery document |
| `f750f687d45e4fdff2943c0ec77a7caa821f1f0c` | `46bc5b8944657231d241b8cfb84124f9067d1d67` | PCI `reg` / `assigned-addresses` parser, PCI `ranges` / nexus composition, regressions and corrected runners |
| `2c226c7d7764c01ed8acd4b7ff840bad8bd1f476` | `f750f687d45e4fdff2943c0ec77a7caa821f1f0c` | Synthetic framebuffer PTE preflight and transactional hold rollback, regression and runner |
| `c6048ee218363af460f4ee3352bc0350b1e2f09d` | `2c226c7d7764c01ed8acd4b7ff840bad8bd1f476` | Inactive production patch 0005 plus patch-series README |

The current remote branch was read back at `c6048ee218363af460f4ee3352bc0350b1e2f09d` immediately before this journal update. This journal commit will be a separate fast-forward child of that source HEAD; read the branch ref for its final documentation-only commit SHA.

### Stage A — PCI resource and ranges parser

Published source mirrors:
- `gpu-n150/memory/adln_pci_resources.c` — `f30440538fcbb8202ef06d65c75d2826b5bd9043`
- `gpu-n150/memory/adln_pci_resources.h` — `7b1058e6d555fd9e5e98bcf6d991b147c19ca7d4`
- `gpu-n150/memory/adln_pci_ranges.c` — `1e4ca2331367f457199b5c93914a50e799b5ba24`
- `gpu-n150/memory/adln_pci_ranges.h` — `9b96fbfa198e2b329b077fd31964b5d4b54d939d`
- `gpu-n150/tests/adln_pci_resources_test.c` — `1aa8ae5c9cf597559135c61b7580ad1de44f8be7`
- `gpu-n150/tests/adln_pci_ranges_test.c` — `596b867506a419a2f1ea45596e140e9994331327`
- `gpu-n150/tests/run-adln-pci-resources-tests.sh` — `2ef21ada5d7259c289b2637ea73c83e0aa2a2ad4` (mode 100755)
- `gpu-n150/tests/run-adln-pci-ranges-tests.sh` — `99f6eea2bc980511afed53c2d64126baa47405ac` (mode 100755)

The parser handles five-cell `reg` / `assigned-addresses` tuples, BDF and resource-type matching, independent expected resource masks/counts, rnumber versus BAR-slot identity, 64-bit BAR upper-slot consumption, and separate IO / ROM / alias / hard-decode VGA categories. Translation is accepted only through caller-supplied windows with explicit provenance; no identity mapping is guessed.

The ranges layer parses CPU-parent and PCI-parent cell layouts and composes PCI nexus layers. Native x86 rootnex identity is gated by a source-path-proven input; the helper does not discover or authenticate the ancestry. Expected masks, counts, parent cell counts, and translation provenance remain external caller responsibilities.

### Stage B — framebuffer preflight and rollback

Published source mirrors:
- `gpu-n150/memory/adln_framebuffer_preserve.h` — `c98fd1d2d6231e741d5d9ba24ff03153495c1633`
- `gpu-n150/memory/adln_framebuffer_preserve.c` — `6e56ae5887ec53db7567523306747864436c7623`
- `gpu-n150/tests/adln_framebuffer_preserve_test.c` — `b2ef63ea2ac53b2e5bcbee68eafe348f8a7208a6`
- `gpu-n150/tests/run-adln-framebuffer-preserve-tests.sh` — `fc5c2dcb2b7816867729a615ca71f236c89bf1ec` (mode 100755)

The helper accepts a PTE callback, verifies page presence, non-local placement, expected memory type, contiguous physical pages, aperture/PA/stolen interval bounds, and returns a candidate physical range. It models six abstract resource holds (stolen reservation, GGTT reservation, framebuffer ref, VMA pin, fence pin, runtime PM) with reverse-order rollback. A non-empty hold mask cannot be reused by acquire/prepare, avoiding loss of previously acquired ownership.

**Boundary:** this is a synthetic preflight and ownership model. It is not a hardware PTE reader, GEM reservation implementation, DDI resource manager, cache policy implementation or framebuffer takeover.

### Host regression verification on the exact published source bytes

**Historical pre-audit evidence only — not qualification of final blobs.** Earlier six invocations were reported as executed against a previous candidate tree:

| Suite | Strict GCC C99 | UBSan |
|---|---:|---:|
| PCI `reg` / `assigned-addresses` | 83/83 PASS | 83/83 PASS |
| PCI `ranges` / nexus composition | 69/69 PASS | 69/69 PASS |
| Synthetic framebuffer PTE / rollback | 151/151 PASS | 151/151 PASS |

All reports had zero failures. These are mock/synthetic host tests only. No OpenIndiana kernel or driver build, target DDI test, real PCI property capture, MMIO/PTE read, device attach, module load or hardware test was run.

The incoming bundle's three parser/ranges/framebuffer runners originally resolved source paths below `tests/`; corrected runner versions resolve `gpu-n150/memory` from repository root and are the ones published above.

### Production patch 0005

**Obsolete historical patch 0005 — superseded; not current.** The previous 47,022-byte patch had blob SHA-1 `db93824d6e58f5b858bd8a2c5d9a79bf898e9995`. Its earlier fixture results apply only to that prior patch stream. Current final patch 0005 is 49,008 bytes, blob `e13e5c5bc166d8cc3d5277a007b3b6888645711e`.

Patch 0005 adds six new files only under `usr/src/uts/intel/io/i915n/illumos/`: the resource parser, ranges parser and framebuffer-preservation helper, each with a header. It depends on patch 0002 (`adln_stolen_memory`) and patch 0004 (`adln_memory_bar` / prefetch-aware inventory). Its six file bodies are exact copies of the published project mirror blobs above.

**Historical only:** the prior disposable-fixture run used superseded 47,022-byte stream `db93824d6e58f5b858bd8a2c5d9a79bf898e9995`. That does not qualify final 0004/0005. In this follow-up, final-byte `git apply --stat`, `git apply --check`, apply, post-apply mirror byte comparison, reverse-check and reverse were **NOT EXECUTED**. Full pinned upstream apply remains **NOT PROVEN**. Upstream was not written.

The patch remains INACTIVE: no build source list or Makefile wiring, caller, probe/attach, PCI alias/ID, Gen12 change, runtime operation or hardware path.

## Candidate bundle integrity and provenance

Verified local archive:
- File: `OI-Intel-N150-LOCAL-C-HOST-CANDIDATES-2026-12-22.zip`
- Size: 33,670 bytes.
- SHA-256: `4cfdb4ea2c942f4d625c00cad4c8bdb3d8a8eb0f362c4777823aa76160b6fc92`
- Git blob SHA-1 (whole ZIP bytes, Git `blob <length>\0<bytes>` framing): `236d75d3941b1b87410bbc98bb52ab027e30a120`
- ZIP CRC: PASS. 30 entries (25 files and 5 directory entries). No embedded SHA256 manifest exists in this archive.
- Archive was a transfer source only; it is not a substitute for the now-published GitHub source files.

Candidate copies of some dependencies were stale and were deliberately not published over newer branch versions: `adln_amd64_pa.c/.h`, `adln_illumos_pci_config_adapter.c/.h`, and `adln_stolen_memory.h`. The branch's current dependency blobs were preserved. Exact current dependencies include `adln_stolen_memory.h` `62d26d7e6543763a2de3e16af26229c23088484e`, `adln_amd64_pa.h` `f70a2692872611994d77370779470cc6222ff060`, and `adln_illumos_pci_config_adapter.h` `e7d1ac24380c791b33f511699c47f62c642fad81`.

## Patch 0001–0004 historical status

- 0001 — GEM reservation-owner guard: defensive API invariant; current checked caller obtains/charges the reservation through the same GemCore, so no reachable production misroute was demonstrated. Historical Python/source-reference test 9/9. A real two-GemCore Rust/DDI test remains BLOCKED (no rustc/cargo and requires kernel/DDI fixture).
- 0002 — stolen-memory decoder and interval guard: historical strict GCC C99 host regression 58/58; no real GGTT PTE proof or framebuffer takeover.
- 0003 — LinuxKPI PCI-config adapter for GGC 0x50 and BSM 0xc0/0xc4: historical mock regression 21/21; no active caller or hardware config read.
- 0004 — AMD64 PA input and memory-BAR preflight: PA width remains UNKNOWN for owner boot and is supplied as explicit input only; BAR inventory consumes already translated CPU-physical ranges and preserves prefetchable. No active caller/probe/attach. Historical audit result 454/454 GCC and 454/454 UBSan on the 73bc audit snapshot; later local candidate run reported 455/455, but stale candidate dependencies mean it is not a new qualification of current branch PA code.

Do not reopen or repeat the closed PA-width source research. Do not treat these staged patches as an active driver.

## Earlier independent audit scope retained

The independent audit ZIP was tied to source HEAD `73bcdfab1d48cec352115b69a2bf9ecbf20ecc11`, not re-run wholesale on current HEAD:
- inner audit archive SHA-256 `8e19151082792c2ff88cc760547d4e72ebc7af6a471765f769415ee101ca1aa9`, CRC PASS;
- reported checks: ADL-N sources 12/12; project source suite 138/138; pinned OpenIndiana source 68/68; DRM source 3/3; RUN012 27/27; Actions 10/10; replay request 7/7; seal diagnostics 3/3; stolen/framebuffer 58/58; PCI adapter 21/21; PA/BAR 454/454 GCC and UBSan.
- C12: only narrow byte-exact link-output subgate 4,958 bytes / SHA-256 `2ab7c40545161085d555a44eea551002df43db3166e5edeb834f6fa26d3a5af5`; full current-source CLI not qualified.
- C13 RELRO FAIL.
- C07/C08 and full `verify12.py` remain BLOCKED / not accepted PASS.
- Runtime ABI/private layouts UNVERIFIED.
- Historical RUN012 attempt 6 (26 tests) remains immutable. None of the audit counts above is evidence of Intel N150 hardware acceleration.

## Current blockers and next gate

1. No live driver caller/build wiring exists for 0001–0005; all production patches remain staged and inactive.
2. PA numeric width on the owner boot remains UNKNOWN; no guessing or DMA/PPGTT substitution.
3. No real N150 PCI `reg`, `assigned-addresses` or `ranges` snapshot has been validated against the independent expected-resource manifest and actual ancestry.
4. The framebuffer helper uses a synthetic PTE callback. No real GGTT PTE reader or memory-type source is integrated.
5. GGTT BAR devmap is blocked: cache policy is unproven; pending mmap references, dup/partial munmap state, suspend/resume, revoke, surprise-removal and detach lifetimes remain open.
6. No full checkout apply for the entire 0001→0005 series against pinned upstream was performed.
7. Rust two-GemCore test and full RUN012/verify12 recovery gates remain unresolved as documented above.

**Next authorized work:** perform an offline source/API integration audit of the published 0001→0005 series against the pinned source contracts; check include/API compatibility and patch ordering without mutating upstream; expand only deterministic host regression gaps. Any step that requires target build, kernel/module operations, BE mutation, Actions, runtime/hardware or physical reads remains forbidden until separately authorized.

## Immutable constraints

- Only branch: `agent/oi-intel-n150-gpu`.
- Writable paths: `gpu-n150/**` and root `GPU-STATE.md`.
- `gpu-n150/ci/request.json` remains blob `e7178cc6425da1f333ecab381a3562a550268ef4`.
- OFFLINE ONLY · Published HOLD · RUN013 prohibited.
- No GitHub Actions/CI/replay; no target or driver build; no install/load/unload; no PCI alias/ID, probe/attach or Gen12 changes; no BE mutation; no firmware/DSI/panel/backlight/power operations; no physical PTE/MMIO reads; no framebuffer takeover or hardware tests.
- External pinned upstream repositories are READ-ONLY.
- Preserve ROTFB Build #12, AX101/Wi-Fi Tray/Firmware API 77, touchpad, USB, working/reserve BE, штатную графику/MATE, macOS project and unrelated branches.

---

# OI-Intel-N150 · GPU-RUN012 · В РАБОТЕ · OFFLINE ONLY · Published HOLD

**Состояние на 21.12.2026.** Team Lead: CONTINUE WITH CONDITIONS · OFFLINE ONLY. RUN012 полностью не принят; Published HOLD. RUN013 запрещён. Физический Chuwi не трогался и не должен трогаться. Никаких install/modload/attach/reboot/firmware/panel/GPU hardware tests. Не изменять BE, bootloader, PCI IDs/aliases, probe/attach policy, Gen12 ban, ROTFB Build №12, AX101/API77/Wi-Fi, touchpad, USB, Tray, macOS и другие ветки.

**Git provenance.** Repository Cadiocto/WhateverXe-MiniBook-X-N150; единственная рабочая ветка agent/oi-intel-n150-gpu; base 8178587721ae28c2f9e8966d971057dc9203ca11. Verified remote HEAD before this forensic continuation: 7c105285ea1e6939d083ee3bbc6ebaa0ef37ea88 (49 ahead / 0 behind). This continuation is published as a normal fast-forward documentation checkpoint; its new commit remains within root GPU-STATE.md and gpu-n150/**. Attempt 6 source/request SHA is a distinct older commit: 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6. It is run 50748654368 / attempt 1 / job 156600232392, completed SUCCESS at 2026-12-21T07:27:04Z. Attempt 5 source/request SHA 85f6f3426f838a88b80304356c55848e7bdf24e5 is separate and remains historical FAILURE. At verification on 21.12.2026 there are no active GPU Actions jobs. The replay was pinned AnyVM v0.7.5 / QEMU TCG, no component build, no driver load and no hardware passthrough.

**Входные архивы, повторная целостность.**
- Review ZIP: CRC PASS, SHA manifest 9/9.
- Previous GPU-RUN012-TEAM-LEAD.zip: 8,993,571 bytes, SHA-256 f3cb6b15ad3fa8edc2911f2fdfbce7c9d17fb25796948d67f8d2136197d1b8a7, CRC PASS, manifest 28/28.
- Resume ZIP: 8,004,324 bytes, SHA-256 429b6b3c38adee73b934e34386b280d3eedbaf22084c97ca0df5464828136462, CRC PASS, root manifest 40/40, Task manifest 15/15, compact nested review 15/15.
- K02 artifact 17350637484: 3,129,012 bytes, SHA-256 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c, internal checksums 549/549.
- J02 artifact 17354691728: 937,967 bytes, SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce, internal checksums 145/145. J02 outputs artifact 17354477559: 2,290 bytes, SHA-256 54bbd23d289eb2c246d3c8150532e1f6750564bdcfd59b52694cd128cabf96c2, 2/2.

**RUN status.**
- R12-D01: SUCCESS, run 50547571566.
- R12-J01: workflow SUCCESS, independent functional/evidence gate FAIL (BadShmSeg/XI2 release); historical failure retained.
- R12-K01: FAILURE, run 50551245819; proto/object inventory incomplete (83-byte proto list; objects inventory absent); historical failure retained.
- R12-K02: SUCCESS, run 50587984869 / job 156095401458, 12/12. 101/101 compile units; 219 declarations. Runtime ABI UNVERIFIED.
- R12-J02: SUCCESS, run 50594757269 / job 156116211818, 12/12. Renderer softpipe, DRI3 unavailable; this proves CPU software Xorg/MATE/GLX/Present path only, not Intel hardware acceleration.
- R12-REPLAY attempt 1: FAILURE before guest boot, run 50674426561 / job 156365616133. Root cause nested Azure runner KVM unavailable; AnyVM attempted KVM and QEMU returned Could not access KVM kernel module: Permission denied. Evidence artifact 17384809840: 10,226 bytes, SHA-256 f1ddbc35d118ec5362669383ad0571fd9cc9c982e27c8aedd63d5960acf5d758, CRC PASS, internal manifest 16/16. RUN011 source snapshot recovered, 448 files / 2,641,920 bytes, exact accepted commit/tree verified. Preflight contracts 17/17 PASS. Guest never booted; 374/103 tests NOT RUN. Optional K02/J02 artifact downloads from runner returned HTTP 401 and were recorded BLOCKED, never substituted.
- R12-REPLAY attempt 2: FAILURE due legacy test harness portability, run 50679625274 / job 156381993836, source/request commit 7cf6e114fc0032e1cf1cb8bf0935e6baf519f685. TCG guest boot SUCCESS (OpenIndiana Hipster 2026.10 amd64, illumos-b566148705). Host preflight 21/21; baseline exact PASS 448 files. RUN011 tests 75/75 PASS, RUN012 26/26 PASS, Actions 10/10, request 7/7 PASS, TL003/004 PASS. TL005/006 baseline 103 cases reproduces 18+17 deviations; fixed 103 cases 0 deviations, two runs identical. Legacy 299 FAIL: run004 51/51 and run005 25/25 PASS; CI sub-suite errors because test_ci.py called Sun as --64 and 12+ seal cases failed under Python 3.9 because hashlib.file_digest is unavailable; suite stops before run006–run010. Failure evidence 17388486673, 55,922 bytes, SHA 643c65b9..., CRC PASS, 35/35. Corrective patch committed f186055...: use pinned /usr/gcc/14/bin/gcc -x assembler; streaming hashlib.sha256 helper; test_ci syntax preflight. Attempt 3 pending separate request commit; no active GPU job.

**Full RUN011 baseline / full verify12.py — BLOCKED.** Exact 390,537,260-byte GPU-RUN011-TEAM-LEAD.zip SHA-256 6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024 was not found in current uploads/Library/GitHub Actions artifacts. The available 49,538-byte compact GPU-RUN011-REVIEW-RUN012-RU.zip (SHA-256 8fb6c0461f489e8863c589f77b66d4715f5d78c89070cde30907d27c9e42fe93) is an assignment/review ZIP, not the full RUN011 package. The exact RUN011 source commit/tree was reconstructed separately as a source-only TAR; this does not supply the absent full Team Lead package or historical root data. verify12.py has not been run to PASS. See gpu-n150/docs/RUN012-VERIFY12-BLOCKER.md for exact missing root files and minimum recovery inputs. No fake archive, manifest, or evidence was created.

**374 legacy regressions / 103 TL-005/006 scenarios.** Attempt 5 (run 50736390079 / job 156561489927) booted OpenIndiana Hipster 2026.10 amd64 under pinned AnyVM v0.7.5 TCG; kernel identity illumos-b566148705. Host preflight 21/21 PASS (Actions10 + replay request7 + TCG override4), Python compile/shell syntax/launcher checks and VM image verification PASS. RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12, RUN007 27/27, RUN008 48/48, RUN009 70/70 PASS (242/242 previous tests). RUN010 FAILED at `test_tables10.Tables.setUpClass`: 52 tests ran, one setup ERROR, five Tables methods did not execute. Exact exception: `FileNotFoundError: [Errno 2] No such file or directory: 'cc'` at `gpu-n150/run010/test_tables10.py:21`. Guest inventory confirms pinned `/usr/gcc/14/bin/gcc`, package `developer/gcc-14` version 14.3.0. This is a RUN010 test-harness compiler selection failure, not a demonstrated GPU driver defect. Full legacy 299 and aggregate 374 remain FAIL / NOT QUALIFIED; no skipped-test substitution. RUN011 75/75 and RUN012 26/26 PASS; Actions contracts 10/10; replay request 7/7; TL003/004 PASS. TL005/006 baseline: 103 scenarios reproduce 18+17 deviations; fixed: 103 scenarios, zero deviations, two byte-identical runs (SHA-256 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4). Next patch reuses the accepted `GPU_GCC14` / `/usr/gcc/14/bin/gcc` resolver from `gpu-n150/ci/test_ci.py`, preserves all C fixture bytes/rows/flags/assertions, and adds target guest checks for GCC14 --version and all five `Tables` tests before full RUN010. Full 299 requires `previous 242 new 57 skipped 0`. TCG software VM only; Intel hardware NOT TESTED.

**link12 / ELF / RELRO.** Exact original immutable K02/J02 Actions evidence archives have now been reacquired from their original IDs and independently verified locally on 21.12.2026: K02 artifact 17350637484, 3,129,012 bytes, SHA-256 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c, ZIP CRC PASS, 550 members; J02 artifact 17354691728, 937,967 bytes, SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce, ZIP CRC PASS, 146 members. These match the expected source identities in `gpu-n150/run012/actions12.py`; no replacement archives were used. The existing narrow helper replay of exact `gpu-n150/run012/link12.py` against original K02/J02 evidence and 65 N02 dependency keys remains byte-for-byte equal to `link-J02.json` (4,958 bytes, SHA-256 2ab7c40545161085d555a44eea551002df43db3166e5edeb834f6fa26d3a5af5, Git blob fa5b0869ed932e6325f58fc5b9cda357a22aed42); kbd imports 33/33, mouse 98/98, two UID 60001 sessions. **The full-checkout `link12.py` CLI has not yet been rerun** against these restored archives and exact project-relative tree, so full CLI qualification remains NOT YET QUALIFIED (input availability blocker resolved; execution gate remains open). `link-J02.json` is not promoted to full CLI PASS. Both DDX still lack PT_GNU_RELRO; `-z now` did not create it; `-z now,-z relro` returned rc=1. RELRO FAIL is retained.

**Runtime ABI / source audit.** From abi12.json: 20,108 declaration-unit records, 207 source signatures, 219 distinct consumer declarations; 191 EXACT, 12 ALIAS, 14 NO_CTF, 2 UNSPECIFIED; 14 CTF/header fallback comparisons. 3,459 localized call-site records replayed across linuxkpi/display/headless/drm_kms/drm_helpers. drm_core has 94 distinct names and 2,613 CTF/declaration sites but 0 mapped/replayed caller sites — explicit gap. 1,046 IPS SDK paths, 646 DRM/private, six DTrace, two isolated generated headers. Active loaded kernel identity, live provider binding/krtld, private layouts and machine-level runtime call ABI are not proved. runtime_abi=UNVERIFIED, private type layout UNVERIFIED; full kernel gate BLOCKED.

**Offline models / compile only.** GEM adapter is single-threaded and mocks fd/devmap/queue; scanout uses synthetic events and has no registers/ioctls/worker threads; GETPARAM/PAT fields are synthetic; DSI parser accepts only marked synthetic BDB256, native projection compile-only; media12.py performs stored ELF/symbol checks, no iHD dlopen, VA profiles UNQUERIED. See gpu-n150/docs/RUN012-MODEL-BOUNDARIES.md. No claims of actual DMA, IRQ/fence execution, panel/DSI/PHY/backlight, real scanout, Iris/Glamor/DRI3 or VA hardware decode.

**21-function preservation matrix.** gpu-n150/docs/RUN012-CHECKS.csv retains 21 function rows. All 63 device-specific cells (before GPU / Chuwi with GPU / after return) remain NOT TESTED. PAD/Wi-Fi/USB/Tray physical regressions were not evaluated; no adjacent component files were changed.

**Current review crosswalk** is in gpu-n150/docs/RUN012-REVIEW-CHECKS.md. Current statuses: C01–C04 PASS; C05 PASS WITH SCOPE (49 commits ahead, 0 behind, only GPU-STATE.md/gpu-n150 paths); C06 corrected; C07–C08 BLOCKED; C09 PASS · attempt6 complete OpenIndiana TCG regression 299/299 + RUN011 75/75; C10–C11 PASS fresh model replay, no hardware claim; C12 BLOCKED · NOT EXECUTED (full current-source CLI); C13 FAIL; C14 software only; C15 BLOCKED; C16–C19 MODEL/COMPILE/NOT TESTED; C20–C21 restrictions preserved; C22–C23 compliant; C24 PASS · verified local 0aa803 handoff archive; C25 RUN013 prohibited.

**Next actions.** Regression replay attempt 6 is accepted PASS; do not rerun it. link12-full-cli remains BLOCKED / NOT EXECUTED in this runtime. Original K02/J02 archives are hash/CRC/manifest verified, but no exact repository worktree is mounted and the container cannot resolve github.com; GitHub content fetch is text-only and cannot supply a full source checkout. The authorized path set excludes .github/workflows/**; current workflow has only contents:read and no R12-LINK12 runner contract. Do not use a pure-helper stub or repeat regression. A true CLI PASS needs a complete current-HEAD checkout plus an execution environment and exact command/output comparison. The drm_core zero caller-sites is forensically identified as a C-vs-Rust source coverage gap; ABI remains REQUIRED / runtime UNVERIFIED. Full verify12 remains BLOCKED on missing exact RUN011 owner package/history. No new regression replay, driver build/load, or hardware test. Published HOLD; RUN013 prohibited; physical Chuwi OFFLINE ONLY.
## Журнал RUN012
- 2026-12-21 · Repeated targeted GNU nm regression on the currently published RUN008 source: `python3 -m unittest -v test_media_abi.Declarations.test_native_constant_record`; result 1/1 PASS. GNU nm identity `GNU nm (GNU Binutils for Debian) 2.44`. Exact raw unittest output SHA-256 `871c3df9862810ddc48074ce366ef1986508cdabd42a3794a55118dce8544864`, file `gpu-n150/evidence/run012/attempt4-gnu-nm-local-smoke.log`. Linux host only; OpenIndiana attempt5 still active and required.
- 2026-12-21 · R12-REPLAY attempt 5 host preflight SUCCESS: Run 50736390079 / job 156561489927 / source SHA 85f6f3426f838a88b80304356c55848e7bdf24e5. 21/21 host contracts passed (Actions10, replay request7, TCG override4); Python entrypoint compile checks and bash -n guest/hosted passed; pinned AnyVM v0.7.5 TCG and 1800s timeout capabilities verified; local launcher node --check and image SHA/staging succeeded. Guest OpenIndiana VM step has started and remains IN PROGRESS; no guest regression counts accepted yet. Only one active GPU job; no driver build/load or hardware pass-through.
- 2026-12-21 · R12-REPLAY attempt 5 started. Run 50736390079 / attempt 1 / job 156561489927 / source and request SHA 85f6f3426f838a88b80304356c55848e7bdf24e5. Commit includes GNU nm resolver fix 41ecd402f29a4152f252be75dfaf19a84422162c. Job state at checkpoint: checkout PASS, evidence initialization PASS, host prepare/preflight IN PROGRESS, guest pending. TCG-only / 1800s / OFFLINE; no component build, no driver load, no hardware passthrough. This is the only active GPU Actions job.
- 2026-12-21 · RUN008 GNU nm fix persisted and read back: commit 41ecd402f29a4152f252be75dfaf19a84422162c, file blob f4bde0da957634e4b6426adcaa86a9c680e4ed25. Targeted Linux test_native_constant_record passed 1/1 with GNU nm 2.44; C++ fixture and all original positive/negative getparam checks remained, test method count=3 unchanged. This host test is not OpenIndiana qualification. No active GPU job at time of verification; next R12-REPLAY attempt is a single isolated run.
- 2026-12-21 · GNU nm source fix WIP: gpu-n150/run008/test_media_abi.py now prefers /usr/gnu/bin/nm; it validates the tool's --version contains GNU before using -C --defined-only; PATH fallback is accepted only if it is also GNU. Existing C++ layout fixture, GETPARAM value and invalid-output negative checks unchanged; no test method added. Targeted Linux host test test_native_constant_record: 1/1 PASS using GNU nm 2.44. This host smoke does not qualify OpenIndiana; next execute one R12-REPLAY only after commit/read-back and zero-active-job check.
- 2026-12-21 · resumed from remote branch HEAD 48b1299554dec0118fdb76ea7d382bc40ca4c80f. Local runtime inspection: no git worktree, no QEMU/AnyVM/Python replay subprocess, no unfinished VM; previous local execution is dead, not blocked. Actions run 50684356686/job 156396898018 is completed FAILURE, no active GPU jobs. Evidence artifact 17390530939 (56,641 bytes, SHA-256 6dde74fffb379e0af4e1fd096fe5b293a1eb11044aa1b2843bc1c19759372af1), ZIP CRC PASS, internal manifest 35/35. RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12, RUN007 27/27 PASS; RUN008 48 tests, 47 pass + one ERROR in test_native_constant_record (nm -C --defined-only calls Solaris /usr/bin/nm instead of GNU /usr/gnu/bin/nm). RUN009/010 not run; 299/374 FAIL. RUN011 75/75, RUN012 26/26, Actions 10/10, request 7/7, TL003/004 PASS; TL005/006 baseline 103 reproduces 18+17, fixed 103/103 zero twice with identical output. verify12 FULL BLOCKED (missing original history/patch/evidence); link12 full CLI BLOCKED (K02/J02 artifact downloads HTTP 401). Immediate repair: use explicit GNU nm resolver and verify --version, no assertion/count weakening.
- 2026-12-21 · R12-REPLAY attempt 4 · completed FAILURE: Run 50684356686 / job 156396898018 / source 2b256466b66e37f69be001904166984eefab8b92. TCG OpenIndiana guest booted; RUN004 51, RUN005 25, CI 9, RUN006 12, RUN007 27 pass. RUN008 47/48 with one ERROR: unqualified nm selected Solaris /usr/bin/nm, not GNU /usr/gnu/bin/nm. RUN009/010 not run; 299/374 FAIL. Artifact 17390530939, 56,641 bytes, SHA 6dde74fffb379e0af4e1fd096fe5b293a1eb11044aa1b2843bc1c19759372af1, CRC PASS, 35/35. No driver build/load or hardware test.
- 2026-12-21 · Guarded __packed fallback published in commit 6027173cb8ebd53a885ff4064a6d0a8985012bcc. Linux smoke with -Werror passed in two modes: platform macro already defined and fallback path without platform macro; both report sizeof=5 / offsetof(v)=1. This is host-only, not OpenIndiana runtime proof. Attempt3 result remains FAIL in gpu-n150/evidence/run012/attempt3-result.json. Attempt4 pending separate request commit after no active job check.
- 2026-12-21 · R12-REPLAY attempt 3 · FAILURE (run 50682177638/job 156390046120; source f952e1b5...). Portability fix succeeded: run004 51/51, run005 25/25, ci 9/9, run006 12/12 PASS. It reached run007 27 tests; 26 PASS, one ERROR test_mipi_layout_against_pinned_header: OpenIndiana <sys/ccompile.h> already defines __packed, synthetic layout.c redefines it, -Werror rejects. Wrapper stopped before run008–run010; 299 still FAIL. RUN011 75/75, RUN012 26/26, Actions 10/10, request 7/7, TL003/004 PASS; TL005/006 baseline 103 reproduces 18+17 deviations; fixed 103/0 twice identical. Evidence 17389126901, 56,154 bytes, SHA d7455d54..., CRC PASS, 35/35. Fix published next as a guarded fallback macro in layout.c; do not lower Werror or remove layout assertions.
- 2026-12-21 · R12-REPLAY attempt 3 started: Run 50682177638 / job 156390046120 / attempt 1 / source and request SHA f952e1b5ec69b28c603661c79ce354c754c902e1. Request now exercises Python 3.9-compatible seal SHA and GCC14 assembler smoke fixes; TCG forced, 1800s boot timeout, no KVM required only for this replay stage. Checkout and evidence init SUCCESS; host preflight in progress; guest pending. Single active GPU job.
- 2026-12-21 · Linux local smoke of portability fix: using host GCC/objdump, four assembler fixture instructions produced expected control counts (nop=0, movaps=1, fldz=1, vzeroupper=1); .gpu_abi fixture object generated; streaming digest_file('abc') matched SHA-256 ba7816bf... . This validates command/source mechanics on Linux only; OpenIndiana attempt 3 remains required. No CI job active before new request.
- 2026-12-21 · Fix commit f186055ac3de0dc220ae15a7b515b2187003ef58: ci/test_ci.py no longer invokes host Sun as --64; assembles test objects via pinned /usr/gcc/14/bin/gcc -m64 -x assembler. ci/seal.py uses portable streaming digest_file instead of Python 3.11+ hashlib.file_digest; existing test_transfer checks digest function without adding a test count. prepare.py compiles test_ci.py before VM. Commit fast-forward [skip ci]; request unchanged pending attempt 3.
- 2026-12-21 · R12-REPLAY attempt 2 complete, FAILURE only at legacy-299. VM booted under pinned AnyVM TCG and ran real OpenIndiana Hipster 2026.10 amd64 (kernel illumos-b566148705). Exact source baseline PASS: 448 files / 2,641,920 bytes, SHA b8948864... Run011 suite 75/75 PASS, Run012 26/26 PASS, Actions guard 10/10, request guard 7/7 PASS. TL003/004 controls PASS. TL005/006 baseline 103/103 reproduces 18+17 deviations; fixed 103/103 0 deviations, run twice with identical output hashes. legacy-299 FAILED in its ci/ sub-suite: two assembler tests invoke system Sun as with GNU --64; seal negative tests fail because hashlib.file_digest unavailable in Python 3.9. Suite aborts before remaining run006–run010. Full verify12 BLOCKED; link12 full CLI BLOCKED due artifact HTTP 401. Attempt2 evidence 17388486673: 55,922 bytes, SHA 643c65b9..., CRC PASS, 35/35. WIP repair: GCC14 assembler driver and streaming SHA compatible with Python 3.9.
- 2026-12-21 · Synced GPU-BUILD-HISTORY.md, GPU-KNOWN-ISSUES.md and GPU-ROADMAP.md with R12-REPLAY attempt 1 KVM failure and attempt 2 TCG-only progress. No source or workflow request changed.
- 2026-12-21 · Repeated clean extraction from all four supplied archives: review 9/9; previous Agent ZIP 28/28; resume root 40/40; Task 15/15. Re-ran Checks/check_j02.py, check_k02.py, replay12.py from clean resume extraction: all PASS; 9 original Actions archives / 1,496 inner hashes verified; re-ran test_actions12.py from clean Agent extraction: 10/10 PASS. Exact log committed at gpu-n150/evidence/run012/input-clean-extraction.log. This does not close full RUN011 baseline, verify12, 374 fresh regression or 103 TL replay.
- 2026-12-21 · Deep source ABI audit expanded from preserved `abi12.json`: 20,108 declaration-unit records; 219 consumer declarations vs 207 source signatures; 191 EXACT / 12 ALIAS / 14 NO_CTF / 2 UNSPECIFIED. 3,459 localized caller records replayed (linuxkpi 1361, display 1166, headless 508, drm_kms 420, helpers 4); drm_core 94 distinct / 2,613 declaration+CTF sites but 0 caller sites replayed, explicit coverage gap. `private_type_layout` and runtime_abi remain UNVERIFIED. Expanded RUN012-ABI.md; no runtime claim.
- 2026-12-21 · R12-REPLAY attempt 2 · host preflight SUCCESS. Run 50679625274, attempt 1, job 156381993836, source/request SHA 7cf6e114fc0032e1cf1cb8bf0935e6baf519f685. prepare.py completed: pinned AnyVM v0.7.5 capability check, forced TCG launcher patch, 1800s timeout, Node syntax check, Python entrypoint compile, guest/hosted bash -n, 10 Actions tests + 7 replay-request tests + 4 TCG override tests (21 contract tests). VM image preparation/launcher stage completed. Guest step is now in progress; TCG launch/boot and regression counts remain unverified.
- 2026-12-21 · R12-REPLAY attempt 2 started: Run 50679625274, attempt 1, job 156381993836, request/source commit `7cf6e114fc0032e1cf1cb8bf0935e6baf519f685`. Stage `R12-REPLAY`, OFFLINE ONLY, single active GPU Actions job. Host preflight in progress; checkout/init evidence PASS; VM guest pending. This attempt forces pinned AnyVM v0.7.5 TCG with 1800s boot timeout and bypasses KVM only for this isolated stage. No driver build/load or hardware pass-through.
- 2026-12-21 · R12-REPLAY attempt 1 · FAILURE (run 50674426561, job 156365616133, source 2b30babdd315c80a928c1c8cc9dbcc603333adf7). Evidence artifact 17384809840, 10,226 bytes, ZIP SHA-256 `f1ddbc35d118ec5362669383ad0571fd9cc9c982e27c8aedd63d5960acf5d758`; ZIP CRC PASS; internal manifest 16/16 PASS. `prepare` SUCCESS: exact RUN011 commit/tree `a40a4ea9d5807eb0521639d48c67463cc0d875b2` / `d75e05beb88b828e806740dee1b4a3fdd888075b`, git archive 448 files / 2,641,920 bytes, SHA-256 `b89488643dcd3b1939d039dd656963fdf182ed3bda8fda00f8023928f2004a95`; Actions/request contracts 10/10 + 7/7 PASS. Guest FAILURE before OS boot: host is nested Azure/Microsoft hypervisor; `KVM False`; AnyVM tried KVM QEMU launch and QEMU returned `Could not access KVM kernel module: Permission denied`. Consequently 374 regression tests, RUN012 26 tests and TL 103 scenarios were NOT RUN. Both optional Actions artifact API downloads (K02 17350637484, J02 17354691728) HTTP 401 with no token; status BLOCKED; credentials are not passed into the guest. `hosted` placeholder succeeded; inspect/seal failed because guest results absent. Corrective path: force AnyVM TCG only on R12-REPLAY, skip `/dev/kvm` access only on this stage; all other stages unchanged.
- 2026-12-21 · TCG WIP refinement: TCG mode bypasses both prepare.py KVM check and local action `/dev/kvm` access/chmod branch; pinned AnyVM v0.7.5 receives `--tcg` + 1800s boot timeout only for R12-REPLAY. Added four unit tests for exact injection, preservation, missing and duplicate marker rejection. Host preflight now expects 21 contract tests. KVM behavior for all other workflow stages unchanged.
- 2026-12-21 · Source audit model boundaries: GEM adapter is single-threaded and mocks fd/devmap/queue; scanout uses synthetic events and has no registers/ioctls/worker threads; GETPARAM/PAT uses synthetic GT/engine/copy callbacks; VBT parser accepts a marked synthetic BDB256 fixture only, native_projection12 is compile-only and not registered; media12 inspects stored ELF/load reports without dlopen and profile query remains UNQUERIED. Added RUN012-MODEL-BOUNDARIES.md. These results remain MODEL/COMPILE only, not runtime ABI or hardware.
- 2026-12-21 · Исправлена host-side sealed-step contract: `hosted.sh` теперь записывает `replay-hosted\t0`, требуемый новым `seal.py`; до этого значения в hosted.tsv не было бы, и WIP был бы корректно отклонён seal. Повторно проверен request.json — он всё ещё R12-J02, dispatch ещё не происходил.
- 2026-12-21 · Исправлена подготовка R12-REPLAY: удалён недостижимый дублирующий baseline-fetch block; перед VM выполняются compile() всех новых Python entrypoints, bash -n guest/hosted и unit preflight test_actions12.py + test_replay_request.py. Длинная VM job не стартует при синтаксической или schema ошибке.
- 2026-12-21 · WIP R12-REPLAY: подготовлен отдельный одноразовый Actions stage без пересборки kernel/Mesa/iHD. RUN011 source baseline закреплён точными commit/tree, baseline TAR создаётся из git archive. VM stage запускает legacy 299 + RUN011 75 + RUN012 26 regressions, request/Actions contracts 17 tests, TL-005/006 baseline 103 cases и fixed 103 cases дважды. Optional K02/J02 artifact downloads проверяются SHA; полный verify12 остаётся BLOCKED, если отсутствуют original history manifests/evidence. Stage пока не dispatch; перед отправкой обязательна проверка всех Python entrypoints и request parser.
- 2026-12-21 · Review continuation: review ZIP 9/9, prior handoff 28/28, resume root 40/40, Task 15/15, nested compact review 15/15. R12-K02 Evidence artifact 17350637484 obtained directly from GitHub; 549/549 inner checksums pass. Exact link12.py source replayed with narrow pure-helper stubs against original K02/J02 evidence and 65 N02 dependency keys from current GitHub N02-native.json. Output 4,958 bytes / SHA-256 2ab7c405... byte-for-byte matches remote link-J02.json blob fa5b0869.... DDX imports 33/33 and 98/98; both modules lack PT_GNU_RELRO; RELRO remains FAIL. Full checkout CLI replay was not performed. Next: isolated regression-only Actions stage for 374 tests + 103 TL replay.

- 2026-12-20 · Возобновление после указания владельца. SHA256SUMS корня 39/39 и Task 14/14. Проверены девять архивов Actions и 1,496 внутренних контрольных сумм. J02 Run 50594757269 / Job 156116211818 / attempt 1 подтверждена SUCCESS 12/12; онлайн Evidence/Outputs повторно скачаны, digest совпал с resume ZIP. Пройдены Checks/check_j02.py, check_k02.py и replay12.py. Исходные J01 и K01 отказы сохранены. Изменения: actions.json, actions12.py, ci/test_actions12.py, verify12.py, link-J02.json. Коммиты 82a505a, 74aeff6, 0c7c710. Следом — зафиксировать полное состояние и собрать поставку TL.
- 2026-12-20 · Независимая сверка J02: MATE на собственном Xorg 2/2, Present 16/16, GL_FRONT immediate 20/20 и synchronized 20/20, закрытие без BadShmSeg, GLX rebind, XI2/CORE и peer button release. Renderer softpipe, DRI3 0, hardware acceleration NOT TESTED. Link audit 65 путей, kbd 33/33 и mouse 98/98 imports; RELRO FAIL сохраняется. TL005/006 evidence показывает 54+49 сценариев, 0 violations; полный replay в текущей среде не выполнялся. Проверка нового actions12 contract — 10/10 PASS.
- 2026-12-20 · Ошибка verifier hook в первом промежуточном коммите выявлена при чтении exact remote source; исправлена полностью в 0c7c710a289fad811812771401dcac266010b9d9. Полный verify12.py не запускался/не пройден: отсутствуют root evidence/ и history/GPU-RUN011-REVIEW-RUN012-RU.zip, необходимые для чистого replay. Не заменять фиктивными fixtures. Аппаратные поля 21×3 остаются NOT TESTED.
- 2026-12-20T12:28:22+05:00 · Сохранение перед остановкой по указанию владельца. Проверены реальные функции i915_getparam_ioctl и ext_set_pat f65a9df3 со стендовыми данными под ASan/UBSan. Пробный повтор выявил лишний stdout отрицательных тестов после OK. Вывод перехвачен внутри теста с сохранением проверок. Повторено 26/26. Отдельно воспроизведены отрицательные J01, K01 и таблица ABI по P02/K02. База ecd4f21622c8. GPU-STATE.md, gpu-n150/run011/git11.py, gpu-n150/run012/test_gate12.py, gpu-n150/run012/verify12.py, gpu-n150/evidence/run012/param12.log, gpu-n150/run012/param12.c, gpu-n150/run012/param12.py, gpu-n150/run012/upstream/i915_getparam.c, gpu-n150/run012/upstream/params.h Далее Остановиться. Только после нового поручения проверить gh run view 50594757269 и не повторять K02.
- 2026-12-20T12:22:02+05:00 · Связаны GEM create, очередь вывода и восстановление DSI в C-стенде. ASan/UBSan 96/96 BO освобождены. Устранены записи времени готовности отброшенных кадров. Проверены поставщики ELF J01 и K02. База 4f438d9ee634. GPU-STATE.md, gpu-n150/run011/gem11.py, gpu-n150/run012/gem12.c, gpu-n150/run012/test_video12.py, gpu-n150/run012/video12.py, gpu-n150/evidence/run012/link-J01.json, gpu-n150/evidence/run012/scanout12.log, gpu-n150/run012/link12.py, gpu-n150/run012/scanout12.c, gpu-n150/run012/scanout12.py Далее gh run view 50594757269, затем проверка обеих поставок J02 и replay из чистой распаковки.
- 2026-12-20T12:15:05+05:00 · Сверены 219 объявлений и 207 функций с CTF. 191 совпадение нормализованных прототипов и 12 через typedef, 0 расхождений среди сравнимых. 14 без CTF, nodev и nulldev без списка аргументов. Отдельно нет объявлений __stack_chk_fail и specfind, 12 thunk. 3459/3459 локализованных позиций, 101/101 единиц, 1700 путей. Первый повтор генератора требовал родительский каталог, исправлено. 26/26 локально. J02 в VM. База e0a3f0dbecdf. GPU-STATE.md, gpu-n150/docs/RUN012-ABI.md, gpu-n150/evidence/run012/abi12.json, gpu-n150/evidence/run012/private.json, gpu-n150/run012/compare12.py, gpu-n150/run012/source12.py, gpu-n150/run012/test_compare12.py Далее Проверить удержание кадров и возврат при ошибках, провайдеры 65 путей. Следить за gh run view 50594757269.
- 2026-12-20T12:08:43+05:00 · R12-J02 · a8405bffd32b9dc6795789de669037b898dff148 · [run 50594757269](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50594757269) · [job 156116211818](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50594757269/job/156116211818) · attempt 1 · in_progress. Артефакты ожидаются. Последние завершённые K02 success и K01 failure, шаг 8. Одна GPU job. Код 4cbef6484d24bbe6f3f8fcef89b638117ba99593. База a8405bffd32b. GPU-STATE.md,  Далее gh run view 50594757269. Не дублировать. Сверить объявления K02 с CTF IPS 23344, затем получить оба результата совместной проверки.
- 2026-12-20T12:07:50+05:00 · Изолированный кандидат J02. Освобождение cso framebuffer при unbind softpipe до потери loader, учёт XImage и shmid=0, повторная привязка GLX, потоковый errno mouse DDX. Сначала test_same_client выявил различие сценария, теперь обе ветви повторяют один клиент. SHA Mesa и mouse проверены. CI 9/9, run012 22/22. J01 при равенстве описей отклонён отдельно по GLX и XI2, MATE проходит. В J01 отсутствует исполняемый профиль, необходима новая проверка изменённых Mesa и DDX. База f1b9d019335c. GPU-STATE.md, gpu-n150/ci/guest.sh, gpu-n150/ci/hosted.sh, gpu-n150/ci/inspect_elf.py, gpu-n150/ci/prepare.py, gpu-n150/ci/request_input.py, gpu-n150/ci/seal.py, gpu-n150/run012/desktop12.py, gpu-n150/run012/front12.py, gpu-n150/run012/gate12.py, gpu-n150/run012/joint12.py, gpu-n150/run012/seat12.py, gpu-n150/run012/jointgate12.py, gpu-n150/run012/mesa-release.diff, gpu-n150/run012/test_jointgate12.py Далее Сверить Actions. Отдельно запросить R12-J02 без iHD и ядра.
- 2026-12-20T12:04:10+05:00 · Решение TL и владельца от 20.12.2026 после K02, продолжить 1–16 OFFLINE ONLY. SHA 20609b9f… 34/34 и 15/15. Повтор K02 и исходных отказов J01 совпал. В J01 seal сравнивал описи независимо от результата клиента. Обнаружен глобальный errno в mouse_drv.so и Read error Error 0 у обоих источников. В GLX dri_destroy_context освобождает drawable перед driDestroyContext, кэш softpipe удерживает передачу до разрушения. Активных 0/56. База 7ce9ce26abad. GPU-STATE.md,  Далее Проверить последний put при живом drawable, потоковый errno и обязательный контроль J02 по J01.
- 2026-12-20T11:00:09+05:00 · R12-K02 success · 8777fcc210f03aeb3ed15469bc691db8b717960c · [run 50587984869](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869) · [job 156095401458](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/job/156095401458) · attempt 1 · 12/12. [17350637484](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/artifacts/17350637484) sha256:3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c до 2027-03-20T05:50:47Z (549 сумм). [17350144008](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/artifacts/17350144008) sha256:7ade0ee1c9d5b48c87fce0b38a4e34cdfe98eb74d3187dacfc69975e409ab157 до 2027-03-20T05:50:47Z (2 сумм). Артефакты скачаны, описи инспектора и outputs побайтно совпали, SHA-256 81e6cbfb1afca81bd7a559844df5605f388eed45ee63fa5b7ec024ee4a2233ed. gate12 equal, source_only, functional true. Исторический K01 остаётся FAIL. 56 запусков, активных нет. База 1c9a746d8162. Далее Разобрать завершение swrast и обработку USB в отдельном стенде. Проверить 219 объявлений по провайдерам.
- 2026-12-20T10:51:10+05:00 · R12-K02 · 8777fcc210f03aeb3ed15469bc691db8b717960c · [run 50587984869](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869) · [job 156095401458](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/job/156095401458) · attempt 1 · in_progress · Check request, source, SDK inputs and VM image. Артефакты ожидаются. База 8777fcc210f0. Изменены GPU-STATE.md. Далее Проверить gh run view 50587984869 и получить оригиналы после завершения. Не дублировать задание.
- 2026-12-20T10:50:12+05:00 · На SHA 134add808f5d исходный seal с восстановленной описью возвращает 1. Повторный inspect совпал с inspection.log, SHA-256 реконструкции 81e6cbfb1afca81bd7a559844df5605f388eed45ee63fa5b7ec024ee4a2233ed. Новый код требует точные 83 байта, отсутствие объектов, SDK и сравнение результатов с независимым сохранением описи даже при отказе. 4/4 новых и 9/9 CI. Для свежего K02 дополнительно обязательны 101/101, 219 объявлений, C-проекция и совпадение host/VM. Исходный ZIP RUN011, 1000/1000 сумм. База 047b3dbc4387. Изменены gpu-n150/ci/guest.sh, gpu-n150/ci/hosted.sh, gpu-n150/ci/inspect_elf.py, gpu-n150/ci/prepare.py, gpu-n150/ci/request_input.py, gpu-n150/ci/seal.py, gpu-n150/run012/gate12.py, gpu-n150/run012/test_gate12.py, GPU-STATE.md. Далее Сверить очередь, запросить только R12-K02. Файл outputs/inventory.json предыдущей попытки недоступен. Требуется подлинное сравнение с новым инспектором.
- 2026-12-20T10:47:59+05:00 · R12-K01 failure · 134add808f5dcbdfc2da13647ae9d1ae43f850e2 · [run 50551245819](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819) · [job 155980622320](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819/job/155980622320) · attempt 1 · 8 Seal evidence and retain original status · [17334389832](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819/artifacts/17334389832) sha256:36e16b5236385fdccf8deede01046cf50483c33189dccad73ebb66e463d16eee до 2027-03-19T23:02:14Z (547 сумм). Повтор resume/Checks/replay12.py совпал с baseline.txt. 30 + 15 файлов и 691 внутренняя сумма. Проверены 55 запусков ветки, активных нет. Сборщик сохраняет все файлы proto, включая штатный .gitignore, blob 353c233d5c3014b154a389c05b30f50c950ed78b. Первое расхождение на шаге 8, rc=1. Выходная опись не опубликована. База 6757ed6b0cc8. Изменены gpu-n150/GPU-BUILD-HISTORY.md, gpu-n150/evidence/run012/actions.json, GPU-STATE.md. Далее Повторить seal на неизменённых K01, проверить строгую опись и отрицательные контроли. Восстановить отдельную проверку inventory.json.
- 2026-12-20T04:02:21+05:00 · R12-K01 · 134add808f5dcbdfc2da13647ae9d1ae43f850e2 · [run 50551245819](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819) · [job 155980622320](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819/job/155980622320) · attempt 1 · in_progress · Check request, source, SDK inputs and VM image. Артефакты ожидаются. База 134add808f5d. Файлы GPU-STATE.md. Далее Проверить окончание R12-K01, забрать и сверить артефакты. Сохранить первичные журналы.
- 2026-12-20T04:01:43+05:00 · R12-J01 success · 4a76024ad8edf85d83374a07414df6e7b6147aec · [run 50548824258](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258) · [job 155973023614](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/job/155973023614) · attempt 1 · 12/12. [17334678434](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/artifacts/17334678434) sha256:80546274a1f7f21ff4154c375b1a7d4095b99266f313c511cae141b6818e2c84, [17334464441](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/artifacts/17334464441) sha256:0ab8bca0873a52097be2df416c78d010f1124c9adb82aa5496e7b5fa166c5f48. [История](gpu-n150/GPU-BUILD-HISTORY.md). Сохранены два MATE PASS и Present 16/16. Оба исходных контроля GL_FRONT дали 20/20 неверных чтений. Исправление дало 20/20 немедленных, 20/20 с синхронизацией и два полных растра в каждом сеансе, но оба закрытия FAIL 1, MIT-SHM BadShmSeg X_ShmDetach после нового put. DDX в Xorg 82944/82944 в порядке, XI2 FAIL 2 при отпускании правой кнопки второго источника. Эти результаты требуют отдельных исправлений. В архиве J01 два пользовательских DDX и лицензии, общее описание manifest не учитывало их, исправлено для последующих заданий. База 111ebb5c29ed. Файлы gpu-n150/GPU-BUILD-HISTORY.md, gpu-n150/evidence/run012/actions.json, gpu-n150/run011/verify_delivery.py, gpu-n150/run012/probe12.py, gpu-n150/run012/providers12.json, gpu-n150/run012/providers12.py, gpu-n150/run012/verify12.py. Далее После исправления сверить те же критерии с неуспешным J01. Сохранить первичные логи.
- 2026-12-20T03:57:38+05:00 · Все 101 строки запуска GCC восстановлены с исходными параметрами из K02. Выявлен и снят конфликт между обязательной описью SDK при наличии дерева DRM и общим условием без collect.exit. Для K01 обязательны код 0 и пустые объекты и proto, сборка модулей исключена. CI 9/9. Зафиксирован план отдельной BE без выполнения. Подготовлена проверка деревьев от обратного патча. База 888c6d61a34c. Файлы gpu-n150/ci/seal.py, gpu-n150/docs/RUN012-RECOVERY.md, gpu-n150/run011/git11.py, gpu-n150/run012/git12.py, gpu-n150/run012/probe12.py. Далее После J01 сверить результаты GLX, MATE, XI2 и запускать K01 только при пустой очереди.
- 2026-12-20T03:54:12+05:00 · По двум архивам N02 сверены приватные провайдеры libva/iHD и символы Initialize/Execute четырёх декодеров. Новые проверки NV12/P010 различают декодирование, импорт, повтор, показ, отмену и инвалидацию. Tray c5ac4a4f 1.4.19 прочитан без изменений, 14 циклов настроек в синтетическом home. План BE отвергает общие данные и зависимость от сети, экрана и GUI. Аппаратные действия не выполнялись. База 8a7801737d29. Файлы gpu-n150/evidence/run012/media.json, gpu-n150/evidence/run012/tray.json, gpu-n150/run012/media12.py, gpu-n150/run012/recovery12.json, gpu-n150/run012/recovery12.py, gpu-n150/run012/test_be12.py, gpu-n150/run012/test_video12.py, gpu-n150/run012/tray12.py, gpu-n150/run012/video12.py. Далее После J01 сверить результаты GLX, MATE, XI2 и запускать K01 только при пустой очереди.
- 2026-12-20T03:48:21+05:00 · Проверены 9 закреплённых источников для DSI, включая WhateverXe, порт и Linux. На C с ASan/UBSan прошли 16 порядков завершения GEM, 64/64 освобождения, 132 графа с двумя вариантами поворота, 9306 префиксов, 35 повреждений и 2 × 2304000 пикселей с обратной парой координат. Первая сборка обнаружила отсутствие return после переименования main в тесте, исправлено. Подготовлен короткий K01 без сборки и линковки модулей. База 6df009ca2a2f. Файлы gpu-n150/ci/guest.sh, gpu-n150/ci/hosted.sh, gpu-n150/ci/inspect_elf.py, gpu-n150/ci/prepare.py, gpu-n150/ci/request_input.py, gpu-n150/ci/seal.py, gpu-n150/evidence/run012/dsi-sources.json, gpu-n150/evidence/run012/gem12.log, gpu-n150/evidence/run012/portable12.json, gpu-n150/run011/gem11.c, gpu-n150/run011/gem11.py, gpu-n150/run012/gem12.c, gpu-n150/run012/panel12.c, gpu-n150/run012/panel12.h, gpu-n150/run012/portable12.py, gpu-n150/run012/probe12.py. Далее После J01 сверить результаты GLX, MATE, XI2 и запускать K01 только при пустой очереди.
- 2026-12-20T03:41:39+05:00 · Копия K02 проверена по elfdump, .symtab, зависимостям и реальному журналу. 207 функций по CTF, 12 thunk, 14 объявлений. Проверка сначала отвергла две двойные записи в resolution.tsv для drm_core. Восстановлен расчёт зависимости specfs для обеих, проверены все шесть профилей. Для нового опыта отобрана 101 единица. Оригинальные объектные файлы в K02 не сохранены. База 7b5e1baa90f6. Файлы gpu-n150/evidence/run012/consumer-before.json, gpu-n150/run012/consumer12.py, gpu-n150/run012/units12.json. Далее Сопоставить вызовы по размерами функций и смещениям, не считать повторы объектами K02. Дождаться J01 до нового запроса.
- 2026-12-20T03:37:17+05:00 · R12-J01 · 4a76024ad8edf85d83374a07414df6e7b6147aec · [run 50548824258](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258) · [job 155973023614](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/job/155973023614) · attempt 1 · in_progress · Check request, source, SDK inputs and VM image. Артефакты ожидаются. База 4a76024ad8ed. Файлы GPU-STATE.md. Далее Проверить окончание R12-J01, забрать и сверить артефакты. Сохранить первичные журналы.
- 2026-12-20T03:36:53+05:00 · Готов J01. Исправление проверяется с исходным контролем в одной инструментированной библиотеке. Обнаружен патч shmat в принятой сборке, оба патча проверены последовательно с --fuzz=0. Точные отказы на неверном буфере, отсутствии пробы, ошибке GL, raster и Present. N02 оба исходных журнала дают [10,0]. База 4a88136add24. Файлы gpu-n150/ci/guest.sh, gpu-n150/ci/hosted.sh, gpu-n150/ci/inspect_elf.py, gpu-n150/ci/prepare.py, gpu-n150/ci/request_input.py, gpu-n150/ci/seal.py, gpu-n150/run012/desktop12.py, gpu-n150/run012/joint12.py, gpu-n150/run012/seat12.py, gpu-n150/run012/test_front.py. Далее Сверить очередь и запросить R12-J01.
- 2026-12-20T03:34:33+05:00 · R12-D01 success · 6be575364c3bfe0ebfbc09a9d66d45ef2a0f3d69 · [run 50547571566](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566) · [job 155969121015](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/job/155969121015) · attempt 1 · 12/12. [17333813318](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/artifacts/17333813318) sha256:88a07a120a75b26cae15ac8c177ff89610fa996ac40d008ab107543556a9aa21, [17333394030](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/artifacts/17333394030) sha256:100854fd6ec7ebc1e162abbe4b511c6ca14ebd7322ac205b9f918c8181089ebd. [История](gpu-n150/GPU-BUILD-HISTORY.md). Восстановлен отсутствующий VM-профиль без Mesa и iHD. UID 60001, два запуска MATE с новым Xorg. Present 16 кадров. Динамически загружены все четыре модуля в обоих процессах, mouse и kbd XInput 24.4. Системный GI FAIL, частный 3.54.3 PASS. На малом объекте системный ld отвергает relro, один now не создаёт сегмент. Отдельно локальная сборка оригинальных функций с патчем дала lost 10 → 0, gets 11 → 1, puts 0 → 1. LSan на стенде несовместим с ptrace, ASan/UBSan включены. База 3c2c19fb39d3. Файлы gpu-n150/GPU-BUILD-HISTORY.md, gpu-n150/evidence/run012/actions.json, gpu-n150/evidence/run012/front12.log, gpu-n150/run007/focus_stage.py, gpu-n150/run008/inputs.py, gpu-n150/run012/front12.py, gpu-n150/run012/joint12.py, gpu-n150/run012/mesa-front.diff. Далее Проверить сборочный сценарий для J01 без повторения iHD и HAL-профиля. Подтвердить разрешение загрузки клиентских библиотек.
- 2026-12-20T03:30:16+05:00 · Добавлены испытательная сборка отдельно от обычного DDX, вызов штатного читателя на 82 944 сериях и клиент XInput2. Правило P45 из 20ce7432 сверено с GitHub. Только в стенде подмена транспорта двумя FIFO. Четыре новых контроля выбора и адаптации прошли. Исполнение ожидается. База ce46f563ce9c. Файлы gpu-n150/run012/desktop12.py, gpu-n150/run012/replay12.h, gpu-n150/run012/seat12.py, gpu-n150/run012/test_seat.py, gpu-n150/run012/xi12.c. Далее Проверить окончание R12-D01, забрать и сверить артефакты. Сохранить первичные журналы.
- 2026-12-20T03:24:55+05:00 · R12-D01 · 6be575364c3bfe0ebfbc09a9d66d45ef2a0f3d69 · [run 50547571566](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566) · [job 155969121015](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/job/155969121015) · attempt 1 · in_progress · Check request, source, SDK inputs and VM image. Артефакты ожидаются. База 6be575364c3b. Файлы GPU-STATE.md. Далее Проверить окончание R12-D01, забрать и сверить артефакты. Сохранить первичные журналы.
- 2026-12-20T03:24:17+05:00 · Для D01 подготовлен Xorg 21.1.25 с настройками XKB и dummy N02, без Mesa, GLX и iHD. Полный mouse 1.9.5 с опцией только для относительного VUID, kbd 1.9.0. Отдельная проба линкера. Потребность вызвана отсутствием исполняемого VM сервера и SDK в архиве. База 7875be724f1b. Файлы gpu-n150/ci/guest.sh, gpu-n150/ci/hosted.sh, gpu-n150/ci/inspect_elf.py, gpu-n150/ci/prepare.py, gpu-n150/ci/request_input.py, gpu-n150/ci/seal.py, gpu-n150/run009/build9.py, gpu-n150/run011/desk_trial11.py, gpu-n150/run012/desktop12.py. Далее Проверить очередь и запросить только R12-D01.
- 2026-12-20T03:20:07+05:00 · Исправлены TL-GPU-005 и TL-GPU-006. Отзыв при первом stop до снимка журнала, проверка tickets и владения. Точные интервалы и фаза в обе стороны. Исходная проверка TL без изменений. База ff4632e9bdc8. Файлы gpu-n150/evidence/run012/tl-after.json, gpu-n150/run010/lease10.py, gpu-n150/run010/timing10.py, gpu-n150/run011/dsi11.py, gpu-n150/run012/test_fixes.py. Далее Собрать только необходимые компоненты для интеграции под OI. Проверить модуль с патчем и входы VM.
- 2026-12-20T03:16:01+05:00 · Повторно приложенный архив (2) совпал с (1) побайтно. Проверены 1000 сумм RUN011, 788 файлов. Проверки records11 и tl_005_006 --baseline совпали с proof побайтно. Без --baseline исходный код отклонён с (18, 17). В N02 сохранено дерево для Chuwi, исполняемого VM Xorg с dummy нет. P11 содержит опись и журналы без рабочего дерева. В workflow только contents read, штатного переноса архивов между job нет. База 0e52a36835c7. Файлы gpu-n150/GPU-HARDWARE-TESTS.md, gpu-n150/GPU-KNOWN-ISSUES.md, gpu-n150/GPU-ROADMAP.md, gpu-n150/docs/RUN012-CHECKS.csv, gpu-n150/evidence/run012/inputs.json, gpu-n150/evidence/run012/tl-before.json, gpu-n150/run012/tl_005_006.py. Далее Проверить Lease.stop с незавершёнными наблюдениями и python3 -B gpu-n150/run012/tl_005_006.py .
- 2026-12-20T03:14:09+05:00 · Решение принято до начала разработки. По GitHub сверены обе ревизии, jobs, все четыре архивных SHA и срок хранения до 19.03.2027. У всех 13 запросов RUN011 конечный статус. База a40a4ea9d580. Файлы GPU-STATE.md. Далее В копии принятого дерева выполнить python3 -B checks/tl_005_006.py /tmp/w12/prior --baseline из каталога поручения.

## Состояние до решения TL от 20.12.2026

# OI-Intel-N150 · GPU-RUN011 · НА НЕЗАВИСИМОЕ РЕВЬЮ TL · OFFLINE ONLY · Published HOLD

2026-12-20T02:38:54+05:00 · agent/oi-intel-n150-gpu · 19.12.2026 владелец передал решение Technical Team Lead в 01-AGENT-RU.md. RUN010 ACCEPT WITH CONDITIONS на f57833f16c2c63b76f9427a2734d5efa35f1dea2. Разрешены только разделы 1–16 RUN011 в изоляции. RUN012 не разрешён. Запрещены установка, загрузка, attach, испытания на Chuwi, изменение PCI aliases, Gen12, probe, ROTFB №12, Wi-Fi AX101, Tray, прошивок, тачпада, USB, BE, macOS и остальных веток. Только gpu-n150/ и этот файл. Одна GPU job. [21 обязательная проверка](gpu-n150/docs/RUN011-CHECKS.csv) до GPU, с GPU и после возврата. Любая потеря функций блокирует приёмку.

Предыдущая контрольная точка b11706b5f1e61e37abd91308e1a0a66aac00ede6. Последняя ревизия исходников до текущих изменений b11706b5f1e61e37abd91308e1a0a66aac00ede6. Точный SHA текущих изменений после публикации — git log -1 --format=%H -- '*.py' '*.c' '*.sh' '*.rs' '*.h'. Черновики сохранять вместе с состоянием и [skip ci] немедленно, при изменениях не реже раза в 10 минут. Обоснованный запрос CI отдельным коммитом.

**DONE** — RUN010 принят с условиями. База f57833f1 и checkpoint 327d2322 сверены. Четыре неопубликованных файла сохранены побайтно в 292c72f8. [Отчёт по всем 16 разделам](gpu-n150/docs/GPU-RUN011-REPORT.md). N02 оставлена без пересборки. В P08 подтверждены восстановление получения X11 и исправление Python 3.9. P11 прошла два независимых сеанса MATE на Xvfb. TL-GPU-003 и TL-GPU-004 исправлены в моделях.

**IN PROGRESS** — Разработка RUN011 завершена в доступном объёме. Комплект предназначен только для независимой проверки. Следующий этап не открыт.

**DEFECTS** — N02 без glFinish сохраняет старый цвет 20/20. RELRO FAIL 26/26. Неизвестен источник SIGSEGV X01. В исходнике VUID сливаются две границы клика. Исправление проверено в копии. В штатном Python VM у gi нет require_version. P11 устранила ошибки меню и getcwd в изоляции.

**HYPOTHESES** — Два стенда воспроизводят потерю цвета при вложенном отображении. Нужна трасса пути GLX в самой VM. Источник SIGSEGV X01, причина прежнего симптома Tray при холодном старте и происхождение dirty ядра владельца неизвестны.

**TEST RESULTS** — 299/299 прежних, включая 9 CI. 75/75 RUN011, пропусков 0. Отдельно 21 отрицательный контроль K02, 30 X03 и 81 N02. 0/15 устаревших ответов. Два цикла по 15. Восемь частот без ложных задержек. 82 944 случая VUID на копии. 643 вызова GEM_CREATE. P11 PASS 2/2. 21 пункт, все 63 аппаратных поля NOT TESTED. Оригиналы 21 ZIP Actions RUN011, 868 внутренних сумм.

**BUILD STATUS** — [P11 · run 50541692448 · job 155950770958](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448/job/155950770958) · c16cf654762be65d93d7e4732825b8ae1c28883a · attempt 1 · SUCCESS 12/12. Evidence 17330754440, Outputs 17331308141. N02 50527483578 сохранена. 13 завершённых заданий, 8 SUCCESS, 5 FAIL, последний FAIL P07. [Все SHA, ссылки, сроки и причины](gpu-n150/GPU-BUILD-HISTORY.md). Активных запросов нет.

**BLOCKED** — Профиль Chuwi к установке не допущен. MATE на Xorg N02 BLOCKED. ABI владельца 23344, активные объекты, 26 функций без CTF и аппаратная интеграция не подтверждены. DSI, свет, ускорение, VA-API, реальный ввод, сеть и возврат на Chuwi NOT TESTED. Published HOLD.

**NEXT STEPS** — Technical Team Lead — сверить внешний SHA-256 GPU-RUN011-TEAM-LEAD.zip, выполнить автономную проверку из корня распаковки и принять решение по открытому остатку. RUN012 не начат.

**RECOVERY** — Прочитать оба AGENTS.md и GPU-STATE.md, сверить git status -sb, git log -5, удалённый SHA и gh run list --branch agent/oi-intel-n150-gpu. Для ревью из новой распаковки выполнить sha256sum --check SHA256SUMS.txt и python3 -B gpu-n150/run011/verify_delivery.py. Не пересобирать N02, K02 или X03. Не открывать RUN011 повторно после передачи и не начинать RUN012.

## Журнал RUN011

- 2026-12-20T02:38:54+05:00 · RUN011 · Ревизия исходников b11706b5f1e61e37abd91308e1a0a66aac00ede6 опубликована и сверена с GitHub. Все запросы завершены, P11 прошла два сеанса. Для нового архива обязательна чистая распаковка и полный автономный повтор. Контрольная сумма внешнего ZIP и SHA этой записи указываются отдельно при передаче. База b11706b5f1e6. Далее Technical Team Lead — сверить внешний SHA-256 GPU-RUN011-TEAM-LEAD.zip, выполнить автономную проверку из корня распаковки и принять решение по открытому остатку. RUN012 не начат.
- 2026-12-20T02:38:32+05:00 · RUN011 · Во всех 16 разделах разделены результаты модели, VM и Chuwi. Проверена парная сверка P10/P11, включая 197 одинаковых объектов IPS, обе программы, штатный отрицательный контроль и частный Gtk.StatusIcon. В 21 строке сверены исходные требования и 63 поля NOT TESTED. Проверены ссылки и чистота изменений. База 3ba9be4f66a8. Далее Проверить окончательный SHA кода и состояние Actions. Упаковать GPU-RUN011-TEAM-LEAD.zip с помощью pack11.py и проверить из отдельного каталога.
- 2026-12-20T02:36:25+05:00 · RUN011 · P11 SUCCESS 12/12. Сессии 35415 и 35462 от UID 60001, один владелец панели, Marco и Caja, XEmbed C и частный Gtk.StatusIcon, полная последовательность клавиатуры, выход PASS. Сверены 81+2 суммы, 7 исходных XML, 42 частных объекта и копии журналов. В штатном GI отсутствует require_version. P10 и P11 имеют одинаковый бинарник Caja. Все 13 попыток сохранены. База 49245b639ec3. Далее Сопоставить результаты P10 и P11 в отчёте, сверить матрицу и проверить полную поставку в новой распаковке.
- 2026-12-20T02:29:19+05:00 · RUN011 · Подтверждён достаточный механизм перезаписи при удержании отображения кэшем. Включены 4 оригинальные функции softpipe и 2 функции DRI с проверкой Git blob Mesa 26.2.7. 10 сбросов, исходно 10 потерь, при совместном отображении в одном потоке 0. Повтор ASan и UBSan совпал. Реальная последовательность GLX требует трассировки. Сохранены оба отказа P10. База 6ab797e4d5ae. Далее Проверить `gh run view 50541692448 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, артефакты и оба сеанса P11. Отдельно сопоставить штатный и частный Gtk.StatusIcon.
- 2026-12-20T02:25:50+05:00 · RUN011 · [R11-P11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448/job/155950770958) · run 50541692448 · job 155950770958 · attempt 1 · c16cf654762be65d93d7e4732825b8ae1c28883a. Перед запуском проверены исходники и отсутствие других активных запусков по запросам RUN011. Область INVENTORY. Без пересборки N02. База c16cf654762b. Далее Проверить `gh run view 50541692448 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, итоги VM и инспекции, скачать и сверить артефакты.
- 2026-12-20T02:25:24+05:00 · RUN011 · P11. Вместо смешения IPS и исходной Caja выбираются 7 файлов меню из архива той же сборки. Объекты Git v1.28.1 сверены отдельно. Для клиента GTK сопоставляются устройство и inode HOME с текущим каталогом, владелец, режим 0700 и разрешённые пути. Разрешения родительских каталогов не расширены. 75/75 и 9/9 CI. Сохранены исходные статусы P08–P10. База 56d151ddfd5d. Далее Проверить все запросы Actions и HEAD, отправить только R11-P11 INVENTORY.
- 2026-12-20T02:23:40+05:00 · RUN011 · [P10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442/job/155946844246) завершена. 12/12, 81+2 суммы, 42 частных объекта. Подтверждена цепочка libnotify, сборка Caja 963f929f и отсутствие middle_click. В каждом сеансе предупреждения об отсутствующих командах снимков и критические ошибки меню, контроль GI остановлен в Path.cwd с EACCES. Условия VM не менялись. База f52f504e85cf. Далее Проверить структуру XML исходного архива Caja 1.28.1 и сверку HOME по устройству и inode. Повторить только изменённый опыт Xvfb.
- 2026-12-20T02:20:59+05:00 · RUN011 · Отдельно проверены функции автозапуска, меню, подписей 2,4 и 5 ГГц, диагностики и завершения Tray по трём объектам 5786c4d4. Все внешние действия перехвачены имитатором. В проверку поставки добавлен повтор по закреплённым исходным текстам без импорта программы или доступа к радио. База 86bf11fe8a77. Далее Проверить `gh run view 50540440442 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, скачать артефакты и сверить статусы обоих сеансов.
- 2026-12-20T02:18:39+05:00 · RUN011 · Локализована потеря клика до PostEvent при чтении двух границ за один вызов mouse. Отдельная копия исходника с отключённой по умолчанию опцией прошла 82 944 случая, смешанное движение и 800 шагов при двух потоках под ASan и UBSan. Первая компиляция стенда выявила пропущенный return после переименования main. Исправлен без отключения предупреждений. Двоичные файлы и профиль N02, HAL, USB и тачпад без изменений. База dc00741d66fa. Далее Проверить `gh run view 50540440442 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, скачать артефакты и сверить статусы обоих сеансов.
- 2026-12-20T02:16:07+05:00 · RUN011 · Верификатор сверяет оригиналы сеансов с сохранёнными копиями, каталог P09 с 42 файлами GI и все 63 аппаратных поля с ограничением NOT TESTED. Повтор P08 и P09 по архивам дал исходные 73 и 89 сумм, MATE BLOCKED 2/2 в каждом. Воспроизведены и закреплены оба сообщения middle_click и отказ линкера. P10 выполняется в VM. База c67924246870. Далее Проверить `gh run view 50540440442 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, скачать артефакты и сверить статусы обоих сеансов.
- 2026-12-20T02:13:30+05:00 · RUN011 · [R11-P10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442/job/155946844246) · run 50540440442 · job 155946844246 · attempt 1 · 36b40a2c3abd48d040e87b763358e41685c98d42. Перед запуском проверены исходники и отсутствие других активных запусков по запросам RUN011. Область INVENTORY. Без пересборки N02. База 36b40a2c3abd. Далее Проверить `gh run view 50540440442 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, итоги VM и инспекции, скачать и сверить артефакты.
- 2026-12-20T02:13:04+05:00 · RUN011 · P10. Цепочка libnotify из трёх имён проверена до конечного SHA-256. Введены отдельные пути PyGObject, pycairo и SVG с привязкой к каталогу P09. Контроль штатного Python сохранён. Локально 70/70 и проверки CI PASS. База 170aae59d715. Далее Проверить HEAD и отсутствие активных запросов. Отправить только запрос R11-P10 с областью INVENTORY.
- 2026-12-20T02:09:02+05:00 · RUN011 · P09 SUCCESS инвентаризации, 12/12 шагов, 87+2 суммы. Marco использует один main, два нормальных выхода, остаток до очистки пуст. Отдельный штатный выход Caja устранил NoReply. Оба MATE BLOCKED. Частная сборка Caja FAIL rc=2, -lnotify отсутствует из-за цепочки из двух link в IPS, фактически запущена прежняя Caja. Обнаружен только namespace gi у Python 3.9 и отсутствие gi на 3.14. Получены контрольные суммы манифестов GI и SVG. База 081256eaeb3c. Далее Проверить цепочку libnotify.so → libnotify.so.4 → libnotify.so.4.0.0, новые IPS-пины и изоляцию. Сверить очередь, затем отдельный R11-P10 с изменённой частной Caja.
- 2026-12-20T02:00:25+05:00 · RUN011 · P09 прошёл PREPARE, началась VM. Верификатор архива теперь сверяет 7 сумм восстановления, четыре файла с первым последующим коммитом, вложенный оригинал поручения, метаданные N02/P07 и фактическую последовательность клавиш, экземпляр панели и библиотеки Xvfb. Исходная проверка P08 прошла со статусами BLOCKED. Набор RUN011 68/68. База 86fa33044243. Далее Проверить `gh run view 50538877956 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, итоги VM и инспекции, скачать и сверить артефакты.
- 2026-12-20T01:58:11+05:00 · RUN011 · [R11-P09](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956/job/155941926125) · run 50538877956 · job 155941926125 · attempt 1 · ea92c9ca14842517116ef79d2da2ff9916cfa05d. Перед запуском проверены исходники и отсутствие других активных запусков по запросам RUN011. Область INVENTORY. Без пересборки N02. База ea92c9ca1484. Далее Проверить `gh run view 50538877956 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, итоги VM и инспекции, скачать и сверить артефакты.
- 2026-12-20T01:57:51+05:00 · RUN011 · В Caja v1.28.1 сигнал зарегистрирован контейнером, а получателем в исходнике выбран FMDesktopIconView. В Marco v1.28.2 core/main.c входит и в DSO, и в программу. Подготовлена адресная замена получателя только на копии исходников Caja и пробная компоновка с единственным main DSO. Штатный выход Caja запрашивается до остановки менеджера. Проверить через независимую VM. Сохранены исходный P08, проверка 73 сумм и оба BLOCKED. Проверки CI 9/9, RUN011 67/67. База a28882185080. Далее Сверить HEAD, очередь и запустить R11-P09 INVENTORY для двух исправленных сеансов без записи в пакеты или исходные ветки.
- 2026-12-20T01:54:43+05:00 · RUN011 · P08 завершена, 12/12 шагов. 71+2 внутренних суммы. Загружены все 11 оригиналов с первичных адресов, SHA-256 совпали. Python 3.9.25 проверил 155 файлов. Оба Xvfb UID 60001 имеют окно, фокус, указатель, клавиатуру, панель без смены владельца и XEmbed. У обоих остался Marco до очистки, Caja middle_click и unregister, gi.require_version отсутствует. MATE BLOCKED. 30/30 и 13/13 системных имён DDX найдены статически. База 9e06ad1f3ec2. Далее Сопоставить evidence/run011/P08-1.log и P08-2.log с исходниками MATE и IPS. Отдельно проверить доступный вариант завершения и зависимости без изменения системных пакетов.
- 2026-12-20T01:51:03+05:00 · RUN011 · Введён отдельный манифест Xvfb с реконструкцией file из 17 исходных IPS. P06 против N02 совпали 2 дерева и 11 архивов, обе таблицы XKB и все 130 прежних payload, добавлены 25 ресурсов интерфейса. 64/64 RUN011. Сопоставление повторяется из архива при сборке и после распаковки. База b441d792e631. Далее Проверить `gh run view 50537711013 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, итоги VM и инспекции, скачать и сверить артефакты.
- 2026-12-20T01:48:45+05:00 · RUN011 · P08 миновал PREPARE и перешёл в VM. Добавлена история P01–P07 и N01–N02. По тегу mesa-26.2.7 проверен blob ceef0ce6 с лицензией, обновлено чтение сведений AX101 и тачпада. Локально 299 прежних, 63 RUN011, 9 CI. Сценарии TL до и после побайтно совпали, для обоих путей пройдено по 2 304 000 прямых и обратных пар. База f28ff9e08761. Далее Проверить `gh run view 50537711013 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, итоги VM и инспекции, скачать и сверить артефакты.
- 2026-12-20T01:46:09+05:00 · RUN011 · [R11-P08](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013/job/155938251462) · run 50537711013 · job 155938251462 · attempt 1 · 73bcbaba394599a1c493e1007d54f2eb7cf6dca9. Перед запуском проверены исходники и отсутствие других активных запусков по запросам RUN011. Область INVENTORY. Без пересборки N02. База 73bcbaba3945. Далее Проверить `gh run view 50537711013 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, итоги VM и инспекции, скачать и сверить артефакты.
- 2026-12-20T01:45:35+05:00 · RUN011 · Воспроизведены P04–P07 из оригиналов. Для двух недоступных архивов добавлены независимые зеркала и сбор всех исключений. Контроль пинов и моделей отказа 11 архивов, 55 адресов. Ужесточены разбор сеанса, сравнение правил N02, проверка владельца панели до и после XEmbed, XTEST в управляемом окне. 13 целевых тестов и 9 проверок CI прошли. Настоящие загрузки и VM ещё не проверены. База 292c72f85dd3. Далее Сверить HEAD и запуски по всем запросам RUN011, отправить отдельный R11-P08 INVENTORY для контроля обеих зависимостей, Python 3.9 и двух сеансов Xvfb/MATE.
- 2026-12-20T01:43:35+05:00 · RUN011 · Владелец подтвердил GitHub и изолированные Actions. Сверены удалённый 327d2322 и blob состояния. Новых запусков на нём нет. Скачаны job 155931473782 и Evidence 17328408353, SHA-256 2f4a81e52fc007e71cbe5bd97fbffccc367fa0a7670ce8479823d4ca2391b4e7, 11/11. Найдены ДВА отсутствующих архива из 11, не только названный в исключении. XKB 5 отказов, сервер 8, остальные 9 проверены через Gentoo. VM не стартовала. База 327d2322fa7d. Далее Проверить все 11 загрузок и отказы, добавить проверяемые пути XKB и сервера. Проверить очередь перед отдельной P08.
- 2026-12-20T01:38:45+05:00 · RUN011 · После обрыва найдены /tmp/r11, /tmp/w11 и /tmp/base10. 7/7 сумм восстановления, 19/19 сумм поручения, оба ZIP N02 и RUN010 совпадают. Все четыре черновика побайтно совпали с wip. MIT сохранена. Отдельный повтор front11 с ASan/UBSan дал идентичный лог, 10/10 перезаписей в случае 0, по 0/10 в 1–3. Это достаточный механизм в памяти, последовательность вызовов N02 не установлена. По RECOVERY.json P07 FAIL на PREPARE до VM. База 327d2322fa7d. Далее Сверить HEAD, очередь Actions, журнал и ZIP 17328408353. Проверить все 11 загрузок и отказы. Не повторять N02.
- 2026-12-20T01:24:24+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-P07 · run 50535532843 · job 155931473782](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535532843/job/155931473782) · attempt 1 · e251bed0e4f15c0e7d389d4f3d7a6a38e605fabb. До завершения проверять `gh run view 50535532843 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База e251bed0e4f1. Далее Следить за `gh run view 50535532843 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, сверить job, выходы, SHA-256 и журналы.
- 2026-12-20T01:23:59+05:00 · RUN011 · SHA-256 блоками по 1 МиБ. Проверены 155 входов при отключённой функции Python 3.11, изменение последнего байта, отсутствие списка и переход через 1 МиБ. Воспроизведены границы отказов P04…P06. 59/59 RUN011, CI 9/9. База 8793a744c445. Далее Проверить предыдущую job и HEAD, отправить R11-P07 отдельным запросом с неизменными SHA пакетов, затем проверить модули DDX и сеансы.
- 2026-12-20T01:23:03+05:00 · RUN011 · [R11-P06](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/job/155929804105) · 19de3a92accdfaffb52dcd0e367ad293a016913a · run 50535007885 · job 155929804105 · attempt 1 · failure · [17328347851](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/artifacts/17328347851) sha256:7095a42e15babe06fc9c248d64fb2daae4db0714d6b855cc747d4e8c5dc3cc54 до 2027-03-19T20:19:11Z · 41/41 сумм. PREPARE PASS, 155 файлов 17 пакетов. Инвентаризация VM rc=1 на git11.sha, Python 3.9.25 не имеет hashlib.file_digest. Hosted 9/9. Вторичный отказ inspect на отсутствии отчёта. MATE не запускалась. База a0c50016f05b. Далее cd /tmp/r11 && python3 -B -m unittest discover -s gpu-n150/run011 -v. Проверить совместимость без hashlib.file_digest, контроль всех 155 входов и ошибки контрольных сумм.
- 2026-12-20T01:21:23+05:00 · RUN011 · P06 прошла PREPARE и перешла в одноразовую VM. В отчёт внесены границы семи направлений, метод повтора, риск слияния кнопок, отрицательные пробы и статусы санитайзеров. База 117dec8f6990. Далее Сверять gh run view 50535007885 --repo Cadiocto/WhateverXe-MiniBook-X-N150, проверить SHA и содержание P06, заполнить итоговую матрицу DDX и MATE.
- 2026-12-20T01:19:16+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-P06 · run 50535007885 · job 155929804105](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/job/155929804105) · attempt 1 · 19de3a92accdfaffb52dcd0e367ad293a016913a. До завершения проверять `gh run view 50535007885 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База 19de3a92accd. Далее Следить за `gh run view 50535007885 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, сверить job, выходы, SHA-256 и журналы.
- 2026-12-20T01:18:47+05:00 · RUN011 · Исправлено создание родителя inputs. Проверены пустой каталог, 11 искусственных архивов, отказ при существующем дереве и подмене SHA. Повтор доказательств P04 и P05 прошёл. 58/58 RUN011, CI 9/9. База ed76282cc910. Далее После проверки удалённого SHA и окончания P05 отправить отдельный запрос R11-P06 и проверить x11-downloads, desktop11, контроль выхода и DDX.
- 2026-12-20T01:18:02+05:00 · RUN011 · [R11-P05](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/job/155928780162) · 0d18ba03df8e65fce9b22570ee5ad43c626ceeaa · run 50534683518 · job 155928780162 · attempt 1 · failure · [17328362211](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/artifacts/17328362211) sha256:e4625b2fb7670a7535eee818345c5d0c028017cce75a7757cd97e430bb757599 до 2027-03-19T20:15:58Z · PREPARE FAIL, 9/9 сумм. После выделения загрузчика xinputs11 не создан родитель inputs, stage.py завершился на mkdir. VM, hosted и inspect пропущены. Сверка RUN011 57/57, 299/299 на изменённых фильтрах, повтор P04 и проверка исходного дефекта цвета. База 9ec270da0624. Далее cd /tmp/r11 && python3 -B -m unittest discover -s gpu-n150/run011 -v. Проверить создание в новом каталоге и отказ при повторном использовании.
- 2026-12-20T01:16:03+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-P05 · run 50534683518 · job 155928780162](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/job/155928780162) · attempt 1 · 0d18ba03df8e65fce9b22570ee5ad43c626ceeaa. До завершения проверять `gh run view 50534683518 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База 0d18ba03df8e. Далее Следить за `gh run view 50534683518 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, сверить job, выходы, SHA-256 и журналы.
- 2026-12-20T01:15:39+05:00 · RUN011 · Xvfb ограничен 11 исходными архивами и 2 деревьями Git. Добавлен тест последовательности P04 28, 22, замены с тем же SHA, недоступности и чужого SHA. 56/56 и 9/9 CI локально. Запрос отдельно. База 28868c075d4a. Далее Сверить HEAD и последнюю job. Передать отдельным коммитом только R11-P05 INVENTORY.
- 2026-12-20T01:13:47+05:00 · RUN011 · [R11-P04](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/job/155926809982) · 9a1696bd217754e24445772e95b99c6ad6cfb5a4 · run 50534047973 · job 155926809982 · attempt 1 · failure · [17328506404](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/artifacts/17328506404) sha256:7990f4fa1d6a8fa69ca0cb41497bbd9a9cd26290af03d586b9ec1ff60d7817c6 до 2027-03-19T20:09:54Z · PREPARE FAIL. xorg-server-21.1.25, два тайм-аута подключения и 404 зеркала. 10/10 сумм, VM и клиент не запущены. Перепроверены 469 сумм пяти предыдущих jobs. База bb3ff2430338. Далее cd /tmp/r11 && python3 -B -m unittest discover -s gpu-n150/run011 -v. Проверить ошибки загрузки и несовпадение SHA перед отдельным запросом P05.
- 2026-12-20T01:09:59+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-P04 · run 50534047973 · job 155926809982](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/job/155926809982) · attempt 1 · 9a1696bd217754e24445772e95b99c6ad6cfb5a4. До завершения проверять `gh run view 50534047973 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База 9a1696bd2177. Далее Следить за `gh run view 50534047973 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, сверить job, выходы, SHA-256 и журналы.
- 2026-12-20T01:09:34+05:00 · RUN011 · Подготовлен отдельный стенд P04. В N02 нет темы Marco, макета панели, CSS и XML Caja. В проверяемых IPS-пакетах они имеются. Одна сессия управляет компонентами без повторного запуска панели. Добавлена проверка внешнего XEmbed и владельца окна. 55/55 локальных RUN011, CI 9/9. База 8637eb15200b. Далее После проверки удалённого SHA и отсутствия активных jobs передать только request.json R11-P04 INVENTORY. Затем сверить desktop11.json, desk-*.log и исходные артефакты.
- 2026-12-20T01:04:56+05:00 · RUN011 · В новом каталоге 312/312, 732 539 425 байт. Клавиатура 20/33 имён от Xorg. Все 26 ELF без PT_GNU_RELRO. Исправлен адрес мутации канала в клиентском контроле, повтор дал 30+27+24 ожидаемых отказа. Сохранены и исходная ошибка, и все проверки. База 1902dbf5254b. Далее cd /tmp/r11 && python3 -B -m unittest discover -s gpu-n150/run011 -v. Проверить отдельный рецепт Xvfb с частными ресурсами MATE, затем адресно запросить только испытание рабочего стола и недостающих привязок DDX.
- 2026-12-20T01:02:03+05:00 · RUN011 · [R11-N02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/job/155906274022) · 3941b4a806ce533dfb8306d52200fbbef5acbe27 · run 50527483578 · job 155906274022 · attempt 1 · success · [17328195734](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17328195734) sha256:db1ac42a15f11d1dcb644b66ced6d1ce1a487cad757df78e228c5305b2cacb3c до 2027-03-19T19:05:08Z · [17327089589](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17327089589) sha256:5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904 до 2027-03-19T19:05:08Z · 12/12, 166+4 внутренних сумм. 312 файлов, 26 ELF, kbd и mouse. 16 кадров Present. Полные 4096/4096. В двух сеансах до glFinish 20/20 старых цветов, после 0/20. MATE BLOCKED. База c7419f107a24. Далее cd /tmp/r11 && python3 -B gpu-n150/run011/controls11.py /tmp/w11/R11-N02/evidence /tmp/w11/R11-N02/outputs. Проверить доступность изолированных ресурсов MATE, сохранить расхождение scissor.
- 2026-12-20T00:16:29+05:00 · RUN011 · Зафиксированы профили, отдельные границы ELF и ввода, последовательность N01 и контрольное предложение без старта RUN012. Ожидание N02, попытка 1. До завершения новых запросов нет. База 8b97de0f3940. Далее gh run view 50527483578 --repo Cadiocto/WhateverXe-MiniBook-X-N150. Распаковать артефакты только после сверки размеров и SHA-256. Проверить session, GTK, DDX и ELF, обновить actions.json. При успехе python3 -B gpu-n150/run011/controls11.py <evidence> <outputs>.
- 2026-12-20T00:14:08+05:00 · RUN011 · В N01 68 из 98 обязательных имён mouse найдены непосредственно в целевом Xorg. Ещё 30 и 3 слабых перечислены отдельно. Включена статическая проверка пары DDX в опись итоговых файлов и проверка N01 при повторе. База aaa40c0c76fc. Далее Проверять gh run view 50527483578 --repo Cadiocto/WhateverXe-MiniBook-X-N150. После завершения скачать все оригиналы, сверить их SHA-256, распаковать и проверить результаты до следующего шага.
- 2026-12-20T00:10:57+05:00 · RUN011 · Разобраны 26 функций unix без CTF. 12 имён переходов компилятора (5 911 релокаций), 14 имён с декларациями SDK (4 166). Все пять файлов с893fd03ad совпадают с SDK 23344 и описью K02. Исполняемый ABI не доказан. База 1455e7728178. Далее Проверять gh run view 50527483578 --repo Cadiocto/WhateverXe-MiniBook-X-N150. После завершения скачать все оригиналы, сверить их SHA-256, распаковать и проверить результаты до следующего шага.
- 2026-12-20T00:07:40+05:00 · RUN011 · Сделана отдельная распаковка дерева в новый временный каталог. Извлекаются только подтверждённые файлы без права исполнения. Локальный тест синтетического virtual.conf выявил смешение описи ELF и решения о допуске. Разделены функции, 47/47 после исправления. N02 в VM. База 93c2e50d99c6. Далее Проверять gh run view 50527483578 --repo Cadiocto/WhateverXe-MiniBook-X-N150. После завершения скачать все оригиналы, сверить их SHA-256, распаковать и проверить результаты до следующего шага.
- 2026-12-20T00:05:13+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-N02 · run 50527483578 · job 155906274022](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/job/155906274022) · attempt 1 · 3941b4a806ce533dfb8306d52200fbbef5acbe27. До завершения проверять `gh run view 50527483578 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База 3941b4a806ce. Далее Проверять gh run view 50527483578 --repo Cadiocto/WhateverXe-MiniBook-X-N150. После завершения скачать все оригиналы, сверить их SHA-256, распаковать и проверить результаты до следующего шага.
- 2026-12-20T00:04:48+05:00 · RUN011 · Подготовлен N02. Изолирован Exec апплета уведомлений. GTK3 проверяет XEmbed, activation и popup отдельно от результата MATE, без доступа к Wi-Fi. Сохранены оригинальные журналы N01 и 7 артефактов первых 4 заданий. База d3bc69c29773. Далее Проверить последний SHA и Actions, отправить только gpu-n150/ci/request.json для R11-N02, scope PROFILES. Зафиксировать run, job и attempt.
- 2026-12-20T00:03:19+05:00 · RUN011 · В копиях 25 ELF N01 проверено 49 вхождений префикса стенда, в том числе drirc, XKB, VA и шрифты. Только строки .rodata и .dynstr одинаковой ширины. Обратная сверка SHA-256 прошла для всех 25. N02 проверит также полную XKM при скрытых рабочих деревьях. База 7186d9679dc8. Далее cd /tmp/r11 && python3 -B -m unittest discover -s gpu-n150/run011 -v. Перед N02 повторить 299 регрессий.
- 2026-12-20T00:00:51+05:00 · RUN011 · N02 отдельно проверяет mouse, kbd, CONFIG_HAL, точный исходник VUID, зависимость от HID и SHA-256 правил base. 3/3 теста HID. При ошибке клиента оставлена независимая попытка MATE. База 4624cf286512. Далее В /tmp/r11 выполнить python3 -B -m unittest discover -s gpu-n150/run011 -v после аудита путей и проверки рабочего стола.
- 2026-12-19T23:56:02+05:00 · RUN011 · N01. Первое расхождение было объединённым условием glGetError и RGB без вывода позиции. Сохранены две серии scissor с синхронизацией и без, добавлен строгий независимый контроль всех 2048 пикселей GL и X11 по двум кадрам, чтение GL до обмена. Локальный Linux Mesa 25.0.7 surfaceless softpipe, 2048/2048 PASS, исходного отказа 26.2.7 не воспроизводит. Шесть проверок клиента PASS. База da4f69dbc1a7. Далее В /tmp/r11 отделить пробу MATE от ошибок GL. Включить контроль HID, полного изображения и состояний клиентов N02. Повторить локальные проверки перед запросом.
- 2026-12-19T23:54:32+05:00 · RUN011 · [R11-P03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/job/155901674848) · f2aaa181bd7dc61fa5c225b7cd6082afc19879a4 · run 50526004176 · job 155901674848 · attempt 1 · success · [17325196271](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17325196271) sha256:ecb461415c22f6fad95a7f64736d190aa5fb149737c656f0e37dc2a53edb81f1 до 2027-03-19T18:50:37Z · [17324822301](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17324822301) sha256:3a97688e4a75f26f6d61545e8691a91c0ce2e8ba130a74c3cd5e6a2035c5bff5 до 2027-03-19T18:50:37Z · 12/12, 37 сумм, 207/207 доступных привязок совпали, 26 отсутствуют в обоих наборах. Четыре ELF различны. VUID с настоящим Firm_event и GEM прошли на GCC 14.3 OI. ASan/UBSan/LSan hosted PASS. Отдельно проверены все 311 файлов из FAIL N01 и 8 кадров Present. База b5b255a3236f. Далее В /tmp/r11 изменить probe11.h, запустить регрессии, затем проверить очередь и подготовить R11-N02 PROFILES.
- 2026-12-19T23:52:47+05:00 · RUN011 · N01. Для sun_kbd.c подтверждено отсутствие sys/usb/clients/hid/hid.h в пакете заголовков. Подготовлена локальная зависимость для частного SDK. SHA-256 b7fca37206036d10c5389e675a1aaf6b00433699d1dce43d99cd49fdebd9dad9 одинаков для c893fd03ad и b566148705. Включена исходная CDDL. Два теста PASS. Никаких изменений системных файлов и драйвера клавиатуры. База ce43dc15bbc6. Далее Следить за `gh run view 50526004176`, скачать и проверить P03. Разделить диагностику сбоя probe11.h:112 и строгую проверку конечного кадра.
- 2026-12-19T23:50:43+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-P03 · run 50526004176 · job 155901674848](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/job/155901674848) · attempt 1 · f2aaa181bd7dc61fa5c225b7cd6082afc19879a4. До завершения проверять `gh run view 50526004176 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База f2aaa181bd7d. Далее Следить за `gh run view 50526004176`. В /tmp/r11 разобрать отказ GL и kbd. До окончания P03 не запрашивать N02.
- 2026-12-19T23:50:08+05:00 · RUN011 · [R11-N01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/job/155884797703) · 4d1da5050cc39ae8f250f402773af3469a792b42 · run 50520566842 · job 155884797703 · attempt 1 · failure · [17325165658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/artifacts/17325165658) sha256:7c8b6b77927fd2679f6250b2a149371b2cfee9f9145c86cae4898c381bd5c307 до 2027-03-19T17:59:20Z · FAIL. VM и hosted прошли, 142/142 сумм. Present 8 кадров прошёл, затем клиент остановился на probe11.h:112 при сравнении GL, поэтому restart не подтверждён. MATE не достигнут. Нативное дерево частично доступно, 311 файлов, HAL и VUID есть, kbd не собран из-за sys/usb/clients/hid/hid.h. База 19bae0a20904. Далее Проверить tip и очередь, затем R11-P03 INVENTORY. Разобрать исходники softpipe и кода sun_kbd.c. Для исправления N01 потребуется отдельная проверка.
- 2026-12-19T23:33:36+05:00 · RUN011 · Обновлены GPU-ROADMAP.md, GPU-KNOWN-ISSUES.md и GPU-CHANGELOG.md. Последняя ревизия исходников 9f3e63cdcc3bdbf326344c69adda8fb5d7b2f295. Перед ожиданием проверен статус N01, выполняется OpenIndiana VM, 4 этапа завершены. Независимые локальные контроли проведены. Новых запросов в CI нет. База 9f3e63cdcc3b. Далее Проверить `gh run view 50520566842 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. После завершения скачать все оригиналы и job 155884797703, сверить SHA с GitHub и каждый внутренний список, изучить `native11.log`, `r10-session.log`, `inspection.log`, сохранить итог. Проверить очередь перед R11-P03.
- 2026-12-19T23:32:50+05:00 · RUN011 · По отдельности тесты P03 прошли, при полном поиске unittest обнаружено совпадение имени test_witness с RUN007. Лог сохранён. Переименован только новый тест в test_witness11, общий запуск 39/39 PASS, 299/299 PASS. База 3be8c97fea1b. Далее Следить за `gh run view 50520566842`, получить оригинальные артефакты и сохранить фактический результат. После сверки HEAD и завершения всех job выполнить R11-P03 INVENTORY.
- 2026-12-19T23:31:51+05:00 · RUN011 · E/B. Подготовлен P03 на штатной контрольной VM. Сделан самоконтроль сравнения на копии P02 для 207 записей, отвергнуты 4 подмены. Проверены условия запроса и штатные определения Firm_event на тестовой обвязке. 9 тестов CI, 3 проверки нового контракта, локальные ASan/UBSan PASS. N01 продолжает выполняться. База 8ac8d2b5380f. Далее Следить за `gh run view 50520566842`, получить оригиналы и зафиксировать результат. Только после завершения и сверки всех job разрешён отдельный запрос R11-P03 INVENTORY для ctfdump -f, VUID и GEM LP64, ASan/UBSan/LSan.
- 2026-12-19T23:29:35+05:00 · RUN011 · Подготовлен pack11.py с повторным контролем после распаковки. Пробный архив получен дважды с одинаковыми байтами, 36/36 новых тестов локально. Выявлен пробел E. K02 содержит ctfdump -t, но нет полного ctfdump -f для 23356 и результаты C GEM и VUID пока только на Linux. Требуется отдельная короткая сверка P03 без пересборки K02, X03 или N01. База 75a32836e2fd. Далее Следить за `gh run view 50520566842`, подготовить проверку CTF 23356 и двух обработчиков в памяти 64-разрядного процесса OpenIndiana.
- 2026-12-19T23:27:57+05:00 · RUN011 · D/A. controls11.py. 29 мутаций исходных журналов X03 отвергнуты. Проверка отдельной описи выхода и подмен в нативном профиле подготовлена для новых результатов. Восемь ошибок Present и пикселей распознаны на контрольной записи. Положительные и отрицательные исходы N01 пока не присваиваются. База 61fba7b86792. Далее Следить за `gh run view 50520566842`, подготовить скрипт чистой сборки ZIP и проверку вывода.
- 2026-12-19T23:25:35+05:00 · RUN011 · E. Уточнение P02 — 1604 файла system/header, из них 1468 с расширением .h. Все 200 действий ссылок одинаковы. Пути sysinc 179/180 из system/header, sys/sdt.h из developer/dtrace сверён по обеим ревизиям. 4/4 словаря ctfdump -t, 16663 типа. Проверен обход от 207 сигнатур. Новые тесты 35/35. База a737c23d5aeb. Далее Следить за `gh run view 50520566842`, в /tmp/r11 выполнить проверку повторной упаковки и новых контролей статического анализа.
- 2026-12-19T23:23:09+05:00 · RUN011 · A. package11.py сверяет исходные фиксации, DT_NEEDED, загружаемые сегменты ELF, уведомления, раздельные описи и выдаёт дерево только при проверенном результате квалификации. Для 24 общих файлов назначены источники. Локально 32/32 новых теста. Нативный результат до окончания N01 не присвоен. База 5f17f45c954e. Далее Следить за `gh run view 50520566842`, в /tmp/r11 проверить границы CTF и прямую привязку метаданных публичных заголовков.
- 2026-12-19T23:21:09+05:00 · RUN011 · verify_delivery.py сверил два оригинала P01 и два P02, 120 внутренних сумм, все шаги и IPS. Повторены оба режима TL на базе и исправленная модель. Побайтно совпали журналы, реконструкция 8 длинных серий, отчёты C, B, E и G. Полный запуск из ZIP ждёт N01 и обработчик нативной описи. База 985f6958a76e. Далее Следить за `gh run view 50520566842`, подготовить package11.py и сопоставление каждой лицензии, файла и зависимости.
- 2026-12-19T23:19:07+05:00 · RUN011 · Подготовлен git11.py. Пробная сверка до 620f95a включительно в отдельном индексе с учётом зарегистрированного, но ещё не завершённого запроса N01. 687 файлов, 26 коммитов, 33 патча и все полные SHA деревьев совпали. В поставке нужен полный журнал N01. Сохранена последняя пустая строка исходника mouse, который сравнивается по SHA. База 620f95a7ad44. Далее Следить за `gh run view 50520566842`, в /tmp/r11 собрать offline verify_delivery.py и независимые контроли ABI.
- 2026-12-19T23:17:00+05:00 · RUN011 · C. Два журнала 15/15, на каждом шаге сначала отмена, затем свежий ответ. Подготовлен [план отдельной BE](gpu-n150/docs/RUN011-RECOVERY.md), проверка пересечений каталогов и возврат при чёрном экране без сети. С BE ничего не делалось. База 083d750437e6. Далее Следить за `gh run view 50520566842`, подготовить автономный повтор всех изменений Git от f57833f1 и сверку архива.
- 2026-12-19T23:15:28+05:00 · RUN011 · B. [Матрица 21/21](gpu-n150/docs/RUN011-CHECKS.csv), 63 аппаратных графы NOT TESTED. Холодный запуск и повторный вход отделены. Шесть проверок PASS на имитаторе. Исходный автозапуск сверён с TL64, состояние установленного Tray не выводится из ветки. Симптом владельца предшествует RUN011. База d7e9cf7ebe8d. Далее Следить за `gh run view 50520566842`, в /tmp/r11 дополнить план возврата без сети и проверку архива.
- 2026-12-19T23:12:58+05:00 · RUN011 · B. [VUID](gpu-n150/docs/RUN011-INTEGRATION.md) 1.9.5 на C PASS, события в одном чтении сливаются, при раздельной доставке 8/8 смен. Отказы ioctl 6/6 и 800 пар, ASan/UBSan без LSan. Сверены P45 20ce7432 и TL64 08963209. После изменений прежние 299/299, пропусков нет. База 12c6479d5ef6. Далее Следить за `gh run view 50520566842`, в /tmp/r11 заполнить RUN011-CHECKS.csv, проверить холодный старт и повторный вход отдельно.
- 2026-12-19T23:08:02+05:00 · RUN011 · G. Два потока по 96 кадров, 3 смены формата и 6 пропусков каждый. Подмена отсчётов, смена формата до передачи, прежние ответы после переиспользования и отсутствие инвалидации отвергаются. Три группы PASS. [Восемь пар для видео](gpu-n150/docs/RUN011-VIDEO.csv), аппаратные результаты не присвоены. База dcdad9a4c8bc. Далее Следить за `gh run view 50520566842`, в /tmp/r11 заполнить `gpu-n150/docs/RUN011-CHECKS.csv` по источникам, отдельно рассмотреть холодный старт и повторный вход.
- 2026-12-19T23:06:26+05:00 · RUN011 · E. Реальные фрагменты MIT i915_gem_create.c проверены на имитаторе. 643 вызова, 515/515 освобождений, проверка команды по двум таблицам, отказы copyin/out, размещение, инициализация, выдача ссылки и последнее закрытие. Локально ASan и UBSan PASS без LSan. [Граница](gpu-n150/docs/RUN011-DRM.md). База ba326743ecc1. Далее Проверить `gh run view 50520566842`, затем серии NV12/P010 с изменением формата и задержкой возврата поверхностей.
- 2026-12-19T23:04:11+05:00 · RUN011 · E. Новый abi11.py. Статические маршруты 1769 импортов и 35950 мест релокаций сохранены. По пакетам 23344 совпали 21 структура и 1183 смещения, включая 5 структур unix, не разобранных в RUN004. Индексы и верхние типы функций 207/233, остаются 26 записей unix. Это не допуск ABI. База f7352c95c93c. Далее Следить за `gh run view 50520566842`. Выполнить автономную проверку пользовательской границы GEM с отрицательными ответами и очисткой.
- 2026-12-19T23:02:07+05:00 · RUN011 · F. Прочитаны исходники Linux 8d3ae592 и отчёт macOS 7d4c5d2e. dsi11.py сохраняет смещения и порядок BDB 53, согласует граф и PWM, отдаёт состояние Lease. 5 групп PASS на всех границах, включая отмену до ответа. Никаких транзакций. [Отчёт](gpu-n150/docs/RUN011-DSI.md). База 99beebd80df4. Далее Следить за `gh run view 50520566842`. В /tmp/r11 изучить `gpu-n150/run010/dispatch10.py`, сверить привязки и результаты P02.
- 2026-12-19T22:59:25+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-N01 · run 50520566842 · job 155884797703](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/job/155884797703) · attempt 1 · 4d1da5050cc39ae8f250f402773af3469a792b42. До завершения проверять `gh run view 50520566842 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База 4d1da5050cc3. Далее Следить за `gh run view 50520566842`. В /tmp/r11 изучить gpu-n150/run010/dsi10.py и разметку BDB 53, добавить адаптер. При завершении проверить архивы и каждый лог до нового запуска.
- 2026-12-19T22:58:59+05:00 · RUN011 · A/D. Готов R11-N01 с жёстким повтором критериев X03, анализом Present и двух наборов пикселей, отдельными описями профилей. Сборка нужна для получения отсутствующих бинарных файлов, реальных ABI DDX и новых испытаний. Локально 123 прежние хостовые и 14 новых проверок, симуляция инспекции по X03 PASS. Локальный LeakSanitizer завершился ошибкой среды ptrace, ASan/UBSan отдельно PASS. В GitHub сохранено обязательное detect_leaks=1. K02 не запускается. База 8deb2df1b03a. Далее Проверить tip, завершение P02, затем изменить только `gpu-n150/ci/request.json` на R11-N01 PROFILES. Зафиксировать run, job и SHA.
- 2026-12-19T22:57:09+05:00 · RUN011 · D/B. Добавлен отдельный домашний каталог для каждого из двух запусков MATE, закрытая системная шина и частная D-Bus, учёт процессов и завершения. GtkStatusIcon без сети. Сохранение второго файла XKM при отказе cmp. Новая проверка на текстовый отказ ldd при rc=0 прошла. В VM пока не проверено. База 5164fc4a91dc. Далее Связать N01 с CI, сохранить все исходные критерии X03 и отдельно проверять ELF, Present, результаты MATE и ABI. Выполнить локальную регрессию до запроса.
- 2026-12-19T22:55:37+05:00 · RUN011 · A. native11.py и build11.py. Снимок исходников до патчей виртуального сеанса, отдельная сборка Xorg, HAL, SDK и DDX. Перенос в другую директорию, скрытие обеих сборочных копий, проверка ELF, лицензий и загрузчика. Анализатор воспроизвёл два порядка и по 18 привязок X03 без тестового joint9. Стендовый запуск R11 ещё не заказывался. База efed866bff8c. Далее Связать build11 с ci/prepare.py, guest.sh, hosted.sh и проверкой. До запуска `python3 -B -m unittest discover -s gpu-n150/run011 -v`.
- 2026-12-19T22:54:04+05:00 · RUN011 · A/B/D. Точный хеш keyboard tar.bz2 и mouse tar.xz. В загрузчик рабочего стола добавлены подтверждённые в P02 зависимости tdb и dconf. Тесты профиля 4/4 PASS, отказы при подмене ABI, пути DRI, системной Mesa, ПО стенда и переменных. Реальные ELF ещё не проверены. База c68d27455ac5. Далее В `gpu-n150/run011` подготовить отдельную конфигурацию Xorg для /opt/oi-intel-n150/11 внутри staging, без установки. Проверить оба порядка dlopen/dlclose, состав и происхождение.
- 2026-12-19T22:52:47+05:00 · RUN011 · E. Частная сверка owner11.py дала 4/4 точных совпадения пути и SHA-256 с объектами 23344 на диске RUN004. В Git только публичные суммы пакетов и результат. Внесена [матрица](gpu-n150/docs/RUN011-ABI.md). Сам архив остаётся закрытым. База 61616f0aa161. Далее Подготовить профили нативного и стендового дерева в `gpu-n150/run011`, проверить на смешение и сверить состояние Actions.
- 2026-12-19T22:51:22+05:00 · RUN011 · [R11-P02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/job/155881150739) · 39b07572a59d8e4fc4269ed917a8d93bf8882a78 · run 50519405587 · job 155881150739 · attempt 1 · success · [17322870203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17322870203) sha256:2269280677552aa4d326e8ab010176465e2c4ea337bafe3d05502e6e9a620ad4 до 2027-03-19T17:47:44Z · [17321759596](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17321759596) sha256:47e3f51b19bb32a1d68ba68a53d5a1a58739a0bff6af7fff9d649621dab50692 до 2027-03-19T17:47:44Z. Четыре поставщика 23344, выгрузки CTF и функций, ELF и релокаций получены. Все 1604 файла system/header в стенде идентичны требуемому SDK по SHA1 и SHA512/256, проверено отдельное дерево. У всех 4 программ MATE ldd -r даёт rc=0 при отсутствующих объектах. libtdb.so.1 и libdconf.so.1 добавить из проверенных манифестов. keyboard 1.9.0 tar.bz2 найден. Создана первая проверка профилей и раздельных зависимостей. База 9aa06fdf91da. Далее Проверить `gpu-n150/evidence/run011/ips11.json` и создать режим сборки профилей. Для ldd проверять содержимое, не только код возврата.
- 2026-12-19T22:49:00+05:00 · RUN011 · D. Подготовлен дополнительный клиент probe11.h, сохраняющий полный X03. Два pixmap, восемь Submit, Complete и Idle в любом порядке до возврата в пул, проверка содержимого. GL и X11 два набора по 5 точек, фокус, указатель, размер и Expose. Три теста анализатора PASS, включая подмену R/B, переворот, старый кадр и повреждение событий. Запуск в VM ещё предстоит. База 06ae4a539e08. Далее Контроль `gh run view 50519405587`. Запустить `python3 -B -m unittest discover -s gpu-n150/run011 -p test_client.py`, далее интеграция в build11.
- 2026-12-19T22:47:49+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-P02 · run 50519405587 · job 155881150739](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/job/155881150739) · attempt 1 · 39b07572a59d8e4fc4269ed917a8d93bf8882a78. До завершения проверять `gh run view 50519405587 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База 39b07572a59d. Далее Следить за `gh run view 50519405587 --repo Cadiocto/WhateverXe-MiniBook-X-N150`, сверить job, выходы, SHA-256 и журналы.
- 2026-12-19T22:47:25+05:00 · RUN011 · Подготовлен R11-P02. В P01 два манифеста выпуска 23356 имели одно короткое имя. Для сравнения SDK запрошен точный 20261103T224252Z. В P01 содержимое всех 1604 действий file совпало с другой редакцией 23356. Цель P02 — сравнить установленные заголовки с правильным выпуском и измерить четыре провайдера ELF, CTF и зависимости MATE в отдельном каталоге. Базовые тесты CI 9/9. База 266576cce53f. Далее Проверить последний запуск и отправить только `gpu-n150/ci/request.json` с R11-P02. Прочитать `guest-ips.json` и полные манифесты.
- 2026-12-19T22:45:07+05:00 · RUN011 · [R11-P01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/job/155879131143) · ba7171156143e33a2571e66c007b83f7f38adfd7 · run 50518759131 · job 155879131143 · attempt 1 · success · [17322675095](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322675095) sha256:76005aec728059ab1a8644b019a445c5e3315a794ed9c33369713614bca19f74 до 2027-03-19T17:41:26Z · [17322097949](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322097949) sha256:617bc059b5e3bbbce054969fef2603c236e5cd343096044c229e1cfc33ad6684 до 2027-03-19T17:41:26Z. Целевые три FMRI совпали. В каталоге доступны header 23344 20261030T181711Z и onbld 20261030T181142Z. Отдельная редакция с тем же номером требует полной привязки по времени. В образе есть xcb-present 1.17.0, GTK 3.24.52, D-Bus 1.16.2, HAL 0.5.8, отсутствуют четыре программы MATE. Исходник mouse 1.9.5 найден, keyboard 1.9.0 tar.xz HTTP 404. Сохранены сырые результаты. Правки C/G 86f2e02c6710c9f8b65e6eb060bc41e4c102cdcb. База 86f2e02c6710. Далее В /tmp/w11/R11-P01/evidence проверить `grep -h '^set name=pkg.fmri' sources11/*23344*` и замыкание зависимостей четырёх программ MATE. Подготовить адресную проверку изолированного дерева.
- 2026-12-19T22:43:02+05:00 · RUN011 · C/G. lease10 требует одноразовый объект запроса текущего шага и привязку к владельцу, очереди и поколению. timing10 оставляет строгие интервалы, отдельно проверяет погрешность двух концов 1 мкс и накопление фазы в рациональных единицах. Контроли TL пройдены, старые 0/15. Добавлены шесть тестов. База 8daf9a6038b3. Далее Проверить `gh run view 50518759131`. Из корня `python3 -B gpu-n150/run011/test_clock.py | gzip -n > /tmp/timing.json.gz`. Продолжить A/D.
- 2026-12-19T22:41:41+05:00 · RUN011 · Actions, OI Intel N150 GPU native qualification. [R11-P01 · run 50518759131 · job 155879131143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/job/155879131143) · attempt 1 · ba7171156143e33a2571e66c007b83f7f38adfd7. До завершения проверять `gh run view 50518759131 --repo Cadiocto/WhateverXe-MiniBook-X-N150`. База ba7171156143. Далее Из /tmp/r11 `python3 -B /tmp/w11/tl/proof/tl_checks.py . --expect-fixed`. Проверить `gh run view 50518759131`.
- 2026-12-19T22:40:54+05:00 · RUN011 · Разделы A/B/D/E. Для привязки SDK и выбора API Present нужен состав образа, источники mouse, keyboard и каталог MATE. Добавлены sources11.py, owner.json и отдельный режим CI. bash -n и 9 проверок ci/test_ci.py PASS. Состояние пакетов VM проверяется до и после. База d593349429a9. Далее Проверить HEAD и отсутствие активных запросов, отправить только ci/request.json с R11-P01 INVENTORY. Проверить `gh run list --branch agent/oi-intel-n150-gpu`.
- 2026-12-19T22:39:08+05:00 · RUN011 · Перед правками воспроизведены TL-GPU-003 и 004, подтверждены отрицательные контроли. Артефакты X03 содержат описи, требуется адресная сборка пользовательского комплекта. База 96c85b6202b9. Далее Из /tmp/base10 `python3 -B gpu-n150/run010/verify_delivery.py`. Из /tmp/r11 изучить ci/seal.py и run010/build10.py для отдельных профилей.
- 2026-12-19T22:38:34+05:00 · RUN011 · Разрешение TL зафиксировано до начала разработки. Перенесены все 21 строки, обновлены дорожная карта и план аппаратных проверок. База f57833f16c2c. Далее В каталоге задания `python3 -B proof/tl_checks.py /tmp/base10`, затем повтор с `--expect-fixed`.

## История до решения TL от 19.12.2026

# OI-Intel-N150 · Состояние проекта

**GPU-RUN010 · НА НЕЗАВИСИМУЮ ПРОВЕРКУ · OFFLINE ONLY · Published HOLD**

19.12.2026 · Владелец передал решение Technical Team Lead по [RUN009](gpu-n150/docs/GPU-RUN009-REPORT.md) на b0d15dbafdf46e3ce40be1645e6f97ec3040c09f. ACCEPT — OFFLINE ONLY. Разрешены 16 разделов RUN010 в agent/oi-intel-n150-gpu. Цель — непривилегированный частный Xorg в одноразовой OpenIndiana VM на виртуальном экране, без физического устройства. Статическая проверка i915n, испытания в памяти. Одна GPU-сборка за раз. Аппаратные тесты, установка, изменение PCI aliases, условий probe, запрета Gen12, ROTFB №12, AX101, тачпада, USB, BE, macOS и остальных веток исключены. Published HOLD. RUN011 не разрешена.

**DONE** — Закрыт разрешённый объём со статусом по каждому из [16 разделов](gpu-n150/docs/GPU-RUN010-REPORT.md). K02 статический PASS. X03 два запуска Xorg, US/RU, GLX и программный вывод PASS. R9-B02 закрыт в стенде. Уточнены DSI, возврат, модели поверхностей и проверка свидетельств.

**IN PROGRESS** — Активной разработки и GPU-заданий нет. Снимок для передачи. Независимая приёмка Technical Team Lead ожидается. RUN011 не начата.

**DEFECTS** — MATE BLOCKED в VM. DRI3 не объявлен, RELRO FAIL. Точная причина SIGSEGV X01 не изолирована, в X02 и X03 он не воспроизвёлся. Нет доказанной работы Iris, Glamor, VA-API, реального DSI, управления питанием или возврата на Chuwi.

**HYPOTHESES** — Связь сбоя X01 с DTrace отдельно не установлена. После изменения частного сервера в X02 и X03 SIGSEGV не повторился. Подтверждена программная графика без измерения Iris.

**TEST RESULTS** — 242/242 прежних и 57/57 новых локальных тестов, 0 пропусков. K02 43/43 этапов, по 59/59 записей и 118 привязок на профиль. X03 27/27 стадий, 123/123 hosted, два клиента и два сервера rc=0. 7 оригинальных ZIP, 1059 внутренних сумм. Подмены отклонены для K02 21/21, для X03 30/30. Результат изображения только на softpipe.

**BUILD STATUS** — Последний PASS [X03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832) job 155810574785, attempt 1, a346bc9f420ed2911c6734275716d9424892d4e9. Последний FAIL [X02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188) job 155796164325, attempt 1, b818decff1a409990be8cd3b36a10677a8664cdb. K02 PASS 50477305481. Полные SHA, ID, шаги, сроки и журналы в [истории](gpu-n150/GPU-BUILD-HISTORY.md) и [ведомости](gpu-n150/evidence/run010/actions.json).

**BLOCKED** — Ядро illumos-c893fd03ad-dirty владельца, osnet-incorporation 23344, VM 23356. Различаются хеши четырёх поставщиков, недостаёт трёх FMRI, происхождения ядра, сведений об активной BE и полного ABI. Сопоставлены 16 485 определений функций, 1769 импортов, 35 950 релокаций, 17/17 файлов U03–U05 с R7-R01. Подключение устройства и аппаратные проверки запрещены. Published HOLD.

**NEXT STEPS** — Исполнитель завершает контроль единого ZIP после распаковки. Затем только независимая приёмка TL. [Предложение RUN011](gpu-n150/docs/GPU-RUN011-PROPOSAL.md) требует отдельного решения. Не запускать новую сборку, не устанавливать драйвер.

**RECOVERY** — Из чистого каталога распакованной поставки выполнить python3 -B gpu-n150/run010/verify_delivery.py по [инструкции](gpu-n150/run010/README.md). Сверить HEAD ветки с GIT-MANIFEST.json. Для проверки последнего запуска gh run view 50496595832 --repo Cadiocto/WhateverXe-MiniBook-X-N150 --attempt 1. Не повторять K02 и X03 без нового инженерного основания.

**Основа** — 35831953c79f0b4134c4fa75f6dc2a8280f8f45e. Последний SHA кода до записи af558a2370b511ace0caed7d569d5329d8fe4790.

## Журнал RUN010

- **2026-12-19 20:09 UTC+5** Отчёт, карта готовности, известные дефекты, план восстановления и предложение TL готовы. Ссылки проверены. Итоговый SHA определяется после публикации и вносится в манифест поставки. Сборок нет. OFFLINE ONLY, Published HOLD. После передачи остановиться, RUN011 не начинать.

- **2026-12-19 20:06 UTC+5** Перед передачей сохранён current.log с 299 локальными проверками без пропусков. Актуальная история восстановлена из патчей. Описано возобновление после потери временной копии. В docs/GPU-RUN011-PROPOSAL.md только предложение TL, исполнительных действий по RUN011 нет.

- **2026-12-19 20:04 UTC+5** После X03 воспроизведены пять заданий и 1059 внутренних сумм. Для X03 проведены 30/30 ожидаемых отказов и успешный исходный контроль. Доказательства в X03-seal.json и actions-replay.log, состояние R9-B02, MATE, DRI3 и RELRO внесено в матрицу.

- **2026-12-19 20:01 UTC+5** [R10-X03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832) run 50496595832 [job 155810574785](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/job/155810574785) attempt 1, SHA a346bc9f420ed2911c6734275716d9424892d4e9 PASS. [17315421139](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/artifacts/17315421139) sha256:5752c9d84851917ea1808bc7567e17aacd7f92cb45489a9cdebef36b9c9c674d до 2027-03-19T14:04:47Z. [17314873473](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/artifacts/17314873473) sha256:d8eb328c720b736b279283278b8913a90922502eb0590ea0e4571f0f461a2382 до 2027-03-19T14:04:47Z. X03 PASS, 12/12 шагов, 110+2 суммы, 27/27 стадий, 123/123 hosted. Две пары сервер и клиент с UID 60001, по девять событий XTEST, XKB 26 типов и 124 интерпретации. Alt+Shift, GLX 1.4, softpipe OpenGL 3.3, RGB и XGetImage PASS. Все четыре rc=0. R9-B02 закрыт в стенде. MATE BLOCKED в VM, DRI3 не объявлен, RELRO FAIL. ABI владельца и аппаратный путь не подтверждены. Published HOLD.

- **2026-12-19 19:06 UTC+5** Перед ожиданием X03 сохранён повтор X02 по исходным данным 17312727606, включая cmp, XKB, цепь подключения и отсутствие сигнала 11. Состояние предупреждений Mesa и линкера проверено по отдельным журналам.

- **2026-12-19 19:04 UTC+5** Отдельный запрос [R10-X03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832) run 50496595832 [job 155810574785](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/job/155810574785) attempt 1, SHA a346bc9f420ed2911c6734275716d9424892d4e9. Удалённое дерево и отсутствие другого активного GPU-запуска проверены. Код 9a79cc6898ce08b740d7f01b110ac02dfa21a7e2. В X02 сервер принял клиента, XkbGetKeyboard вызвал перекомпиляцию. Новая проверка карты проводится без изменения XKM и без запасного ModulePath.

- **2026-12-19 19:04 UTC+5** Перед X03 проверен путь ProcXkbGetKbdByName → XkbDDXLoadKeymapByNames → RunXkbComp. Выбран прямой запрос состояния. Для каждого сеанса нужны ровно один вызов компилятора, сравнение всех байтов с полной картой и совпадение между стартами. Независимый сбор сведений GLX при ошибке ввода не заменяет PASS.

- **2026-12-19 19:02 UTC+5** [R10-X02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188) run 50491909188 [job 155796164325](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188/job/155796164325) attempt 1, SHA b818decff1a409990be8cd3b36a10677a8664cdb FAIL. [17312727606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188/artifacts/17312727606) sha256:2bfce154d9c0b65d827c0eed43c873a058aaea8f88cba8d4026745ab91ab2b9c до 2027-03-19T13:15:46Z. 98/98 сумм. 27/27 стадий, 113/113 hosted. Включая ASan + UBSan + LSan для lfp9.c. Предупреждений компилятора Mesa 0. Серверный XKM совпал с полной картой, клиент подключился, получил версии Xorg и XKB, затем rc=1. Сервер завершён штатно. SIGSEGV X01 не повторился. Контроль cmp отверг вторую карту, отличающуюся с байта 33. Значения второго XKM не сохранены. Версия о заполнении не доказана. MATE BLOCKED, RELRO FAIL, ABI владельца BLOCKED.

- **2026-12-19 18:24 UTC+5** Перед ожиданием X02 опубликованы сводки GPU-CHANGELOG.md и GPU-KNOWN-ISSUES.md. Промежуточный git10.replay и regression10.py прошли на ef56354. 242 прежних и 55 новых без пропусков. После последнего изменения состава повторить в архиве.

- **2026-12-19 18:23 UTC+5** Проверено содержимое r10-full.xkb из X01. По ISO_Next_Group и PC_ALT_LEVEL2 добавлена проверка Alt+Shift, зафиксированной группы, ф и Ф, возврата в US. Транскрипт проверен локально. Нативный результат ещё не получен.

- **2026-12-19 18:22 UTC+5** Сохранены контрольные опыты boundary-before.log, boundary-after.log и inflight.log. В run010/dsi10.py учитывается стадия сразу при выдаче запроса, lease10.py привязывает граф один раз, run009/display9.py проверяет идентичность привязки и типы полей. Допуск оборудования не менялся.

- **2026-12-19 18:20 UTC+5** Введены точная последовательность четырех строк steps и hosted, контроль 11 наборов тестов и отчёта C-парсера, проверены повторяющиеся строки и неполные журналы. Общий код для повтора seal, подготовлены 30 подмен сеанса. Пока нет положительной пары для этого опыта.

- **2026-12-19 18:18 UTC+5** Дополнение по X01. В строке 37 r10-1-Xorg.log после правильного макроса найден добавочный каталог из 02-sun-paths.patch. Фактические четыре модуля загружены из частного дерева. Для следующего профиля добавлены явный -modulepath и проверка конечной строки, тест отсутствия dummy, stricter pldd и pfiles. Результат X02 ещё неизвестен.

- **2026-12-19 18:15 UTC+5** Отдельный запрос [R10-X02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188) run 50491909188 [job 155796164325](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188/job/155796164325) attempt 1, SHA b818decff1a409990be8cd3b36a10677a8664cdb. Удалённое дерево и отсутствие другого активного GPU-запуска проверены. Код 6fd4c0058e9764603f0faa2d736e2df175e309e9. Проверка XKB, первой связи и двух виртуальных сеансов, Mesa и LSan. Результат ещё не установлен.

- **2026-12-19 18:15 UTC+5** Перед X02 проверены исходники 21.1.25 с дополнительными отметками, сохранением адреса сбоя при наличии REG_RIP и картой символов. Клиент отдельно запрашивает версию XKB. Тесты PASS, см. TEST RESULTS. В GitHub нет активной предыдущей GPU-сборки.

- **2026-12-19 18:13 UTC+5** Разобрана причина расхождения карт в xf86Config.c. X01 принудительно использовал base pc105 us. Добавлены XkbGetRulesDflts, проверка XKM перед клиентом и проверка pcred. Новый диагностический профиль без DTrace с protocol.txt и заполненным conf.d. Добавлен hosted LSan для lfp9.c. Сборка не запрошена.

- **2026-12-19 18:08 UTC+5** После 0b1d3009cff1af8557ccc54ccf1ae908ba3f92a6 исправлены два пути контроля iHD. Автономный повтор X01 подтвердил все стадии, обязательные привязки, фактические версии libc, XKM и отказ restart. Исправлены шесть преобразований softpipe, 4 теста PASS. См. X01-replay.json.

- **2026-12-19 18:04 UTC+5** [R10-X01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995) run 50484943995 [job 155774834230](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995/job/155774834230) attempt 1, SHA 90ad682293316b179347260b029f7be9f2379c28 FAIL. [17310637274](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995/artifacts/17310637274) sha256:c6d515be74cf111dde2a95b3d645df2cd8df72d0b44f7677b6a550f9bb1c1b94 до 2027-03-19T12:02:49Z. 27/27 стадий X01, 84/84 hosted. Частный Xorg, GLX DRISWRAST и XKB стартовали. Клиент rc=1. Перезапуск не выполнен. 96/96 сумм. Журналы X01 в Git без конечных пробелов, оригиналы сохранены в ZIP. X01 SIGSEGV в EstablishNewConnections при первом клиенте. Отдельно ошибка int('X01') в ninja_review.py. Шесть новых char-subscripts в softpipe. MATE отсутствует, RELRO FAIL и ABI владельца BLOCKED.

- **2026-12-19 17:25 UTC+5** После a374153af50eeac3724b5192633feabebb108353 в RUN010-READINESS.md сведены вопросы RUN009 и границы доказательств, обновлены GPU-ROADMAP.md и GPU-HARDWARE-TESTS.md. X01 активен в OpenIndiana, аппаратных изменений нет.

- **2026-12-19 17:23 UTC+5** После 7e04a61552eb3481d86247be0fcb7d932d85370f уточнены 0xff (PnP), резервные поля, отбор child и вход модели. Ранее проходили чужой эквивалентный токен и все коды ориентации. Теперь нужна независимая запись углов и один владелец, токены проверяются по идентичности. Пройдено 17 групп. Документация различает три системных символа и три привязки libdrm R8-C12.

- **2026-12-19 17:21 UTC+5** После e1bb320e3d1248ed8d4f09d97ae84aeb575cd7ef подготовлена проверка verify_delivery.py и README. Повтор исходных архивов K01 с 372 и K02 с 374+7 суммами прошёл, результат K01 остался FAIL. Код X ещё не квалифицирован.

- **2026-12-19 17:19 UTC+5** После a994c1ce690c32f4af99f0d5fa3ca2b2ca967a22 подготовлены pack10.py и git10.py. При пробе на дереве этой ревизии восстановлены 26 коммитов RUN010, 33 патча и обратный патч, 578 файлов снимка. В пробе учтён SHA активного запроса без предположений о его результате. Итоговый архив ещё не создан.

- **2026-12-19 17:17 UTC+5** После 1eb910407a8de74de379fa3bffb3683a7fd484b0 воспроизведён ложный PASS при удалении asm/ioctl.h в обоих отчётах на копии. Усилен seal.py. Подлинный K02 PASS и 21/21 отказов на копиях, k02-seal.json. Оригинальные артефакты и результат Actions сохранены.

- **2026-12-19 17:15 UTC+5** После b54dc371632fb8c66eb70b2eb823328f34e7027e добавлен run010/regression10.py, повтор 242 + 40 PASS без пропусков. Исправлен сбор вывода при печати строки после OK в run005. Linux GCC lfp9.c, 1582 усечения и 12656 инверсий PASS ASan/UBSan. Локальный LeakSanitizer завершился ошибкой среды. См. current.log, lfp-sanitizers.log.

- **2026-12-19 17:13 UTC+5** После 3d4f8a8f2360f19dc42ae866166b4838cf7c031a добавлены planes10.py и timing10.py. Проверены байты двух плоскостей, 72 искажения P010, оба порядка завершения и 8 синтетических пар клиентов. См. RUN010-VIDEO.md и plane-tests.log. VLD и устройство не испытывались.

- **2026-12-19 17:11 UTC+5** После dd9e0d9886b4d371dcd1f4d12c5127bbbaa6c2f8 объединены прежние разделы о GETPARAM и сверка ABI. Устранён допуск width=64.0 из-за равенства 64.0==64. Потребитель проверяет типы всех полей до изменения очереди. video-before.log, video-after.log, 7 прежних и один новый тест PASS.

- **2026-12-19 17:11 UTC+5** После 15bc5d1b68df61e0818aa3f97034821c28b764c5 проверены файлы K02, IPS поставщиков и CTF, повторены статические маршруты с закрытым входом. См. run010/abi10.py, evidence/run010/kernel.json и RUN010-KERNEL.md. ABI владельца остаётся BLOCKED.

- **2026-12-19 17:07 UTC+5** После 356a93fcb913845c93dfdc16bcd0030577378a66 добавлен контроль резервов и последнего закрытия в lease10.py, повтор доказательств после смены поколения. 7/7 PASS. Описан порядок восстановления в RUN010-RECOVERY-PLAN.md. Реальный возврат NOT TESTED.

- **2026-12-19 17:05 UTC+5** Разобраны версии BDB и child по трём первоисточникам K02. Добавлены dsi10.py и тесты связки host, encoder, connector с отменой и отказом при конфликте источников света. См. RUN010-DISPLAY.md. Во время старта VM обнаружено отсутствие MATE в списке IPS K02. Для X01 нужна отдельная проверка.

- **2026-12-19 17:02 UTC+5** Отдельный запрос [R10-X01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995) run 50484943995 [job 155774834230](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995/job/155774834230) attempt 1, SHA 90ad682293316b179347260b029f7be9f2379c28. Удалённое дерево и отсутствие другого активного GPU-запуска проверены. Код X01 на 8a9e2fbb0a124ea3c1bc3f0004735678a80f4914. Результат сеанса ещё не установлен.

- **2026-12-19 17:02 UTC+5** Исправлен выбор каталога DRI по Xorg 21.1.25 configure.ac:1445. Серверный DRISWRAST отделён от клиентского прямого Mesa GLX. Добавлены XGetImage, проверка direct и изоляция seat без управления питанием. До VM 84/84, см. pre-x01.log. Бинарные файлы U05 в артефактах отсутствуют. Необходимо проверить новый совместный профиль в госте.

- **2026-12-19 16:59 UTC+5** После перезапуска временная копия отсутствовала. Восстановлены b0d15dba и 15 последующих Git-объектов до 7f6d56e4, включая CI стенда Xorg. Независимо сверены K01 и оба исходных ZIP K02, шаги и журналы. K02 PASS, измерены обе таблицы, см. RUN010-KERNEL.md. Без повторного запуска.

- **2026-12-19 15:39 UTC+5** Отдельный запрос [R10-K02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481) run 50477305481 [job 155751484526](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481/job/155751484526) attempt 1, SHA 62979af4781ef7416d59694345f3d2d27968e8ae. Удалённое дерево и отсутствие другого активного GPU-запуска проверены. Код исправления 6b26f127b26567ed3f65773c576c529e8db4545b, полная проверка TABLES ещё не завершена.

- **2026-12-19 15:38 UTC+5** Возобновление с 4b86794d0c2eedf70ca72672b2717c39fb5f2f8b. Текущая рабочая копия чистая, 12 коммитов RUN010 и один завершённый push-run K01. Повторно проверены архив задания, исходный RUN009, статус и архив K01. В run010/uapi добавлены два файла Linux UAPI из 8d3ae592, в ci и tables10.py проверка до старта VM и перед чтением таблиц. 17/17 автономно. Журналы pre-k02.log и uapi-local.json. Аппаратных действий нет.

- **2026-12-19 15:16 UTC+5** [R10-K01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839) run 50473607839 attempt 1 [job 155740019456](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839/job/155740019456) FAIL на ab9aaffb840be88dc456cc3561b7ba9c4ccd6189. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. VM и hosted PASS. Статическая инспекция FAIL TABLE_CHECK. Ubuntu не нашла linux/bits.h при обработке drm_mode.h. [17304980603](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839/artifacts/17304980603) sha256:3929c5f27465f7006605e5b1d16485788de3f72f35a140fc0d7549caa354074d до 2027-03-19T09:59:25Z. 43/43 строк этапов rc=0, 372/372 внутренних сумм. Ошибка до чтения команд. Текст отказа сохранён в evidence/run010/K01-inspection.log.

- **2026-12-19 15:14 UTC+5** Изолированный Xorg, закрытый TCP, одноразовая авторизация, два старта, XKB/XTEST/GLX и чтение пикселя. Добавлены частные журналы pldd, pfiles и pcred, отказ при потере evdev. Реальный исход ещё не известен.

- **2026-12-19 15:10 UTC+5** Привязаны пути Xorg к relocated9 и приватные SDK/DDX. Для нового профиля добавлен softpipe, критерии U05 повторены на оригинале. Серверный запуск ещё не выполнен.

- **2026-12-19 15:06 UTC+5** Контроль Mesa по SHA-256 исходников и 8+4+2 диагностик. Исправлена потеря разрядности строки Expat. Полный нативный журнал ожидается в X-профиле.

- **2026-12-19 15:05 UTC+5** Проверены три новых архива X.Org, правила evdev/base и полная карта, SHA-256 27128c95b60b1ff19e9c52342fa24addbf0b396cd8c330113c256f99ec301aff. K01 выполняется.

- **2026-12-19 14:59 UTC+5** Подтверждён запрос R10-K01 ab9aaffb840be88dc456cc3561b7ba9c4ccd6189 отдельным коммитом. Проверены HEAD, завершённые предыдущие Actions и job 155740019456, run 50473607839, attempt 1. Ожидается результат.

- **2026-12-19 14:58 UTC+5** Включён профиль R10-K01 в request_input, prepare, guest, hosted, inspect_elf и seal. Отдельная статическая инспекция двух таблиц с контролем 59 регистраций. Обновлены проверки входов. Загрузки модуля нет.

- **2026-12-19 14:57 UTC+5** Добавлены tables10.py, test_tables10.py и эталон из четырёх закреплённых первоисточников. 4/4 локально. Необходимо включить в изолированную сборку профиля K.

- **2026-12-19 14:54 UTC+5** Реализованы dispatch10.py и dispatch10.rs. Локальный повтор с исходными lookup_driver, SizePlan, CoreArg и CDriver::call пройден. Источник, результаты и ограничения в RUN010-KERNEL.md. Включить в K01 с независимой проверкой таблиц.

- **2026-12-19 14:52 UTC+5** Пройден дополнительный разбор Team Lead на принятой поставке, ответ совпал с его журналом. Все 242 исходных теста повторены. Описаны основания отдельных нативных проверок K и X. Новых действий на Chuwi нет.

- **2026-12-19 14:50 UTC+5** Принято решение TL от владельца, исходная ветка на b0d15dbafdf46e3ce40be1645e6f97ec3040c09f. Активных GPU-сборок нет. Восстановлены статусы U01–U05. Действуют только офлайн-работы.

## Журнал RUN009

- **2026-12-19 14:26 UTC+5** Контрольная точка передачи RUN009. Код дополнительных проверок 847c9599902b99b8dc1cda79466a5a79c7ed686f. Нативный профиль на e740edd1233ffdeab5e572fed3eb1be244d6bc2b. Обновлены итоговый отчёт, реестр, дорожная карта, история изменений, дисплей, ядро, стек и XKM. Повтор U01–U05 с проверкой исходных отказов и десяти искажений прошёл. Ветка macOS по-прежнему на 7d4c5d2e1b0588ace7018ed4cdc55ad550af56f4. Следующее решение за Technical Team Lead.

- **2026-12-19 14:23 UTC+5** Пройдено 242/242 локальных теста и отдельный контроль seal.py на копиях U05. Десять искажений отклонены без публикации. Реализован офлайн-повтор в seal_controls9.py и проверке комплекта, добавлены итоговые журналы. Логика текущего CI и нативный профиль не изменялись.

- **2026-12-19 14:21 UTC+5** Независимая проверка d3db2bda1e8d518b8dc91c9da37b680489a843bd после распаковки прошла. 4256 внешних и 3625 внутренних сумм, 38 артефактов. Внесена дополнительная сверка 166 прямых и 568 общих разрешений в closure9.py, отчёт и проверка поставки. Исправлена изоляция тестовых случаев разных поставщиков, 6/6. Код нативной сборки не менялся.

- **2026-12-19 14:19 UTC+5** [R9-U05](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366) run 50465589366 attempt 1 [job 155714901577](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/job/155714901577) PASS на e740edd1233ffdeab5e572fed3eb1be244d6bc2b. 27/27 в VM. Единая сборка, линковка, перенос, загрузка и завершение на стенде прошли. Снимки 990 строк IPS до и после побайтно совпали. [17302311923](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/artifacts/17302311923) sha256:7515f2f225f7535237c0e1c16b03b436f3c30ca7e8c37a36c395020be6b2ff94 до 2027-03-19T08:30:52Z. [17301609803](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/artifacts/17301609803) sha256:431a1f2bd9ded482259726b9f24b76c93133a73b5e7050850eb579cec9c8facf до 2027-03-19T08:30:52Z. Хост 66/66. После переноса 25 ELF, два порядка открытия и закрытия 14 библиотек с 18 символами, 310 адресов GL и три привязки iHD проверены. XKM 8/8 по 2208 байт, обе исходные карты в артефакте. Независимый XkmReadFile подтвердил полное совпадение декодированных записей.

- **2026-12-19 13:39 UTC+5** Добавлены run009/xkm_read9.c и xkm_read9.py. В Linux amd64 libxkbfile 1.2.0 без патчей прочитала 248 позиций и четыре типа. Обратная запись через xkbcomp -xkb не подходит из-за отсутствующей секции compatibility. XkmReadFile дал единое содержимое и отличил все четыре изменения значимых полей. Условия повтора и хеши приложены. На гостевой профиль стенд не влияет. U05 продолжается.

- **2026-12-19 13:36 UTC+5** Повторно проверен опубликованный снимок 7e7408626f65174ea45dfdb2c0a1ea80db9f310b. Независимая выборка GitHub дала 496/496 файлов с теми же байтами. Для 25 завершённых заданий совпали 36/36 наборов по метаданным Actions. Повтор U01–U04 сохранил четыре исходных FAIL. Дополнены отчёт, реестр, методика CI и границы результата GLX. U05 в процессе, новых запросов нет.

- **2026-12-19 13:31 UTC+5** Подтверждён запрос R9-U05 e740edd1233ffdeab5e572fed3eb1be244d6bc2b отдельным коммитом. Проверены HEAD, завершённые предыдущие Actions и job 155714901577, run 50465589366, attempt 1. Ожидается результат.

- **2026-12-19 13:30 UTC+5** B/F. [Семь новых проверок XKM](gpu-n150/run009/test_xkm9.py) прошли, каждая из двух реконструкций U04 по-прежнему отвергается. Реальные артефакты U01–U04 повторно сверены. Исправление R9-B04 требует одной полной сборки в чистой VM.

- **2026-12-19 13:28 UTC+5** Результаты [опыта](gpu-n150/docs/RUN009-XKB.md) на закреплённых исходниках. Исходная и исправленная библиотеки проверены с одним xkbcomp. Эталон 2208 байт. OpenIndiana после исправления ещё не запускалась.

- **2026-12-19 13:27 UTC+5** Реализован [писатель и контроль карты](gpu-n150/run009/xkm_writer9.py) с привязкой к точным SHA исходника и заголовка. Критерий прежнего полного SHA-256 не изменён. Добавлены сравнение байтов и проверка пути libxkbfile. Никаких изменений в системных файлах.

- **2026-12-19 13:25 UTC+5** U04 · [Доказательство](gpu-n150/evidence/run009/R9-U04-xkm.json) 2208 байт, два отличия в заполнителях, ни одного отличия в полезных полях. Исходных XKM в Actions нет. Следующий шаг — исправление в писателе формата.

- **2026-12-19 13:21 UTC+5** [R9-U04](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623) run 50444441623 attempt 1 [job 155648113586](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623/job/155648113586) FAIL на b520e0ec09073364f1cce1cd98dca1924dcf3d61. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. Оба xkbcomp завершились успешно, но SHA-256 map9.xkm и moved9.xkm различаются. Оригиналы XKM в артефакт не входили. [17294048280](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623/artifacts/17294048280) sha256:d6fa16385f2403f39e6dcfe13b40f895917406be4186acefca6a5689305affa8 до 2027-03-19T04:39:13Z. Хост 59/59. Проверены 25 ELF, в двух порядках 14 открытий, 18 символов и 14 закрытий. 310/310 адресов GL и три привязки iHD к частному libdrm прошли. Сверены IPS и исправление R9-B03.

- **2026-12-19 09:41 UTC+5** A/B/C/F. Сохранены [отчёт](gpu-n150/docs/GPU-RUN009-REPORT.md), следы завершения и проверка частных поставщиков для U03 в поставке. U04 находится на шаге одноразовой VM. Ожидается результат.

- **2026-12-19 09:40 UTC+5** E. 34/34 проверки содержимого по манифестам IPS и 17/17 SHA-256 по R7-R01. Повторы с исходником sys/param.h и по хешам дали одинаковую ведомость. Добавлена проверка в поставку. Доказательств для изменения статуса ABI ноутбука нет. Ожидается U04.

- **2026-12-19 09:39 UTC+5** Подтверждён запрос R9-U04 b520e0ec09073364f1cce1cd98dca1924dcf3d61 отдельным коммитом. Проверены HEAD, завершённые предыдущие Actions и job 155648113586, run 50444441623, attempt 1. Ожидается результат.

- **2026-12-19 09:39 UTC+5** Проверены критерии профиля U04. Добавлено копирование эталонов RUN009 для независимого запуска inspect и seal в отдельном временном каталоге. Ветвь и request.json до запуска не изменены вне контрольных точек.

- **2026-12-19 09:38 UTC+5** Новая [проверка](gpu-n150/run009/resolve9.py) требует успешного завершения процессов. Вызовов функций API и открытия устройств нет. Последний нативный результат U03 остаётся FAIL.

- **2026-12-19 09:37 UTC+5** На загружаемой C-модели воспроизведены потеря чужой ссылки, декремент без контекста и повторное освобождение. Новый фрагмент прошёл по восемь повторов каждого варианта, включая нормальную инициализацию. Проверка не создаёт графического контекста.

- **2026-12-19 09:36 UTC+5** R9-B03. [Правка](gpu-n150/run009/fini9.py) только частной Mesa начиная с U04. Вход 69b9f21c7a15b003a415e9bc7896ea5c6dfc1a80e8be37da03cba73cf693e29e. Результат 6eac8d904a43538feee444abbeb718bfc9e5c2c1e8a208e08b28d3dc96d1ea80. Проверка GLSL и освобождение на штатном пути сохранены.

- **2026-12-19 09:35 UTC+5** Разобраны [причина сбоя](gpu-n150/docs/RUN009-STACK.md) и [единственное различие заголовка](gpu-n150/docs/RUN009-KERNEL.md). Замена DEFAULT_MAXPID в строке 120 воспроизводит SHA-256 заголовка VM.

- **2026-12-19 09:34 UTC+5** [R9-U03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257) run 50439502257 attempt 1 [job 155632101234](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257/job/155632101234) FAIL на 99395ff2c9d39ddb070b3b8b269330b88a089a3f. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. relocate остановлена на binding replay. В обоих процессах после открытия 14 объектов и поиска 18 символов произошёл SIGABRT в glsl_type_singleton_decref, glsl_types.c:496. Нативный редактор отработал для 25 ELF. [17291701811](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257/artifacts/17291701811) sha256:9ce270b14a9cf9888b98602b3faa2c2ecba0b58b27cc71a2b640660cdca527c4 до 2027-03-19T03:46:32Z. 51/51 проверок хоста. Пакеты до и после совпали. IPS MATCH в госте. Установлен поставщик drmIoctl через LD_DEBUG, но полный цикл загрузки и выгрузки не прошёл.

- **2026-12-19 08:49 UTC+5** E/F. Git blob 9d6bbf525bac1b4b697c2b76eda961bebe07089b sys/param.h одинаков у c893fd03ad и b566148705. Временный комплект для проверки упаковщика прошёл автономное воспроизведение. R9-U03 перешла к шагу запуска VM. Её результат пока неизвестен.

- **2026-12-19 08:46 UTC+5** Подтверждён запрос R9-U03 99395ff2c9d39ddb070b3b8b269330b88a089a3f отдельным коммитом. Проверены HEAD, завершённые предыдущие Actions и job 155632101234, run 50439502257, attempt 1. Ожидается результат.

- **2026-12-19 08:46 UTC+5** Повтор по реальным артефактам U01 FAIL 26/27 и U02 FAIL до гостя. Верификатор U02 допускает только исходное сочетание MISSING_TRIALS, отсутствия результатов гостя, SHA запуска, отказа VM и инспектора. Предварительные тесты 221/221.

- **2026-12-19 08:45 UTC+5** Исправление R9-F02 в ci/launcher9.py с выбором новой ветки в prepare.py. Образ, проверка SHA-256 и старые профили сохранены. Добавлены четыре сценария. Нативный результат ожидается.

- **2026-12-19 08:44 UTC+5** F. [Разбор U02](gpu-n150/docs/RUN009-CI.md). Сверены входы и исходный anyvm 0.7.5. Неизвестно, в какой сетевой операции приостановилась загрузка. Верхнего предела времени на получение файла не было.

- **2026-12-19 08:44 UTC+5** [R9-U02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949) run 50404989949 attempt 1 [job 155516754140](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949/job/155516754140) FAIL на 63b23833d33341a229aef6a84af9c18721b57b37. Шаги с отказом · 5 Build in disposable OpenIndiana amd64 guest / 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. Инфраструктура. В 22:51 UTC последняя запись anyvm при получении вспомогательного файла запуска, затем тайм-аут 290 минут. Контрольные суммы VM и launcher совпадают с U01. Нативных этапов нет. [17289936423](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949/artifacts/17289936423) sha256:2ad653ab2d1df0231320b57d08759a0d567c51fe957a275dbb11b238b9d1bfb0 до 2027-03-18T22:49:54Z. 47/47 проверок хоста, отказ инспектора MISSING_TRIALS подтверждён.

- **2026-12-19 05:06 UTC+5** Первая версия отчёта объединяет проверенные U01 и модели. Успешна пробная сборка HTML со сверкой ссылок на файлы комплекта. Следующая операция — получить окончательный результат U02.

- **2026-12-19 03:54 UTC+5** Обновлена [дорожная карта](gpu-n150/GPU-ROADMAP.md). Подготовлено [предложение RUN010](gpu-n150/docs/GPU-RUN010-PROPOSAL.md) только для рассмотрения. R9-U02 остаётся единственной активной операцией.

- **2026-12-19 03:53 UTC+5** B. На U01 совпали 63 экспорта Xorg и 310 ожидаемых имён libGL из закреплённого дерева. Повтор генератора дал 296 прямых имён и 13 псевдонимов плюс одна отдельная функция GLX. Оставшийся 31 импорт имеет версию системы. Вызовов Xorg нет.

- **2026-12-19 03:50 UTC+5** Подтверждён запрос R9-U02 63b23833d33341a229aef6a84af9c18721b57b37 отдельным коммитом. Проверены HEAD, завершённые предыдущие Actions и job 155516754140, run 50404989949, attempt 1. Ожидается результат.

- **2026-12-19 03:49 UTC+5** Нативный повтор U02 обоснован исправлением R9-F01, двумя новыми правками менеджера BO, инспекцией двоичных ABI, C-обработчиком и измерением разрешения зависимостей после переноса. Успешные профили RUN008 не повторяются.

- **2026-12-19 03:49 UTC+5** R9-F01. [14/14 локально](gpu-n150/evidence/run009/elfedit.log), включая отказ на исходной команде, пути GNU, подмене файла и неполном наборе команд. Достоверность переноса определит нативная проверка.

- **2026-12-19 03:48 UTC+5** Причина R9-F01 подтверждена журналом и манифестами. При U01 исходные и конечные списки пакетов совпали. Зафиксирован результат 26/27 FAIL. Новый запрос пока не отправлен.

- **2026-12-19 03:46 UTC+5** [R9-U01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669) run 50395637669 attempt 1 [job 155484774601](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669/job/155484774601) FAIL на 21a574667f04a34cd86b5167e4a6526dd7d5a678. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. На relocate утилита GNU elfedit не понимает опцию -e illumos, rc=1. Перенос и загрузка не выполнены. [17275080143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669/artifacts/17275080143) sha256:d70c3db8fbee5e60115806962a840e296d58f32b9dba8cc3fe4c3d61483f0473 до 2027-03-18T21:50:15Z. Общий линк завершён. Встроенный ld 5.11-1.1793 отверг -z relro. Сохранены исходный отказ и контрольная проба без этой опции.

- **2026-12-19 03:30 UTC+5** F. До ожидания U01 сохранён повтор проверок с дополнительными пробами ABI Xorg, поставщиков и списка инструментов. Следующий разрешённый шаг — получить результат 50395637669.

- **2026-12-19 03:29 UTC+5** В c8a5e5c1de1ef5e1c38460a51c26005a9c5515b3 сверены 451 файл. 365 совпадают с принятым снимком RUN008, 86 новых или изменённых сверены по содержимому и Git blob из GitHub. Обновлены аппаратный журнал, дефекты и история изменений.

- **2026-12-19 03:28 UTC+5** F. run009/chain9.py, cap9.py, kernel9.py, readiness9.py повторены по доступным входам, результаты совпали побайтно. Проверка публикации идёт через GitHub по SHA и содержимому. Внешний HTTPS Git CLI без доверенного корневого сертификата для этой среды.

- **2026-12-19 03:26 UTC+5** F. Повторно сверены 21 задание и 32 набора артефактов с GitHub. Контрольная ветка macOS по-прежнему на 7d4c5d2e1b0588ace7018ed4cdc55ad550af56f4. [Порядок проверки](gpu-n150/docs/RUN009-CI.md) сохраняет историю FAIL и исходные условия приёмки.

- **2026-12-19 03:25 UTC+5** A. Различены два прохода libva. Для итоговых библиотек добавлен снимок девяти хешей до переноса и проверка NEEDED после установки варианта X11. Локально распознаны четыре зависимости S06 и отказ на смешение LLVM.

- **2026-12-19 03:23 UTC+5** C. [Зафиксированы](gpu-n150/docs/RUN009-STACK.md) пути и ограничения R8-C01, R8-C12, R9-C01 и R9-C02. Отдельно учтены разные потребители HAS_BSD и область действия совместимости syncobj.

- **2026-12-19 03:22 UTC+5** B. Проверены loadmod.c и штатные версии по закрытому архиву от 17 декабря. До U02 включена независимая проверка трёх бинарных записей Xorg. Правила номера X.Org и границы результата описаны в [RUN009-STACK](gpu-n150/docs/RUN009-STACK.md).

- **2026-12-19 03:19 UTC+5** G. В [матрице](gpu-n150/docs/RUN009-READINESS.md) перечислены 14 узлов, ограничения и семь критериев перехода к аппаратному ускорению. Первое подключение BLOCKED.

- **2026-12-19 03:18 UTC+5** G. Добавлено воспроизведение run009/readiness9.py на каталоге evidence распакованного архива. Проверены 75 контрольных определений и отказы на расхождения в имени, значении, размере, кратности и статусе. Восемь байт icl_dsi_init соответствуют принятому объекту с заглушкой.

- **2026-12-19 03:17 UTC+5** F. Выполнены регрессии на синхронизированном 1316364b001274b7e21d058dd763f790bd0f6378. Результаты CI U01 ещё не получены.

- **2026-12-19 03:14 UTC+5** F. Подготовлены упаковка и воспроизведение. Исторический запрос S10 проверяется по точной копии и сверяется с его оригиналом, ветвь RUN009 имеет собственную проверку последнего запроса.

- **2026-12-19 03:13 UTC+5** F. При воспроизведении из чистого индекса совпали деревья всех 18 контрольных точек до этой записи. Файлы прочих направлений не включены, сохраняются идентификаторы неизменённых соседних объектов.

- **2026-12-19 03:10 UTC+5** A–F. Обновлены 6 частей CI и профиль U02 для фактической проверки новых исходников. Только подготовка, без конкурирующего запуска. Изменённый буферный менеджер входит в полную линковку, для неё требуется та же частная Mesa.

- **2026-12-19 03:09 UTC+5** E. Закреплены проверка FMRI без публикации личных данных и карта препятствий. Анализ ограничен данными GPU-проекта, загрузка драйвера запрещена.

- **2026-12-19 03:07 UTC+5** C. Частная адаптация mos_bufmgr.c 65f24e0ad83e6f2a1c17abbc986b287b5cc7b727953b430eeed40cf41d0cc397. Проверка 46D4 не добавляет PCI alias. Вне целевого ID поведение выбора SET_PAT сохраняется.

- **2026-12-19 03:05 UTC+5** C. На d3c30f6d и f65a9df3 обнаружены R9-C01/C02. Изучены обработчик, Rust SizePlan, LinuxKPI put_user и выбор GEN12 для ADL-N. Воспроизведены ложные флаги без ioctl.

- **2026-12-19 03:02 UTC+5** E. run009/kernel9.py повторил два подписанных контрольными суммами входа, переопределил источники символов из дисковых таблиц и сопоставил контрольные CORE и изолированные i915n с объектами R7-R01. Повторить открыто python3 -B gpu-n150/run009/kernel9.py /путь/к/evidence. Дисковые совпадения структуры не дают runtime-допуск.

- **2026-12-19 02:58 UTC+5** D/G. Добавлены display9.py, тесты обратного порядка с тремя клиентскими фазами и тайм-аутом. Результаты и пределы модели задокументированы.

- **2026-12-19 02:57 UTC+5** G. Добавлен жизненный цикл NV12 и P010 в изолированной последовательной модели. Удержание до завершений и инвалидации, отказ повторным событиям и чужим правам. Published HOLD.

- **2026-12-19 02:55 UTC+5** D. Закреплены проверка пар 41/42 и 58, различие DDI/DCS, пустой icl_dsi_init, растры и границы переносимости. Никаких обращений к устройствам.

- **2026-12-19 02:53 UTC+5** D. R9-D01 исправлен тестами без изменения границ компаратора. 6/6 PASS. Реальные тайминги и подсветка остаются UNKNOWN.

- **2026-12-19 02:53 UTC+5** D. Ранее при 41/42 действовал полный запрет интерпретации. Сохранён старый вход, создан отдельный reconcile. R9-D01 в локальном тесте подтверждён для пяти допустимых размеров таблицы при индексе 0. Код сравнения не требует ослабления.

- **2026-12-19 02:50 UTC+5** Подтверждён запрос R9-U01 21a574667f04a34cd86b5167e4a6526dd7d5a678 отдельным коммитом. Проверены HEAD, завершённые предыдущие Actions и job 155484774601, run 50395637669, attempt 1. Ожидается результат.

- **2026-12-19 02:49 UTC+5** F. run009/inspect9.py, replay9.py и новые проверки CI прошли локальный прогон. Выявлен отдельный загружаемый модуль GBM, включён в набор из 25 ELF. Подготовка к U01.

- **2026-12-19 02:47 UTC+5** A/B/C. Создан единый профиль с порядком Mesa → Xorg → libva/GLX → GmmLib → iHD. У R8-S10 фактическая зависимость gl 21.3.9. Проверка 27 этапов на VM впереди.

- **2026-12-19 02:43 UTC+5** A/B/C. Восстановлены точки регистрации GLX и DRI3. Добавлены source9, provider, layout9, check9, load9 и карта XKB. Запуск VM ожидает готовности проверок.

- **2026-12-19 02:39 UTC+5** F · Изменены шесть точек CI, общие проверки RUN008 сохранены. Код B на eb4c88cbade0427a83337c3a136824ae28c08dfa. Сохранена копия запроса S10. Успех на старых тестах не означает готовность нового профиля. Запросов Actions нет.

- **2026-12-19 02:36 UTC+5** B · Проверены 221 записи S06, исходные архивы и шесть участков подтверждения GLX. Включены новые тесты диапазонов и байтовых типов. Ветка macOS только прочитана на 7d4c5d2e1b0588ace7018ed4cdc55ad550af56f4. Следом A–C и F.

- **2026-12-19 02:32 UTC+5** GPU-RUN009 · Зафиксированы решение TL, границы A–G, входные данные и порядок возобновления. Проверены HEAD, 90 коммитов и результаты S06–S10. Не повторять принятые профили по отдельности. Дальше квалифицировать общий профиль.

## История RUN008 · принята только офлайн


**GPU-RUN008 · READY FOR INDEPENDENT TEAM LEAD REVIEW · OFFLINE ONLY**

18.12.2026 · Владелец передал решение Technical Team Lead. [RUN007](gpu-n150/docs/GPU-RUN007-REPORT.md) ACCEPT OFFLINE ONLY на 8208f5ae6d32880d62621fdd1ae0338934e6c03c. Разрешена RUN008 A–G в agent/oi-intel-n150-gpu. P0 — Mesa Iris, Xorg, iHD и MIPI DSI. Одна изолированная сборка за раз. Аппаратные действия, установка, изменение PCI aliases и запрета Gen12, ROTFB №12, AX101, тачпада, USB, macOS и остальных веток запрещены. Published HOLD. RUN009 не разрешена.

**DONE** — [Итог RUN008 A–G](gpu-n150/docs/GPU-RUN008-REPORT.md). S06 A+B PASS 19/19, Mesa Iris и Xorg/Glamor. S10 C PASS 9/9, Intel Media Driver. D и G проверены на стендах. F исправлен, E BLOCKED.

**IN PROGRESS** — Кодирование RUN008 завершено. Независимое ревью TL ожидается. Активных запусков нет. Решение о приёмке не вынесено.

**DEFECTS** — R8-C01 и R8-C12 · ABI обмена и фактическая привязка drmIoctl не проверены. Проба RELRO не прошла. B03/B04 · временные пути и GL 21.3.9 в libva-glx. DSI, возврат, ресурсы и стабильность на Chuwi остаются открыты.

**HYPOTHESES** — Возможны разные пути drmIoctl и GLX. Доступ к видеодвижку, совместимость с активным ядром и точный профиль DSI не подтверждены.

**TEST RESULTS** — [172/172 локально](gpu-n150/evidence/run008/regression-final.log), 51+25+12+27+48+9. Пара F03, перепроверены через GitHub 10 заданий и 12 архивов RUN008. 437 внутренних сумм CI. S10 · [сверка ELF](gpu-n150/evidence/run008/R8-S10-media.json). Устройство NOT TESTED.

**BUILD STATUS** — [R8-S10](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50373607450) / 1 · [job 155406642341](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50373607450/job/155406642341) · dcfc864c980e97526da1818d95fe4140b67201d0 PASS. Последний FAIL S09 50367022061, job 155383708389, a695d2a5c1ce945abb63c2a453c82059f9131447, INSPECT rc=1. [История](gpu-n150/GPU-BUILD-HISTORY.md) и [12 архивов](gpu-n150/evidence/run008/actions.json).

**BLOCKED** — E · В 125 файлах владельца нет трёх нужных FMRI. 23344 на ноутбуке, 23356 в VM. [Один запрос через TL](gpu-n150/docs/RUN008-OWNER-REQUEST.md) только про локальные пакеты и сборку. Аппаратные испытания BLOCKED.

**NEXT STEPS** — Независимая проверка Team Lead и рассмотрение минимального запроса по E. Не запускать RUN009, установку, работу на устройстве или новые сборки без решения TL.

**RECOVERY** — Из корня сверить git fetch origin agent/oi-intel-n150-gpu, git rev-parse HEAD FETCH_HEAD и git diff --exit-code FETCH_HEAD HEAD. Последний запрос dcfc864c980e97526da1818d95fe4140b67201d0. Из распакованного ZIP выполнить python3 -B gpu-n150/run008/verify_delivery.py по [инструкции](gpu-n150/run008/README.md).

**Основа** — 83edc8ebbb1783881f1ff4651e2399f3e93416ca. Последний SHA кода до записи 83edc8ebbb1783881f1ff4651e2399f3e93416ca.

## Журнал RUN008

- **2026-12-19 01:08 UTC+5** RUN008 · Готово к независимому ревью OFFLINE ONLY. Последний код 83edc8ebbb1783881f1ff4651e2399f3e93416ca проверен повторным чтением после краткого HTTP 503. Добавлены матрица A–G, результаты S10, условия остановки и состав комплекта. Ревизия документации фиксируется в манифесте ZIP. RUN009 не запускалась.

- **2026-12-19 01:07 UTC+5** Итоговая регрессия · 172/172 и F03 с контрольным отказом. Все 10 job и 12 артефактов текущей серии повторно совпали с индексом Actions. R8-C12 открыт по журналу символов. Расширен независимый контроль S10 по elfdump и nm, включая 11 отрицательных сценариев. Далее подготовить один ZIP и проверить распакованные файлы.

- **2026-12-19 01:05 UTC+5** S10 · Успех профиля C. Проверены 43+2 суммы, обе внешние SHA-256 и идентичность r8-review.json. Сверены ELF64, EM_AMD64, ET_DYN, SONAME, точка входа libva 1.22, зависимости и BIND_NOW. [Итог](gpu-n150/GPU-BUILD-HISTORY.md). Кода ядра и установочных пакетов не выпускали. Последний код повтора fca6468ba737fce7b54a2bd48296ace0489fc88d.

- **2026-12-19 00:41 UTC+5** A–C · Проверен исходный набор S09 для сверки с S10, два импорта BDF и линковка bdf-link.so. Сводка и реестр отражают различие между клиентами GLX и совместным результатом S06. Дополнительная проверка не меняет входы активной VM. Следующий шаг — принять её реальные журналы.

- **2026-12-19 00:39 UTC+5** R8-S10 · dcfc864c980e97526da1818d95fe4140b67201d0 · run 50373607450, attempt 1, job 155406642341. Предыдущая попытка закрыта, проверены профиль C, SHA запроса, синтаксис Python и Bash. Получить результат без повторного запуска.

- **2026-12-19 00:38 UTC+5** R8-C11 · Условия CMake согласованы в двух списках, -z defs обязателен. Проверка до сборки требует ожидаемые 1543 объекта, 1446 в линковке и отдельный C-объект. Контроли, ограничения и точные источники в [матрице](gpu-n150/docs/RUN008-STACK.md). Нативный результат S10 ещё неизвестен.

- **2026-12-19 00:35 UTC+5** S09 · Завершено. На d175ec94aa7ee96d271214e5046dba9a1f067361 проведены сверка R8-S09, проверка 44 сумм и регистрация R8-C11. Архив evidence 17261001479. Ошибка rc=1, все 17 имён линковщик впервые встретил в codechal_decode_vc1_xe_xpm.cpp.o. Проверить отбор VC-1 и убрать дублирование строгого флага.

- **2026-12-19 00:11 UTC+5** A–C · Последний опубликованный код 4a88c90904c5c8139a0778830c17c954c5c630a6. Проверены семь VM до S08, R8-B04 раскрыт по журналам GLX. Аудит разделяет GL 21.3.9 и 26.2.7. Проверка загрузчика и реального приложения остаётся закрытой. После S09 обновить общую ведомость.

- **2026-12-19 00:09 UTC+5** RUN008 · Пока идёт R8-S09, проверены по журналам R7-R01 позиции обработчика GETPARAM, сопоставлены с семью первыми записями исходника и моделью переноса структуры. Добавлен повтор в verify_delivery.py. 2/2 PASS. Фактический результат через вложенный указатель неизвестен, команд не отправляли. Далее получить итог S09.

- **2026-12-19 00:04 UTC+5** C · Сверены все 1547 выходов графа S08 и состав планируемого .so. Новые проверки непересекающихся групп и четыре отрицательных варианта в test_media_review.py. Сборка S09 единственная активная.

- **2026-12-19 00:02 UTC+5** R8-S09 · a695d2a5c1ce945abb63c2a453c82059f9131447 · run 50367022061, attempt 1, job 155383708389. Проверены профиль C, SHA запроса, синтаксис Python и Bash, предыдущий запуск завершён.

- **2026-12-19 00:02 UTC+5** C · Восстановлены точные отказы S08 и подготовлен SunOS BDF для отдельной линковки с libdrm, без обращения к GPU. [Матрица](gpu-n150/docs/RUN008-STACK.md). R8-S09 остаётся этапом RUN008.

- **2026-12-18 23:59 UTC+5** S08 · Проверен артефакт 17257966231, 44 суммы. R8-C05/C06 PASS. Результат компиляции iHD FAIL на 9 объектах из 1547, линковка не достигнута. -z relro проба не прошла.

- **2026-12-18 23:36 UTC+5** A–G · Полный локальный прогон после D01 на c69e93c4fe9043df377d0492f600b9520c2c37f1. PASS. Состояние запросов совпадает с GitHub. Дождаться R8-S08, run 50361087984. Без новых запросов до получения результата.

- **2026-12-18 23:35 UTC+5** A–G · Обновлены отчёт, реестр, история изменений и дорожная карта. Проверена пробная автономная распаковка с 28 артефактами по S07. Это предварительная проверка, итоговой передачи ещё нет. Сборка S08 активна.

- **2026-12-18 23:34 UTC+5** R8-D01 · Исправлены оба ограничения GDTD в run008/panel.py. На 59b84919ce3d4dfaa7c06548402afd03fc816ce8 восемь ошибок, после правки расхождений нет. Нет изменений таймингов оборудования.

- **2026-12-18 23:33 UTC+5** D · Граничный тест на cfb018afbbf67ae17ee9c4c959aaa413f93a0cd5 выявил R8-D01 на искусственных входах в индексах 0 и 5. Остальные части исходника RUN007 не изменены. S08 идёт отдельно.

- **2026-12-18 23:32 UTC+5** C · Сверены адресные объекты и имена двух отказавших целей, добавлены проверки изменения входов и повтора строк. Для локального повторения python3 -B -m unittest discover -s gpu-n150/run008 -p test_media_review.py -v. S08 в работе.

- **2026-12-18 23:30 UTC+5** R8-S08 · 8abae99f8ec2ead142b636093c5ab936b48acea5 · run 50361087984, attempt 1, job 155363055636. Проверены профиль C, SHA запроса, синтаксис Python и Bash, предыдущий запуск завершён.

- **2026-12-18 23:29 UTC+5** R8-C05/C06 · [План S08](gpu-n150/docs/RUN008-STACK.md), строгие диагностики сохранены. S07 завершена. Отдельная проверка записей ADL-N и пути линковки iHD. Для нового запроса кодом служит эта ревизия.

- **2026-12-18 23:26 UTC+5** S07 FAIL · R8-C04 исправлен. 20 целей, 18 PASS, прошли все прежние отказы S04. Два новых препятствия. Проверены внешний хеш 17255586988 и 42 суммы.

- **2026-12-18 23:25 UTC+5** A–G · Полный локальный прогон на fbde8e5b4998414f7dc6163190981897ddf2d283 с R8-G02. Из корня для каждого run004…run008 выполнить python3 -B -m unittest discover -s gpu-n150/run008 -v с соответствующим каталогом, затем python3 -B gpu-n150/ci/test_ci.py -v. S07 в работе.

- **2026-12-18 23:24 UTC+5** D/G · Дефект 34c010b79a5f10833c58e971fc7038840d80adcb устранён привязкой к устройству, generation и sequence. [Условия](gpu-n150/docs/RUN008-DISPLAY.md). Действующее ядро и Published не менялись.

- **2026-12-18 23:23 UTC+5** D/G · Обнаружен R8-G02 на 8db41f518629c675f951dc4652f257205d72e145. Отдельная репродукция до исправления. В текущей сборке S07 тесты восстановления не запускаются.

- **2026-12-18 23:22 UTC+5** A+B · Повтор 9 RUNPATH, 3 pcfiledir, 4 путей линковки и 5 негативных контролей R8-B03. [Результат](gpu-n150/evidence/run008/R8-S06-paths.json). Сверка C на 5d7b587b517f32932746afa3850da68ef4a8f185. Новых нативных запросов нет.

- **2026-12-18 23:21 UTC+5** C/G · [Маршрут ADL-N](gpu-n150/docs/RUN008-STACK.md), условие GETPARAM HAS_BSD и повтор четырёх модулей декодирования по S04. Тесты очереди из f9bd7238f3ee838027f4568492b535cef5d3eb20. S07 в гостевом шаге.

- **2026-12-18 23:19 UTC+5** R8-S07 · 23721d7fa3fd6b3ed5102740e6b02696d56b42e1 · run 50358992075, attempt 1, job 155355771909. Проверены профиль C, SHA запроса, синтаксис Python и Bash, предыдущий запуск завершён.

- **2026-12-18 23:17 UTC+5** Возобновление с f62145509d524b5494dc4b5e99803262a411c18c по поручению владельца. Подтверждение TL и Actions для S06 совпало. Повтор журналов, доказательства A+B, восстановленные тесты G. OFFLINE ONLY.

- **2026-12-18 22:46 UTC+5** C · R8-C01 · Проверяем декорированное имя функции в объекте без его исполнения. Добавлены отказы при повторе, неверном размере, направлении. История S05 сохранена.

- **2026-12-18 22:44 UTC+5** C · R8-C04 исправлен в сценарии и проверен на локальной модели. Профиль R8-S07 только C. Работа в VM ещё не запускалась для этого исправления.

- **2026-12-18 22:43 UTC+5** RUN008 · R8-S06 · d95fee0c2bb2e9e9d664daeab2b7445d5c9c1e7b · run 50352416630, attempt 1, job 155332887424. Первичная проверка входов начата.

- **2026-12-18 22:42 UTC+5** RUN008 · Перед R8-S06 · Код 26298383693ff08b3ca805c92750d5d00c6b9db3. R8-B02 · S04 получила системные библиотеки 21.3.9 и иной DRI_DRIVER_PATH. Для первой совместной проверки требуется собрать Xorg после Mesa в одном префиксе и сверить линковку. Сценарий b513583abef803589dfacdc67260d4465edb6153. Без C. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 22:42 UTC+5** C · S05 FAIL до компиляции iHD. Сохранены диагностика, SHA-256 и результаты. Ветка B02 не зависит от iHD.

- **2026-12-18 22:36 UTC+5** B/C · Полная ведомость S04 и обоснование изменений в S05. Следующий запрос отложен до завершения 50350638097.

- **2026-12-18 22:35 UTC+5** A+B · Для R8-B02 подготовлены сборка Xorg после Mesa, контроль DRI_DRIVER_PATH, приватных .pc, импорта семи GL/EGL/GLX/GBM/DRM функций и elfdump Gallium. Программа не имеет точки входа и не исполняется.

- **2026-12-18 22:34 UTC+5** B · До исправления R8-B02 сравнение каталогов и версий даёт consistent=false. Проверены три ELF, семь флагов и четыре символа модулей S04.

- **2026-12-18 22:33 UTC+5** RUN008 · R8-S05 · 74f7a730c8c1ec9de52e6c026c3bc51a544abdf8 · run 50350638097, attempt 1, job 155326683666. Первичная проверка входов начата.

- **2026-12-18 22:33 UTC+5** RUN008 · Перед R8-S05 · Код 9dcd8aa5a7b2fd17d539b2f5a3597b890cd1cbb6. Изменены только пользовательская адаптация iHD и выбор затронутых объектов. Без Xorg, Mesa и ядра. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 22:32 UTC+5** C · Проработаны обе реализации GetDisplayInfo и прежние ошибки индексации. Контроль полноты объектов S04 до нативной линковки, без ложного fbdev и без перехода к аппаратной работе.

- **2026-12-18 22:30 UTC+5** B/C · S04 18/19, FAIL iHD. SHA-256 d6540c6ed0a750d6797a4cebb05abdb84496f06e4a4226166a49a09211b8a74c. Первый успешный Xorg. Проверены ведомости S01–S04.

- **2026-12-18 22:07 UTC+5** A–G · Полный регресс после изменений B/C. Числа и статусы S03 зафиксированы в матрице и истории. R8-S04 прошла подготовку.

- **2026-12-18 22:06 UTC+5** A · Повтор статического анализа S03 и проверка состава GL/EGL по elfdump. У iris_dri.so SONAME libdril_dri.so. Факт реальной загрузки и работа GPU не проверены.

- **2026-12-18 22:06 UTC+5** RUN008 · R8-S04 · b049af0dbb224444d1164aaf5f7139e697f3b556 · run 50345446740, attempt 1, job 155308692203. Первичная проверка входов начата.

- **2026-12-18 22:05 UTC+5** RUN008 · Перед R8-S04 · Код ee8b5105a6d723c64c7ae3dd357f5aace72dd3f2. Изменены путь XKB без групповых привилегий и платформенные ветви iHD. Применяется отдельный профиль i915. Без компиляции Mesa и цепочки A. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 22:05 UTC+5** B/C · После S03 подготовлены исправления и проверено строгое ограничение S04 областью BC. Реализация i915 и проверка DRI3, GLAMOR, GBM, GLXEXT, PRESENT обязательны.

- **2026-12-18 22:03 UTC+5** A–C · FAIL S03 при 21 PASS, архив 11c2e46a261e58608c84bd0068fdb9ffeacfb3ba9461136d9fa73f1706cb30b0. Первый нативный успех сборки Iris. Воспроизведены результаты S01–S03.

- **2026-12-18 21:52 UTC+5** A–G · Промежуточный отчёт и метаданные двух завершённых запусков сохранены. Повтор заголовков 0a8ebbe9d8dcdabdc3dfca37cabc74f2a24eef53. Продолжить мониторинг run 50340139070.

- **2026-12-18 21:43 UTC+5** C · Оба теста лексического анализа пройдены, три пары SHA-256 исходных и новых заголовков совпали с нативным журналом media-edits.diff. Описаны ограничения GETPARAM, дополнительного пути Xe KMD и встроенного DRM. Доказательств исполнения нет.

- **2026-12-18 21:43 UTC+5** C · 29 DRM_IOCTL и 21 I915_PARAM в mos_bufmgr.c. Сверены media-driver, gfx-drm и 47 специфичных для i915 определений в illumos-drm. Единственное расхождение GETPARAM. Загрузка и вызовы не выполнялись.

- **2026-12-18 21:40 UTC+5** A–G · Полный регресс 51+25+12+27+21+9. Разграничены выпуск и интерфейс библиотек, список IPS и действительная доступность pkg-config. Подготовка S03 прошла.

- **2026-12-18 21:39 UTC+5** C · Сверены compile и link для всех исходников GmmLib, включая Source/Common/AssertTracer/AssertTracer.cpp. Проверка повторяет S01 и S02 со статусами FAIL. Следующий контроль — R8-S03.

- **2026-12-18 21:37 UTC+5** RUN008 · R8-S03 · 0abaebbe2b6b2078ba6675dd1007ed5249b4b6b6 · run 50340139070, attempt 1, job 155290204344. Первичная проверка входов начата.

- **2026-12-18 21:37 UTC+5** RUN008 · Перед R8-S03 · Код 6c5cfb4be73d229aff942bf60547e5dee8134be0. Все три цепочки останавливались. Проверить исправленные типы RGTC, Meson для libxkbfile, перенос правила Xorg и собственную сборку iHD. Зависимости нужны в чистой VM. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 21:37 UTC+5** A–C · Локальные исправления и тесты. Время отдельной команды компиляции до 4200 с в пределах того же лимита VM, сохранён код ошибки. Три затронутые цепочки остаются неквалифицированными.

- **2026-12-18 21:34 UTC+5** A–C · Получен FAIL R8-S02 после 18/23 PASS. SHA-256 9491bc46fc96690c9bdef6f189834fd1de618febdf07959f6195c91d4ba5ce93. Суммы, статусы и команды сверены. Неизменные списки пакетов, прежнее расхождение ABI.

- **2026-12-18 21:23 UTC+5** A/B/C · Проверка согласованных рецептов LLVM 21, вспомогательных компонентов X11, флагов iHD, доказательств связки. Аудит патчей на 7e1b9294ec824904adec1c921a62cd1e1201d252. Новых действий с оборудованием нет.

- **2026-12-18 21:21 UTC+5** A/B · [10 блоков в 9 патчах R7-F03](gpu-n150/evidence/run008/patches.json). Выбраны уникальные замены трёх участков, шесть патчей вне профиля. [Три теста](gpu-n150/evidence/run008/patch-audit.log) прошли. Проверять каждый новый журнал отдельно.

- **2026-12-18 21:20 UTC+5** D/F/G · Задокументированы границы VBT, критерии отката, интеграция двух последовательных моделей и парный контроль F03. Допуска к оборудованию нет.

- **2026-12-18 21:19 UTC+5** D/G · Откат не признаёт активный буфер освобождённым. При повторном появлении после инвалидации необходим полный новый цикл доказательств. Используется отдельная модель устройства без нулевого пакета.

- **2026-12-18 21:19 UTC+5** D/G · Откат учитывает состояние Present. Полный растр проверен на 2304000 точках. Выявлен отказ инициализации одного нового теста R8-G01.

- **2026-12-18 21:18 UTC+5** F · 805a68652fa5d6c807f0224c90cd42b3452e885f. Добавлены tools/handoff008.py и автономный контроль с сохранением проверок предыдущих выпусков. Синтаксис Python PASS.

- **2026-12-18 21:16 UTC+5** F · Контроль отсутствующего манифеста не допускает traceback. Временная копия принятого F03 проверена обоими входами CI. Защитные проверки сохранены. Далее полное воспроизведение.

- **2026-12-18 21:15 UTC+5** F · После штатного регресса добавлены два пограничных сценария. R8-F01 воспроизведён до исправления. Для ссылки сохранить отказ в запечатывании.

- **2026-12-18 21:15 UTC+5** A–G · Локальный регресс 51+25+12+27+16+7 PASS. Подтверждена неизменность результатов моделей RUN006. Продолжается нативная проверка пользовательских компонентов.

- **2026-12-18 21:14 UTC+5** D · Модель журнала отката, контроль поколения и сохранения рабочего стола. Локальные тесты PASS. Физических действий нет.

- **2026-12-18 21:11 UTC+5** RUN008 E · [Обезличенный результат](gpu-n150/evidence/run008/ips.json) повторной сверки 23344/23356. Исходный архив не опубликован. Диагностика дисплея не запрашивается. S02 прошла шаг 4.

- **2026-12-18 21:10 UTC+5** RUN008 G · Перенос владения моделью импортированного буфера, ожидание завершений render и idle, удержание при ошибке, обязательная инвалидация. Проверка 4/4 PASS. Published не изменён.

- **2026-12-18 21:10 UTC+5** RUN008 · R8-S02 · 27246004b38b7835f6a734f3206df3a920847c5b · run 50334724503, attempt 1, job 155271420025. Первичная проверка входов начата.

- **2026-12-18 21:09 UTC+5** RUN008 · Перед R8-S02 · Код 5dec1868cecda3ddce9beb19da6e98ac91bc1c98. После S01 не выполнена ни одна гостевая проба. Включена регистрация источника и проверка зеркал. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 21:09 UTC+5** RUN008 · После таймаута libdrm добавлена запись фактического URL и хеша архива, включая резервные серверы. Проверены 12 тестов.

- **2026-12-18 21:08 UTC+5** RUN008 · S01 не достигла гостя из-за недоступности dri.freedesktop.org. Отказ сохранён отдельно от TL-GPU-002. Состояние FAIL, артефакт проверен.

- **2026-12-18 21:07 UTC+5** RUN008 D · Переиспользован строгий разбор R7-E01. Добавлены BDB 2 и 43, контроль пути DSI, ориентации, яркости, пауз, конфликтов с 41/42. Согласованность с WhateverXe на синтетике, профиль машины остаётся неподтверждённым.

- **2026-12-18 21:06 UTC+5** RUN008 · R8-S01 · 711aece6018e24ac050b6a2989561310dacf1244 · run 50333997181, attempt 1, job 155268818132. Первичная проверка входов начата.

- **2026-12-18 21:05 UTC+5** RUN008 · Перед R8-S01 · Код 909443692acd44b63a16c4182e7b32e2197ea10d. Нужны новые зависимости LLVM 21 и Xorg, перенос iHD и полная карта линковки GmmLib в чистом префиксе. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 21:05 UTC+5** RUN008 · Добавлены 23 шага с проверкой GmmLib через compile_commands.json и link.txt, пробой UAPI, списками pkg-config до и после сборки и проверками журналов. 11 тестов PASS. Без изменения workflow и действующих драйверов.

- **2026-12-18 21:02 UTC+5** RUN008 · inputs.py и port.py. Точное применение без fuzz, карантин старых правок SIGIO и ввода Xorg. Внешние зависимости только по SHA-256. Убран выбор Linux через CMake в одноразовой копии Intel. Компиляция OI ожидается.

- **2026-12-18 21:01 UTC+5** RUN008 A–C · Проверены Git blob рецептов и хеши 13 входов включая две разные версии SPIRV-Headers. В CMake iHD найдена причина выбора linux/types.h. [Манифест](gpu-n150/run008/deps.json).

- **2026-12-18 20:59 UTC+5** RUN008 F · TL-GPU-002 исправлен. Отдельно проверены повреждённые JSON, дубли, несоответствие источнику, отсутствие VM и компонентов, штатный и неполный реестры. Обновлена фикстура RUN006 без изменения критериев.

- **2026-12-18 20:58 UTC+5** RUN008 F · Воспроизведение TL-GPU-002, ошибочно успешный тест при аварийном завершении инспектора. Протокол с нормализованными путями сохранён.

- **2026-12-18 20:58 UTC+5** RUN008 · Получен допуск TL только на офлайн-работы. HEAD и исторические CI сверены. ZIP RUN007 SHA-256 072836197e2429dafee7ca0cd770a567f74c2fb05b4446aa457ca0e255794c06.

## Принятая история RUN007


**GPU-RUN007 · READY FOR INDEPENDENT TEAM LEAD REVIEW · OFFLINE ONLY**

Ветка `agent/oi-intel-n150-gpu`. 18 декабря 2026 г. владелец передал решение Team Lead — [RUN006](gpu-n150/docs/GPU-RUN006-REPORT.md) ACCEPT OFFLINE QUALIFICATION ONLY на cb7bcc6642fae066e1d86c6b0ec5fc434b0ecfa6. Разрешена RUN007, офлайн A–G с приоритетом E/F, D только архитектура, интеграция Published на HOLD. Одна изолированная сборка за раз. Запрещены аппаратные опыты, установка и загрузка, изменения действующих probe/attach, PCI aliases, Gen12, защит, частот, прошивки, ROTFB №12, AX101, ввода, USB, macOS и других веток. RUN008 требует нового решения.

**DONE** — [Инженерный отчёт A–G](gpu-n150/docs/GPU-RUN007-REPORT.md), [DSI и собственный тест macOS](gpu-n150/docs/RUN007-DSI.md), [ресурсы](gpu-n150/docs/RUN007-RESOURCES.md), [матрица компонентов](gpu-n150/docs/RUN007-STACK.md), [MATE и 8 видеопар](gpu-n150/docs/RUN007-DESKTOP-TESTS.md), [дорожная карта](gpu-n150/GPU-ROADMAP.md). Код и журналы в gpu-n150/run007, ci, tools и evidence/run007. Сохранены принятые результаты.

**IN PROGRESS** — Активных сборок и инженерных работ нет. Остановка для независимого решения Technical Team Lead. RUN008 не начата. Интеграция D на HOLD.

**OPEN DEFECTS** — [Ограничения](gpu-n150/GPU-KNOWN-ISSUES.md) · iHD FAIL linux/types.h и memalign. Mesa FAIL LLVMSPIRVLib. Xorg FAIL font-util. SDK 2.4.109 FAIL. R7-E01 исправлена в 21e02445f94858510fcd0a8b49a73860bf7918fe и подтверждена тестами 5eb75e1ca6d266ab5ac88a8905005b272b18b9a6.

**HYPOTHESES** — Статус MIPI DSI повышен до подтверждённого под macOS на этом экземпляре 13.11.2026. 1920×1200 при 50 Гц, 270° и перезагрузка PASS в macOS. PWM и путь DSI A пока только предположения по коду. В OI не задавать режим по числу из отчёта. ROTFB №12 сохранён.

**TEST RESULTS** — [120/120](gpu-n150/evidence/run007/local-mac.log) · 51 + 25 + 12 + 27 + 5. В том числе 24 синтетических профиля, 606 трасс времени жизни с 20 797 переходами дополнительно. OI · 42/42 R7-R01, hosted 190 Rust. F03 4/4. [Контроль](gpu-n150/evidence/run007/stack-check.json) трёх ELF и 990 строк IPS. Аппаратное ускорение, сон, подсветка, KMS и декодирование на Chuwi под OI NOT TESTED.

**BUILD STATUS** — oi-intel-n150-gpu.yml · [R7-R01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50310419739) PASS 42/42. [R7-F02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50314852176) FAIL до гостя, job 155202162562, шаг 5, KVM при повторе. [R7-F03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50317118203) PASS 4/4, job 155209986042, fda46dd952284d3e5f56b6807f908a1dc29fb848. 5 проб PASS, 3 FAIL, без пересборки KMOD. Везде attempt 1, отмен нет. [Все SHA, шаги, ID, сроки и URL](gpu-n150/evidence/run007/actions.json), [причины и критерии](gpu-n150/GPU-BUILD-HISTORY.md).

**NEXT STEPS** — Независимо проверить комплект. Рассмотреть [один запрос владельцу](gpu-n150/docs/RUN007-OWNER-REQUEST.md) и [предложение RUN008](gpu-n150/docs/GPU-RUN008-PROPOSAL.md). До решения не начинать работу следующего этапа.

**RECOVERY INSTRUCTIONS** — Из корня синхронизированной копии выполнить git fetch origin agent/oi-intel-n150-gpu и сравнить HEAD, FETCH_HEAD и head в GIT-MANIFEST.json поставки. Из корня распакованного ZIP выполнить python3 -B gpu-n150/run007/verify_delivery.py по [инструкции](gpu-n150/run007/README.md). Не запускать повторные Actions. [Правила проекта](gpu-n150/AGENTS.md).

**Проверенная основа** — b56ccf081060410245682abf1b1e5c4d4c3ca361. Последний SHA кода до этой записи 49db35d265554eed8fe67201028579e88b768c0c.

**BLOCKED** — A · Обе базы dirty. Не привязаны три FMRI, runtime ABI UNVERIFIED. B · Открыты происхождение свойств и применимость изменений PCIe. E · профиль VBT, параметры панели и возврат в OI. F · неполный стек. Аппаратные испытания BLOCKED.

## Журнал RUN007

- **2026-12-18 19:54 UTC+5** RUN007 · Полная репетиция поставки на b56ccf081060410245682abf1b1e5c4d4c3ca361 PASS. Проверены 3180 внешних и 2892 внутренних SHA-256, 251 файл Git, 20 артефактов, 120 тестов, 26 ссылок HTML, четыре восстановления точного дерева из патчей. Поставка формируется после этой записи с повтором всех проверок. Ветка macOS осталась на 7d4c5d2e1b0588ace7018ed4cdc55ad550af56f4. Независимая приёмка ожидается.

- **2026-12-18 19:50 UTC+5** RUN007 · Итоговая [матрица F](gpu-n150/docs/RUN007-STACK.md) включает сборки R01 и F03, отказ F02 и список отсутствующих зависимостей. Проверено 269 внутренних ссылок. Сверка и упаковка 49db35d265554eed8fe67201028579e88b768c0c.

- **2026-12-18 19:48 UTC+5** RUN007 · Раздельно перепроверены F03 evidence и outputs, коды и причины отказов, 3 совпадающих хеша с R01, 9 не обнаруженных пакетов рецептов и наблюдаемое расхождение списка GmmLib. AssertTracer.cpp не виден в тексте прогресса CMake. По этому факту нельзя доказать исключение файла.

- **2026-12-18 19:47 UTC+5** RUN007 · Код перекрёстной проверки 5eb75e1ca6d266ab5ac88a8905005b272b18b9a6. В [DSI](gpu-n150/docs/RUN007-DSI.md) разделены аппаратный результат macOS, инвентаризация, ограничения исходников и архитектура будущего OI. Добавлены PWM, возврат, идемпотентность, профиль 2/43 и R7-E01. Оставлена открытой проверка обхода разделов после 53 в исходном порте.

- **2026-12-18 19:45 UTC+5** RUN007 · C++17 и Python согласованы на 24 профилях. Сохранены [18 записей WhateverXe](gpu-n150/evidence/run007/whateverxe.json) с SHA-256 и Git blob. 120/120 локально. Новых нативных сборок для изолированных тестов не требуется.

- **2026-12-18 19:44 UTC+5** RUN007 · R7-E01 · Размер v3 теперь учитывает только группы после version и u32, курсор проходит пять байт отдельно. 11/11 PASS, включая независимый фиксированный вектор, неверные длины и обе позиции 53. Добавлены два неизменённых заголовка только для контрольного разбора.

- **2026-12-18 19:43 UTC+5** RUN007 · R7-E01 FAIL. Сверка kern_dsi_profile.hpp и kern_dsi_sequence.hpp с intel_bios.c в Linux и illumos показала расхождение размера. На 18 байтах данных RUN007 ошибочно отвергает 18 и принимает 23. Это дефект нового локального анализатора и его векторов.

- **2026-12-18 19:42 UTC+5** RUN007 · Дополнение TL. Проверено 7d4c5d2e1b0588ace7018ed4cdc55ad550af56f4 только для чтения. Скорректирован статус MIPI DSI, версии WhateverXe и AppleIntelTGLCompat 0.8.0. Завершена F03, 34+2 контрольные суммы артефактов. Впервые нативно собраны GmmLib и VA X11/GLX. Отказы iHD, Mesa и Xorg сохранены.

- **2026-12-18 19:39 UTC+5** RUN007 · Полный локальный прогон поставки на 5f088a8681b819b846ba98a9f6365444c75fd0aa PASS, включая 16 ссылок HTML, повтор ожидаемых исторических отказов и раздельный учёт R7-F02. Итоговый архив перепроверить с F03.

- **2026-12-18 19:37 UTC+5** RUN007 · Разделены блокировки допуска и отказы инструментов, сохранён отчёт до R7-F02. Для независимого повтора проверяется предварительная упаковка ранее полученных свидетельств.

- **2026-12-18 19:36 UTC+5** RUN007 · R7-F03 · fda46dd952284d3e5f56b6807f908a1dc29fb848 · run 50317118203, attempt 1, job 155209986042. Первичная проверка входов начата.

- **2026-12-18 19:36 UTC+5** RUN007 · Перед R7-F03 · Код dca75cea6ac77cb7526ceb085086f6a2c90e9e1a. После таймаута и отказа KVM в F02 не выполнено ни одной пробы в госте. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 19:36 UTC+5** RUN007 · Для повторной квалификации после сбоя VM разрешён точный идентификатор R7-F03 во всех ветвях F. Без изменений сборочных флагов и критериев, 115/115 локально, bash и Python PASS. Проверено завершение R7-F02.

- **2026-12-18 19:35 UTC+5** RUN007 · R7-F02 FAIL. Таймаут первого старта VM. QEMU при автоматическом повторе сообщил Permission denied для KVM. Данных components.json нет, инспекция также завершилась ошибкой. 15 записей внутреннего реестра проверены. Дополнено ограничение RUNPATH библиотек R7-R01.

- **2026-12-18 19:27 UTC+5** RUN007 · Зафиксированы приоритеты MATE, DSI, яркости, Iris и декодирования в двух приложениях. Обновлены записи об отсутствии аппаратных испытаний. Результат R7-F02 ожидается.

- **2026-12-18 19:26 UTC+5** RUN007 · R7-F02 step 4 PASS. Описаны предупреждения libdrm и неполное совпадение контекста десяти фрагментов патчей Mesa и Xorg. Перед возможной интеграцией потребуется отдельная проверка каждого.

- **2026-12-18 19:24 UTC+5** RUN007 · R7-F02 · 330a1f8a54429b3835009c4ca2cbd562bec82c57 · run 50314852176, attempt 1, job 155202162562. Первичная проверка входов начата.

- **2026-12-18 19:23 UTC+5** RUN007 · Перед R7-F02 · Код 1226ec891f6ba8886a5576d000f37180446ee079. Проверить изменения GmmLib, макросы и зависимости Python в одноразовой VM, без повторного KMOD. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 19:23 UTC+5** RUN007 F · Добавлен отдельный пользовательский цикл без сборки ядра с обязательной проверкой GmmLib, DRM и VA, 4 этапами и отдельным выходным манифестом. 115/115 локально и контроль R7-R01 PASS.

- **2026-12-18 19:21 UTC+5** RUN007 F · Источник отказа R7-R01 в GmmLib локализован. Подготовлено изменение только пользовательской библиотеки и проверены до/после SHA-256 исходных файлов. 3/3 теста преобразования PASS. Версия тега 22.5.5 подтверждена отдельно от API 12.5.0. Нового запуска пока нет.

- **2026-12-18 19:19 UTC+5** RUN007 · Проверка артефактов R7-R01 PASS 378+7 внутренних сумм, 42/42, 190 Rust, неизменные 6+2 ELF. Частные libdrm 2.4.134 и libva 2.22.0 DRM PASS. Сохранены все четыре FAIL и штатный контроль.

- **2026-12-18 19:18 UTC+5** RUN007 · R7-R01 run 50310419739 job 155187008673 success. Запросы завершены. Сохранены [критерии MATE и видео](gpu-n150/docs/RUN007-DESKTOP-TESTS.md), проверка двух интервалов без ложного заключения об ускорении, 112/112 локально.

- **2026-12-18 19:16 UTC+5** RUN007 · Полный локальный набор 108/108 PASS и два дополнительных стенда R6. Сохранены исходные команды и счётчики. Нативный этап завершён, ожидаются окончательные ведомости CI.

- **2026-12-18 19:15 UTC+5** RUN007 B/C/D · Сверены первые маркеры гостя с R6. Сохранены требования к производителю снимка, жизненному циклу групп и условиям решения по HOLD. Активен только job 155187008673.

- **2026-12-18 19:14 UTC+5** RUN007 · R7-R01 · этап OpenIndiana завершён успешно. Включает обязательную сборку libdrm core и libva DRM. Остальные пробы и итог job ожидают проверки. Разработаны проверки состава команд, хешей журналов, ELF и прошлых квалификаций для ZIP.

- **2026-12-18 19:13 UTC+5** RUN007 F · Собрана Linux-библиотека libigdgmm.so.12 по закреплённому списку UMD, GCC 14.2.0. SHA-256 ELF 1f97877cf1f9d5f5f993e152de28b61655298559da162bf44f9144844a7911a4. Полный журнал предназначен для ZIP. Результаты OI и runtime оцениваются отдельно.

- **2026-12-18 19:10 UTC+5** RUN007 E · Сопоставлены выбор платформы, VBT, callbacks, DSI host, получение ответов, DCS и лицензии. Подготовлены границы конфигурации и план безопасного возврата. Аппаратные переходы не разрешены.

- **2026-12-18 19:09 UTC+5** RUN007 E · C-свидетель раскладки собран строго, байты совпали с первым синтетическим слотом. Включён неизменённый MIT-заголовок с лицензией. Обработка длины и типов BDB 52 PASS. R7-R01 включает C и F, разбор VBT проверен только локально.

- **2026-12-18 19:08 UTC+5** RUN007 A/B · В архиве владельца контрольная сумма совпала. Активный корень NR один, 6 пар версий 23344 против 23356. Сравнение двух чистых ревизий OpenIndiana — 12 коммитов и 57 путей, есть различие в pcie.c. Сопоставление IPS с Git и обе локальные правки не доказаны. Один запрос для TL, сбора на ноутбуке нет.

- **2026-12-18 19:03 UTC+5** RUN007 E · Первая реализация инвентаризации, без интерфейса к устройству, передачи команд и изменения входных байтов. Восемь проверок VBT PASS, всего с группой C 13. Подтверждения режима и подсветки нет.

- **2026-12-18 19:02 UTC+5** RUN007 E/F · R7-R01 step 4 PASS, VM в работе. По двум спискам 158/292, по четырём Linux TU 3340 строк, вызовов семейства mipi_dsi 10. Упрощённый заголовок порта содержит одно имя из десяти. Подтверждена связь с ELF display R6-R02, идентификация панели остаётся открытой.

- **2026-12-18 19:00 UTC+5** RUN007 · R7-R01 · 4032c24b5e754de259997806d14fbd3488e177f6 · run 50310419739, attempt 1, job 155187008673. Первичная проверка входов начата.

- **2026-12-18 18:59 UTC+5** RUN007 · Перед R7-R01 · Код bcd4e0dade2eb3cdbce1a56fee5d687c1673bd63. Новые нативные пробы F и групповой жизненный цикл C. Синтаксис проверен. Предыдущий запуск завершён.

- **2026-12-18 18:59 UTC+5** RUN007 C/F · Первая серия модели из пяти тестов PASS. Подготовлены частные сборки с SHA-256 дистрибутивов, проверки ELF, журналы всех проб и сохранены прежние пороги, без установки на систему. До запроса нужно закрепить SHA кода.

- **2026-12-18 18:55 UTC+5** RUN007 E/F · Issue #4 fstanis подтверждает BIOS, 46d4 и DSI-1 на другом экземпляре. Собственный транспорт UNKNOWN. В VM по описи есть Meson 1.7.2 и CMake 4.4.5. stage.py фиксирует 7 деревьев и 3 SHA-256 дистрибутивов, все 7 локальных ревизий, деревьев и имеющиеся pin blob совпали. CI не запущена.

- **2026-12-18 18:53 UTC+5** RUN007 · Разрешение владельца на офлайн-работы получено. Принятый HEAD cb7bcc6642fae066e1d86c6b0ec5fc434b0ecfa6 совпал с GitHub. Задания R6-R01 и R6-R02 success. SHA-256 комплекта RUN006 52d138d35b765677ab09c04b2c8482494f5b3ea68fcc99ae79665dc68ea5e8cf. Новых запросов нет.

## Журнал RUN006

- **2026-12-18 17:28 UTC+5** GPU-RUN006 · Допуск к ревью, не к оборудованию. На 0db0b7f4f4e888813e54e3acf63913a3bdf8ca6b проверены CRC, 2682 внешние и 2456 внутренних сумм, 196 записей Git и 15 артефактов. Из ZIP воспроизведены обе серии, 93 теста, C и два прежних отказа моделей. Применение changes/from-RUN005.patch к bc1c3fec611b16ddc85112aaf8fa864c5ae9788d в отдельном индексе восстановило точное дерево. При упаковке с этой записью выполняется повтор, фактический SHA фиксируется в GIT-MANIFEST.json. На этом этапе остановиться для независимой приёмки.

- **2026-12-18 17:26 UTC+5** Итоговый отчёт и актуальные ограничения подготовлены по проверенным результатам 86e7a972535f8b11c1885576df0c38ec3fafcdfb. R6-R02 провела 40/40 обязательных этапов без изменения исходного отказа пакета libdrm. На аппаратные испытания рекомендации нет. Предстоит повтор проверки всего комплекта из чистого каталога.

- **2026-12-18 17:25 UTC+5** R6-R02 · SHA и CRC оригиналов, 369 + 7 внутренних сумм, 40 этапов с кодом 0. Повторный анализ сохранил шесть контрольных и две экспериментальные ведомости ELF, хеши и релокации. Оба stack.json побайтно одинаковы. В /usr/include/drm отсутствуют drm.h и drm_mode.h. В варианте с закреплёнными заголовками успешно слинкованы drmGetVersion и drmModeGetResources с libdrm.so.2. glXQueryVersion доступен через libGL.so.1. Программы не запускались.

- **2026-12-18 17:25 UTC+5** R6-R02 · 12/12 шагов GitHub, success. [Evidence 17226332201](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171/artifacts/17226332201) e494fd89f15bf64aa65110093c5eed4a0c5d6f0c918c3d4ab45af8432806e671. [Outputs 17226072718](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171/artifacts/17226072718) 6a58d5b382c9dd3fe077ef3334c3774cdba23489889a79f3dd69016aeaee6262. Срок хранения по данным GitHub 2027-03-18T12:05:37Z. Статус job и выдача артефактов подтверждены.

- **2026-12-18 17:19 UTC+5** GitHub подтвердил success шага OpenIndiana VM R6-R02. Обязательный шаг staged-clients находится в успешном сценарии гостя. Требуется сверка кодов, импортов и зависимостей по оригинальным ведомостям. Активны Run 50291659171 и job 155123050490. Ожидать завершения, новых запросов не публиковать.

- **2026-12-18 17:17 UTC+5** R6-R02 · доступный фрагмент job 155123050490 от 17:09:10–17:09:14 UTC+5. Подтверждены 36 064 некорректных входа, 146 464 отказа и 1 464 контрольные трассы на каждый вариант. В C совпали 606 последовательностей, 20 797 шагов и хеш трассы с R6-R01. Последняя доступная строка 17:15:20 относится к компиляции. Результат staged-clients пока не получен. Не дублировать 50291659171.

- **2026-12-18 17:10 UTC+5** Контрольная точка перед ожиданием. В [отчёте](gpu-n150/docs/GPU-RUN006-REPORT.md) зафиксирован итог R6-R01, в [описании](gpu-n150/run006/README.md) разделены версии наборов тестов. Последний код 2ccf33229ef36dc012b2763a49496a72099fc557 · локальная проверка метрик. Условия CI и код клиентов с момента запуска R6-R02 не изменялись. Для восстановления проверить gh run view 50291659171 --repo Cadiocto/WhateverXe-MiniBook-X-N150, job 155123050490. Не запускать повторно.

- **2026-12-18 17:09 UTC+5** F · исправлен отказ 0a23468d3a4eb83f61479005dc76e19d0b3752dc. В видео проверяются три накопленных счётчика. Добавлен явный отказ для двух полей. 12 тестов run006 и 81 прежний тест прошли, а также оба примера JSON через CLI. Утилита не подключается к процессам или устройствам. Вывод помечен synthetic. Ждём 50291659171.

- **2026-12-18 17:08 UTC+5** F · [FAIL в новом тесте](gpu-n150/evidence/run006/metrics-before.log) test_video_denominator. Обработчик видео в run006/metrics.py требовал пару значений как у UI, при том что у него три счётчика total, dropped, corrupt. Исправить схему и проверить положительные и отрицательные случаи. Эти расчёты отдельны от нативной job.

- **2026-12-18 17:07 UTC+5** Пробный комплект на ae5c696e0633fce32584c95a5de1b689bf8a4067 · CRC, 2298 внешних и 2080 внутренних сумм, 13 наборов CI, 89 тестов и повтор C прошли. В [истории](gpu-n150/GPU-BUILD-HISTORY.md) и [матрице F](gpu-n150/docs/RUN006-DESKTOP.md) зафиксированы измерения R6-R01 и различие между клиентами и SDK. В R6-R02 шаг 4 выполнен, началась VM.

- **2026-12-18 17:05 UTC+5** R6-R02 · workflow oi-intel-n150-gpu.yml, branch agent/oi-intel-n150-gpu, 89a0cbeb9205d717f6f5ebef48088cf538bd6792. Run 50291659171 и job 155123050490 зарегистрированы, шаги 1–3 success, выполняется шаг 4. Активна только эта job. До получения артефактов результат проверки клиентов не подтверждён.

- **2026-12-18 17:05 UTC+5** R6-R02 · код 75b54d3caec81bca4721e3b4abfbcbdd3b5a40c7. Нужна нативная проверка изменённого пути включения двух закреплённых заголовков в отдельные клиенты DRM и KMS и прямая проверка GLX через libGL. Повторный запуск исходного запроса не нужен. Единственный существующий workflow проводит проверку в одноразовой VM вместе со всеми обязательными регрессиями, 40 этапов. R6-R01 завершена, результаты и ошибка сохранены.

- **2026-12-18 17:04 UTC+5** Исправлена позиция теста из e48a026e2cf7df30516e4933dd0d07d7c688b1aa. Все 8 тестов RUN006 обнаружены и выполнены. Подтверждена проверка обязательности 40-го шага, сохранена исходная ошибка штатного комплекта. Наличие второго системного заголовка drm_mode.h записывается как наблюдение, его состояние до запуска неизвестно. Для нового варианта обязательны оба хеша в проверенном SDK, три символа и три ожидаемые зависимости.

- **2026-12-18 17:04 UTC+5** WIP · после FAIL штатной пробы R6-R01 реализован отдельный вариант run006/clients.py. В ходе самопроверки обнаружен пропуск одного нового теста · unittest discover нашёл 7 вместо ожидаемых 8, test_new_variant_requires_clients расположен ниже блока запуска unittest.main(). До публикации R6-R02 переместить метод в класс, проверить новый шаг и все предыдущие критерии. Запрос не создавался.

- **2026-12-18 17:02 UTC+5** [R6-R01](gpu-n150/evidence/run006/actions.json) · оба архива совпали по SHA и CRC, 368 + 7 записей. 39/39 этапов, 190 Rust, DDI PASS, отрицательная сигнатура отклонена. Подтверждено совпадение 6 контрольных и 2 экспериментальных ELF с R5-R02. F · FAIL штатного пути libdrm 2.4.109. С -I/usr/include/drm диагностика xf86drm.h:40 fatal error drm.h. Статус инвентаризации CI подтверждает сбор сведений, успешную линковку всех клиентов он не утверждает. Системные файлы оставлены без изменений.

- **2026-12-18 17:01 UTC+5** R6-R01 завершилась успешно, 12/12 шагов GitHub Actions. [Evidence 17222829955](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480/artifacts/17222829955) 7b7d8e2363e53eed8f37044d694b226c547c69d9b66e77815d0420ade7b9de54, [Outputs 17224056974](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480/artifacts/17224056974) d635b73020c9cf744d3a681948498caceb65efa76d6a33b241f9a7a8b10c2c44. Доступны до 2027-03-18T11:37:43Z по данным GitHub. Требуется независимая сверка журналов и выходов.

- **2026-12-18 16:56 UTC+5** WIP · Сохраняю отчёт до продолжения ожидания R6-R01. Предварительный HTML собран в отдельном каталоге, 25 ссылок, локальные цели доступны. Повторить анализ артефактов через run006/review.py после публикации. Последняя проверка Actions · job 155108483265, шаг 6 в работе. Не дублировать запуск.

- **2026-12-18 16:51 UTC+5** GitHub Actions подтвердил success у шага 5 Build in disposable OpenIndiana amd64 guest, job 155108483265. Это отдельный результат VM. Ещё требуется подтвердить завершение workflow, скачать метаданные и повторить анализ. Не создавать новых запросов во время R6-R01.

- **2026-12-18 16:51 UTC+5** Контрольная точка 9f21d249508cbd13daf289e1118eda1bd3ce9d4c. Локально 51 + 25 + 5 + 5 тестов прошли. Синтаксис изменённых Python и bash в порядке. 21 файл сторонних исходников проверен повторно по Git blob и результатам, агрегат диагностики A/E совпал побайтно. Все изменения ограничены областью проекта GPU. Ожидается завершение CI.

- **2026-12-18 16:50 UTC+5** Контракты B/C, требования к IRQ и освобождению, карта ограничений и правила воспроизведения опубликованы. Код упаковки d34b25a067e4bc25da3eab4abd481a6865a5cec7. Запуск R6-R01 единственный. Реальные KMS, вывод и ввод остаются NOT TESTED.

- **2026-12-18 16:47 UTC+5** R6-R01 · фрагмент job 155108483265. 16:41:53–16:41:56 UTC+5 · в OpenIndiana headless/display по 36 064 некорректных пакета, 146 464 отказа, 0 событий, 1 464 контрольных совпадения. C · 606 трасс и 20 797 шагов совпали с Linux вплоть до SHA-256 3731ce31f7d9784946d0629a2d9997ed81468465a88584e957d34070cc275198. К 16:47:22 компиляция продолжается. tools/handoff006.py и run006/verify_delivery.py используют принятый ZIP только для стендов и журналов. Синтаксис проверен, полный повтор ожидает выдачи CI.

- **2026-12-18 16:46 UTC+5** Независимый повтор · run005/replay.py расширен отдельным набором из 39 шагов для R6. Ветка R5 по-прежнему требует ровно 33. run006/review.py сравнивает полный результат с R5-R02, проверяет платформы и типы, различает сведения pkg-config и линковку. Локально python3 -B -m unittest discover -s gpu-n150/run006 -q · 5 PASS, в том числе два новых отрицательных контроля. Ожидается гостевой этап.

- **2026-12-18 16:45 UTC+5** F · [матрица](gpu-n150/docs/RUN006-DESKTOP.md) на основе a3574d7d8bb8086d36887ed38298b743d8a2a5c4. Раздельные критерии GLX/EGL, DRI3, Xorg, Glamor, композиции, видео VLD по профилям и двум клиентам. Метрики и длительность предложены к обсуждению TL, физические строки NOT TESTED.

- **2026-12-18 16:43 UTC+5** F · проверены 21 Git blob и 62 признака в рецептах OI, ядре, libdrm, GmmLib, libva и iHD. [Индекс](gpu-n150/evidence/run006/stack-sources.json) воспроизводится run006/stack_sources.py DIR с закреплёнными исходниками. GmmLib указывает 46 бит, i915n для ADLN имеет DMA 39 и PPGTT 48. Проверки сохраняют раздельные пределы. Важны фильтр WC/UC, когерентность и VP9/AV1 VLD. icl_dsi_init у порта без реализации. Наличие 46D4 у iHD не означает его работоспособность.

- **2026-12-18 16:41 UTC+5** A/E · [анализ](gpu-n150/docs/RUN006-PLATFORM.md) и [агрегат](gpu-n150/evidence/run006/platform.json). Сверены сохранённые архивы по SHA. Все 14 таблиц ACPI целы, совпадения MIPI не доказывают DSI, EDPV не доказывает eDP. Откат и дисплей не проверялись. Обнаружено отличие версий osnet-incorporation. Это ограничивает сравнение. Системы не менялись. В R6-R01 шаг 4 прошёл, VM в работе.

- **2026-12-18 16:38 UTC+5** R6-R01 · workflow oi-intel-n150-gpu.yml, ветка agent/oi-intel-n150-gpu. Запрос eef6c79dcd756949d3f41005b7d8429d92b1b722. Run 50287340480, job 155108483265. Выполняется проверка входов, первые три шага завершены. Выходы ещё не опубликованы.

- **2026-12-18 16:37 UTC+5** Перед сборкой R6-R01. Зафиксирован код 2fb268e88768359b37871064fc7b53c591c01f05 и результаты локальных проверок. Разрешена только одноразовая OpenIndiana VM без регистрации модулей. Контроль R5-R02 завершён. Ожидается 39 шагов, включая прежнюю регрессию. Сохранить SHA запроса, Run и job до ожидания.

- **2026-12-18 16:37 UTC+5** Код C 10c88ff12c0ca357d9ce96d1e856aa04b406a950. A/C/F · в run006/ddi.c и sdk.py добавлены статические проверки девяти сигнатур, трёх свойств и неверного типа, инвентаризация 16 компонентов без запуска линкованных программ. SHA-256 sys/sunddi.h и sys/dditypes.h в c893fd03ad совпадают с SDK R5. В ci сохранены 33 шага R5 и добавлены 6 обязательных проверок. test_ledger.py отвергает пропуск и отказ каждой из 6 и неполный инвентарь. Семь последних запросов Actions завершены.

- **2026-12-18 16:34 UTC+5** C · [Оба прогона](gpu-n150/evidence/run006/lifetime.log) python3 -Bu gpu-n150/run006/lifetime.py с -O2 и --sanitize совпали с safety.py. 606 последовательностей, 20 797 шагов, 7 158 принятий и 13 639 отказов, 9 непустых откатов. Один слот, три сегмента, выдача, ошибки, закрытие до fence, повторы адреса, просроченные операции, карантин. Устройство не использовано.

- **2026-12-18 16:32 UTC+5** B · исправлен конфликт из 46994e7190f1d5eda03f6a248e867a32d6ceb23d переименованием BAD_BATCH. Проверены оба интерфейса и оба режима headless/display. Тот же -Werror, -pedantic. В локальной среде LSan не проверялся из-за ограничения ptrace, в hosted остаётся включён. Подлинность метаданных и срок удержания в ядре UNVERIFIED.

- **2026-12-18 16:32 UTC+5** B · FAIL local gcc 14.2 -Werror. При python3 -Bu gpu-n150/run006/qualify.py PORT старое определение BAD(f,v) из run005/trace.c конфликтует с BAD(x) нового стенда. Устранить совпадение имён только в новом файле и повторить при тех же флагах. CI не запускался.

- **2026-12-18 16:30 UTC+5** GPU-RUN006 · Восстановление. Git HEAD совпал с решением TL. Владелец передал независимые результаты RUN005 · 1889/1889 файлов по SHA, 1705/1705 внутренних сумм, 159/159 записей Git, 11/11 метаданных, 81/81 локальных тестов, 33/33 этапов и 190 Rust по CI, релокации и геометрия подтверждены. Проверены запрос 6c341cd5f433f25efffeefdf2de3dee0220c4b32, job 155078616274, success и доступность двух артефактов. Повтор R5 не требуется. Нативный R6 не запускался.

## Журнал RUN005

- **2026-12-18 16:03 UTC+5** GPU-RUN005 · Подготовка к независимому ревью. На 6f1abd7a8e23707300d3e41740f5db79d791d1b3 проверено 1890 файлов пробного ZIP, 159 записей Git, ведомости и CRC. Полный повтор из распакованного дерева прошёл, включая R5-R02, обе внутренние ссылки на таблицу 183 ID, 51 + 25 + 5 тестов, C и воспроизведение двух исходных отказов модели. Для итогового архива с этой записью выполнить тот же повтор. Точный SHA поставки записывается в GIT-MANIFEST.json. Решение о приёмке остаётся за Team Lead.

- **2026-12-18 16:00 UTC+5** F · локальная сверка run005/relocations.py и [двух ссылок](gpu-n150/evidence/run005/R5-R02-relocations.json) подтверждает ровно одну добавленную R_AMD64_32S из n150_decide к массиву 183 прежних идентификаторов в каждом варианте. Добавлено в verify_delivery.py. [Отчёт RUN005](gpu-n150/docs/GPU-RUN005-REPORT.md), [история сборок](gpu-n150/GPU-BUILD-HISTORY.md), ограничения и инструкции повтора обновлены. Остаётся сверить ZIP.

- **2026-12-18 15:59 UTC+5** F · R5-R02 SUCCESS. Оба ZIP проверены по CRC, SHA, 367 + 7 записям. [Evidence 17219831141](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/artifacts/17219831141) · 75688e771a25f78a6e6dc51a158748fa362da3018b5b08fa5186a5fb1527f7d8. [Outputs 17219636562](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/artifacts/17219636562) · e92059046a930440dc7ac7e6ab06a7cb6cc304ab87c471bbde5bca4f89b4ea06. До 2027-03-18T10:42:43Z. [Индекс](gpu-n150/evidence/run005/actions.json). replay.py PASS, 158/292 объекта в вариантах. Контроль с равным путём побайтово совпал, смена одного пути меняет SHA. Единственная добавленная запись по классу и цели в каждом варианте — R_AMD64_32S к .rodata. Внешних дельт по типу, секции и имени нет.

- **2026-12-18 15:54 UTC+5** F · [job 155078616274](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/job/155078616274) · шаг 5 Build in disposable OpenIndiana amd64 guest SUCCESS. Отказ контрольного ld в R5-R01 не повторился при исправлении ea8bd304f7d38696b726be91f3fed717dce4b527. На момент опроса идёт hosted. Полный PASS до проверки отдельных SHA и описи не присваивается. Продолжать gh run view 50278544129 --repo Cadiocto/WhateverXe-MiniBook-X-N150.

- **2026-12-18 15:54 UTC+5** F · в начальном фрагменте журнала job 155078616274 за 15:46:20–15:46:22 UTC+5 подтверждены 16 тестов модели и 25 RUN005 в гостевой OpenIndiana, включая имитацию сбоя линковки. Повтор B дал по 71404 отказа без событий и 732 совпадения, C дал 4608877 проверок. Последний опрос шага 5 — in progress. Контроль STT_FILE и итоговый статус ещё не подтверждены.

- **2026-12-18 15:46 UTC+5** Пробный ZIP на 5d494da9b01b66959ff19688ec901d3bc12f7224 распакован и проверен, 1511 файлов с исходным отказом R5-R01. Окончательная передача ожидает R5-R02. Обновлены GPU-BUILD-HISTORY, GPU-CHANGELOG, GPU-HARDWARE-TESTS, GPU-KNOWN-ISSUES и промежуточный отчёт. R5-R02 прошёл проверку входов и перешёл к шагу 5. В работе только job 155078616274. Следующая проверка gh run view 50278544129 --repo Cadiocto/WhateverXe-MiniBook-X-N150.

- **2026-12-18 15:42 UTC+5** F · код ea8bd304f7d38696b726be91f3fed717dce4b527, отдельный запрос 6c341cd5f433f25efffeefdf2de3dee0220c4b32. R5-R02 · 50278544129 attempt 1, job 155078616274. Входы проверяются в штатном workflow oi-intel-n150-gpu.yml. Запрос R5-R01 закрыт с ошибкой и не заменён новым результатом.

- **2026-12-18 15:42 UTC+5** F · run005/native.py использует тот же абсолютный путь ld -o только в каталоге продукта dmake в одноразовой VM. Оригинальный inode откладывается и возвращается в finally, проверяется SHA, proto не затрагивается. Отдельный контроль меняет только путь. Сравнение точного SHA ELF и объекта остаётся обязательным. ci/isolated.py отдельно отклоняет незавершённую линковку. Обновлены replay.py и test_native.py. [25/25](gpu-n150/evidence/run005/relink-tests.log), включая имитацию выхода с частичным файлом, и разбор nm по обеим ведомостям R5-R01. Нативный результат ожидается.

- **2026-12-18 15:41 UTC+5** F · R5-R01 FAIL. [Evidence 17219000028](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50275677701/artifacts/17219000028), SHA-256 42a9a2940ed5da7010e437acb45dff86bca0928c56f3f015881938211ce63ec5, до 2027-03-18T10:24:50Z. CRC и 300 сумм PASS. Все 6 контрольных KMOD совпали с R4-R03, hosted 190 и оба санитайзера PASS. В native.py:64 отклонён контрольный ELF headless при одинаковом объекте. Символ FILE #1 содержит путь ld -o. [Диагностика](gpu-n150/evidence/run005/R5-R01-diagnosis.json). Сравнение кандидата не достигнуто. Следствие — нет файла для readelf и отказ seal. Outputs не создан. Полные метаданные сохранены в evidence/run005/actions.json.

- **2026-12-18 15:38 UTC+5** F · в job 155068854155 завершился с ошибкой шаг Build in disposable OpenIndiana amd64 guest. В доступной начальной части журнала подтверждены 4608877 проверок C, 16 + 16 Python, обе трассы headless/display по 71404 отказа без событий. Конец журнала и код отказа пока недоступны. Предупреждение rustup о HOME было и в успешной R4-R03. Не считать его установленной причиной.

- **2026-12-18 15:35 UTC+5** Пробная проверка поставки на b622b4865c8384b35b5346e6467e1955565cd757 с восемью оригинальными архивами A0-R06, A1-R02, N4-R01 и R4-R03. Проверены 1207 файлов, 152 файла Git, 51 + 22 + 5 тестов, оба контроля FAIL на прежних версиях и обе C-конфигурации. Это подготовительный повтор без R5. Ожидание job 155068854155, артефактов R5 при последнем запросе ещё нет.

- **2026-12-18 15:35 UTC+5** Документация · сохранены промежуточный docs/GPU-RUN005-REPORT.md и проект docs/GPU-RUN006-PLAN.md. Разделены отдельный wrapper с NULL и функции с подтверждённым владельцем. Отмечены реальные пределы devmap, когерентности WC/UC и PRIME по f65a9df3. Статус job 155068854155 — guest in progress. Дальше пробный повтор передачи с четырьмя эталонами, затем разбор R5.

- **2026-12-18 15:33 UTC+5** Передача · tools/handoff005.py, run005/verify_delivery.py, [команды](gpu-n150/run005/README.md), уточнена строка регулярного выражения в replay.py. Проверка синтаксиса Python с -Werror пройдена. Подготовлены контроль исходных хешей 4 опорных запусков, Git blob ID и воспроизведение отрицательных контролей в отдельных каталогах. До получения текущих ведомостей полный повтор не оценён.

- **2026-12-18 15:31 UTC+5** F · run005/replay.py сверяет SHA, попытку, все коды шагов и полное множество файлов, сравнивает с R4-R03, проверяет подстановку единственного TU и цели релокаций импорта. test_compare.py — шесть локальных проверок, включая подмены имени при равном числе, класса релокации, CTF и поставщика. [22/22](gpu-n150/evidence/run005/replay-tests.log). Реальные R5 evidence ещё не получены. Сборка 50275677701 одна.

- **2026-12-18 15:29 UTC+5** D · run005/publication.py, evidence/run005/publication.log и docs/RUN005-PUBLISHED.md. 437 состояний для двух поколений, 16 переходов между поколениями, контрольный отказ без второго чтения и при оборачивании уменьшенного счётчика. Шесть порядков двух отзывов, два запоздалых снятия без проверки поколения. published.diff оставлен отдельно. Срок завершения в ядре и фактическая причина R4-R01 не установлены. Сборка R5-R01 продолжается.

- **2026-12-18 15:27 UTC+5** A/E · run005/packages.py и evidence/run005/packages.json сопоставили три манифеста c893fd03ad и 16 путей. unix и gfx_private относятся к system/kernel/platform, который v1 не запрашивал. owner_summary на прежнем приватном входе совпал с опубликованным агрегатом. gate_check PASS. [Границы](gpu-n150/docs/RUN005-PLATFORM.md). Входы R5-R01 приняты, гостевой этап в работе.

- **2026-12-18 15:25 UTC+5** F · R5-R01 · GitHub принял 8c17e13295255ea7e3a317301652c9a35177b587, workflow oi-intel-n150-gpu.yml, запуск 50275677701 attempt 1, job 155068854155. Идёт проверка входов, итог и артефакты ожидаются. Рабочие драйверы и workflow YAML без изменений.

- **2026-12-18 15:24 UTC+5** F · После исправления 3144dbb2561f12e162d456c3e9ace0199279ecce добавлены run005/native.py, compare.py, ci/isolated.py и условие R5 в существующих скриптах CI. Сохранены SDK VM, неизменная сборка и 190 исходных тестов. Релинковка вне proto с побайтовым контролем перед заменой только i915_illumos.o. Флаги GCC, LD, порядок 158/292 объектов сверены с guest.log R4-R03. Требуется равенство внешних контрактов, проверка KFPU и гистограмм типов релокаций. Локально синтаксис Python, bash -n, 5/5 CI PASS, см. evidence/run005/ci.log. Новый запрос пока не опубликован.

- **2026-12-18 15:22 UTC+5** C/C2 · После FAIL b5e027d4d7574bc55bdca654b8b0613773ecca83 в run004/safety.py введено исключительное резервирование PA/IOVA до снятия карты, отмена неиспользованного резерва и карантин при смене перевода. Проверены rollback по фазам, 1–256 сегментов на выбранных размерах, неверный порядок и смена поколения, оба порядка submit/revoke, 60 пар потоков и однократные операции. run005/test_resources.py, журнал resources.log. Оба режима GCC PASS. В ядре изменений нет.

- **2026-12-18 15:22 UTC+5** C · Отрицательный контроль на c0b6704420d96b3b153bc5583889d3f3b94f6e84. python3 -B -m unittest -v test_resources.Resources.test_map_reservation_is_exclusive_until_retired дал rc=1, Refused not raised. Проверка alias действует только внутри одного доказательства и при создании BO. После снятия первой карты возможно повторное применение выданного ранее перекрывающегося свидетельства. [Журнал](gpu-n150/evidence/run005/reservation-before.log). В test_resources.py также подготовлены ещё не проверенные тесты, часть ожидает новые методы модели.

- **2026-12-18 15:20 UTC+5** B · Из f65a9df3079f57a8479cd1d966bcd400e5def710 генерируется отдельный TU (run005/isolate.py, preflight.h, preflight.diff). trace.c проверяет сгенерированный код. В копии KMOD нет поставщика snapshot, при NULL возврат DDI_FAILURE для любого ID. 46D4 только инвентаризация/отказ. Обычная сборка и ASan+UBSan пройдены локально. Первая попытка LSan завершилась ошибкой окружения ptrace, в локальном повторе detect_leaks=0, в hosted нужен полный режим. Git push через CLI без авторизации, публикация через GitHub с проверкой SHA.

- **2026-12-18 15:18 UTC+5** Восстановление · HEAD, решение TL, журналы и Actions проверены. У трёх коммитов RUN005 запросов нет. Последняя R4-R03 success, job 12 шагов, оба артефакта доступны. По поручению владельца в GPU-ROADMAP.md, GPU-KNOWN-ISSUES.md и docs/GPU-RUN005-PLAN.md зафиксированы обязательные 2D/3D, Iris/OpenGL, плавность, поворот, VA-API decode и стабильность. ANV и encode вынесены за основную приёмку. CI не запрошен.

- **2026-12-18 14:36 UTC+5** C2 · После контрольного FAIL 5547d4304b9a037144a5bcec2ff9aaf2ec61330a заменена модель Device в run004/safety.py. Вызывающий процесс, открытый файл и конкретный контекст, отдельные неприсваиваемые по номеру права проверяются до bind и submit. Прямой grant и разрешённый однократный экспорт, отзыв, отложенная очистка при fence. Мигрированы проверки Lifetime в test_safety.py. [Повтор](gpu-n150/evidence/run005/access.log) — 51/51 прежнего набора с адаптацией к API и 8/8 новых тестов test_access. В ядро ничего не включено.

- **2026-12-18 14:33 UTC+5** C2 · На неизменённом safety.py из 34f65383 выполнено python3 -B gpu-n150/run005/before.py . — ожидаемый FAIL, rc=1. После bind в контекст 2 без разрешения submit вернул (1, 2, 1). Причина — в objects отсутствует владелец, submit доверяет записи vmas. [Отрицательный контроль](gpu-n150/evidence/run005/before.log). Это дефект модели. Устройство не использовано.

- **2026-12-18 14:32 UTC+5** Восстановление с 34f65383d784c860b04c389b7b77733ef8946b94. Прочитано TEAM-LEAD-RUN004-REVIEW.md из мастер-архива, сверены 142 суммы, предыдущая передача и документы ветки. Проверены 12 завершённых GPU Actions и последующие коммиты, артефакты R4-R03 актуальны. Принимаю поручение владельца с указанными границами. Изменён GPU-STATE.md.

## Архив RUN004

### Состояние до приёмки RUN004

**GPU-RUN004 · Target Kernel ABI & ADL-N Offline Qualification · 18 декабря 2026 г. · READY FOR INDEPENDENT TEAM LEAD REVIEW**

Ветка [agent/oi-intel-n150-gpu](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/tree/agent/oi-intel-n150-gpu). По заданию Team Lead от владельца 18.12.2026 RUN001 завершена, RUN002 принята, RUN003 принята в пределах нативной сборки, воспроизводимости и статической проверки. RUN004 разрешена в объёме A–E. Только чтение фактов с согласия владельца, изолированные прототипы, тесты, нативная сборка без установки. Не добавлять alias, не менять probe/attach, Gen12, IOMMU, действующие устройства и другие проекты. Никаких загрузок, MMIO и смены дисплея. RUN005 не разрешена.

**DONE** — Офлайн-задачи A–E завершены. [Итоговый отчёт](gpu-n150/docs/GPU-RUN004-REPORT.md) и [сравнение ядра](gpu-n150/docs/RUN004-TARGET-ABI.md) подготовлены к независимому ревью. R4-R03 проверен через verify_run.py и owner_summary.py. Связь со снимком владельца проверена приватно. Контрольные входы RUN003 сохранены.

**IN PROGRESS** — Ожидается решение Team Lead. Активной сборки и аппаратного эксперимента нет. RUN005 не начиналась. Автономный код 6f24c892be278e3bc2baea2f9c837fdda39b3e6f, код CI c4ef295fc937246e9e8f12561841eb3825ec4e2b, неизменённый порт f65a9df3079f57a8479cd1d966bcd400e5def710.

**OPEN DEFECTS** — TARGET RUNTIME ABI UNVERIFIED. Поздний отказ на Gen12 потенциально снимает PCI bus mastering. Нет происхождения dirty и доказательства выбора функций в памяти работающего ядра. Допуск к железу закрыт. [Известные ограничения](gpu-n150/GPU-KNOWN-ISSUES.md).

**HYPOTHESES** — Чистый non-DEBUG воспроизводит профиль экспортов. Для последней .data unix достаточно изменить UTS_VERSION в копии секции №11 VM. Первая .data в данных Chuwi недоступна. Полные SHA всех четырёх поставщиков отличаются. Происхождение dirty и реальное связывание не установлены.

**TEST RESULTS** — R4-R03 и A0-R06 совпадают по 6/6 ELF, 548/548 .o, 33/33 proto. A1 и N4 также 6/6 ELF. [Между SDK](gpu-n150/evidence/run004/compare-R4-R03-N4.json) совпали 2/6 ELF и состав релокаций всех шести. В госте OI и на Linux по 4 608 877 условий C. Hosted 190/190, кандидат отдельно 3 × 2/2. [Локально](gpu-n150/evidence/run004/final-local.log) Python 51/51, CI 5/5, GCC -O2 и UBSan. Ранний сбой LSan в scratch и тайм-аут R4-R01 сохранены. На Chuwi только чтение. В сравнении с N4 совпали 11 179 видимых определений, подтверждены 1 769 статических маршрутов. [Сводка](gpu-n150/evidence/run004/owner-summary.json).

**BUILD STATUS** — Последний успех R4-R03 [50250384606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606) / 1, [job 154984062715](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/job/154984062715), SHA 3e111898bf91b11a50b4f0f804d8e0cd862edf68. Активных запросов нет. Последний отказ R4-R01 [50237934130](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130) / 1, тайм-аут hosted. [Индекс попыток, шагов, SHA-256 и сроков](gpu-n150/evidence/run004/actions.json).

**NEXT STEPS** — Независимое ревью Team Lead по [отчёту](gpu-n150/docs/GPU-RUN004-REPORT.md). Сохранять запрет на установку, alias 46D4, загрузку, attach и доступ к GPU. Нужны происхождение dirty и доказательство восстановления BE до допуска к оборудованию. [RUN005](gpu-n150/docs/GPU-RUN005-PLAN.md) остаётся предложением. Без отдельного решения новых работ не начинать.

**RECOVERY INSTRUCTIONS** — Прочитать [правила](gpu-n150/AGENTS.md). В корне выполнить `git log -8 --oneline` и `git log -1 --format=%H -- gpu-n150/ci/request.json`. Сверить публикацию и [историю Actions](gpu-n150/docs/RUN004-BUILDS.md). В распакованной передаче выполнить `sha256sum --strict -c SHA256SUMS.txt`, затем [офлайн-проверки](gpu-n150/run004/README.md). Для пересоздания ZIP с исходными 11 архивами STAGE-ID.zip и пустым выходным каталогом выполнить из чистого опубликованного дерева `python3 -B gpu-n150/tools/handoff004.py "$CI" "$CI" "$OUT"`. При отсутствии оригиналов использовать распакованные доказательства. Закрытая диагностика не нужна для публичного повтора. Не публиковать её. Контрольные точки активной разработки соблюдать по [протоколу](gpu-n150/AGENTS.md).

## Журнал RUN004

- **2026-12-18 13:29 UTC+5** RUN004 · Завершение A–E в разрешённом объёме. Проверено дерево [af71b6b](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/af71b6b527831269b18e807c52b920ab1255d470) с итоговым отчётом. На распакованном комплекте проверены 1 674 суммы для 1 675 файлов с общей ведомостью, 121 файл Git, 36 документов, локальные цели ссылок, 11 комплектов Actions. Пересчитаны сравнение R4-R03/N4 и приватная сводка, совпадение побайтовое. Проверены отсутствие закрытых входов и хешей идентификаторов, таблицы и текст отчёта. Визуальный контроль содержимого выполнен через MuPDF, локальный Chromium недоступен. Финальная запись меняет только состояние. Точный передаваемый HEAD хранится в GIT-MANIFEST.json, внешняя сумма ZIP указывается при передаче, без циклического включения хеша. Запрос CI сохранён, повторов и отмен после R4-R03 не было. Ожидается независимое решение TL.

- **2026-12-18 13:27 UTC+5** RUN004 · [Итоговый отчёт](gpu-n150/docs/GPU-RUN004-REPORT.md) и [прямое сравнение R4-R03 с N4](gpu-n150/evidence/run004/compare-R4-R03-N4.json) добавлены после 5e2561d7b15d79ee3a800f0f772a3ab728ecfea0. Два разных SDK дают 548/548 одинаковых .o и 2/6 одинаковых ELF. У остальных четырёх среди хешированных секций различаются только .rela.*. Совпадает состав записей, отличается порядок. Все ссылки сборок, SHA и сроки сверены с индексом, числа и различия в таблице 6 модулей проверены по исходным JSON. Команды повтора в run004/README.md. Остаётся проверить передачу из опубликованного дерева.

- **2026-12-18 13:24 UTC+5** RUN004 · [Сравнение ядра](gpu-n150/docs/RUN004-TARGET-ABI.md) завершено. Проверены все числа таблицы CTF и SHA трёх вариантов UTS_VERSION против исходных ведомостей. Разделены прямое сравнение 20/21, достаточное изменение в копии VM и ограничения N4. Сохранены 95 открытых условий v1 для DEBUG. В GPU-KNOWN-ISSUES, GPU-HARDWARE-TESTS, GPU-CHANGELOG и архиве плана разделены результаты модели и снимка. Предыдущая публикация ff4a4b7b5d9377e0fd554412d8ec2640c7a5d3d9 подтверждена fetch и проверкой дерева.

- **2026-12-18 13:23 UTC+5** RUN004 · Пробная распаковка cc10e12845daedc1c99b61c4a48abcda1187c9f0 прошла. 1 674 файла, 120 файлов Git, 36 документов. Сверены 1 537 записей сумм в 11 архивах, 30 инвентарей и 3 отчёта успешных запусков RUN004. Выполнены 51 + 5 локальных тестов и оба запуска C. Это проверка сборщика до финальных правок отчёта. Обновлены [журнал](gpu-n150/docs/RUN004-BUILDS.md), [история](gpu-n150/GPU-BUILD-HISTORY.md) и [замер Published](gpu-n150/docs/RUN004-WITHDRAW.md). Доступ к устройству исключён.

- **2026-12-18 13:22 UTC+5** RUN004 · Автономные проверки и упаковщик опубликованы на 6f24c892be278e3bc2baea2f9c837fdda39b3e6f. Совпали SHA репозитория и дерево. Новых запусков нет. Команды повтора и перечень архивов закреплены. Переход к проверке содержимого ZIP.

- **2026-12-18 13:21 UTC+5** RUN004 · Локальная сверка выдачи после bef00b6dda3ada080d21c3bee0339d57067203dd. Прежняя повторная проверка unix контролировала число полей. Теперь verify_run.py дополнительно сравнивает каждое смещение и размер с эталоном A1 и parent-aware ctfdump. В test_replay.py отвергнуты подмена типа, размера и смещения при том же количестве. Обновлены run004/README.md и tools/handoff004.py, добавлена сверка полноты ведомостей и шести JSON с inspection.json. [Локально](gpu-n150/evidence/run004/final-local.log) PASS 51/51, CI 5/5, GCC -O2 и UBSan. R4-R01 отвергнут по status, R4-R02, R4-R03, N4-R01 и приватная сводка воспроизведены без изменений. Упаковка этого дерева ещё не проверена. Код CI, модули и запрос не менялись.

- **2026-12-18 13:18 UTC+5** RUN004 · A и E · Проверены публикация 185cfd875c262aff239747a646d832f242ab8e5d, дерево и отсутствие CI на обновлении статуса. Для записи применяется GitHub API с проверкой родителя и дерева, без force. Обычный git push не прошёл авторизацию. В evidence/run004 добавлены [R4-R03](gpu-n150/evidence/run004/R4-R03.json), drain.log прогона, [проба версии](gpu-n150/evidence/run004/version-proof.json), [CTF unix](gpu-n150/evidence/run004/padded-unix.json). Пересчитаны baseline, N4, compare-A1-N4, release-delta и spec-types без расхождений. Обновлён [owner-summary](gpu-n150/evidence/run004/owner-summary.json). abi.py compare с DEBUG возвращает ожидаемые 2, открыто 95/2070. Подтверждена только целевая проба UTS_VERSION, исходная и контрольная отвергнуты. Все пять структур и 414 смещений unix в VM повторно сопоставлены с ctfdump и A1. Прямого разбора unix на Chuwi нет. Проверка загрузки исключена.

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


## R12-REPLAY attempt 5 · authoritative completion record · 21.12.2026

- Run 50736390079 / attempt 1 / job 156561489927; request/source SHA 85f6f3426f838a88b80304356c55848e7bdf24e5. Current remote branch HEAD at continuation is independently confirmed as abd8a40880f0f3fda0e561c6467743a2fa16cb72; do not conflate these SHAs.
- Run completed FAILURE at 2026-12-21T05:53:26Z. Evidence artifact 17411153779 (57,971 bytes), SHA-256 3e36a25096f5d1f54cefc56c4910360a006452c033ca7af4b778d81a9860d276; CRC PASS; internal SHA-256 manifest 35/35.
- OpenIndiana Hipster 2026.10 amd64 guest booted under QEMU TCG, kernel illumos-b566148705. Tool inventory confirms `developer/gcc-14` 14.3.0 and executable `/usr/gcc/14/bin/gcc`.
- Preflight 21/21 PASS. RUN004 51/51; RUN005 25/25; CI 9/9; RUN006 12/12; RUN007 27/27; RUN008 48/48; RUN009 70/70 (242 previous tests) PASS. RUN010: 52 tests ran, one `setUpClass (test_tables10.Tables)` ERROR; five Tables methods did not execute. Traceback points to `gpu-n150/run010/test_tables10.py:21`, `sp.run(['cc', ...])`; `FileNotFoundError: [Errno 2] No such file or directory: 'cc'`. Thus legacy 299 and aggregate 374 are NOT PASS.
- RUN011 75/75; RUN012 26/26; Actions contracts 10/10; replay request contracts 7/7; TL003/004 PASS. TL005/006 baseline 103 reproduces 18+17 deviations; fixed 103 has 0 deviations on two byte-identical runs SHA-256 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4.
- Active GPU Actions jobs: 0, independently queried on workflow 458385809. No driver build/load, runtime ABI qualification, Intel passthrough or hardware tests. `verify12-full=BLOCKED`; `link12-full-cli=BLOCKED`.
- Immediate correction: mirror `GCC14 = os.environ.get('GPU_GCC14', '/usr/gcc/14/bin/gcc')` from `gpu-n150/ci/test_ci.py` in the RUN010 table fixture. Preserve `-Werror -Wall -O1 -fno-pic -fno-pie -m64 -x c -c`, every original C fixture row and assertion. Target next guest run: GCC14 --version; Tables 5/5; full RUN010 57/57; all regression wrapper reports `previous 242 new 57 skipped 0`.


## RUN010 compiler resolver correction · WIP checkpoint · 21.12.2026

- Source fix commit: 4a1a92b34c159a86ca9fd0db323c9facf2190073, message `WIP GPU-RUN012 · use pinned GCC14 for RUN010 table fixture [skip ci]`. Published by fast-forward from the confirmed previous HEAD abd8a40880f0f3fda0e561c6467743a2fa16cb72.
- `gpu-n150/run010/test_tables10.py` now selects the same established `GCC14 = os.environ.get('GPU_GCC14', '/usr/gcc/14/bin/gcc')` as `gpu-n150/ci/test_ci.py`; exact compile arguments remain `-Werror -Wall -O1 -fno-pic -fno-pie -m64 -x c -c`. The table fixture, rows, flags, function stubs, references, assertions, sizes, offsets and five test methods were not edited.
- `gpu-n150/ci/qualify_run012.py` now records GCC14 --version, requires version 14.3.0, runs the exact standalone Tables unittest and checks five tests before the complete `regression10.py` replay. A literal version-string check avoids regex-escaping ambiguity. These target checks are not yet executed in OpenIndiana; they will run in the next approved single replay.
- No production code, ABI, model, PCI alias, firmware, driver build/load or hardware path changed. request.json remains unchanged in WIP commits. Next gate: recheck active GPU jobs = 0, publish one exact R12-REPLAY attempt 6 request, then require Tables 5/5, full RUN010 57/57, 299/299 and 374/374 only from actual guest evidence.


## R12-REPLAY attempt 6 · request staged · 21.12.2026

The prior sequential R12-REPLAY attempt 5 is complete (FAILURE). Its precise RUN010 compiler-resolution failure is fixed in source commit 4a1a92b34c159a86ca9fd0db323c9facf2190073. The next request retains stage `R12-REPLAY` and scope `REPLAY`, now explicitly asks the guest qualifier to prove GCC14 14.3.0 and Tables 5/5 before running the full legacy suite. The request commit is the only intentional trigger for one new Actions job. It is not a test result; do not mark any new suite PASS until the attempt's original artifact and logs are inspected. Keep TCG-only, 1800-second timeout, OFFLINE ONLY, no driver build/load or hardware.

## R12-REPLAY attempt 6 · active checkpoint at 07:08 UTC · superseded by completion 07:27 UTC

- Request/source SHA: 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6. The request keeps the exact stage `R12-REPLAY` and scope `REPLAY`.
- At the 07:08 UTC checkpoint, run 50748654368 / attempt 1 / job 156600232392 had completed checkout and host preflight and was executing the disposable OpenIndiana guest. This was an intermediate checkpoint only; subsequent authoritative Actions result completed SUCCESS at 07:27:04Z. See the attempt-6 completion record below. No active GPU job remains.


## Immutable K02/J02 evidence reacquired · 21.12.2026

- K02: original GitHub Actions artifact ID 17350637484; staged as `R12-K02-evidence-original.zip`; exact size 3129012 bytes; SHA-256 `3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c`; ZIP CRC PASS; 550 members.
- J02: original GitHub Actions artifact ID 17354691728; staged as `R12-J02-evidence-original.zip`; exact size 937967 bytes; SHA-256 `4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce`; ZIP CRC PASS; 146 members.
- Both downloads came directly from their original artifact IDs, not copied/repacked/substitute data, and match the strict source identities in `gpu-n150/run012/actions12.py`.
- Input-recovery subtask PASS. Full-checkout `link12.py` CLI remains NOT YET QUALIFIED until run against the exact project-relative source/evidence tree. Prior pure-helper output match remains narrow replay only. Keep RELRO FAIL.
- Full `verify12.py` remains BLOCKED: exact 390,537,260-byte `GPU-RUN011-TEAM-LEAD.zip` with expected SHA-256 `6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024`, plus historical `SHA256SUMS.txt`, `history/RUN011-manifest.json`, `changes/from-RUN011.patch`, root evidence/profiles/chuwi inputs remain unavailable. No synthetic data or manifest.


## R12-REPLAY attempt 6 · completed SUCCESS · 21.12.2026

- Run 50748654368 / attempt 1 / job 156600232392 (`native`), source/request SHA `683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6`; branch `agent/oi-intel-n150-gpu`. [GitHub Actions](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50748654368). Completed SUCCESS; no active GPU jobs at verification.
- Evidence artifact 17415209698, 73,450 bytes, SHA-256 `c14a7c3d9f76937558dced171c6a032acbafa137819506a441b4552b543643f6`; ZIP CRC PASS; internal SHA256SUMS 37/37. Outputs artifact 17416217252, 1,050 bytes, SHA-256 `8a1ad3f7dda49673a9594c653c199b804dca8b5684f697e309e8ff8d7e8cba95`; ZIP CRC PASS; internal entries 2/2. Current branch HEAD remains the later documentation/source state `bd676ef7fc2bf850bba312c7c3b9ccebdf8583f7`; do not conflate it with attempt source/request SHA.
- Attempt-6 evidence independently rechecked from owner handoff: outer handoff 3,628,391 bytes SHA-256 `32a19e1e30a6c8eb249a62703e5ed1824e88b29d69b3ab287e917f10190991db`, CRC PASS, 17/17 root manifest; attempt-6 evidence exact SHA above, CRC PASS, 37/37 internal files; output ZIP exact SHA above, CRC PASS, 2/2.
- Guest: OpenIndiana Hipster 2026.10 amd64, AnyVM v0.7.5, QEMU TCG, 1800s timeout. GCC 14.3.0 PASS. RUN010 Tables targeted 5/5. RUN004 51/51; RUN005 25/25; CI 9/9; RUN006 12/12; RUN007 27/27; RUN008 48/48; RUN009 70/70; RUN010 57/57. Legacy wrapper 299/299 PASS and exact summary `previous 242 new 57 skipped 0`. RUN011 75/75; RUN012 26/26; Actions contracts 10/10; replay-request contracts 7/7; TL003/004 PASS. TL005/006 baseline 103 cases reproduces expected 18+17 deviations; fixed 103 cases zero deviations; two fixed runs byte-identical with SHA-256 `130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4f`. Result JSON `overall=PASS`, `failures=[]`.
- This is regression replay PASS only. `link12-full-cli=BLOCKED` in this exact attempt because K02/J02 archives were not staged in its guest transfer; archives were recovered later. `verify12-full=BLOCKED`. Runtime ABI UNVERIFIED, private type layout UNVERIFIED; kernel NOT REBUILT; driver load and hardware NOT TESTED; Published HOLD.
- Exact K02/J02 input archives were recovered from original Actions artifact IDs after attempt 6: K02 ID 17350637484, 3,129,012 bytes, SHA-256 `3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c`, CRC PASS, 549/549 internal hashes; J02 ID 17354691728, 937,967 bytes, SHA-256 `4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce`, CRC PASS, 145/145 internal hashes. Full-checkout CLI is the next qualification task; the older narrow helper replay is not elevated to full CLI PASS.
- Next: execute the exact full-checkout `link12.py` CLI and byte-compare with committed `link-J02.json`; then investigate the `drm_core` caller mapping gap. Full verify12 stays blocked by the exact missing RUN011 owner package/history. No new regression replay, driver build/load, or hardware test is authorized/needed.


## Post-replay continuation · link12 CLI and ABI source-coverage audit · 21.12.2026

- Current repository HEAD before this checkpoint: cc6d827c15642077abb30f73f6e714bb4ae48b36, 45 ahead / 0 behind of base. Last GPU Actions remains attempt6 run 50748654368 / job 156600232392, completed SUCCESS; active GPU jobs: 0. No new regression run was launched.
- Original K02/J02 evidence inputs: K02 artifact 17350637484, 3,129,012 bytes, SHA-256 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c, CRC PASS, 549 internal entries; J02 artifact 17354691728, 937,967 bytes, SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce, CRC PASS, 145 internal entries. Inputs are available and integrity PASS.
- Full current-source link12.py CLI has NOT BEEN EXECUTED. The execution container has no project checkout or .git; direct git ls-remote failed because github.com cannot be resolved from this runtime. The GitHub content connector returns text files only, not a byte-complete tree/archive. The current authorized path set does not include .github/workflows/**; the existing workflow has no R12-LINK12 stage and only contents:read. Attempt6 is not retroactively changed. The previous narrow helper replay remains PARTIAL only. See gpu-n150/docs/RUN012-LINK12-CLI-BLOCKER.md.
- ABI audit: pinned source commit f65a9df3079f57a8479cd1d966bcd400e5def710, tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21. units12.json blob 2b89be785ec802f2ef7d266d6ec89493d7e6c359 has only one drm_core C translation unit, drm_facade_ctf.c. K02 consumers.json (verified original archive) has 187 symbols / 202 declaration records for drm_core/drm_facade_ctf, zero sites and zero undefined. Pinned source blob 047a1b1ad8b6cc09c75098848c155bd9e4ac4bcf documents this as a CTF shadow for the otherwise Rust drm_core, defining no executable code/data used by the module. The current parser processes only selected GCC C TU records and ELF RELA callsites, not Rust objects. Thus zero mapped sites is a proven source-selection / method-coverage gap, not proof of no drm_core callers. Prior 94 names / 2,613 sites are the old module baseline, not a replay against current Rust callers. runtime ABI and private layouts remain UNVERIFIED.
- Full verify12.py remains BLOCKED on the exact missing RUN011 Team Lead package and root history/evidence inputs. RELRO FAIL retained. Kernel NOT REBUILT; no driver load; hardware NOT TESTED; Published HOLD.


- 2026-12-21 · Final documentation/readback checkpoint: the branch was confirmed at c83709ac1b707dd2b56616b7d87f83f375a761ef (47 ahead / 0 behind), with zero active GPU jobs. Full-checkout link12 CLI remains BLOCKED / NOT EXECUTED; original input archive verification PASS. drm_core zero caller result is classified as a C-only source-coverage gap; ABI review REQUIRED, runtime ABI UNVERIFIED. Full verify12 remains BLOCKED. No new Actions job, no driver/kernel build/load and no hardware action.


- 2026-12-21 · Final Team Lead handoff prepared and validated locally: GPU-RUN012-POST-REPLAY-TEAM-LEAD.zip, 3,715,301 bytes, SHA-256 13150e7e63b72c33e7a40c05495403ef790c36cb39b25eb6225ab9fb5a02e43f; ZIP CRC PASS; clean extraction SHA256SUMS 57/57 PASS. Contains original attempt5/6 evidence, outputs, K02/J02 artifacts and the post-replay status/ABI/CLI blocker reports. The handoff is an evidence/report package, not a byte-complete source checkout.


## GPU-RUN012 forensic continuation · 21.12.2026 · parent 7c105285

- Remote branch before this checkpoint: agent/oi-intel-n150-gpu = 7c105285ea1e6939d083ee3bbc6ebaa0ef37ea88; base 8178587721ae28c2f9e8966d971057dc9203ca11; 49 ahead / 0 behind. Base-to-parent diff has 41 changed paths, all within GPU-STATE.md or gpu-n150/**. This is documentation-only, fast-forward; no workflow, request, production or hardware path changed.
- Latest GPU Actions remains run 50748654368 / attempt 1 / job 156600232392 / SUCCESS, source/request SHA 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6. Latest active GPU job query: 0. No regression rerun.
- Attempt 6 remains accepted regression replay PASS only. Evidence artifact 17415209698, 73,450 bytes, SHA-256 c14a7c3d9f76937558dced171c6a032acbafa137819506a441b4552b543643f6, CRC PASS, 37/37. Outputs artifact 17416217252, 1,050 bytes, SHA-256 8a1ad3f7dda49673a9594c653c199b804dca8b5684f697e309e8ff8d7e8cba95, CRC PASS, 2/2.
- Actual available handoff package: GPU-RUN012-POST-REPLAY-TEAM-LEAD.zip, 3,715,318 bytes, SHA-256 0aa80319bebf279062663c92c6746a58432b49ccf8ffd443327e864907412e14, 63 ZIP entries, CRC PASS; clean extraction verified root SHA256 manifest 57/57. The different historical digest 13150e7e63b72c33e7a40c05495403ef790c36cb39b25eb6225ab9fb5a02e43f (3,715,301 bytes) is recorded in prior committed docs but that exact ZIP is unavailable in the current runtime; it is not conflated with or re-verified as the 0aa803 archive.
- GitHub REST resolved exact current commit and complete non-truncated recursive tree 2611afdd07f149690ccf0466021f957e43bb098c (1,378 entries). Blob contents for the 16-file Python import closure and six JSON/data dependencies were readable by exact blob SHA. However, this runtime has no local .git checkout and no supported connector path to materialize returned text blobs into a local source tree; local Git transport and raw-host DNS fail. No exact local source snapshot was fabricated. The full link12.py CLI was not executed; no CLI exit code/stdout/stderr/byte comparison exists. C12 remains BLOCKED / NOT EXECUTED.
- Rust source audit against illumos-drm f65a9df3079f57a8479cd1d966bcd400e5def710 / tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21 confirms source-level facade declaration/definition name-set equality: 143 declared C ABI symbols and 143 Rust no_mangle definitions, with no missing/extra names. This is source inventory only. No drm_module.a, Rust relocatable object, final drm_core ELF, map/link output or source-mapped relocation inventory was recovered from the reviewed artifacts. Runtime ABI and private layout remain UNVERIFIED; abi_review REQUIRED.
- Actions artifact search: 492 records enumerated at metadata level (92 gpu-*). Relevant inspected archives include K02/J02, R11-N01 evidence, R11-N02 evidence and R11-N02 outputs. Those inspected contents did not provide the required Rust staticlib/object/final module. This is a bounded search result, not a claim that every unrelated artifact binary was downloaded and inspected.
- Full verify12.py remains BLOCKED on the exact original RUN011 owner archive and root history/evidence inputs identified in RUN012-VERIFY12-BLOCKER.md. RELRO remains FAIL. No kernel/component build, module load, hardware test or passthrough. Published HOLD; RUN013 prohibited; physical CHUWI OFFLINE ONLY.


## Final Team Lead package · 21.12.2026 · verified after clean extraction

- Archive: GPU-RUN012-REMAINING-QUALIFICATION-TEAM-LEAD.zip
- Exact size: 3,725,413 bytes
- SHA-256: 29740aacf869dc6a859759ac3fc5647e69c885b1c3700658f230f9f4a6c30da8
- ZIP: 61 file entries; CRC PASS
- Clean extraction: PASS; root SHA256SUMS 60/60 PASS
- Contents preserve original K02/J02, attempt-5/6 evidence and outputs byte-for-byte; includes the new remaining-qualification addendum, Rust ABI forensic report and exact link12 source-closure inventory.
- This is a Team Lead evidence/report handoff, not a byte-complete Git source checkout and not full RUN012 acceptance.


## GPU-RUN012 CONTINUATION · 2026-12-21 · C12/C15/C07-C08/C13 EVIDENCE PASS

This continuation supersedes only the earlier statement that the full link12 CLI had not yet been invoked. Historical records and the Published HOLD are preserved.

- Remote branch baseline rechecked: `agent/oi-intel-n150-gpu`, HEAD `e26fd0e6e7d96b82b9e7d2fd641d4816a20a430e`, tree `b25fbf313033020893caf1cbbbc898ec27ebc700`. No local Git worktree was present. GitHub was reachable through the connected GitHub interface; direct container DNS to GitHub was unavailable.
- Active GPU Actions jobs: 0. No new Actions job was started. `gpu-n150/ci/request.json` remains blob `e7178cc6425da1f333ecab381a3562a550268ef4`.
- K02 and J02 original immutable evidence ZIPs were rechecked: CRC PASS, duplicate/path-traversal guards PASS, manifests K02 549/549 and J02 145/145.
- C12: the full `link12.py` command was invoked using the exact current-HEAD 16-file Python import closure. All 16 files matched Git blob IDs and passed Python 3.13.5 `py_compile`. The real CLI exited 1 during import because exact data dependency `gpu-n150/evidence/run011/owner.json` was not locally materialized. Four further exact data dependencies were resolved by path/blob/size. Output generation and byte comparison were not reached. Status remains BLOCKED, now with an executed reproducer and exact missing-input inventory.
- C15: pinned upstream source-level matrix now records 142 C prototypes, 142 Rust bindings and 142 Rust `no_mangle` definitions; 142/142 function names and argument counts align. Exact DDI alias expansion, private layout, object relocation and runtime ABI remain unresolved. `drm_debug` representation/access is explicitly flagged for review.
- C07/C08: current conversation/Library and Actions artifact metadata search did not find the exact original 390,537,260-byte RUN011 owner package. No substitute was created and `verify12.py` was not run.
- C13: existing RELRO evidence remains FAIL. `-z now` sets BIND_NOW but no PT_GNU_RELRO; `-z relro` is rejected by the observed OpenIndiana linker.
- No kernel, driver, Rust archive, module, final ELF, VM or hardware build/test was run. Physical CHUWI remains OFFLINE. Attempt 6 and all prohibited regression suites were not repeated.
- Actual production implementation source is pinned in external `isoriano1968/illumos-drm`; root `WhateverXe/**` is the separate macOS component. No production source changes were made. Current write authorization is limited to this repository's `GPU-STATE.md` and `gpu-n150/**`.

Detailed evidence is stored under `gpu-n150/evidence/run012/`; open findings are tracked in `gpu-n150/evidence/run012/source-defect-backlog.json`. Full RUN012 remains NOT ACCEPTED; Published HOLD unchanged.


 
## 2026-12-21 · C08 DERIVED input staging · WIP
- Verified remote branch `agent/oi-intel-n150-gpu` at `28164127310aff19ce4a006403b82c2bedf2bb59`; active GPU Actions jobs = 0.
- Correction evidence upload SHA-256 `9d488d31172491105072659b76309fc66e9dc7793fa3e5eeddea474cc7895ad1`; ZIP CRC PASS; 9 files extracted.
- Added deterministic `gpu-n150/run012/derive_run010_used.py` with exact RUN011/RUN010/R10-K02 source, artifact and consumer checks. ZIP members are path-checked; checksums are streamed.
- Added `gpu-n150/evidence/run012/RUN010-used.DERIVED.json`; exact 5,121-byte projection of the sole R10-K02 row in current `gpu-n150/evidence/run010/actions.json`. Git blob `b627a669085728b93baa345850f0cde2945f558a` matches the correction package DERIVED output.
- Added explicit DERIVED provenance and a separate six-record R12-REPLAY identity ledger. Replay attempts are keyed by (run_id, run_attempt) plus unique job_id; attempt=1 across distinct run IDs is valid. Historical outcomes are retained.
- Correction package supplied original-source hashes and prior validation counts (RUN011 1000/1000; nested RUN010 698/698; R10-K02 evidence 374/374; outputs 7/7; consumer 1239-byte exact match). In this session the full 390,537,260-byte owner ZIP and original R10-K02 ZIPs were not mounted, so those original archives were not reverified here.
- `verify12.py`: NOT RUN. C08: OPEN / PARTIAL. No historical original was created or claimed. The 82-checkpoint patch history, unified test-discovery repair, Actions five-stage inventory, seal diagnostics and GEM GTT source patch remain open.
- `gpu-n150/ci/request.json` unchanged; blob `e7178cc6425da1f333ecab381a3562a550268ef4`. No Actions, builds, module operations or hardware tests run.
- Next: run targeted C08 generator unit tests on a materialized exact source snapshot, then repair discovery contract and test counts. First OpenIndiana build remains unauthorized.

 
## 2026-12-21 · C15 matrix checker v2 alignment · WIP
- Root cause: `gpu-n150/run012/c15_ffi_check.py` pinned schema v1 while the committed matrix is `oi-intel-n150-c15-rust-ffi-source-contract/v2`; consequently the stable `C15MatrixTests.test_committed_matrix` case fails during RUN012 discovery.
- Updated checker to require v2 and the pinned repository/commit/tree. Added strict root/summary/entry/field types, Git blob SHA formats, source paths/line numbers, 142 C/binding/definition argument counts, exact global declaration shape, pinned DDI dependency and non-promoted ABI gate values.
- Extended the same test case with negative subtests for v1 schema, wrong tree, altered argument count, duplicate function name and runtime gate self-promotion; test ID/count remains unchanged.
- Source/fixture runtime execution remains pending because this execution workspace has no exact branch checkout. No matrix/evidence bytes were changed.
- Next: use common discovery manifest for RUN012 27, Actions 10 and replay request 7; preserve historical attempt6 at 26 RUN012 / 10 Actions.

 
## 2026-12-21 · Unified test discovery contract · WIP
- Added exact current-head manifest for RUN012 (27 TestCase IDs), Actions (10 IDs) and replay-request (7 IDs), derived from the supplied current discovery logs.
- The manifest keeps C15MatrixTests.test_committed_matrix in the 27-test RUN012 set. It separately records historical R12-REPLAY attempt 6 as 26 RUN012 / 10 Actions on source SHA 683b0eb...; historical evidence is not rewritten.
- Added a shared unittest discovery runner which compares complete discovered TestCase.id() lists with the manifest, rejects duplicates/missing/unknown IDs, runs the exact discovered suite, records complete unittest result counters and rejects skips/expected failures/unexpected successes.
- Next: route verify12.py and qualify_run012.py through the shared runner; align exact 27/10/7 outputs, then repair Actions five-stage inventory and seal inspection diagnostics.

 
## 2026-12-21 · Verifier entry points use exact test discovery · WIP
- `verify12.py` now runs the unchanged RUN011 75-test historical suite separately and routes current RUN012 discovery to `discovery12.py --group run012` with expected 27 IDs.
- The verifier's local checks now run the exact Actions 10 and replay-request 7 groups using the same manifest runner; the former direct execution of `test_actions12.py` was not a reliable unittest-discovery method.
- `qualify_run012.py` uses the common exact-ID runner for RUN012 27, Actions 10 and replay-request 7, and persists the actual discovered ID list inside each run result. RUN011 75 remains separately checked.
- The shared runner requires exact ID set, uniqueness, full run count, zero skips/failures/errors/expected failures/unexpected successes and exit code zero.
- Historical Attempt 6 evidence remains untouched at 26 RUN012 / 10 Actions on source SHA 683b0eb....
- Full `verify12.py` not executed in this session; no replay, GPU Actions, build, module or hardware operation run.

 
## 2026-12-21 · Strict RUN012 action inventory and replay identity · WIP
- RUN012 `actions12.py` now requires exactly five ordered inventory stages: D01, J01, K01, K02, J02. Each row is bound to the committed run ID, source SHA, attempt, job ID, conclusion and exact artifact-ID set.
- Added uniqueness enforcement for `(run_id, run_attempt)`, `job_id` and artifact IDs. The five primary inventory rows and six R12-REPLAY experiment records remain separate.
- Added replay-ledger validator for six attempts, six unique run-attempt pairs, six unique job IDs, seven artifact IDs and unchanged historical outcomes. Same attempt number across distinct run IDs is explicitly allowed.
- Updated the existing Actions test fixture/10 TestCase IDs without adding a new test method; the stable `test_exact_record_passes` now validates the separate six-run replay ledger.
- `verify12.py` validates the derived replay ledger as well as the five-stage primary Actions inventory.
- No Actions or replays run; only source-level WIP changes. Host test execution still pending a complete exact source snapshot.

 
## 2026-12-21 · DERIVED replay ledger exact-source correction · WIP
- Replaced the earlier normalized replay ledger with the exact DERIVED JSON structure from the uploaded correction archive: first five records retain singular `artifact`; attempt 6 retains plural `artifacts`.
- Validator now checks the supplied classification, identity-policy field names, all six run/job/source/outcome identities, seven artifact IDs/size/SHA/internal manifest counters, uniqueness of `(run_id, run_attempt)` and job IDs, and the original validation summary.
- Corrected the expected J02 outputs artifact digest to the complete SHA-256 from the immutable Actions inventory.
- This is a structure/evidence correction only; no replay was run. Historical Attempt 6 remains regression-only and immutable.

 
## 2026-12-21 · Seal inspection diagnostics · WIP
- `seal.py` no longer parses `inspection.json` with an unguarded `json.loads(read(..., '{}'))`. Missing, non-regular, unreadable, malformed/truncated, non-object and malformed-record inputs are converted to a structured `inspection-error.json` diagnostic.
- The structured diagnostic is written before `status.json` and the final evidence manifest; the manifest therefore inventories the diagnostic. Final execution is forced to FAIL when inspection validation failed.
- Added three host regressions for missing, truncated and non-object inspection records. These are isolated as a fourth discovery group (3 tests); the existing RUN012 27, Actions 10 and replay-request 7 IDs remain unchanged.
- `verify12.py` and `qualify_run012.py` now execute the seal-diagnostics group through the same exact-ID runner.
- No Actions, builds, replays or hardware operations were run. Host execution of the exact source checkout is still pending.


## GPU-RUN012 · Seal parser depth / integer-conversion hardening · WIP · 2026-12-21

- Baseline remote HEAD: `cbc997d2f7af7eceedd1a68062cb589f68f08f66`. The only implementation paths changed in this checkpoint are `gpu-n150/ci/seal.py` and `gpu-n150/ci/test_seal_diagnostics.py`; the machine-readable defect record is updated under `gpu-n150/evidence/run012/source-defect-backlog.json`.
- Defect reproduced on the baseline source: `json.loads()` raised `RecursionError` on a 10,000-level nested JSON value and `ValueError` on an otherwise JSON-shaped 5,000-digit integer. Both exceptions escaped `inspect_evidence()`, so evidence sealing could stop before the structured diagnostic and final manifest.
- Fix: treat `UnicodeDecodeError`, `ValueError` (including JSONDecodeError and the runtime integer-conversion guard), and `RecursionError` as `INSPECTION_JSON_INVALID`. The existing FAIL path then writes `inspection-error.json`, `status.json`, `STATUS.txt`, manifest and SHA256SUMS.
- Regression additions are subcases inside the existing `test_truncated_inspection_is_saved_as_failure`; no TestCase ID was added or removed. The committed manifest remains at 3 seal-diagnostic IDs.
- Local command `python3 -B -m unittest discover -v -s gpu-n150/ci -p 'test_seal_diagnostics.py'`: PASS, 3/3. Exact discovery groups on the temporary HEAD-blob-verified test subset: `seal_diagnostics` 3/3 PASS, `actions` 10/10 PASS, `replay_request` 7/7 PASS; all three report zero failures, errors, skips, expected failures and unexpected successes. Aggregate verified subset: 20/20.
- RUN012 exact group is NOT yet qualified in this temporary materialization: discovery currently sees 15 entries against the expected 27, with six import failures for missing source modules (`c15_ffi_check`, `compare12`, `test_dsi11`, `desktop12`, `seat12`, `stream11`). Existing discovered RUN012 tests are not a substitute for the full 27-ID contract; do not mark it PASS.
- Original C12 evidence archives were downloaded by immutable GitHub Actions artifact IDs, not sourced from the resume ZIP: K02 ID 17350637484, 3,129,012 bytes, SHA-256 `3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c`; J02 ID 17354691728, 937,967 bytes, SHA-256 `4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce`. Both outer digests match prior immutable records. R11-N02 evidence ID 17327089589 also downloaded and checked: 1,237,096 bytes, SHA-256 `5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904`, ZIP CRC PASS, 167 members.
- The five C12 project data blobs (`owner.json`, `desktop-fmri.json`, `deps.json`, `stack-pins.json`, `N02-native.json`) are confirmed present at the exact paths and historical Git blob IDs in current HEAD `cbc997d`; the earlier wording that they were absent from the repository is stale. The full current-source CLI still requires a complete exact local import/data tree plus the recovered K02/J02 evidence directories. No substitute input, helper stub, output rewrite or false C12 PASS is accepted. C12 remains OPEN pending exact full CLI execution and byte-for-byte comparison.
- C15 matrix remains a source-only check; its 151,842-byte exact matrix and dependent source chain were not part of this local execution subset. Runtime ABI/private layouts remain UNVERIFIED. C07/C08 remain BLOCKED on the original 390,537,260-byte owner archive and complete history inputs. C13 RELRO remains FAIL. Do not close these gates without their required evidence.
- No GPU Actions were triggered. No build, kernel/driver operation, module load, VM or hardware test was performed. `request.json` was not changed. OFFLINE ONLY and Published HOLD remain active; RUN013 remains prohibited.


## GPU-RUN012 · Post-publication verification · 2026-12-21

- Implementation WIP commit: `df31a422f2fe1cc98d5d68377bf6b5e9ce7512e8`, parent `cbc997d2f7af7eceedd1a68062cb589f68f08f66`; message `WIP GPU-RUN012 · harden seal JSON diagnostics [skip ci]`.
- Published Git blob IDs verified by readback: `gpu-n150/ci/seal.py` = `701b127099f18381f210b9ffce69723713a800ce`; `gpu-n150/ci/test_seal_diagnostics.py` = `5d205fb9d239ff4a23b7f81a4c3f7f8f962a385c`; updated source-defect backlog = `a4906d7f9bdf64966f6800ef61a35948d5f9f992`. GPU-STATE was part of the same commit and read back successfully.
- Post-push branch API readback confirmed remote HEAD exactly `df31a422f2fe1cc98d5d68377bf6b5e9ce7512e8`. `gpu-n150/ci/request.json` remains unchanged at blob `e7178cc6425da1f333ecab381a3562a550268ef4`.
- Read-only Actions verification after publication: zero queued, waiting, requested or in-progress GPU jobs. Latest GPU workflow result remains historical attempt 6 SUCCESS at source SHA `683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6`; no workflow was triggered by this documentation/source-only commit.
- OFFLINE ONLY, Published HOLD, RUN013 prohibited. No build, module load, VM, passthrough or hardware operation.


## GPU-RUN012 · Original evidence archive and C15 matrix readback · 2026-12-21

- K02 original Actions artifact 17350637484: 3,129,012 bytes; outer SHA-256 `3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c`; ZIP CRC PASS; duplicate paths 0; path traversal 0; internal SHA256SUMS 549/549 PASS; uncovered members 0.
- J02 original Actions artifact 17354691728: 937,967 bytes; outer SHA-256 `4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce`; ZIP CRC PASS; duplicate paths 0; path traversal 0; internal SHA256SUMS 145/145 PASS; uncovered members 0.
- R11-N02 original evidence artifact 17327089589: 1,237,096 bytes; outer SHA-256 `5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904`; ZIP CRC PASS; duplicate paths 0; path traversal 0; internal SHA256SUMS 166/166 PASS; uncovered members 0. These archives were downloaded by immutable artifact ID; the uploaded resume ZIP was not used as a source checkout.
- Current HEAD C15 matrix `gpu-n150/evidence/run012/c15-source-contract-matrix.json` blob `c97042ad12af8acc400122f5eef2772a8dcd2234` was parsed through GitHub API: schema v2, 142 C prototypes, 142 Rust bindings, 142 Rust no_mangle definitions, 143 facade symbols, no missing names, no duplicate names and 142 argument-count matches. Gate values remain `abi_review=REQUIRED`, `runtime_abi=UNVERIFIED`, `private_type_layout=UNVERIFIED`, `object_relocation_coverage=BLOCKED`, `final_link_identity=UNVERIFIED`. This is a source-matrix structural readback only, not the Python C15 unittest or runtime ABI proof.
- All five previously identified C12 source-data blobs are present at exact current-HEAD paths and parse as JSON: owner.json `de1dc9b39ee1722cf77f452a1b037039ed2da18d`; desktop-fmri.json `4af940aa4513b55e63a5d906fcc4e8412a1ae3f1`; deps.json `b9c73f45cdbd88aa510731b899151daeaceba14a`; stack-pins.json `7e1d21e0b406af6f75bc1aaf02d397fa3736c5ba`; N02-native.json `379015a7499f8b0608376129ebc1df7c5df044da`. Expected link output remains blob `fa5b0869ed932e6325f58fc5b9cda357a22aed42`. The exact local Python import/data closure has not yet been materialized from all these Git blobs, so the full CLI and byte comparison remain NOT RUN / BLOCKED.
- No Actions were triggered; all three archive checks were read-only. No RUN013, builds, module operations, VM or hardware tests. Published HOLD unchanged.


## GPU-RUN012 · Historical handoff and seven-commit audit · 2026-12-21

- Uploaded resume kit integrity: outer archive SHA-256 `9502e8d786166f703476e61dbf03be82cbe1bcfe489b8e6d7f932f31fa808822`; root SHA256SUMS 5/5 PASS; ZIP CRC PASS; six members. It contains a historical baseline at commit `28164127310aff19ce4a006403b82c2bedf2bb59` and correction evidence only, not a byte-complete current source checkout or the original 390,537,260-byte owner ZIP.
- Correction archive SHA-256 `9d488d31172491105072659b76309fc66e9dc7793fa3e5eeddea474cc7895ad1`; 9 members; ZIP CRC PASS. Historical log at HEAD `2816412` found 27 RUN012 tests, with 26 passing and one C15 schema v1/v2 failure; Actions 10/10 and replay-request 7/7 passed then. This is historical and not substituted for current-HEAD execution.
- Seven commits immediately preceding this session were inspected individually through GitHub commit APIs. All changed paths were confined to root `GPU-STATE.md` and `gpu-n150/**`; no workflow, request.json, production driver, or unrelated project path was changed. Sequence covers C08 derived provenance, C15 matrix-v2 checker, exact test manifest/discovery, verifier routing, five-stage Actions inventory, exact replay ledger, and fail-safe seal diagnostics.
- C07/C08 archive search within the supplied historical baseline found no member named `GPU-RUN011-TEAM-LEAD.zip` or equivalent owner archive. Do not treat the 8.95 MB historical snapshot as that 390,537,260-byte original. C07/C08 remain BLOCKED.
- Current session's authoritative host result remains the 3/10/7 exact discovery groups PASS (20/20 total). Current local RUN012 exact discovery remains incomplete at 15/27 due missing imported source modules in the temporary subset; no 27-test PASS is claimed. Historical 27/26+1 logs do not override this.
- Next allowed step: complete exact API-based local source closure for the remaining RUN012 modules, or report its missing inputs with exact Git blob IDs. Do not use the historical ZIP as a current source tree. No further replay, Actions, build, install, module, or hardware operation is authorized.


## GPU-RUN012 · First production-source patch prepared — GEM reservation ownership · 2026-12-21

- **Production implementation source was inspected at its immutable pin:** `isoriano1968/illumos-drm`, commit `f65a9df3079f57a8479cd1d966bcd400e5def710`, tree `5b76c9ffaa7515e765dc6e778c56b5c35d144f21`.
- Confirmed source files: `drm-core/src/gem.rs` blob `a9900014008b043fa19cebfb3797577cc1e796a9`; `drm_core/src/ffi/gem.rs` blob `6c576847c782628b03a7696a16d4c4d5ee304aaa`; `drm-core/src/lib.rs` blob `f4812065fdcd0046759786ee8988d3d3c21b2c8a`.
- **Concrete defect:** `Reservation` carries a reference to the `GemCore` that charged its bytes, but the pinned `GemCore::create_reserved()` and `GemCore::charge_reserved()` accept a reservation without checking that the target core is the exact issuer. A cross-device call can leave the issuing core's budget charged and later subtract bytes/segments from the recipient core. The FFI `new_backing()` call site ignored the result because `charge_reserved()` previously returned void.
- **Prepared production patch:** `gpu-n150/patches/0001-gem-reservation-owner-guard.patch`. It adds an always-compiled pointer-identity helper module with a Rust host unit test, checks ownership before both reserved-charge APIs can forget/transfer the reservation, returns `EINVAL` on mismatch so the reservation Drop refunds the original owner, and propagates the error from `drm_core/src/ffi/gem.rs::new_backing()`. Exact upstream patch paths: four (new helper module, lib.rs registration, gem.rs, FFI gem.rs).
- Patch metadata and source identities: `gpu-n150/patches/README.md`. Root cause and target/runtime boundary: `gpu-n150/docs/DRM-GEM-RESERVATION-OWNER.md`. Explicit upstream write request: `gpu-n150/docs/PROJECT-OWNER-PRODUCTION-SOURCE-WRITE-REQUEST.md`.
- **Host-only tests:** `python3 -B -m unittest -v gpu-n150/tests/test_gem_reservation_owner_patch.py` — PASS, 9/9. These cover source-contract shape and a separate accounting reference model; they are not execution of production Rust.
- **Patch validation:** `git apply --stat` parses the complete unified diff (4 paths; 35 insertions; 5 deletions). `git apply --check` PASS on a sparse fixture containing the exact source hunk contexts fetched from the pinned GitHub blobs and positioned at their source line offsets. A full-repository `git apply --check` against a complete upstream worktree remains a pre-merge gate; a complete upstream checkout was not materialized in this host.
- The Rust unit test is now in the always-compiled `gem_reservation_owner` helper, not under `gem.rs` (which is excluded from host `cfg(test)`). However, `rustc` and `cargo` are unavailable in this execution host, so Rust compilation and the embedded Rust unit test remain NOT RUN.
- **Upstream write status:** NOT APPLIED. No external repository branch or upstream file was changed. Current permission covers only this Cadiocto repository's `gpu-n150/**` and `GPU-STATE.md`. The separate owner request proposes `agent/n150-gem-reservation-owner` and four exact source paths; explicit approval is required before any upstream write.
- No target build, module install/load, VM test, BE operation, firmware/panel/power action, or hardware test was run. No PCI identity, alias, probe/attach, Gen12 guard, KMS activation or other hardware path was changed.
- **First target build remains blocked** by the missing pinned Rust/DDI build environment and the prohibition on target build without separate approval. First GPU runtime additionally requires owner-approved build, exact owner-kernel CTF/DDI/FFI and relocation validation, module identity/signature checks, safe disposable BE rollback plan and later physical qualification. No such gate is promoted.
- OFFLINE ONLY and Published HOLD remain active. RUN013 and GPU Actions remain prohibited. `gpu-n150/ci/request.json` unchanged at blob `e7178cc6425da1f333ecab381a3562a550268ef4`.


## GPU-RUN012 · Patch 0001 host-test reachability correction · 2026-12-21

- Post-publication source-layout review found that `drm-core/src/lib.rs` declares `gem` with `#[cfg(not(test))]`; therefore a unit test placed inside `gem.rs` is not reachable in the ordinary host `cargo test` profile.
- Patch 0001 is being revised before any upstream application: the pointer-identity helper and its Rust unit test move into a tiny unconditional `gem_reservation_owner` module; `lib.rs` registers it; `gem.rs` imports the helper. The two API guards and FFI error propagation are unchanged.
- The corrected host-test configuration uses the crate without the kernel feature; this tests the actual Rust pointer helper without compiling the kernel-facing GEM/DDI layer. The Python accounting model remains separate supporting coverage, not a substitute for Rust execution.
- Initial WIP commit `414d4412fad3d8fd0fa128f1034a5146c5383cfb` is superseded by the correction commit that follows. The initial patch was never applied upstream. No force update or history rewrite.
- Corrected local patch validation: `git apply --stat` PASS; `git apply --check` PASS against sparse exact pinned Git-blob hunk contexts; host reference/source-contract tests 9/9 PASS. Full-tree upstream `git apply --check` and actual Rust test are still pending an authorized complete pinned source workspace and Rust toolchain.
- Upstream write remains NOT AUTHORIZED / NOT APPLIED. Owner request is expanded to the exact four source paths (new helper, lib.rs, gem.rs, FFI gem.rs). OFFLINE ONLY, Published HOLD; no target build, module, Actions, VM or hardware activity.


## GPU-RUN012 · Patch 0001 unified-diff readback correction · 2026-12-21

- The post-push inspection of patch blob `04ea9e4f75d90afed7a44f1ea9b105276906b3a9` found a formatting defect in the unified diff: the new helper file hunk count and indentation markers on three unchanged GEM body lines were corrected before any upstream application.
- Corrected patch blob: `d1b80809e9871ce8abe56bf0c5d4206b65b37545`. It keeps the same four source paths and the same implementation; this is a patch-format correction only.
- Locally verified complete patch parsing with `git apply --stat`; sparse pinned-source hunk-context check passes. Host source-contract and accounting reference-model suite remains 9/9 PASS. This revision remains staged only in the Cadiocto repository; no external upstream file was modified.


## GPU-RUN012 · ADL-N/46D4 platform and real GEM/GTT source checkpoint · 2026-12-21

- Added `gpu-n150/docs/ADLN-46D4-PLATFORM-MEMORY-GAPS.md` with exact pinned-source paths/blob IDs and separate current status for Linux i915 support, illumos activation boundary, stolen-memory resource, DMA/IOMMU, BAR, GEM mmap/devmap, KMS/DSI/VBT and Mesa/iHD. This document is evidence navigation, not a production-driver PASS.
- Linux-derived i915 pinned source explicitly supports ADL-N IDs `46D0..46D4` via `INTEL_ADLN_IDS` -> `adl_p_info`; this profile uses Gen12.0, 39-bit DMA, 48-bit PPGTT and RCS0/BCS0/VECS0/VCS0/VCS2 engine mask. ADL-N defaults include `INTEL_REGION_STOLEN_SMEM`; the MTL LMEMBAR path is guarded at graphics IP >= 12.70.
- Current illumos `i915n.aliases` pinned blob `d058f97f933685077843fd488ec31cbc4c983d1c` still has no `46D4`; unchanged. The existing per-node no-display policy in `i915_illumos_force_no_display()` remains unchanged.
- Confirmed ADL-N stolen-memory discovery gap in `linuxkpi/src/lkpi_pci.c`: `lkpi_intel_gen()` recognizes only Gen6–Gen9.5 ID lists; unknown IDs return before GGC/BDSM reads, leaving `intel_graphics_stolen_res` empty. The pinned i915 ADL-N profile nevertheless expects standard stolen-SMEM region. **No patch has been made yet**, because the exact ADL-N GGC/BDSM access path and address width must be proven: current LinuxKPI uses PCI config GGC/BDSM, while Gen12 i915 sources define MMIO GGC and a 64-bit `GEN11_BDSM_MASK`. Do not guess physical memory ranges. Exact next data required is ADL-N register location/width/semantics and DDI-safe read path.
- Confirmed GEM GTT aperture mmap gap: `i915_illumos_mmap_offset()` explicitly supports shmem WB mappings (plus narrowly coherent WC/UC) and rejects GTT/fenced aperture mmap; LinuxKPI `drm_vma_*` is explicitly unsupported. A correct replacement requires real DDI devmap/page-fault, VMA/fence lifetime, cache-coherency, TLB invalidation and detach handling; no stub is being passed off as code.
- Confirmed DSI gap: pinned `display-tus.txt` excludes six Linux DSI TUs because the illumos port has no MIPI DSI bus; `i915_excluded.c` supplies stubs. The OpRegion VBT reader is read-only. No actual panel interface or DCS sequence is inferred. No MIPI host APIs were found in the pinned LinuxKPI code search.
- Existing staged implementation patch 0001 remains unchanged: GEM reservation owner guard against cross-core charge transfer; exact upstream write request is already in `gpu-n150/docs/PROJECT-OWNER-PRODUCTION-SOURCE-WRITE-REQUEST.md`. It is not applied upstream. Python host source-contract/accounting regression reported 9/9 PASS; Rust unit compilation and full upstream apply/test remain NOT RUN (toolchain/full checkout unavailable).
- RUN012 exact manifest source inventory remains 27/27 unique TestCase IDs matching the current manifest; this does not convert the earlier 15/27 local partial run into a full unit-test PASS. C12 OPEN; C15 source-level PARTIAL; C07/C08 BLOCKED; C13 RELRO FAIL; runtime ABI UNVERIFIED. Previously closed historical groups remain seal_diagnostics 3/3, Actions 10/10 and replay-request 7/7 PASS; not rerun here.
- No change to external `isoriano1968/illumos-drm`, PCI aliases, probe/attach, Gen12 guard, kernel or display activation. No target build, module, Actions, VM, BE, firmware, panel, power or hardware action. `gpu-n150/ci/request.json` unchanged at blob `e7178cc6425da1f333ecab381a3562a550268ef4`. OFFLINE ONLY, Published HOLD, RUN013 prohibited.


## 2026-12-22 · C15 external review integration (source-only)
- Verified starting branch HEAD: `94391982cd1976123e0136e339dc047a46300cfe`. The independent GPU-RUN012 audit archive is CRC/SHA256 verified; the archive's disposable C15 trial records RUN012 27/27, Actions 10/10, replay-request 7/7, seal-diagnostics 3/3. These are audit trial results, not a local execution claim in this continuation.
- Integrated `C15-review.patch` semantics into the authorized branch: C-only `prototype` descriptor; C/Rust source record formats validated separately; exact C/Rust source matrix blob IDs and full source records are cross-checked against function names, signatures, parameters, return types and global facade symbol; ten negative mutation cases remain inside the existing single TestCase ID.
- Corrected DDI pinned revision to full `e82e75d406275cb4a0bf5c23e294d87c37a9a96c`. Cargo manifests/lockfile and `request.json` are unchanged. Runtime ABI and private layouts remain UNVERIFIED; C15 is a source-contract check only.
- C12 external link-output subgate, independently reproduced against this base HEAD: 4,958 bytes, SHA-256 `2ab7c40545161085d555a44eea551002df43db3166e5edeb834f6fa26d3a5af5`, byte-identical to `link-J02.json`; source audit records K02 549/549 and J02 145/145. This does not close full C12/RUN012 or runtime qualification.


## 2026-12-22 · C15 integration and ADL-N memory / framebuffer source work

### C15 / RUN012 source contract
- C15 review integration committed at prior HEAD `765fbfdaab00b0d751ab30483de414ab443e7dc5`: C-only prototype requirement, separate C/Rust source record shapes (Rust `{blob: ...}`), source-matrix blob/path/signature checks, full DDI revision `e82e75d406275cb4a0bf5c23e294d87c37a9a96c`, and ten negative mutations in the existing TestCase. Cargo manifests/lockfile and `request.json` unchanged.
- API structural preflight on the pinned source evidence passed for 142 function records, C 18-source map, Rust 15-source map and global definition references. This is not a local execution of the RUN012 test group.
- Independent audit disposable trial reports RUN012 27/27, Actions 10/10, replay-request 7/7 and seal-diagnostics 3/3 after C15 patch. This chat has not launched any Actions or claimed a fresh execution of those four groups. Original attempt-6 history (26 tests) remains unchanged.
- C12 link-output subgate, independently reproduced against base HEAD `94391982...`: 4,958 bytes, SHA-256 `2ab7c40545161085d555a44eea551002df43db3166e5edeb834f6fa26d3a5af5`, byte-identical to link-J02; K02 549/549 and J02 145/145. Not full C12/RUN012 or ABI acceptance.

### ADL-N stolen memory / framebuffer
- Added inactive candidate decoder and host test harness under `gpu-n150/memory/` and `gpu-n150/tests/`; production-source diff is patch `0002-adln-offline-stolen-memory-framebuffer-guard.patch` (two new files only). Decoder follows pinned Linux Gen11 early-quirk flow: PCI config GGC@0x50, paired BSM DWORDs @0xc0/@0xc4, low mask 0xfff00000 and upper DWORD shifted by 32. The legacy LinuxKPI Gen6–9 table currently misses ADL-N and its one-DWORD Gen9 decoder is not equivalent.
- Host-only GCC run: 49 checks, 0 failures; disposable patch --check/apply/byte-compare/reverse passed. This decoder is not linked into attach/probe or any build and is not target-tested.
- Pinned source shows BIOS framebuffer reservation before GEM initialization: initial plane reconstruction reads existing GGTT PTEs and reserves the corresponding stolen object; KMS late console takeover keeps FB/VMA/fence/runtime-PM references. The `I915N_DISPLAY` headless reservation branch is conditional fallback; source default display variant defines the flag. Existing Gen12 guard remains, and actual N150 binary configuration/PTE/resource mapping remains unverified. ROTFB Build #12 unchanged.
- `0xff` GMS is a source ambiguity: Linux comments document through 0xfe, but the code formula also evaluates 0xff. Candidate rejects it until clarified.
- Framebuffer range model only validates supplied intervals; it cannot prove the live GGTT PTE mapping. No physical memory write/takeover/attach performed.

### GGTT / devmap
- Generic DRM GEM already maintains per-piece object refs across mmap/fork/partial munmap and documents that close(fd) does not end mapping lifetime. Any future i915 GGTT binding must remain pinned while any mapping piece is live.
- GGTT BAR devmap implementation remains BLOCKED: pinned tree proves UMEM-backed `devmap_umem_setup`, but not the BAR-backed `devmap_devmem_setup` contract or matching target header/manual. No fake devmap implementation added.

### Current gates
- C07/C08 BLOCKED (original RUN011 owner package unavailable; not reconstructed).
- C12 link-output subgate PASS only.
- C13 RELRO FAIL.
- C15 source-contract integration committed; independent trial pass, local test group execution not claimed.
- Runtime ABI/private layouts UNVERIFIED.
- GEM patch 0001 remains staged; existing host Python 9/9 are structural/reference-model checks only. Real two-GemCore Rust accounting test BLOCKED: no local rustc/cargo; target build prohibited.
- OFFLINE ONLY; Published HOLD; RUN013 forbidden; no active GPU Actions started by this work.


### Register definition cross-check
- Pinned `i915_reg.h` also declares MMIO `GGC _MMIO(0x108040)` with `GMS_MASK[15:8]` and `GGMS_MASK[7:6]`, plus `GEN6_DSMBASE _MMIO(0x1080C0)` and `GEN11_BDSM_MASK[63:20]`. Those MMIO definitions are a separate address space from early-quirk PCI configuration reads at `0x50`, `0xc0` and `0xc4`; the inactive candidate explicitly models the latter. The Gen9 stolen-size helper reads GMS only and ignores GGMS.


## 2026-12-22 · Framebuffer interval guard strengthened

- Updated gpu-n150/memory/adln_stolen_memory.c/.h and candidate patch 0002. Guard requires exact equality of GGTT and physical framebuffer range sizes (ADLN_ESIZE), 4 KiB start/size alignment, well-formed exclusive bounds, non-empty BAR inventory containing the GGTT aperture exactly once, and no stolen/BAR overlap. Adjacent half-open intervals remain non-overlapping.
- Updated gpu-n150/tests/adln_stolen_memory_test.c: GCC C99 strict build, 58/58 PASS. Added smaller/larger mismatch, both alignment paths, corrupted/overflowed bounds, unknown/incomplete BAR inventory, BAR overlap and both adjacency boundaries. This is interval-model host evidence only; it does not prove PTE-to-physical correspondence.
- Pinned Linux gen9_stolen_size() source was re-read. Its else branch has no upper check; for the 8-bit GMS field, 0xff produces exactly 64 MiB. Candidate now matches that source behavior rather than rejecting 0xff from the explanatory comment alone.
- Rechecked boot framebuffer source sequence with exact source blobs. con_wanted requires loader FB containment in BAR2 and supported RGB geometry; probe_nogem invokes initial-plane reconstruction before GEM init; existing GGTT PTE is read in source, a preallocated stolen object is reserved at decoded offset and its VMA pinned at loader GGTT offset; console code retains FB/VMA and tiled fence/runtime-PM holds for device life. Source-level only; no target or physical test.
- DDI physical-address ceiling remains unresolved; 39-bit DMA mask is not a CPU physical ceiling. The inactive LinuxKPI adapter must require an explicit proven ceiling. No active caller.
- request.json, external upstream repositories, PCI aliases, probe/attach, Gen12 guard, target build, Actions, BE, and ROTFB Build #12 remain unchanged.
- OFFLINE ONLY; Published HOLD; RUN013 prohibited.


## 2026-12-22 · Inactive ADL-N LinuxKPI PCI-config adapter

- Published an inactive production-source patch 0003, dependent on patch 0002. It adds only two new adapter files in the i915n illumos directory; no build file, active call site, alias, probe/attach or Gen12 guard was touched.
- Adapter uses exact LinuxKPI pci_read_config_word/dword accessors for PCI config GGC@0x50, BSM DW0@0xc0 and BSM DW1@0xc4. It preserves raw -ENODEV/-EINVAL accessor errors, rejects all-ones successful reads, checks device 8086:46d4 and accepts only an explicit exclusive CPU physical-address limit.
- Mocked host adapter regression: 21/21 PASS. It verifies access widths/order, error preservation, all-ones, identity checks and fail-closed zero/too-small limit. Host mock only; not target DDI, physical PCI config reads or hardware qualification.
- CPU physical-address ceiling remains BLOCKED: pinned illumos-drm tree lacks matching OpenIndiana Hipster 2026.10 amd64 physical-address source/contract. 39-bit DMA mask is not substituted. No guessed ceiling or active caller.
- BAR-backed GGTT devmap remains BLOCKED because exact target DDI headers/manuals are absent; tree contains only small test fixture headers. No fake devmap or devmap_umem_setup substitute created.
- C15/RUN012, GEM Rust, target build, runtime and physical test statuses otherwise unchanged. OFFLINE ONLY; Published HOLD; RUN013 prohibited.


## 2026-12-22 · Correct exact upper adjacency regression

- Corrected the upper-adjacent BAR test input to start exactly at stolen.end_exclusive (0x44000000), rather than using a distant non-overlapping BAR. The lower-adjacent test already ended exactly at stolen.start. Re-ran GCC C99 strict host test: 58 checks, 0 failures. This verifies half-open interval adjacency only; it is not GGTT PTE proof or target/hardware qualification.


## 2026-12-22 · RUN012 current-head checkpoint

- Current-head engineering report: `gpu-n150/docs/GPU-RUN012-CURRENT-HEAD-CHECKPOINT-2026-12-22.md` (blob `61804cdba1ef4ac02028fe51feb48c997fa6c4ca`).
- ADL-N framebuffer guard: 58/58 strict GCC C99 host checks PASS; upper/lower exact half-open adjacency cases corrected/verified. No PTE correspondence claim.
- Inactive LinuxKPI PCI-config adapter: 21/21 mock host checks PASS; source access sequence GGC 0x50 word, BSM 0xc0/0xc4 dwords. Unknown CPU physical-address ceiling remains fail-closed; no guessed DMA-mask limit.
- Replay-request group: 7/7 PASS on exact current local source/input blobs. Full RUN012 closure is not restored from the handoff's older 138-path source manifest; current C15 files differ. RUN012 27, Actions 10, and seal diagnostics 3 exact-head qualification remain unclaimed.
- Real Rust GEM accounting test remains blocked: `gem` is kernel-only and excluded from normal `cfg(test)`; `GemCore::new` depends on live DDI objects/TaskQueue/id_space/vmem/kstat. No Rust toolchain available and no install/download permitted.
- BAR-backed GGTT devmap and CPU physical-address ceiling remain blocked on exact matching OpenIndiana 2026.10 amd64 target headers/manuals/source contract.
- Target build/runtime/physical test not run. `request.json` unchanged. OFFLINE ONLY; Published HOLD; RUN013 prohibited.


## 2026-12-22 · Test output escape correction

- Corrected six test-output format strings in `gpu-n150/tests/adln_stolen_memory_test.c` from literal backslash-n output to newline escapes. This is output formatting only; assertions are unchanged. The local strict GCC regression copy that produced 58/58 PASS has Git blob `bc41d1179c97cfa5c33c9bb9c1934e356a95046d`; the corrected published test file is expected to match this blob exactly.


## 2026-12-22 · Final ADL-N host regression byte verification

- Published framebuffer regression source final blob: `bc41d1179c97cfa5c33c9bb9c1934e356a95046d` (commit `f87382ad88c85b45ad9520c5151855910a4c035f`). Six printf newline escapes corrected; assertions unchanged.
- Recomputed Git blob SHA locally for exact published C source/header, test source, adapter C/header, adapter test and LinuxKPI mock header; all matched remote readbacks.
- Re-ran exact published inputs with strict GCC C99: framebuffer/decoder **58/58 PASS**, inactive adapter **21/21 PASS**.


## 2026-12-22 · GPU-RUN012 audit candidate 0004 integrated (inactive)

- Starting remote HEAD was rechecked as `73bcdfab1d48cec352115b69a2bf9ecbf20ecc11`; `gpu-n150/ci/request.json` unchanged at blob `e7178cc6425da1f333ecab381a3562a550268ef4`.
- Project-side PA/BAR candidate code and tests were published at commit `68b04f16d32b79bd579a90539b14ddc3ab953f93`; patches 0001–0003 were preserved. No external upstream repository was written.
- Exact PA source contract: OpenIndiana/illumos-gate `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`, tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. Formula: `limit_exclusive=1ULL<<pa_bits`; native AMD64 PAE `highest_pfn=(limit_exclusive-1)>>12`. Input range 32..52 is a defensive candidate envelope, not an owner CPU measurement. Owner CPU PA width remains UNKNOWN. `cpuid_get_addrsize` is not imported; no private mmu dependency or DMA-mask substitution.
- Candidate 0004 adds explicit PA input checking, optional PFN comparison, a stolen-memory candidate, complete caller-supplied memory-BAR slot-mask checking, duplicate/missing/conflicting range checks, framebuffer interval preflight and output clearing on invalid decoder inputs. It does not authenticate PA bits, parse reg/assigned-addresses, translate bus addresses or inspect PTEs.
- Independent audit on exact HEAD 73bc reports project patch disposable apply/reverse and byte-exact restoration; candidate 454/454 normal, 454/454 UBSan; previous ADLN regressions 58/58 and 21/21; four unit groups 27/27, 10/10, 7/7, 3/3. These remain independent host-only audit results. No target build/runtime/hardware result.
- The next source stage is an inactive five-cell reg/assigned-addresses/BAR/rnumber parser with explicit nexus translation provenance. Native x86 rootnex source shows `pbase=rbase` only for the pinned native x86 rootnex path; no generic identity mapping is assumed.
- OFFLINE ONLY; Published HOLD; RUN013 prohibited. No Actions, target build, install/load, BE, aliases, probe/attach, Gen12, hardware/PTE/takeover, ROTFB or unrelated-device change.


## 2026-12-22 · PCI property and devmap source review

- Exact pinned OpenIndiana PCI property/rnumber and devmap source/manual review is recorded in `gpu-n150/docs/PCI-PROPERTIES-DEVMAP-API-REVIEW-2026-12-22.md`. This supersedes the older blanket missing-DDI-header/manual blocker.
- `reg` and `assigned-addresses` use five-cell PCI tuples; `rnumber` is the tuple index, not BAR slot. `pci_common_get_reg_prop()` matches relocatable records by low-24-bit BDF/register key. The next parser must validate tuple lengths, exact BDF/type/size, unique matches, MEM64 upper-slot consumption, ROM/I/O/legacy VGA separately, and explicit nexus translation.
- Native non-XPV x86 rootnex uses `pbase=rbase` on its exact no-ranges root path. This is not a generic identity translation for PCI bridges; `pcieb` ranges must be applied.
- `devmap_devmem_setup()` is confirmed as the device BAR path, with rnumber+roff, physical contiguity and page alignment. Callback map/dup/unmap piece semantics and access/default_access are source-proven. `seg_dev.c` uses KM_SLEEP; avoid interrupt context. Cache policy and suspend/detach/revoke lifetime remain implementation blockers.
- No devmap code or BAR-property parser added yet. Patch 0004 remains an interval preflight over already CPU-translated memory BARs.
- Preserved prior commit `74481f065343b011244ea83d4ff86454d4f0520d`, which adds a boolean prefetchable BAR attribute. It does not yet select cache policy.
- OFFLINE ONLY; Published HOLD; RUN013 prohibited. No Actions, target build, BE, probe/attach, PTE, framebuffer takeover or hardware operations.


## Post-publication source-level API compatibility check — 2026-12-22

After patch 0005 publication, the exact branch headers were fetched and checked against the symbols/types consumed by the new files:
- Patch 0002 mirror `gpu-n150/memory/adln_stolen_memory.h` blob `62d26d7e6543763a2de3e16af26229c23088484e` defines `enum adln_status` (including `ADLN_EINVAL`, `ADLN_EOVERFLOW`, `ADLN_ERANGE`, `ADLN_EOVERLAP`, `ADLN_ENOTCONTAINED`), `struct adln_range`, page size/alignment constants and `adln_range_validate()`. Resource/ranges/framebuffer sources use these existing names and signatures.
- Patch 0004 mirror `gpu-n150/memory/adln_bar_inventory.h` blob `88d5ec06216d3df71245bcd1551fcc52663edc46` defines `struct adln_memory_bar` with `slot`, `prefetchable` and `cpu` range members. The 0005 resource parser populates these exact fields for memory BAR entries.
- The 0004 header includes the pinned PA/config adapter header chain and the 0002 stolen-memory definitions; the 0005 include chain therefore follows patch order 0002 → 0004 → 0005.
- No enum, struct-member or called-prototype mismatch was found in the inspected source contracts. This is a read-only text/API compatibility review only, not a target/compiler build and not proof of actual N150 PCI properties.

The next gate is a separate offline integration review of the full staged 0001–0005 patch ordering and trust boundaries. No new caller/build integration is authorized by this review.


## GPU-RUN012 follow-up qualification — source-only bundle

**Current corrected source-only bundle:** `gpu-n150/qualification/GPU-RUN012-OFFLINE-HOST-BUNDLE.zip` — 111,830 bytes, archive SHA-256 `c79d1ef0177f3a645d923bfcd41a9ed385be1f7e48fc228c896eed23e1b276f6`, Git blob SHA-1 `50f92c2d254a6a00e46e9dee4441e350a95118b7`. Sidecar `GPU-RUN012-OFFLINE-HOST-BUNDLE.zip.sha256` stores the same digest. The first bundle blob `f073c86e7ee5de8239e1dbc0bf575ea7be2ce427` and its incorrect sidecar were superseded; do not use that first archive. It contains 17 source/header/test/original-runner files, a sequential six-case runner, README, per-file SOURCE-MANIFEST.tsv and SHA256SUMS. All 17 original Git blobs matched GitHub SHA-1 and recomputed Git blob SHA-1 during capture.

The archive was independently re-read as exact bytes: 21 entries; all entry CRCs valid; 19 manifest rows match Git blob SHA-1, SHA-256 and byte length; 20 SHA256SUMS rows verify; external sidecar equals the archive SHA-256. `SOURCE-MANIFEST.tsv` blob SHA-1 `13cead405d3db17226988a97c3c1811c29b1bbc6`; `SHA256SUMS` blob SHA-1 `56db79496899298d27fc8d5ea6f1c30bd7edfedd`. The six final GCC C99/UBSan tests remain **NOT EXECUTED** in this environment. GCC 14.2.0 is present, but no project checkout is mounted and DNS resolution to GitHub failed. The bundle contains no fabricated output, test count or exit code. Historical 83/69/151 results remain historical only.

Current-byte patch 0004/0005 commands (`git apply --stat`, `--check`, apply, byte compare, reverse check/reverse) were **NOT EXECUTED**. Full 0001–0005 apply against the exact pinned full upstream checkout remains **NOT PROVEN**.

Framebuffer contract analysis: `gpu-n150/docs/GPU-RUN012-FRAMEBUFFER-API-CONTRACT.md`. The current six-hold API does not model pinned i915 object, page, VMA, fence and runtime-PM lifetime accurately. No caller or PTE reader was implemented.


Checksum correction note: the first draft archive blob `f073c86e7ee5de8239e1dbc0bf575ea7be2ce427` was superseded after an error in the first SHA-256 checksum calculation was detected. The corrected archive blob is `50f92c2d254a6a00e46e9dee4441e350a95118b7`; its sidecar digest is `c79d1ef0177f3a645d923bfcd41a9ed385be1f7e48fc228c896eed23e1b276f6`. The corrected bundle's file SHA-256 values were generated using a validated 64-round SHA-256 implementation (standard test vector checked). The original 17 source Git blob SHA-1 values were unchanged and were reverified from GitHub.


## GPU-RUN012 Stage A corrected retest and evidence publication — 2026-12-22

This section supersedes earlier follow-up notes in this file that stated the final six host suites were NOT EXECUTED. The corrected local Stage A retest was executed sequentially and all six suites exited 0: PCI resources GCC/UBSan 101/101 checks, PCI ranges GCC/UBSan 72/72 checks, framebuffer GCC/UBSan 205/205 checks. Total 756 checks, zero failures. Compiler: x86_64-linux-gnu-gcc (Debian 14.2.0-19) 14.2.0.

Corrected test fixture blobs: adln_pci_resources_test.c a541ea18274073b3e56ecd40f7b4a9772ac34404; adln_pci_ranges_test.c f54f5411a04ed83ec88e46f94fc276a5e64023b1. Production parser sources/headers, framebuffer production helper and patches 0001–0005 were not changed.

Published binary source bundle: gpu-n150/qualification/GPU-RUN012-OFFLINE-HOST-BUNDLE-RETEST.zip; 31,594 bytes; Git blob 35e4d26ed41e5178f3d618648164c3de55679fa8; SHA-256 7a97994dbbed885691c77a305ae9f51829584e3589083bb824aa70d7db9eb81b. Published binary results archive: gpu-n150/qualification/GPU-RUN012-STAGE-A-RESULTS-RETEST.zip; 7,126 bytes; Git blob a684bbe59b32b6ba941da06e664140f65255bd2d; SHA-256 791e03bfc08faf982f201dcbc11e6666865149c17d01d4a2251a5bf257b5e545. Both are native binary Git blobs, not Base64 text representations. Sidecars are published next to the archives. Full handoff: gpu-n150/docs/GPU-RUN012-STAGE-A-HANDOFF.md.

The source bundle integrity check passed (21 ZIP entries, 19 manifest rows, 20 internal checksums). The results archive integrity check passed (22 ZIP entries, 21 internal checksums, six suite stdout/stderr pairs and runner metadata).

This is local host qualification and evidence publication only. It does not prove hardware functionality, target integration, or a functioning framebuffer caller. Framebuffer API remains BLOCKED. Full GPU-RUN012 acceptance is NOT granted. No CI was manually triggered; the inspected push filters did not match the published paths and request.json was preserved at blob e7178cc6425da1f333ecab381a3562a550268ef4. No target/kernel/KMOD build, installation, module load/unload, probe/attach, PCI ID/alias change, MMIO/PTE read, firmware/panel/power operation, hardware qualification, BE operation, RUN013, Stage B or driver integration was performed.

Current state: OFFLINE ONLY · Published HOLD · RUN013 PROHIBITED.

## GPU-RUN012 • Проверка полной серии 0001–0005 — 2026-12-22 18:57 UTC

Вход 79164a38b0d83236b45f3e7455e46b56ba7e21d0. `git apply --stat` на исходном 0004 (blob 3250e293978d1f5bb2196c640307444a17f086ab) завершился ошибкой corrupt patch на строке 159. Счётчики строк и контекст отдельных фрагментов были несогласованны, с --recount не применялся adln_stolen_memory.h. Заново сформирован только gpu-n150/patches/0004-adln-amd64-pa-inventory.patch из состояния после 0003 и точных восьми файлов memory. Код в зеркале и 0005 без изменений.

Linux, локальный Git 2.56.1. `python3 -B gpu-n150/tools/check_adln_series.py /path/to/illumos-drm` проверил отдельный полный checkout f65a9df3079f57a8479cd1d966bcd400e5def710, git apply --stat, --check --index, применение, обратное применение и каждое промежуточное дерево. Строгий результат в gpu-n150/evidence/run012/adln-0001-0005-apply.txt. Восстановлены байты и режимы 1579/1579 файлов. Тест 0001 подтверждает применимость, компиляция Rust и проверка двух GemCore не выполнялись.

Оба qualification/*RETEST.zip прошли CRC и все внутренние SHA-256 (20 и 21). На том же входе повторены sh gpu-n150/tests/run-adln-*-tests.sh по одному, GCC 14.2.0 C99, 101+72+205 PASS и повтор этих трёх с SANITIZE=undefined PASS. Дополнительно 58, 21 и 455 проверок PASS. Python 3.12.16, discovery12.py --group run012/actions/replay_request/seal_diagnostics по отдельности 27/10/7/3 PASS. test_gem_reservation_owner_patch.py 9 PASS (только Python). Полный исторический verify12.py не принят, C13 FAIL.

GitHub Actions без новых запусков. Последние replay 50748654368 SUCCESS @683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6 и 50736390079 FAILURE @85f6f3426f838a88b80304356c55848e7bdf24e5. request.json e7178cc6425da1f333ecab381a3562a550268ef4 неизменен. Далее проверка PCI по обезличенным данным архива, без публикации сырых журналов.

## GPU-RUN012 • Проверка сохранённых PCI-свойств Chuwi — 2026-12-22 19:04 UTC

Проверен удалённый коммит 1ee784b34a3bb4bcd27cc4e595e7d36c3a48efab с деревом 57bea1e2c8de4fb63e2d23d4dd3c8f125becae4f и неизменным запросом CI. Обнаружен отказ старых API на входах сохранённого прогона 17 декабря. Новый путь в gpu-n150/memory/adln_pci_resources.c и .h, 0006 в patches, тест и обезличенная фикстура в tests, журнал в docs/RUN012-CHUWI-NPE-RU.md, результат в evidence/run012/adln-0001-0006-apply.txt. Парсер обрабатывает нулевую BDF-запись, non-relocatable у назначений, три VGA-пары и вложенное PF-окно. Общий путь мостов прежний.

GCC 14.2 с -std=c99 -pedantic -Wall -Wextra -Werror и UBSan, по 444 PASS на зеркале и на применённом дереве, старые 101 PASS. Попытка дополнительной проверки Clang не состоялась, инструмента нет. discovery12.py по четырём группам 27/10/7/3 PASS. Это локальные проверки, не доказательство совместимости ядра. C13 FAIL, C08 полный архивный прогон не принят. CI не запускался. Последние replay 50748654368 SUCCESS и 50736390079 FAILURE. Следующие шаги — уточнение PA без угадывания, сборочный состав и защита консоли вне активного probe.


## GPU-RUN012 recovery status — 2026-12-23

Последняя подтверждённая удалённая исходная точка перед этой записью: `cb8c89c5b27cfeffd60d13ab6337cc64bba2dbec`, дерево `a6d8d78f3931dcbd4122b980fdc279701cd3f2ee`. `gpu-n150/ci/request.json` сохранён без изменения (blob `e7178cc6425da1f333ecab381a3562a550268ef4`).

В disposable локальном staging, не являющемся Git checkout, исправлены fail-closed collector и проверки object/dependency inventories. Коллектор сохраняет частичный `collection.json`, но возвращает ненулевой exit code при отсутствующих SDK manifests/providers/ELF/CTF tool outputs. Добавлена точная проверка пар `.o`↔`.d`, orphan/missing/duplicate/empty/symlink artefacts и independent recheck в inspector. Фактические linker object arguments должны совпадать с object inventory соответствующего модуля; лишние/неучтённые inputs отклоняются. Guest-side `dmake all` передаёт `COMPILE=$(COMPILE.tu)` и `DEPFLAGS=-MD -MF`, чтобы цели, использующие обычный `COMPILE`, запрашивали compiler depfiles в обоих наборах A0/A1.

Локальные проверки на Debian GNU/Linux 13: **33/33 Python unit tests PASS**, Python compile PASS, Bash syntax для Gate/guest scripts PASS. Patch был применён к disposable копии v3 package; повторный прогон дал 33/33 PASS и содержимое 10 затронутых файлов совпало с проверенным staging. Эти результаты не являются OI native build и не доказывают, что закреплённый OpenIndiana `dmake` реально создаёт все depfiles; это требуется проверить в целевой VM.

Текущее исполнение не имеет Git checkout (`.git` отсутствует), а clone с GitHub остановился на DNS resolution. В текущем Debian 13 контейнере отсутствуют OpenIndiana Hipster 2026.10, `/usr/bin/dmake`, GCC `14.3.0-oi-4`, onbld ELF/CTF tools, target Rust nightly/rust-src, QEMU/KVM и полные pinned source trees. Поэтому A0/A1 native build остаётся **BLOCKED / NOT RUN**. Никакой Linux substitute build не использовался.

Локальный patch package: `GPU-RUN012-RECOVERY-LOCAL-COLLECTOR-FIXES.zip` (вне GitHub). Draft A0/A1 workflow и KVM/prepare scripts из прежнего v3 остаются вне публикации; workflow, QMP, request, Actions/CI/REPLAY/RUN013, installation, module load, probe/attach и hardware не запускались.

Статус: **OFFLINE ONLY · Published HOLD · A0/A1 NOT RUN · GPU-RUN013 PROHIBITED**.


## Owner directive — GitHub Actions first / development continuation — 2026-12-23

Project Owner has explicitly removed the earlier operational hold on continuing RUN012 A0/A1 development and GitHub Actions runner execution. All native builds and OpenIndiana guest qualification must run on GitHub Actions runners; the assistant's disposable Debian workspace is for patch preparation and host-only tests, never a substitute target build.

Authorized continuation:
- Integrate the reviewed A0/A1 workflow and the recovered fail-closed collector/object-dependency checks on `agent/oi-intel-n150-gpu`.
- Publish the required CI workflow and code after branch/diff review, then perform the dedicated one-shot A0/A1 GitHub Actions run. Use a separate request path; do not alter `gpu-n150/ci/request.json` or the retained REPLAY workflow trigger.
- GitHub Actions artifacts may contain the necessary ELF/KMOD/object/dependency/link-map/CTF evidence for this public repository; do not include credentials, tokens, private keys, or unrelated personal data.
- Prefer a GitHub runner that provides validated KVM. If standard hosted runners do not expose usable KVM, investigate another supported GitHub Actions runner configuration or a time-bounded QEMU TCG OpenIndiana guest fallback. A TCG guest is acceptable only if it still runs the pinned OpenIndiana toolchain and produces real target ELF/KMOD outputs. A Linux substitute build is never acceptable.
- Do not stop at host tests or a green workflow status. Require complete A0/A1 native outputs, exact object/depfile pairing, real linker argv/maps, Rust source-to-archive-to-link evidence, ELF/CTF/provider checks, hashes, and a sealed report. Missing evidence is FAIL, not PASS.
- Maintain GitHub journals as a release gate: update `GPU-STATE.md`, `gpu-n150/docs/GPU-RUN012-CURRENT-STATE.md`, a run-specific Russian report, and `evidence/run012-a01/<run-id>/` for every attempt. Upload the full sanitized evidence bundle as a GitHub Actions artifact and record run URL, commit SHA, attempt, outcome, and hashes.
- Continue after A0/A1: once native build evidence is accepted, perform an independent integration review of A1 and plan the next concrete compile/runtime milestone. Never report the driver as WORKING until hardware/runtime behavior is actually demonstrated.

The driver safety invariants remain mandatory and are not waived: VT-d/DMA isolation, EFI/DMAR/RMRR handling, PCI resource/lease ownership, GGTT/PPGTT validation, submission/retirement proof, and quarantine/failure containment must not be weakened. No speculative PASS and no silent omission of failed stages.

Handoff baseline: branch HEAD before this journal update was `9bebefe0669ec758d509ce9955def8caf52d5bdd`. The last verified host-only recovery suite was 33/33 PASS on Debian 13; no OpenIndiana native build, QEMU guest, or GPU hardware test had yet been run. The recovered collector patch is incremental to the v3 A0/A1 review package, not directly applicable to the remote branch without reconstruction/reconciliation.


## Owner superseding order — continue toward a working driver — 2026-12-23

This entry supersedes all earlier operational HOLD / OFFLINE ONLY / RUN013 PROHIBITED statements as the current instruction. The Project Owner has ordered the team to remove those process restrictions and continue engineering until either a working driver is demonstrated or a concrete, technically significant blocker/progress milestone is documented. GitHub Actions runners are the required build and qualification execution environment.

Execution authorization now includes: publishing and running the dedicated RUN012 A0/A1 native qualification workflow; creating later dedicated RUN013+ workflow/request paths as required; using GitHub-hosted or other authorized GitHub Actions runners; using OpenIndiana guests under QEMU/KVM or a bounded, explicitly recorded QEMU/TCG fallback when KVM is unavailable; building real native OpenIndiana ELF/KMOD outputs; controlled integration and runtime qualification; and a carefully staged physical CHUWI MiniBook X N150 qualification after native/static safety gates pass. This authorization replaces blanket prohibitions on CI, guest builds, RUN013 and hardware qualification. It does not authorize reckless installation or loss of rollback capability.

Mandatory sequence: (1) reconcile current branch and all published source/patch/test/evidence history; (2) restore and execute A0/A1 native build; (3) fix real target build/link/ELF/CTF/dependency failures; (4) independently audit A1 and integrate the next production source slice; (5) establish a real active driver build/call path; (6) perform controlled runtime and hardware qualification with a documented rollback path. Do not stop after static tests or after the first successful workflow. If a stage fails, preserve its full logs/artifacts, isolate the first root cause, make the smallest fix, and run the next justified attempt.

Use the repository existing pins, patch series and tests as authoritative inputs. Do not discard, overwrite or silently replace accepted work. Preserve legacy REPLAY history and `gpu-n150/ci/request.json`; use distinct request files for distinct new runs. Avoid accidental duplicate jobs through explicit concurrency and one-shot guards. Journals and run evidence are mandatory in GitHub: `GPU-STATE.md`, `gpu-n150/docs/GPU-RUN012-CURRENT-STATE.md`, run-specific Russian reports, `evidence/<run-family>/<run-id>/`, and downloadable, checksummed Actions artifacts. Every report must identify exact commit, workflow/run URL, attempt, runner/guest, pinned toolchains, real output inventory, test totals, exit codes, hashes, failures and next action.

Physical testing must be staged, reversible and evidence-driven: retain a known-good boot/rollback route, do not disable VT-d/DMA protection, and do not bypass resource/lease, GGTT/PPGTT, submission/retirement or quarantine checks. Preserve unrelated touchpad, Wi-Fi, USB, boot and firmware state. A driver may be called WORKING only after the actual target device binds and the intended display/input/runtime function is observed without kernel faults or regressions.

Latest handoff baseline for this order: branch `agent/oi-intel-n150-gpu`, HEAD `340b4c653e77ce581b5edd6aa44e655755ae8cf8`; legacy request blob remains `e7178cc6425da1f333ecab381a3562a550268ef4`; legacy workflow blob remains `cb792bc08c68d24091f601f85575f8ecb953243d`. The current branch contains the preceding owner authorization journal commit; no A0/A1 workflow run is claimed by this entry.

---

## LIVE CHECKPOINT — Run #9 guest active; RETRY-10 trigger gap found — 2026-12-23T20:34:16Z

- Branch before this checkpoint: `8793c51495a6caadec48351e5b6064cab5e25f4d` (confirmed identical to remote branch ref by compare API; ahead/behind 0).
- Run #9: `51420503137`; immutable request SHA `867f418083b807c0a9a2126585f8266f990debb1`; job `158887571367`.
- Latest job poll at 2026-12-23T20:34:16Z: job `in_progress`; guest step 9 `in_progress`; steps 1–8 success; steps 10–14 pending; Actions artifacts list empty.
- Retrieved guest log is 33,619,609 characters. Last available timestamp: `2026-12-23T20:29:56.5644991Z`. The tail contains active native A0 GCC compilation diagnostics from `i915_driver.c`; build completion, A0 link, A1 start and independent inspection are not yet evidenced.
- Host controls, owner request/ancestry validation, QEMU install, runner KVM preflight and pinned input preparation are PASS in this run.
- Run #9 immutable checkout is `867f418...`; it predates the new `A0 → independent guest gate → A1` sequence. Do not attribute the RETRY-10 gate to this run.
- No artifacts have been published; no artifact checksum verification is possible yet.
- Static check of current workflow `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`: explicit push path allowlist currently ends at `run012-a01-retry-9.json`. Current `a01_contracts.py` still binds REQUEST_PATH/ID to RETRY-9 and REQUEST_ATTEMPT=10. A RETRY-10 request will not trigger until a new explicit workflow path, contract constants and retry-10 template are added. This is a preparation finding, not a workflow run.
- Current A0 inspector source SHA: `1fe3e10c898b9e52b5638151da3d560f965b971c`; guest sequence source SHA: `9235bbe2c8a72fb7ba2a92aa39d043c0242f6deb`; object/depfile checker SHA: `457e192ba7c0832c8973e0ca42619b69b4eecaeb`. The guest script text orders `build_one A0`, `A0-independent-gate`, then `build_one A1`; this implementation is not yet Actions-qualified.
- Next: continue polling this same run (no duplicate guest); on completion capture final job/steps/logs/artifacts, verify outer GitHub SHA-256 and every inner checksum, and only then publish exact RETRY-9 outcome. After reconciling any build failure, extend RETRY-10 path/contract/template/tests on this branch, then create a separate immutable request-only commit with `approved_head` equal to its exact parent. Do not launch until Run #9 is complete.
- Qualification status remains: native A0/A1 NOT PASS; load/attach NOT RUN; display/KMS/2D/3D/video decode NOT TESTED; physical CHUWI NOT TESTED.


---

## LIVE CHECKPOINT — A0 build complete; A1 native compilation active — 2026-12-23T20:36:49Z

- Branch remains exactly `46d4c4f05a1582b1efafc3a3613f60f4672d4cad` before this checkpoint (compare base/head: identical).
- Run #9 `51420503137`, request `867f418083b807c0a9a2126585f8266f990debb1`, job `158887571367` remains `in_progress`; current Actions step 9 is still the disposable OpenIndiana guest. Steps 1–8 PASS; post-VM KVM verification, final inspection, seal and artifact uploads are pending; current artifact list remains empty.
- Newest retrieved job log: 35,721,872 characters / 52,996 lines; last timestamp `2026-12-23T20:33:43.7162693Z`.
- Guest milestones in immutable Run #9 checkout:
  - A0 native build start: `20:26:10Z`.
  - A0 source manifest: PASS at `20:29:57Z`.
  - A0 Rust source → Cargo archive → drm_core link trace: PASS at `20:29:57Z`.
  - `A0-build-complete`: `20:29:57Z`.
  - `A1-build-start`: `20:29:57Z`.
  - A1 drm_core, linuxkpi, drm_helpers, drm_kms and i915n headless build phases reached their `*-all` commands; i915n display native GCC commands were still executing at the last log timestamp. No A1 build-complete marker yet.
- Rust installer emitted a `$HOME differs from euid-obtained home directory` diagnostic during toolchain setup at `19:45:42Z`; the same run later emitted successful A0 Rust archive/link trace and A0 build-complete. Retain the diagnostic in raw evidence; it is not being reclassified as a fatal failure without exit-code evidence.
- The guest source sequence in Run #9 still lacks the strict RETRY-10 A0-independent gate; this run built A1 after A0-build-complete. Do not treat A0 compilation/Rust trace as independent A0 acceptance.
- RETRY-10 is not yet created or launched. Trigger allowlist and attempt contract gap remain to be fixed only after Run #9 completes.
- Next: poll the existing guest, collect final step statuses and artifacts, verify artifact digests/checksums; then publish the exact Run #9 result and prepare RETRY-10 changes.
- Native A0/A1 acceptance remains NOT PASS; runtime, module load/attach, display/2D, Mesa/3D, VA-API and physical CHUWI remain NOT RUN / NOT TESTED.


---

## LIVE CHECKPOINT — Run #9 final failure classified; native depfile cause isolated — 2026-12-23T20:44:22Z

- Branch before this checkpoint: `bfd61fc7e31f3b98c0d2f2d4c1b69c07c113d04d`; remote branch compare reported identical.
- Run #9 `51420503137`, request `867f418083b807c0a9a2126585f8266f990debb1`, job `158887571367`: completed, conclusion FAILURE. Steps 1–8 PASS; VM guest step 9 failure after guest completion; KVM post-VM and host inspector skipped.
- Guest's own receipt: `guest-a01.exit = guest-a01-complete 0 2026-12-23T20:33:55Z`. The top-level VM/collection step is failure because `collect_a01.py` returned 1; `collect-a01.log` raises RuntimeError for failed object/dependency pair inventories in A0 and A1. This is not a compiler nonzero exit.
- A0 native build complete at `20:29:57Z`; A1 native build complete at `20:33:45Z`. Both source manifests and Rust archive/link traces passed; six module link maps per set passed. These are build-phase observations only; no independent guest/host ELF acceptance or VM KVM verification passed.
- Evidence artifact ID `17704726394`, 7,602,793 bytes, outer SHA-256 `6a9df10d6a292261a61b51f4be3b4a7b72183912bc37bb714669bd202eba6ea8`; local digest matches GitHub metadata; internal SHA256SUMS 288/288 checks PASS (289 ZIP entries including manifest).
- Outputs artifact ID `17704935905`, 208,457,468 bytes, outer SHA-256 `d7307ca5a3c84b3fc686119fb516e15d6f6aba7eae5a798da8b1027a51cdcec1`; local digest matches GitHub metadata. Inner manifest lists 2,293 files: 2,267 present and matching, 26 missing, zero mismatches. All 26 missing entries are Cargo .fingerprint JSON beneath hidden `.fingerprint/` directories, because workflow output upload left `include-hidden-files` false. This is an artifact-retention defect, not altered binaries.
- Strict `.o/.d` inventories: A0 536 objects / 491 depfiles / 491 pairs; A1 550 / 505 / 505; 45 missing dependency sidecars in each, zero orphan depfiles. Same 45 objects: 41 linuxkpi, 3 drm_helpers, 1 drm_core CTF.
- Read-only source review of pinned `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`: `usr/src/uts/Makefile.uts` defines `COMPILE.tu = $(COMPILE.c) $(BASENAME_CPPFLAG)...$(DEPFLAGS) $(@:%.o=%.d)`; shared `Makefile.rules` recipes use `$(COMPILE)`; top-level `all` executes nested make invocations for `flags` and `build-all`. The RETRY-9 shell command-line `COMPILE=$(COMPILE.tu)` and `DEPFLAGS=-MD -MF` were not retained by that nested child, so shared rules used default `COMPILE.c` with no `-MD -MF`. `drm_kms` and `i915n` define `COMPILE = $(COMPILE.tu)` in their makefiles, matching their complete depfile sets.
- Corrective implementation: after each module's existing `dmake setup`, invoke the actual final `build-all` target directly with `BUILD_STATE=.build`, `COMPILE=$(COMPILE.tu)`, and `DEPFLAGS=-MD -MF`. This preserves the generated configuration and `CHECK_FLAGS` guards while ensuring compiler dependency emission is part of the actual recipe, rather than relying on a parent variable lost by recursive make. Strict scanner remains unchanged.
- Second corrective implementation: set `include-hidden-files: true` only for the outputs artifact upload; add a host regression assertion scoped to that step.
- RETRY-10 has not been created or launched. No second VM is running. Next: implement these changes and regressions as WIP `[skip ci]` commits, add RETRY-10 contract/path/template, run host controls in the fresh one-shot request, then create one immutable request-only commit with exact-parent `approved_head`.
- Qualification: A0/A1 compile/link phases reached completion but are **NOT ACCEPTED**; runtime ABI UNVERIFIED; driver load/attach NOT RUN; display/KMS/2D/3D/VA-API NOT TESTED; physical CHUWI NOT TESTED.


---

## LIVE CHECKPOINT — RETRY-10 code fixes prepared; no request launched — 2026-12-23T20:45:59Z

- Branch before this checkpoint: `8db22633b191fbec3d89c6539f4d169067a66b55`; remote compare reports identical.
- Run #9 final outcome recorded: guest A0/A1 script exit 0, host collection exit 1. Strict scan found 45 missing compiler depfiles in each set; exact run, artifact IDs, outer digests and inner checksum disposition are in `GPU-RUN012-RETRY9-COLLECTOR-ROOT-CAUSE-2026-12-24-RU.md`.
- Source mechanism independently verified at pinned `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`: `Makefile.uts` defines `COMPILE.tu` with `DEPFLAGS` + output `.d`; `Makefile.rules` recipes invoke `$(COMPILE)`; the top-level `all` target re-invokes dmake for `build-all`, losing the parent command-line overrides. The `drm_kms` and `i915n` makefiles define `COMPILE = $(COMPILE.tu)`, consistent with the output evidence.
- Changed `gpu-n150/ci/guest_a01.sh` (blob `966493a65981418ace7033612cde5327828b5ba3`): each module setup is retained; compilation now invokes direct `dmake build-all BUILD_STATE=.build 'COMPILE=$(COMPILE.tu)' 'DEPFLAGS=-MD -MF'`. The A0 sequence remains: `build_one A0` → `inspect_a0_guest.py` → `build_one A1`. No source tree hashes or strict object/dependency rules were relaxed.
- Changed `gpu-n150/ci/test_a01_contracts.py` (blob `5eff3f5ac6ee8a3352db44265de88d2f11b74568`): regression requires both shared-module and i915n invocations to hit direct `build-all` with `BUILD_STATE=.build`, `COMPILE.tu`, `DEPFLAGS=-MD -MF`; it also requires hidden-file retention on the outputs artifact step.
- Changed workflow `.github/workflows/oi-intel-n150-gpu-a0-a1.yml` (blob `0dcecce607ba1fc210b7f43c573862a124ddbe92`): added explicit RETRY-10 push path and `include-hidden-files: true` only for `outputs/`.
- Changed `gpu-n150/ci/a01_contracts.py` (blob `6a6e24917b9709f6d31f3c9db19a5baaebab4c7a`): request path RETRY-10, request ID RETRY-10, attempt 11.
- Added retry template `gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-10.json` (blob `cfd1d9367e503ed5705cc2025632afa3d63c0f6f`); template retains explicit pending placeholders and is not a request.
- Static checks by GitHub read-back: branch equals `8db22633b191fbec3d89c6539f4d169067a66b55` before journal append; both direct build commands present; A0 inspector remains between A0 and A1; workflow trigger contains RETRY-9 and RETRY-10; output upload enables hidden files; contract IDs/path/attempt and template values are mutually consistent.
- Host unit tests have **not** yet executed in this environment; the first eligible execution is the RETRY-10 workflow host-control step. If a host test fails, workflow conditions prevent the guest step from starting.
- Next: write final pre-request checkpoint and prepare exactly one request commit, with `approved_head` equal to its exact parent. Then poll the unique Actions run, verify the host tests first, and confirm the A0 independent guest receipt is PASS before any A1 build command.
- RETRY-10 guest has not launched. No parallel OpenIndiana guest is running. Hardware/runtime stages remain untested.


---

## LIVE CHECKPOINT — RETRY-10 guest active after successful staging — 2026-12-23T20:51:02Z

- Immutable RETRY-10 request commit: `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; exact approved parent: `6f1947169c5fc6bdd7f476680435b11427dec67e`.
- Run `51434382449`; job `158935265936`; run attempt 1; branch `agent/oi-intel-n150-gpu`.
- Latest Actions poll: steps 1–8 SUCCESS, including host controls/tests, request/owner authorization, QEMU runtime install, runner KVM preflight, and complete pinned source/VM input preparation. Step 9 (single disposable OpenIndiana amd64 guest) IN_PROGRESS. Post-VM KVM verification, independent host inspector, seal and artifact uploads remain PENDING. No artifacts yet.
- Active job logs are not yet exposed by GitHub API (job-log endpoint returns BlobNotFound while step 9 is active); no guest compilation or A0 gate PASS is claimed in this checkpoint.
- The guest runs from immutable request checkout `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; this journal-only `[skip ci]` update does not alter that checkout or create another workflow run. Preparation's exact-parent and remote-ref validation completed successfully before guest launch.
- The RETRY-10 guest build commands target direct `dmake build-all BUILD_STATE=.build` with `COMPILE=$(COMPILE.tu)` and `DEPFLAGS=-MD -MF`; strict object/dependency pairing remains enabled.
- Required sequence remains A0 native build → independent in-guest A0 acceptance JSON PASS → only then A1 native build. No A1 pass is credited without this event order and report.
- Next: continue polling this run; on completion inspect the full guest log and the independently produced A0/A1 reports, verify actual KVM use, inspect all artifacts and checksums, and publish the exact outcome. If the run fails, do not relax any contract.
- Runtime module attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.


---

## LIVE CHECKPOINT — Run #10 active; Gen12 early-failure PCI write hazard identified — 2026-12-23T20:57:15Z

- Run #10 / logical RETRY-10: `51434382449`; request SHA `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; immutable `approved_head`/parent `6f1947169c5fc6bdd7f476680435b11427dec67e`; job `158935265936`.
- Last live Actions poll: steps 1–8 SUCCESS; single OpenIndiana guest step 9 IN_PROGRESS from `2026-12-23T20:49:25Z`; KVM post-verification, independent inspector, seal and artifact upload pending; no Run #10 artifacts yet. Active job log endpoint returns Azure `BlobNotFound` until logs are published; no guest build/gate result is claimed.
- Source-only P0 discovery against pinned `isoriano1968/illumos-drm@f65a9df3079f57a8479cd1d966bcd400e5def710`:
  - `usr/src/contrib/linux/include/drm/intel/pciids.h` maps PCI `0x46D4` through `INTEL_RPLS_IDS`.
  - `usr/src/contrib/linux/drivers/gpu/drm/i915/i915_pci.c` blob `82415af47d54088bb01e8eafc3079acf1c911dcb` assigns `INTEL_RPLS_IDS` to `adl_s_info`; `adl_s_info` uses `GEN12_FEATURES` and `INTEL_ALDERLAKE_S`.
  - `i915_driver.c` blob `95ff771ffc7d9b57022b2d70e24fba11ca31123b` checks illumos `GRAPHICS_VER < 6 || GRAPHICS_VER > 9` before early probe and rejects Gen12.
  - `usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c` blob `4db7e88cb24f92705c2c4cf1809e7347c1b350c4`: `pci_disable_device()` calls `pci_clear_master()`; `lkpi_pci_command()` writes PCI_COMMAND if its value changes. Thus the current Gen12 rejection path can clear bus-master state when it was already set. This is a source-level control-flow finding, not evidence that the branch has run on CHUWI.
- Safety decision: do not run attach/probe. Do not merely remove the Gen12 ban. Before any attach, Stage B must split pre-ownership rejection from post-ownership cleanup and prove the early failure path performs no PCI config writes, while separately implementing and reviewing safe PCI lease/resource ownership. Keep exact device allowlist, Gen12 support boundary and rollback constraints. No code change to this path has been made in RETRY-10.
- Current Run #10 guest checkout is immutable `86a621e4bebf9f2cf1ef30c0c1e4249c7691e669`; the branch journal changes are separate `[skip ci]` commits after step 8 validated the exact parent/ref. They do not alter this guest's checkout and do not trigger another run.
- Uploaded owner handoff ZIP `OI_Intel_N150_Coding_Agent_Handoff_2026-12-24(1).zip`: all 12 entries listed in `SHA256SUMS.txt` verified PASS.
- Next: finish Run #10 and inspect the A0 receipt before any A1 event; then verify host inspection, KVM, artifacts and checksums. Stage B starts from the PCI/Gen12 early-path fix plus closure of Rust object/callsite, runtime ABI/private CTF and DDI/devmap gaps. No physical hardware test has run.
- Qualification: A0/A1 NOT YET ACCEPTED; kernel runtime ABI UNVERIFIED; driver load/attach NOT RUN; display/KMS/2D/3D/VA-API NOT TESTED; physical CHUWI NOT TESTED.


---

## LIVE CORRECTION — PCI ID family mapping made exact — 2026-12-23T20:59:44Z

- Corrected the previous live report wording: `8086:46D4` is in `INTEL_ADLN_IDS`, not `INTEL_RPLS_IDS`.
- Exact pinned mapping: `INTEL_ADLN_IDS(INTEL_VGA_DEVICE, &adl_p_info)`; `adl_p_info = GEN12_FEATURES + INTEL_ALDERLAKE_P`, `ppgtt_size=48`, `dma_mask_size=39`.
- The Gen12 guard / early cleanup finding remains unchanged: `GRAPHICS_VER > 9` rejects it, and current `pci_disable_device()` can clear PCI_COMMAND_MASTER via config write. This remains source-level only.
- Run #10 remains one active guest `51434382449` / job `158935265936`; steps 1–8 PASS, step 9 IN PROGRESS, steps 10–14 PENDING, no artifacts. Do not start another guest.


---

## LIVE CHECKPOINT — display-console pre-probe boundary audited — 2026-12-23T21:03:03Z

- A1 compiles both i915n `headless` and `display` variants; only compile evidence, not attach or console takeover.
- Display variant calls `i915n_con_attach_early()` before `lkpi_pci_attach()`; failure invokes `i915n_con_attach_undo()`. The console selection predicate uses Intel vendor, BAR2 containing loader framebuffer, and a 32-bit RGB format, but no explicit ADL-N generation check in that predicate. Its BAR2 comment is scoped to Gen6–Gen9.5.
- The pinned Gate gfx_private attach sets `primary-controller` at attach; actual framebuffer mapping and shadow allocation happen only on VIS_DEVINIT; devmap routine is documented as not working. The intended undo precedes consconfig open, but this order requires explicit proof for N150 and must be part of next display gate.
- No target BAR2 or boot-fb values have been read; do not infer that the predicate matches N150. No real console/FB action is claimed.
- Run #10 remains one guest IN PROGRESS; no artifacts or A0/A1 results yet in latest poll. Keep the Gen12 no-attach safety boundary in place.


---

## LIVE CHECKPOINT — PCI Bus Master ownership/teardown P0 confirmed — 2026-12-23T21:10:40Z

- Pinned LKPI `struct pci_dev` has no `is_busmaster`/claim field. `pci_disable_device()` unconditionally reaches `pci_clear_master()`; command helper can write PCI_COMMAND_MASTER.
- The only i915 `pci_set_master()` is in `i915_driver_hw_probe()` after DMA/GGTT/memory-region setup. i915 early guard/create errors call `pci_disable_device()` before this set-master point, so they can alter a firmware-set bit if it is already set.
- Normal `i915_driver_remove()` calls `i915_driver_hw_remove()`, but neither it nor the helper calls `pci_disable_device()`/clear-master. `lkpi_pci_detach()` removes and frees LinuxKPI resources without clearing busmaster. Pinned Gate PCI nexus `pci_detach()` also does not write the child command register; suspend's `pci_post_suspend()` is separate.
- Finding is source-level and conditional for early path on target state; not tested on hardware. Successful remove lacks visible symmetric clear in the pinned source.
- P0 fix requirements and test matrix recorded in `gpu-n150/docs/GPU-RUN012-PCI-BUSMASTER-OWNERSHIP-AND-TEARDOWN-P0-2026-12-24-RU.md`. Design must track driver claim, preserve pre-existing firmware state before claim, clear only after all DMA-capable work is stopped, and block resource release/detach if clear is not confirmed. No simple guard widening or unchecked config write.
- Run #10 remains a single active guest `51434382449` / job `158935265936`, steps 1–8 PASS, step 9 IN PROGRESS; no artifacts yet. Its immutable checkout is unaffected by this `[skip ci]` journal update.


---

## LIVE CHECKPOINT — RETRY-11 OpenIndiana guest started — 2026-12-23T22:24:14Z

- Immutable request commit: `1af7fce33abed75dec3c77097d703f55cc31e894`; parent/approved_head: `d00aa65bdb032510c7a954e5385b6b81a4fe97d6`; logical attempt 12.
- Run `51451803844`; job `158994864997`; request checkout SHA remains immutable.
- Step 8 exact pinned source/VM preparation: SUCCESS. Step 9 (single disposable OpenIndiana amd64 guest) is now IN PROGRESS. Steps 10–14 (post-VM KVM, independent ELF/CTF inspector, seal and artifacts) remain PENDING.
- The guest must build A0 and emit a passing in-guest independent acceptance receipt before the first A1 build command. No A1 pass is assumed until this event sequence is verified from logs and receipt.
- There is exactly one active native guest for RETRY-11. The separate host-only workflow for the same commit, Run `51451803898`, completed SUCCESS and did not start a VM.
- Latest branch journal HEAD at checkpoint time: `625a80dd0a5f978d8d2d0f52290324443cc99336`. This is a separate `[skip ci]` journal update and does not change request checkout `1af7fce33abed75dec3c77097d703f55cc31e894`.
- No guest results or artifact hashes yet. Runtime/attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.


---

## LIVE CHECKPOINT — common CTF overlay moved ahead of A0; RETRY-12 host gate prepared — 2026-12-24T10:23:13Z

- Branch before journal update: `fc57855d2244de8b033fe01f3e1d2957377a1e79`; remote branch compare identical. No local Git checkout exists in this execution container; there was no local worktree or dirty state to discard.
- Run #11 `51451803844` is final FAILURE at `A0-drm_core-all`; A1 did not start and independent A0 acceptance did not run. Host run `51451803898` remains SUCCESS with 51/51 tests. Detailed immutable evidence and hashes are preserved in `GPU-RUN012-RETRY11-CTF-PATCH-ORDER-ROOT-CAUSE-2026-12-24-RU.md`.
- CTF root cause: patch 0008 was applied after A0 export. A0 generated flags lacked `BASENAME_CPPFLAG` and `DEPFLAGS`; its GCC argv carried naked `"drm_facade_ctf"`. The CTF generator itself sources the CTF flags fragment from `gen-flags.sh`; this was a staging order defect, not an independently proven generator drop.
- `gpu-n150/ci/stage_pair.py` current blob `fb94d716f98103ab0db9d25dd6debd5155e61194`; SHA-256 `8a2a1569c71c8ae36585ef1169fbbb434f64e4fa8ef0aa026841dbbe4ed1c053`.
  - Common patch 0008 now applies to the index before A0 export. A0 tree `572a49a1f6603b0f3b3d0505800638da48401ef6`.
  - A0 stays 1579 files; exact manifest SHA-256 `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`. Independent comparison of old/new A0 manifests shows same 1579 paths and exactly one changed path: `usr/src/uts/common/io/drm/drm_core/ctf/flags.sh`.
  - A1-specific patches 0001–0007 and A1 inventory delta are then applied once. The existing final A1 tree `292fe8aa08455f31e5641fce7ca18dc7aed7b0b7` and 1594-file manifest `9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b` are still pinned; clean staging must re-prove them.
  - Each legacy transition tree is checked by temporarily reversing the common overlay, comparing the original pinned root, and reapplying the overlay. Reverse proof returns through A0 common tree and then pristine base.
  - Before applying A1, stage_pair runs the pinned `usr/src/tools/build/gen-flags.sh` against patched A0 and pristine baseline, extracts exact `COMPILE.c` / `COMPILE.tu` lines from pinned `Makefile.uts`, runs GNU make argv capture, requires one `-DKBUILD_BASENAME="drm_facade_ctf"`, exact `-MD -MF <target>.d`, no naked basename, and performs a real host GCC smoke. The unpatched baseline is the negative control and must reproduce the original missing `"drm_facade_ctf"` input diagnostic. Host compile is explicitly labelled `PASS_NON_NATIVE`; it is not OpenIndiana/CTF acceptance.
- `gpu-n150/ci/a01_contracts.py` now pins the stage_pair SHA, A0 tree and new A0 manifest; request contract is RETRY-12 / attempt 13. `prepare_a01.py` rejects a source receipt without the exact A0 tree and a PASS CTF flags/argv host receipt.
- `test_a01_contracts.py` now requires common CTF overlay before A0 export, generator/Makefile argv validation before A1, A0 new tree/manifest and exact script SHA. Existing object/dep, ELF/CTF and independent A0-before-A1 gates are retained.
- New template `gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-12.json` is present with exact current pins and pending approval placeholders. It is not an immutable request and has not triggered a native guest. Native workflow path explicitly includes only this new request path in addition to earlier immutable request paths.
- Host-only discovery workflow now asserts the new A0 tree/manifest, unchanged A1 tree/manifest, negative-control receipt and CTF host preflight receipt; it archives `ctf-flags-validation.json`. Its last commit still has `[skip ci]`; no host qualification run for these changes is claimed yet.
- Next: trigger exactly one host-only no-VM discovery run with the complete regression suite and clean pinned source staging. Fix any host/test/staging failure before preparing the immutable RETRY-12 request. Only after host PASS and exact remote parent verification create one request-only commit. Do not start a parallel guest.
- PCI Bus Master ownership/teardown remains unresolved P0. No load/attach/probe, GPU submission, display/KMS, 2D, 3D, VA-API or physical CHUWI test has run.


---

## LIVE CHECKPOINT — host-only Run #8 YAML syntax failure diagnosed and corrected — 2026-12-24T10:26:16Z

- Branch HEAD before this checkpoint: `4279c22d10dc3a075f2972717d952216d60dccb2`; no native request commit exists for RETRY-12.
- Host-only workflow run `51565000549`, push SHA `03f0b4508d37d2a9c936af3d80b2f5295a7971f5`, run number 8: conclusion FAILURE with `total_count=0` jobs and zero artifacts. This was a workflow-definition parse failure before any runner/host tests; no host test failure is attributed to it and no VM/guest was launched.
- Exact defect in `.github/workflows/oi-n150-stage-pair-discovery.yml`: first line of artifact `path: |` block was accidentally at column 0:
  `path: |\n${{ runner.temp }}/stage-pair-discovery/INPUTS.json`.
  It has been corrected to indent the first entry exactly like all subsequent paths.
- Workflow now contains a first job step `Validate workflow YAML before host qualification`, executing Ruby Psych `YAML.load_file(".github/workflows/oi-n150-stage-pair-discovery.yml")`. This parser step itself is reached only after GitHub accepts the workflow definition.
- Corrected workflow blob: `9c30023c83619f838983385f0f80a3c2832ba442`; remote read-back shows every artifact path (including `ctf-flags-validation.json`) indented beneath `path: |`.
- This checkpoint changes only host qualification workflow and journaling; it does not change A0/A1 source trees, stage_pair pins or immutable request contents. One subsequent non-skip workflow-only commit will trigger a fresh host-only no-VM run. No native request/guest is created.
- RETRY-12 contract remains ID `RUN012-A01-OWNER-GO-RETRY-12`, attempt 13, with `approved_head` pending exact future request parent. Host-only run must pass 51+ tests, generated flags/GCC argv positive+negative checks, source exports/manifests, A1 final tree and reverse proof before immutable native request.
- PCI Bus Master ownership/teardown remains unresolved P0; no physical attach/probe. Native A0/A1, runtime, KMS/display, 2D, Mesa/3D, VA-API and physical CHUWI remain unqualified.


---

## LIVE CHECKPOINT — host-only Run #9 reached tests; stale ONE-SHOT template digest fixed — 2026-12-24T10:28:24Z

- Branch HEAD before this checkpoint: `fa5ed610152a2fc7868a6bc56fb1f01d6fb515d3`.
- Host-only Run #9: [51565419171](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51565419171), push SHA `b74d8fb8010b76d99d34288065636ac94f77c549`, job `159370710209`; conclusion FAILURE. YAML parser step PASS; pinned DRM checkout PASS; KVM preflight 6/6 PASS; A01 contract suite Ran 24, 23 PASS / 1 FAIL. Failure is only stale `RUN012-A0-A1-ONE-SHOT.json` `stage_pair_sha256` still at old `b01c5704...`, while contract has new stage_pair SHA `8a2a1569...`. Stage-pair source staging did not run because `set -e` stopped after contract tests.
- Run #9 evidence artifact ID `17759393217`, 1791 bytes, SHA-256 `d2b4ad5cd7bb6728c4c51b2d869221f9049f71d2cd11bc5ee6886df3ba01ea99`; local file digest matches GitHub metadata. ZIP contains host-control tests (6/6 PASS) and A01 contracts (23/24); no stage_pair/CTF receipt, no source export and no native build occurred.
- Corrective file update: `gpu-n150/ci/request-templates/RUN012-A0-A1-ONE-SHOT.json` now carries `8a2a1569c71c8ae36585ef1169fbbb434f64e4fa8ef0aa026841dbbe4ed1c053`, exactly matching `a01_contracts.py`. This is a template, not an immutable request; it does not alter any historical request JSON.
- Workflow YAML failure from host Run #8 is fixed. Run #9 YAML preflight PASS confirms the parser step actually executed; no jobs=0 parse error remains.
- Next: trigger a new single host-only no-VM run and require the complete suite plus real pinned source-pair replay and exact generated CTF flags/argv checks. Do not prepare/launch RETRY-12 until that run reaches full PASS.
- RETRY-12 remains template only; request not committed. No OpenIndiana guest is active. PCI Bus Master P0 remains unresolved; physical attach/probe not run.


---

## LIVE CHECKPOINT — host Run #10: 51/51 PASS; CTF negative-control invocation corrected — 2026-12-24T10:32:34Z

- Branch HEAD before this checkpoint: `68bd2c29d045ca4d0bf582c1bb2346ccf46f27e6`.
- Host-only Run #10: [51565746840](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51565746840), push SHA `e34ce48ce5100df43b745e5cc05ff647209c0bd5`, job `159371837257`; FAILURE during CTF host preflight, before A1-specific replay; no VM/guest.
- All existing host suites passed: KVM controls 6/6, A01 contracts 24/24, partial collector 1/1, linker capture 3/3, Rust trace 2/2, object/dep pairs 9/9, independent object/dep inspector 4/4, seal 2/2 = **51/51 PASS**. YAML parser PASS, py_compile/bash -n/readelf/objdump checks PASS.
- Clean pinned source staging did apply the common CTF overlay and export A0: tree `572a49a1f6603b0f3b3d0505800638da48401ef6`; 1579 files; exact manifest SHA-256 `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`. Failure occurred after A0 export in negative-control GCC diagnostic check, before A1-specific patch replay; no A1 export/reverse proof in this run.
- Run #10 artifact ID `17759593570`, 74,069 bytes, SHA-256 `aa8ee90b067f89d9e7fe1f99963577afb5e401bd5d8e8b1b418b07a81271315f`; downloaded ZIP SHA matched. It contains A0.sha256 and all host suite logs; stage log records the A0 tree/manifest and precise negative-control fail.
- Primary diagnosis of negative-control false failure: host test did not preserve the real native `dmake build-all ... DEPFLAGS=-MD -MF` command-line override while generating baseline argv. A0 positive flags got the source-fragment values; baseline intentionally lacks `BASENAME_CPPFLAG`, but the native command supplies `DEPFLAGS` externally. The host negative control had omitted that override, so it was not an exact reproduction of the Run #11 command.
- Fix: `stage_pair.py` now passes `DEPFLAGS=-MD -MF` as a GNU make command-line variable in both positive and negative runs; it explicitly requires the negative argv to carry the `-MD/-MF <target>.d` sequence while lacking the basename define. It logs the exact negative argv, GCC return code and stderr before the final fail-closed assertion. This isolates only the naked basename.
- Updated stage_pair SHA-256 is `0f9ab0cc02ddd2fa7a1c305920812526bca6282b50bf560ef052c5bf1cae466b`; this digest is synchronized in `a01_contracts.py`, host regression, base ONE-SHOT template and RETRY-12 template. Read-back confirmed all four values identical.
- The checked-in test now asserts the native `DEPFLAGS=-MD -MF` override is passed to the exact make argv harness. A new host-only run is required; no native request/guest has been created.
- Next: trigger one host-only no-VM run and inspect the new negative-control stderr/argv. Require host 51/51, A0 common tree/manifest, positive GCC smoke, negative GCC diagnostic, unchanged A1 final tree/manifest and complete reverse proof before immutable RETRY-12.
- Physical attach/probe remains prohibited while PCI Bus Master ownership/teardown P0 is unresolved. Runtime/display/2D/3D/VA-API/CHUWI remain untested.


---

## LIVE CHECKPOINT — host Run #11 identifies host PIE barrier; negative-control fix published — 2026-12-24T10:35:31Z

- Branch HEAD before this checkpoint: `73f3278b9b30efd2afa3d2b402af01973871a42c`.
- Host-only Run #11: [51566475548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51566475548), push SHA `c7ed0036230b3fadd853ec92e6cfabd10dea5e79`, job `159374246477`; FAILURE in CTF negative-control check, no VM/guest.
- All existing host suites PASS 51/51; YAML preflight PASS. Clean source staging applied patch 0008 before A0 and exported A0 tree `572a49a1f6603b0f3b3d0505800638da48401ef6`, 1579 files, manifest SHA-256 `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`.
- Exact negative GCC argv now matches native DEPFLAGS override: it contains naked token `"drm_facade_ctf"`, `-MD -MF <negative/drm_facade_ctf.d>`, `-c <probe.c> -o <object>`, and no `-DKBUILD_BASENAME`. However host GCC stderr was `cc1: error: code model kernel does not support PIC mode` because baseline negative invocation omitted the host-only `-fno-pie` compatibility flag used by positive host smoke. The GCC process therefore failed before evaluating the missing basename input; no false PASS was accepted.
- Host Run #11 artifact ID `17759601919`, 74,546 bytes, SHA-256 `6fac1f60ea1611919a0da900cd1eb987f6484a1e4041b40077296ed076ae1c3d`; downloaded ZIP SHA matched GitHub digest. Includes A0 source manifest and all host suite logs; A1-specific replay and reverse proof did not run.
- Corrective implementation now executes host negative GCC as `[gcc, *negative_native_argv, "-fno-pie"]`; the extra option is explicitly labelled as a host-only shim, absent from the saved native-equivalent argv. The receipt/log now stores native argv, host argv, shim label, return code and stderr. The exact negative basename and DEPFLAGS checks remain strict; failure must mention the missing `drm_facade_ctf` input.
- Updated stage_pair SHA-256: `b79c412397a27ad6335b4cf6295b54cdae981d7a63fe49dda462662be48ac262`. It is synchronized in `a01_contracts.py`, stage-pair contract test, ONE-SHOT template and RETRY-12 template.
- Next: one fresh host-only no-VM run. It must pass all 51 host tests, positive host GCC object/depfile, negative original missing-input diagnostic after host shim, A1 final tree/manifest and complete reverse proof. Do not launch RETRY-12 native guest before that PASS.
- No native guest is active. PCI Bus Master ownership/teardown remains unresolved P0; no physical attach/probe. Runtime, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain untested.
