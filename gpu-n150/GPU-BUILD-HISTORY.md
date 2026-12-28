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

Тимлид восстановил состояние после 17057c57. [OpenIndiana №11](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52306499965) прошла целиком, Paired 161766076490 и Stock 161766076965. На Linux сверены четыре ZIP, повторена проверка двух профилей, клиентов и 40 ELF. [Решение и состояние](run012/tl13/02-STATE-RU.md), [оригиналы и суммы](run012/tl13/evidence/run11.json). Статика принята. Физическое испытание, установка и RUN013 остаются на HOLD. Новый запрос CI не отправлялся.

[Задание TL13](run012/tl13/01-AGENT-RU.md) в рамках RUN012. Начать с `python3 -IB gpu-n150/run012/tl13/coverage.py` из корня Git и воспроизводящего теста. Стенд использует 2 объекта и 64 байта, Mesa на CPU дала 9 объектов и 768 байт. В параллельной работе нужны поддержка Gen12, владелец, IDLE и DRAIN, ответ в исходное открытие, независимый возврат и графический стек. Не повторять №11 без изменения входов.

Последний отказ №10 — импорт memcmp в LinuxKPI. Исправление 6131e98e подтверждено на Paired №11 для A0 и A1. Воспроизведение из корня Git с абсолютными каталогами входа IN и нового выхода OUT — `bash gpu-n150/run012/tl12/recheck.sh "$IN" "$OUT" 52306499965 f7736daf4cb38e95ff26b3ae130e4a4591bbbb12 d95889f5dbb63419363d461a96750e6948e04fa0` и `python3 -IB gpu-n150/run012/tl13/check_native11.py "$OUT/review.zip"`.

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

Репликация e97fa251, run 52249025280, attempt 1, review-head 69dbc348. Повторная упаковка на Linux из сохранённых результатов OpenIndiana. Сверены ELF, CTF и вызовы. Различие dev_info 1304 и 720 исключает смешение профилей. Соответствие активной ОС Chuwi не проверено.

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

Архивы №4 на момент сверки доступны.

- [TL11-stock-evidence-52140510089-1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089/artifacts/17996070749) SHA-256 f59832559b88e6ce8b9365b562642260b6ff7babe72593a5ba5d1fe4105b0e4b, до 2027-01-26T19:22:06Z
- [TL11-paired-evidence-52140510089-1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089/artifacts/17995685126) SHA-256 833fb55dc7fed73ea24d3dc3f6d91d697d1c02fa7beecf9d6165589ebd054df2, до 2027-01-26T19:13:34Z
- [TL11-paired-native-52140510089-1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52140510089/artifacts/17993939704) SHA-256 d012c488c8fabb0f9a62801504028a8a36f6792f9e75e9ed38b0b56c9a403496, до 2027-01-26T19:13:37Z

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

В попытке 1 проверены stock 161207419852 и paired 161207420167. Проверены хеши всех пяти архивов вместе с Linux №14, 10 локальных тестов прошли. [Протокол и SHA-256](run012/tl11/evidence/tl-review-oi3-linux14.md). Последняя задача от 22:59 остаётся открытой. Из корня репозитория проверить `git log -3 --oneline` и статус №4. Сохранить результат повторной проверки GEM на A0/A1 и пройти нативную квалификацию исправленного кандидата. Не дублировать активный запуск. Физический запуск HOLD.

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

Linux №12 attempt 1, артефакт 17985019140, SHA-256 `eae631f8445d1b0962147dac3fe0ecfeed7b47761c5487c57a4eaae11ef9b3d2`. [Marco №4](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/52132199678) PASS на Xvfb. В OpenIndiana №2 использован stock-native 17985602555 для независимой проверки mapfile и argv ld. Для paired первая ошибка в gfxp_fb.h на строке 27. Числовой код возврата здесь не подтверждён. Полные SHA исходников и запросов, workflow, ссылки, время истечения, попытки и SHA-256 по каждому артефакту — в ci.json по ссылке выше.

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

Владелец разрешил локальную разработку и использование GitHub Actions для необходимых сборок и недоступных локально проверок, включая изолированную OpenIndiana. Прежний запрет CI в ранних поручениях заменён. Доступ к физическому Chuwi отдельно не выдавался. Не запускать повторно старый RETRY-21.

В архиве 46 файлов, при проверке распаковки совпали 45 контрольных сумм и сам манифест сумм. Новые вспомогательные 04-RESUME.sh и 05-ABI.sh подготовлены, но не исполнялись в сессии передачи. Последняя проверенная нативная сборка — TL05, Actions 51994898521 attempt 1, success. На момент подготовки новых запусков нет.

На 715b38bb последняя запись подтверждает 63 сценария на вариант до расширения. Сначала сверить более новые результаты. Далее из актуального Git выполнить bash "$v/integrate.sh" "$base" "$ten" "$next/integration" "$inputs" full по 03-RESTORE-RU.md, подтвердить 7 × 12 случаев на A0 и A1, проверить desktop с новым view, пересобрать C и Rust после правки LinuxKPI, проверить lkpi_npe_dormant и i_ddi_npe_buffer_v1. Продолжить до реальной работы Iris, 2D, 3D, MATE и iHD. Аппаратное исполнение не подтверждено.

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

## GPU-RUN012 · TL05 · 26.12.2026 · Кандидат RETRY-20, нативная проверка ожидается

RETRY-19 принят отдельно. RETRY-20 до появления фактического результата имеет статус NOT RUN. Пара на одном non-DEBUG SDK c893, без экспериментального Gate.

- Общее промежуточное дерево 5ea54096a9e56f7e96f7152dda31df0e73fa1faf.
- A0 2d58822c3dd5d1eeb0098988ea56d4e0cf2455c7, 1579 файлов. Отдельная ветвь 0018, затем её точный откат.
- A1 4e5712ab1ef05081b571e06b5b77eb79de073f6f, 1594 файла. Только здесь 0001–0007, inventory, 0014, 0016 и 0019.
- DDI A1 a11e5592f13e2ec7975a7a5e804fefe023836494. A0 сохраняет исходный vendor. Cargo.lock обоих вариантов идентичен соответствующему варианту RETRY-19.

На хосте сверены файлы, режимы, SHA-256 и Git blob. Исправлены устаревшие ожидания порядка патчей, стенд PCI и пропуск проверки старого drm_kms. Выполнены 61 локальная проверка CI без VM и отдельный контроль смешения версий. Числа 158/292 и 165/299 для нового нативного запуска пока только ожидаются.

## GPU-RUN012 · TL04 · 26.12.2026 · RETRY-19 PASS · P0 открыт

Ветка agent/oi-intel-n150-gpu. После базы `904b19899cdbf4bd166b5916a706d626cb3da1b9` опубликован коммит кода `3843fe15cc7544198c26b7e3c0d73719e2c993e2` с точным деревом `f6a2af8c4fa03e785845c1cb08c0142d84e8f9a7`. Отдельный коммит запроса `092dc261ba8c84e33a1a3b4c5104996d3d9d21c5` запустил [RETRY-19](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984). Задание 160573794723 завершилось успешно, 16/16 шагов. В запросе attempt 20, GitHub run_attempt 1. Разовый допуск исчерпан. Повтор и REPLAY запрещены.

Одна гостевая OpenIndiana Hipster 2026.10 amd64, illumos-b566148705. KVM подтверждён через QMP, 6/6 проверок, без TCG и проброса GPU. 10:34:55–11:34:30 UTC. Общий non-DEBUG SDK Gate c893fd03ad в private gate/proto/root_i386. Сначала A0 и независимая гостевая проверка A0, затем A1. Проверены оригиналы ZIP и 2749 путей манифестов. Ограниченный срок хранения в Actions.

- [outputs · 17910055154](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984/artifacts/17910055154) · 212047782 байт · SHA-256 `a3d5d0f61ec9e76a5988e0294aab0f1208ac76f3267084b3cc27931096ae9e8d`
- [evidence · 17909167958](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51935435984/artifacts/17909167958) · 8018689 байт · SHA-256 `cba57a567830b8c1bc49755d6c3774e3ffc8184b6a2ec8f5f28233bfbba68997`

Независимо проверены 12 ELF KMOD, 12 карт линкера и обе статики Rust. Из 1086 пар объект и зависимости к i915n относятся 914. A0 headless/display 158/292, без ADL-N. A1 165/299, по 7 объектов и 17 функций ADL-N. В i915n отсутствует lkpi_pci_attach. Для каждого варианта разрешены все 735 объявлений карты LinuxKPI и проверены 311/347 сильных импортов i915n из этого модуля. Метка LinuxKPI 0x4e150004. Подтверждены 81 запись DDI и 12 пар раскладок CTF drm_core. ABI работающего ядра на N150 остаётся непроверенной.

По сравнению с RETRY-18 сохранены SDK, четыре поставщика символов, A0 drm_core и A0 drm_module.a. В drm_helpers и drm_kms отличается только порядок записей RELA при одинаковом составе. В LinuxKPI добавлены 24 экспорта, два импорта из DRM. В обоих i915n вместо ioremap используются lkpi_drmm_ioremap, lkpi_ggtt_ioremap и lkpi_ggtt_iounmap. В A1 изменены drm_core и Rust-архив. A0 использует vendor, A1 использует проверенную отдельную DDI с локальным config и четырьмя удалениями source только в сборочной копии. Проверены семь изменённых исходников Rust A0 и восемь A1.

Блокер P0 — в c893 нет подтверждаемого независимого отзыва DMA для всех requester ID при удерживаемой GGTT scratch и сохранении владельцев при отказе. При ошибке TLB требуется исключить преждевременное освобождение VMA и private BO. Локальная серия рассматривается отдельно, в эту сборку не входит. Установка, загрузка, probe, attach и испытания не проводились. Gen12 guard, запрет attach для всех ID, aliases, ROTFB и восстановление сохранены. Published HOLD. RUN013 закрыт.

## GPU-RUN012 · TL04 · 26.12.2026 · кандидат до отдельного RETRY-19

На базе `904b19899cdbf4bd166b5916a706d626cb3da1b9` принята нативная сборка TL03 [RETRY-18](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044). Восстановление исходных артефактов и проверка 2742 записей, 12 ELF, двух Rust-архивов и 914 объектов i915n успешны. Подтверждена ABI-метка LinuxKPI `0x4e150004`. Первый отказ внешнего инспектора в drm_helpers воспроизведён. Корректная последовательность prologue с `mov %rsp,%rbp` перед call теперь распознаётся с проверкой релокаций. Исправление инспектора локальное. Проверены 18 отрицательных случаев. Гость b566148705, целевой SDK c893, ABI ядра ноутбука остаётся открытым.

Контрольные Git trees экспортов A0 `1a6256723001788964ec245a8fa33259c3a0e371` и A1 `f4221a628bad18849726eb3f01a955f4cb965d18`. DDI A1 `12dd3971c0c38d2902564da5b4cc2c0312486038`. Шаблон `gpu-n150/ci/request-templates/RUN012-A0-A1-RETRY-19.json` содержит только PENDING. Для восстановления получить актуальный HEAD ветки `agent/oi-intel-n150-gpu`, проверить git log, четыре журнала, фактическое состояние Actions и pins. Не переотправлять прежние запросы.

Новая пара TL04 проверена только локально. Строгий INPUTS_ONLY, возврат к f65a9df3, 3173 файла, 1106 объектов C и две Rust staticlib на Linux с `--frozen`. Изменения C после первичной компиляции проверены повторной компиляцией затронутой единицы. В этой среде создание AF_UNIX запрещено, локальный QMP-тест завершился EPERM. Неизменённый тест обязателен на runner, на RETRY-18 он прошёл.

Отдельный request отсутствует в данном изменении. Перед новым запуском нужны прямой GO владельца, проверка удалённого родителя, полного tree и отсутствия активных запусков. На RETRY-19 будет допустим только новый `gpu-n150/ci/requests/run012-a01-retry-19.json`, attempt 20, run_attempt 1. REPLAY не менять. Установка, загрузка, probe, attach, GPU passthrough и аппаратура запрещены. Published HOLD. RUN013 запрещён.

## GPU-RUN012 · TL03 · 26.12.2026 14:31 +05 · RETRY-18 завершён

Ветка `agent/oi-intel-n150-gpu`. От `9da6063ea3a0c4751b9ab913ebb4d6794202e122` опубликован [код TL03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/a91864c3498df091b5e528d294f37b82efbd73f5) `a91864c3498df091b5e528d294f37b82efbd73f5`, дерево `6b7f73c5c289a7110400f9d2dc1aba608ad6affd`. Отдельный [запрос](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/7d8633372ff6b278a4a1dc95f85e37c07ef73e3d) `7d8633372ff6b278a4a1dc95f85e37c07ef73e3d` добавил только `gpu-n150/ci/requests/run012-a01-retry-18.json`, attempt 19. [Run 51923223044](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044) · [job 160535191774](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/job/160535191774) · push · run_attempt 1 · 16/16 success. Время с 13:41:23 до 14:22:23 +05. Единственный GO на CI израсходован.

Нативная сборка и статический инспектор CI прошли для A0 и A1. В одной OpenIndiana Hipster 2026.10 amd64, ядро illumos-b566148705, KVM, 4 vCPU, 8192 МиБ, Gate c893fd03ad в private proto. Для A0 и затем A1 собраны и слинкованы drm_core с Rust, linuxkpi, drm_helpers, drm_kms, i915n headless и display. Инвентари i915n составляют 158/292 и 165/299. В каждом варианте A1 добавлены семь объектов ADL-N. LinuxKPI ABI `0x4e150004U` должен сохраняться во всём комплекте.

В квитанциях GCC 14.3.0-oi-4, Solaris ld 5.11-1.1793, rustc 1.97.0-nightly e8e4541ff и cargo 1.97.0-nightly eb94155a9. Дата toolchain 2026-04-16. Отдельный запрос версии dmake сообщил об отсутствии аргументов. Установлен пакет developer/build/make 0.5.11-2026.0.0.23356, SHA-256 `/usr/bin/dmake` равен `fa7a2174d48d8c06c6ef4674bd6308eb7df5b4a350eb2c8603035f2ea76d66b8`. Предыдущая успешная сборка этого workflow [RETRY-17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212), последняя неудачная [RETRY-15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549).

Оба оригинальных ZIP скачаны. Сверены размеры и SHA-256 по API запуска. Указанный GitHub срок хранения до 26.03.2027 08:41:23 UTC.

- [evidence 17903694653](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/artifacts/17903694653) · 7996128 байт · `680cc58afef0beb9c3cc03a0e97d8f675acde1bc00be4ece4d741bc415b7bbbb`
- [outputs 17903484250](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51923223044/artifacts/17903484250) · 211511607 байт · `941cf5d7526cabb3630d04b13aa615749fb70b65cb0cfd87f7e175287aa65423`

Статус PASS относится к CI. При передаче TL отдельно проверить окончание `checks/verify18.py` по исходным ZIP в пустом каталоге, включая ABI потребителей, SDK, dep-info и ELF. Во время чтения локального результата оборвалась связь со средой. Для восстановления проверить `git fetch origin refs/heads/agent/oi-intel-n150-gpu` и `git log -3 --oneline FETCH_HEAD`. Новую сборку не запускать. Установка, загрузка, probe/attach, аппаратная проверка и REPLAY не выполнялись. Target runtime ABI UNVERIFIED, Published HOLD, RUN013 PROHIBITED. Все защиты, ROTFB и резервное восстановление сохранены.

## GPU-RUN012 · TL03 · 26.12.2026 13:16 +05 · подготовка к отдельной сборке

Ветка `agent/oi-intel-n150-gpu`. На базе `9da6063ea3a0c4751b9ab913ebb4d6794202e122` проверен [RETRY-17](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212) для исходного кода `8069851bf12415c2fe21fdbe1b6195ff06b23b70`. Принята нативная сборка и статическая проверка TL02. Результат ограничен предыдущей парой. Запуск RETRY-18 ещё не выполнен. Активного запроса TL03 в этом изменении нет. Установка, загрузка, attach и доступ к GPU закрыты. Published HOLD, RUN013 PROHIBITED.

Повторно проверены SHA обоих артефактов и 2740 внутренних сумм, 12 ELF, 914 объектов i915n, 7 TU и 17 функций ADL-N в каждом A1. Версии SDK и CTF сверены в границах TL02. Последняя успешная сборка RETRY-17 и последний отказ RETRY-15 с идентификаторами приведены ниже.

`gpu-n150/patches/0013-lkpi-pci-dma-irq-abi.patch` применяется последним общим для A0 и A1. `0014-gem-reservation-commit.patch` применяется только к A1 после инвентаря. Сохранять единый комплект LinuxKPI ABI `0x4e150004U`, смешивание с ABI 3 недопустимо. Изменены `gpu-n150/ci`, тест PCI, описание серии и фильтр push в `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`. Старые запросы и REPLAY сохранены.

Хост Linux. Строгий INPUTS_ONLY и полный reverse прошли. A0 `0307958b34f7c01ca257a639857ec86caa6ccba8` и A1 `09eccf6e160e8f6af8c1fd5d3857419c601fdf5b` совпали с индексами локальной разработки TL02 по всем 3173 файлам. После нормализации абсолютного пути исходников совпали SHA-256 всех 546 + 560 объектов GCC. 61 проверка скриптов и 3 Cargo check на Linux успешны, включая отдельный SysMem. Это подготовка входов. Нативная совместимость нового состава не проверена.

## GPU-RUN012 · TL02 · 2026-12-26T12:20:46+05:00 · RETRY-17 завершён

Ветка `agent/oi-intel-n150-gpu`. Код [8069851bf12415c2fe21fdbe1b6195ff06b23b70](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8069851bf12415c2fe21fdbe1b6195ff06b23b70), дерево `9ad4b9cc6794e0e635296bd07ee838747e8ac3b3`. Следующий коммит [26c5c2a31dda211a051213b788ab37f0d7fe5890](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/26c5c2a31dda211a051213b788ab37f0d7fe5890) добавил только `gpu-n150/ci/requests/run012-a01-retry-17.json` (attempt 18). [Run 51907555212](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212), run_attempt 1, [job 160485069122](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/job/160485069122) **SUCCESS**. Отказов в RETRY-17 нет. Одноразовый GO исчерпан.

Workflow `.github/workflows/oi-intel-n150-gpu-a0-a1.yml`, push, 26.12.2026 11:12:06–11:51:25 +05. QMP подтвердил KVM. Одна VM Hipster 2026.10 amd64 (b566148705), 4 vCPU, 8192 MiB, без passthrough. Один временный non-DEBUG SDK Gate c893fd03ad в private gate/proto/root_i386. GCC 14.3.0-oi-4, Solaris ld, Rust nightly-2026-04-16, locked. DDI map `3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b`. Деревья A0 `1390247b0c8127912305225443f16abed5c9492c`, A1 `44f0cae79e95a90a41344fe1b30bcb4b695d6789`.

В изолированной OpenIndiana A0 → A1 успешно прошли сборку и линковку drm_core с Rust, linuxkpi, drm_helpers, drm_kms и i915n headless/display. A0 дал 158/292 объекта i915n и 0 функций ADL-N, A1 дал 165/299 и по 7 объектов с 17 функциями ADL-N. В 914 объектах и четырёх i915n отсутствует ссылка на lkpi_pci_attach. В обоих linuxkpi есть сильное определение. Проверены 12 ELF, карты линковки, DDI-провайдеры, CTF drm_core и 2740 внутренних SHA-256 двух скачанных ZIP.

Артефакты доступны до 2027-03-26 06:12:07 UTC по сведениям GitHub. Размер в байтах и SHA-256 приведены для исходных ZIP.

- [evidence 17898055565](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/artifacts/17898055565) · 7995193 · `f59f5ce9f36f28659743ceed5eb8a2644f81dadc5a9b3d5ff729c89c4661cbfc`
- [outputs 17897567199](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51907555212/artifacts/17897567199) · 211332833 · `f1bd72b42d30a2617a421e9ebe008508d17b5cc18cd8ad963c5fcfe5a4d0a701`

SHA-256 нативных файлов по результатам повторного чтения.

| Пара | Модуль или архив | SHA-256 |
|---|---|---|
| A0 | drm_core | `c5c30163d26c556b265af233fa61395542632c0ba6baa8e69cefa80a327700fc` |
| A0 | linuxkpi | `5b676444d3f18794d6cc920ba64036302acb566f69411125ed7a9444e9c9615d` |
| A0 | drm_helpers | `b4bcd551aba40270170e4b840ee0d4d09b1b3018ee22ed2ada1dc87a9970911b` |
| A0 | drm_kms | `aaf0a5bdc92d694b6345de3300770fdc18834e37b81bb1755c47c751258e2d74` |
| A0 | headless | `07267de985819769f81e6cd977c395bee88e9270af1cc3fe1d571b79e14aac57` |
| A0 | display | `cd6c2a4b96f84f1f9b5ee29d8ed85a2613e71ab5943224a721ed69e2d2877ab7` |
| A0 | drm_module.a | `e1a2d938561f1aa307752437f1a8a7af6e7f79238d5f33ecc6c4198ed0018d82` |
| A1 | drm_core | `df7a5a9bb298b3802c7d65927f211ad519f2c068d09988ac5aa769e4cee98e36` |
| A1 | linuxkpi | `cd2d948dd0cbce3cd2ecfb727af291bd7379583e80626d12cdff85b853cdda8e` |
| A1 | drm_helpers | `4d5504f47619938e57864ccb20e74e70e416b37712584b5d52f9734318114df4` |
| A1 | drm_kms | `117bbd924c0e45de9a82899a7ac4a8797df8e93087cc640bf009ab95f7f8e42e` |
| A1 | headless | `c1cd480d1e1690daaf396c4e5121cc856d30772e877b492c58ce0d48941dfca0` |
| A1 | display | `e907fe556fa32c2e863294296efc0a476790e05c68ff5cc3e57c83999daa63ef` |
| A1 | drm_module.a | `df63703f1fc1242f5a9baf89a62285d70f6d376b37199b02650e57a5e8c0f083` |

Других активных запусков при сверке нет. Предыдущий нативный отказ [RETRY-15](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51653126549) на шаге 8 связан с отсутствием /usr/gnu/bin/ln, [RETRY-16](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51654331012) прошёл. В отдельной серии подготовки [№44](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823159695) отказал на шаге 5 при наложении патча private.d/pci.txt:6 (exit 1), [№45](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823981691) прошёл. Локальный запрет AF_UNIX не помешал проверке QMP на runner. После потери временного каталога восстановлены копии, повторены скачивание и локальные проверки без запуска Actions. Часть ранних логов настройки локальных стендов утрачена.

P0 открыт. У родительского NPE нет доказанного контракта удержания и отзыва с независимой изоляцией DMA для 8086:46D4. Attach закрыт. Gen12, aliases, ROTFB и консоль сохранены. C/FFI и runtime ABI целевого ядра не подтверждены. На Chuwi драйвер не устанавливался и не загружался, аппаратное ускорение, KMS/DSI и видео не испытывались. C08 BLOCKED, C13 RELRO FAIL, C15 runtime UNVERIFIED. Published HOLD, REPLAY и RUN013 запрещены.

## GPU-RUN012 · TL02 · 2026-12-26T10:56:35+05:00 · приёмка исходников и подготовка RETRY-17

Новый native A0/A1 NOT RUN. Из архивов RETRY-16 (run 51654331012, artifacts 17797773771 и 17798652918) перепроверены 12 исторических ELF. Семь новых импортов объектов lkpi_pci.o GCC Linux соответствуют сильным определениям в прежнем SDK. В четырёх оптимизированных объектах i915_illumos.o прежней ссылки на lkpi_pci_attach нет. Дополнительно сопоставлены 64 объекта затронутых TU и их исторические аналоги. 61 проверка скриптов прошла, 5 из 6 тестов предварительной проверки KVM прошли, обмен QMP локально остановлен EPERM при создании AF_UNIX. На runner оставить все проверки. Один запрос допустим только после GO.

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

## GPU-RUN012 · TL01 · 2026-12-26T09:57:58+05:00 · локально, не опубликовано

После смены среды временная копия предыдущего сеанса и её локальные checkpoints недоступны. Сохранилась история работы. Новый ZIP идентичен 04e112a3… 277/277 и baseline 258/258. На неизменном 1ccb2f9c и f65a9df3 восстановлены полные checkout, TL01 и дельта журналов. Контроль 12/14 → 2/14 → 0/14 совпал с host.log, ce14c9f0… подтверждено повторно. Восстанавливаем незавершённые изменения, прежние pins и временные результаты не подставляем. В предыдущем сеансе были отказы TLS, stat-кеша Git, LSan, ошибка вызова intel_pci_set_io_decode, учёт GEM 8192 байт и 4 сегмента, неверные cookie, раннее освобождение GT, незавершённая v3. Далее проверка на итоговых байтах.

## GPU-RUN012 · TL01 · 26.12.2026 · 03:00 UTC+05:00 · host, без нативной сборки

- Нового Run ID нет. Текущая ветка 1ccb2f9c, подтверждён прошлый host №45. TL01 не входит в нативный RETRY-16.
- Из корня пакета TL01, `python3 -I -B checks/verify.py`, GNU C11, GCC 14.2, UBSan. Исходный №45 даёт 12 ожидаемых отказов, P0-A два на расширенном наборе, TL01 0 из 14 в каждом из режимов headless/display. Проверены обращения внешнего attach к заглушкам, 183 штатных ID и отсев 46D4. Старая проверка проекта, 6 методов с вложенными 21 сценариями и 97 проверками, проходит. Обратное применение восстановило начальные байты выборки. См. proof/host.log и proof/INDEX-ONLY.json в TL01.
- Строгий INPUTS_ONLY нового состава, сборка активной пары, runtime ABI и GPU не проверены. P0 OPEN.

## GPU-RUN012 snapshot rescan — 26 December 2026 (no new build)

- Current remote documentation HEAD before this entry: `344918629f290d34568e307bdfcf3e35cdeb0990`; last code HEAD: `b659cf561f85ed407162fbe4592a029c61b8e30c`.
- Last host run remains #45 / 51823981691 / attempt 1 / job 160217200419 / SUCCESS / DISCOVERY_ONLY. It applied and reverse-applied 0010→0011, discovered A0/A1 trees and passed the extracted-function host harness. It is not a strict INPUTS_ONLY qualification.
- #44 / 51823159695 remains FAIL: step 5 `git apply --check` for 0011 at `usr/src/uts/common/io/linuxkpi/private.d/pci.txt:6`, exit 1; step 6 skipped; no artifact. #45 fixed patch application but did not erase this record.
- No new build, Actions, replay, VM or hardware test was run during this snapshot task. Native RETRY-16 remains for the older source set only.
- #43 artifact 17840838308 expires 2027-01-24T09:52:33Z; #45 artifact 17863572448 expires 2027-01-24T17:45:30Z; native RETRY-16 evidence/output artifacts 17798652918 and 17797773771 expire 2027-03-24T19:37:52Z. Save before expiry if raw evidence is still required.

---

## GPU-RUN012 · Host source-pair candidate 0011 · 25 декабря 2026

Последние host runs после строгого Run #43:

### Run #43 — SUCCESS / INPUTS_ONLY baseline for 0010
[Run 51766052586](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51766052586) · run #43 · attempt 1 · job 160032142998 · head 2dd089b33b26dc7dfc1f650e458d4f5b0a95ef60.
Strict INPUTS_ONLY; production FMA checked-config 15/15, standalone Bus Master model 19/19, A01 contracts 29/29, CTF flags 5/5 and auxiliary host suites passed. Artifact 17840838308, 154,658 bytes, SHA-256 f3f1e7524bdf56c880ac5fc3a0ca078be4f100fbe9abd9516b401a0b162cee9c, expiry 2027-01-24T09:52:33Z. This accepted run qualifies patch 0010 and the #43 source pair only; it does not qualify 0011.

### Run #44 — FAILURE, retained
[Run 51823159695](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823159695) · run #44 · attempt 1 · job 160214581665 · head d1f6a847ab034b9a63b8a093061eef8568bb8b2a.
Step 5 Validate YAML, exact native CTF command replay and host-only negative-control shim: git apply --check of 0011-linuxkpi-pci-busmaster-owner-teardown.patch failed at usr/src/uts/common/io/linuxkpi/private.d/pci.txt:6, exit code 1. Step 6 skipped; no artifact. Failure was corrected in the next commit; this historical FAIL is not erased.

### Run #45 — SUCCESS / DISCOVERY_ONLY, not strict
[Run 51823981691](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51823981691) · run #45 · attempt 1 · job 160217200419 · head b659cf561f85ed407162fbe4592a029c61b8e30c.
The patch-order and source replay succeeded; stage DISCOVERY_ONLY. Common overlay execution order before A0: 0008 → 0009 → 0010 → 0011. A0 tree d82c70b5ba53dfaba70f5d5c983448a154b3a554, 1579 paths, manifest SHA-256 6d12b5d31f35332bfad4064905117c5ec7ceea6085182fe94bbda2432d561fe6. A1 tree aa97d4fe63b8226402c1a35d44535b156e5b3ab4, 1594 paths, manifest SHA-256 eec0e0a403ceb19eb11c6ad7cdac1afc5286d9f84291a357100b6c2e54760e26. Reverse proof returned the pinned base tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.
CTF flags validation PASS; host GCC smoke is explicitly PASS_NON_NATIVE; native compiler not run. The Bus Master production-function harness reports 6 unittest methods, 21 nested C scenarios and 97 nested assertions, all passing. These are nested counts, not 124 independent tests; test harness uses extracted functions and deterministic host stubs, not a full native LKPI/i915 runtime. Artifact 17863572448, 156,009 bytes, SHA-256 8f04d249a318fc798be4c624ac47ee51c949846c3c5dda0151a1d1a2c640964f, expiry 2027-01-24T17:45:30Z.

### Native history is a separate axis
RETRY-16 native A0/A1 Run 51654331012 / attempt 1 / job 159667841653 remains SUCCESS for an older source input containing common CTF patches 0008/0009, before 0010 and 0011. It is not a native qualification of the candidate. Evidence artifact 17798652918 (7,894,598 bytes, SHA-256 bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc); outputs artifact 17797773771 (210,952,943 bytes, SHA-256 918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0); both expire 2027-03-24T19:37:52Z. Scope is isolated compile/link/static inspection only; runtime ABI UNVERIFIED, load/attach/probe/hardware NOT AUTHORIZED / NOT RUN.

See [ACTIONS reconciliation](docs/GPU-RUN012-ACTIONS-RECONCILIATION-2026-12-26.json) and [full technical review](docs/GPU-RUN012-MASTER-SNAPSHOT-2026-12-26-RU.md).

---

# OI-Intel-N150 · История GitHub Actions

## GPU-RUN012 · OpenIndiana amd64 в изолированной VM

Ветка agent/oi-intel-n150-gpu. [Идентификаторы и шаги](evidence/run012/actions.json). В архиве сохранены оригиналы и журналы jobs. Время истечения по UTC. Зелёный статус задания относится к выполнению протокола. Результаты компонентов приведены отдельно.

### R12-J02 · SUCCESS

[Run 50594757269](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50594757269) · [job 156116211818](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50594757269/job/156116211818) · attempt 1 · source a8405bffd32b9dc6795789de669037b898dff148.

12/12 шагов. Два независимых MATE-сеанса на собственном Xorg прошли. Present 16/16. GL_FRONT дал 20/20 корректных немедленных чтений и 20/20 синхронизированных чтений. Закрытие обоих клиентов прошло без BadShmSeg; повторная привязка GLX, события XI2 и CORE, отпускание кнопки второго источника ввода подтверждены. Renderer остаётся softpipe, DRI3=0; это не подтверждает Iris, Glamor или аппаратное исполнение на 46D4.

- [Evidence 17354691728](https://github.com/Cadiocto/WhateverXe-MiniBook-X-150/actions/runs/50594757269/artifacts/17354691728) · 937,967 bytes · SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce · 145 внутренних сумм · до 2027-03-20T07:08:19Z.
- [Outputs 17354477559](https://github.com/Cadiocto/WhateverXe-MiniBook-X-150/actions/runs/50594757269/artifacts/17354477559) · 2,290 bytes · SHA-256 54bbd23d289eb2c246d3c8150532e1f6750564bdcfd59b52694cd128cabf96c2 · 2 внутренних сумм · до 2027-03-20T07:08:19Z.

65 путей библиотек сверены с N02 inventory. Все 131 обязательных импортов двух DDX разрешены по таблицам поставщиков VM (kbd 33/33, mouse 98/98). Оба модуля не имеют PT_GNU_RELRO; обычная линковка и -z now проходят без сегмента, -z now,-z relro завершается ошибкой — RELRO остаётся FAIL. Аппаратное оборудование и Chuwi не проверялись.

### R12-K01 · FAILURE

R12-K01 failure · 134add808f5dcbdfc2da13647ae9d1ae43f850e2 · [run 50551245819](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819) · [job 155980622320](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819/job/155980622320) · attempt 1 · 8 Seal evidence and retain original status · [17334389832](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50551245819/artifacts/17334389832) sha256:36e16b5236385fdccf8deede01046cf50483c33189dccad73ebb66e463d16eee до 2027-03-19T23:02:14Z (547 сумм)

Шаг 8, rc=1. Из 101 TU собрана 101, 219 объявлений. В proto.sha256 одна запись штатного proto/.gitignore, objects.sha256 пуст. Итогового архива outputs нет.

### R12-J01 · PASS

[Run 50548824258](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258) · [job 155973023614](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/job/155973023614) · attempt 1 · 4a76024ad8edf85d83374a07414df6e7b6147aec

12/12 шагов. Сохранены два MATE PASS и Present 16/16. Оба исходных контроля GL_FRONT дали 20/20 неверных чтений. Исправление дало 20/20 немедленных, 20/20 с синхронизацией и два полных растра в каждом сеансе, но оба закрытия FAIL 1, MIT-SHM BadShmSeg X_ShmDetach после нового put. DDX в Xorg 82944/82944 в порядке, XI2 FAIL 2 при отпускании правой кнопки второго источника. Эти результаты требуют отдельных исправлений. В архиве J01 два пользовательских DDX и лицензии, общее описание manifest не учитывало их, исправлено для последующих заданий.

- [Outputs 17334678434](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/artifacts/17334678434) · 2108 байт · SHA-256 80546274a1f7f21ff4154c375b1a7d4095b99266f313c511cae141b6818e2c84 · 2 сумм · до 2027-03-19T22:37:10Z
- [Evidence 17334464441](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50548824258/artifacts/17334464441) · 934632 байт · SHA-256 0ab8bca0873a52097be2df416c78d010f1124c9adb82aa5496e7b5fa166c5f48 · 142 сумм · до 2027-03-19T22:37:10Z

### R12-D01 · PASS

[Run 50547571566](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566) · [job 155969121015](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/job/155969121015) · attempt 1 · 6be575364c3bfe0ebfbc09a9d66d45ef2a0f3d69

12/12 шагов. Восстановлен отсутствующий VM-профиль без Mesa и iHD. UID 60001, два запуска MATE с новым Xorg. Present 16 кадров. Динамически загружены все четыре модуля в обоих процессах, mouse и kbd XInput 24.4. Системный GI FAIL, частный 3.54.3 PASS. На малом объекте системный ld отвергает relro, один now не создаёт сегмент. Отдельно локальная сборка оригинальных функций с патчем дала lost 10 → 0, gets 11 → 1, puts 0 → 1. LSan на стенде несовместим с ptrace, ASan/UBSan включены.

- [Evidence 17333813318](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/artifacts/17333813318) · 782928 байт · SHA-256 88a07a120a75b26cae15ac8c177ff89610fa996ac40d008ab107543556a9aa21 · 105 сумм · до 2027-03-19T22:24:41Z
- [Outputs 17333394030](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50547571566/artifacts/17333394030) · 1750 байт · SHA-256 100854fd6ec7ebc1e162abbe4b511c6ca14ebd7322ac205b9f918c8181089ebd · 2 сумм · до 2027-03-19T22:24:41Z

## GPU-RUN011 · Изолированные проверки OpenIndiana amd64

Ветка agent/oi-intel-n150-gpu. Единственная попытка каждого запроса зафиксирована по имени и манифесту артефакта. [Идентификаторы, шаги и адреса](evidence/run011/actions.json). В архиве для TL сохранены оригиналы, включая журналы jobs. Время истечения указано по UTC. Доступность проверена при получении. Каждый FAIL остаётся в истории.

### R11-P11 · PASS

[Run 50541692448](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448) · [job 155950770958](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448/job/155950770958) · attempt 1 · c16cf654762be65d93d7e4732825b8ae1c28883a

12/12 шагов. Два независимых MATE на Xvfb PASS. Согласованы 7 XML, нет ошибок меню, один владелец панели, выход без остаточных процессов. XEmbed из C и частного PyGObject 3.54.3 PASS. Штатный gi в VM FAIL. N02 и физическая система не изменены.

- [Outputs 17331308141](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448/artifacts/17331308141) · 1412 байт · SHA-256 976c4d1429697555463a28bb6e825c471577afd3a415e55fcce1f3afbfe6d0ab · 2 внутренних сумм · до 2027-03-19T21:25:45Z
- [Evidence 17330754440](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50541692448/artifacts/17330754440) · 656730 байт · SHA-256 bfb7d1ae72bcaa87dc26621caf7c13d1dfdd8c7ac86dc52947a1c5ec1c4e8c95 · 81 внутренних сумм · до 2027-03-19T21:25:45Z

### R11-P10 · PASS

[Run 50540440442](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442) · [job 155946844246](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442/job/155946844246) · attempt 1 · 36b40a2c3abd48d040e87b763358e41685c98d42

12/12 шагов. 81 и 2 суммы. Приватная Caja собрана, middle_click устранён, SVG загружен. Обе сессии BLOCKED. XML с командами снимков IPS не совпали с набором действий исходной Caja. В клиенте GI getcwd вернул EACCES в приватном дереве.

- [Outputs 17331590295](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442/artifacts/17331590295) · 1427 байт · SHA-256 9d396b27f5e04decd1025c1372904c7fc216b63671ed224bb41df2e732c58527 · 2 внутренних сумм · до 2027-03-19T21:13:26Z
- [Evidence 17330663019](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50540440442/artifacts/17330663019) · 657619 байт · SHA-256 1c16017b5b57b494b3ba6bdab645f22d5de2a8cd455819af15c1a2a8867afea0 · 81 внутренних сумм · до 2027-03-19T21:13:26Z

### R11-P09 · PASS

[Run 50538877956](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956) · [job 155941926125](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956/job/155941926125) · attempt 1 · ea92c9ca14842517116ef79d2da2ff9916cfa05d

12/12 шагов. Marco завершился, Caja снялась с регистрации до выхода, оба раза без принудительной очистки. У сборки частной Caja не найден -lnotify. Стандартная Caja сохранила middle_click, оба MATE BLOCKED.

- [Outputs 17331160056](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956/artifacts/17331160056) · 1406 байт · SHA-256 89f62afa1e358181e5734cf39becc64099726bc7bc5497f7199e678152333274 · 2 внутренних сумм · до 2027-03-19T20:58:06Z
- [Evidence 17330716458](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50538877956/artifacts/17330716458) · 673741 байт · SHA-256 2100c6e4d6ea5572cd7fcad6ca8a285906b503ba60ed8038b5a0fa8ed147a9b2 · 87 внутренних сумм · до 2027-03-19T20:58:06Z

### R11-P08 · PASS

[Run 50537711013](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013) · [job 155938251462](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013/job/155938251462) · attempt 1 · 73bcbaba394599a1c493e1007d54f2eb7cf6dca9

12/12 шагов. Все 11 пинов получены, проверены 155 файлов на Python 3.9.25. Два запуска Xvfb прошли оконные и XEmbed проверки. Оба MATE BLOCKED. Ошибка middle_click в Caja, не завершился Marco, неполный gi.

- [Evidence 17330117669](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013/artifacts/17330117669) · 550937 байт · SHA-256 4a3f1676d68b49f554c29afbdb1d65d30e3273470df4c27db2ddb30bc79583f2 · 71 внутренних сумм · до 2027-03-19T20:46:00Z
- [Outputs 17329423817](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50537711013/artifacts/17329423817) · 1422 байт · SHA-256 9df750ccfdc5d37f832f72f50340a15df6ddbb698fed44bb291fe37d8c316a08 · 2 внутренних сумм · до 2027-03-19T20:46:00Z

### R11-P07 · FAIL

[Run 50535532843](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535532843) · [job 155931473782](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535532843/job/155931473782) · attempt 1 · e251bed0e4f15c0e7d389d4f3d7a6a38e605fabb

Отказ на шагах 4, 8. PREPARE. Сервер и XKB недоступны на всех исходных адресах. Остальные девять архивов проверены. Переработка загрузок и отчётности в 402bc535.

- [Evidence 17328408353](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535532843/artifacts/17328408353) · 9795 байт · SHA-256 2f4a81e52fc007e71cbe5bd97fbffccc367fa0a7670ce8479823d4ca2391b4e7 · 11 внутренних сумм · до 2027-03-19T20:24:19Z

### R11-P06 · FAIL

[Run 50535007885](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885) · [job 155929804105](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/job/155929804105) · attempt 1 · 19de3a92accdfaffb52dcd0e367ad293a016913a

Отказ на шагах 5, 7, 8. VM. 155 файлов получены, Python 3.9 не имеет hashlib.file_digest. В 5213ead добавлена потоковая проверка SHA-256.

- [Evidence 17328347851](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/artifacts/17328347851) · 442196 байт · SHA-256 7095a42e15babe06fc9c248d64fb2daae4db0714d6b855cc747d4e8c5dc3cc54 · 41 внутренних сумм · до 2027-03-19T20:19:11Z

### R11-P05 · FAIL

[Run 50534683518](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518) · [job 155928780162](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/job/155928780162) · attempt 1 · 0d18ba03df8e65fce9b22570ee5ad43c626ceeaa

Отказ на шагах 4, 8. PREPARE. На чистом runner отсутствует родитель inputs/components. Исправлено в 881f436.

- [Evidence 17328362211](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/artifacts/17328362211) · 7530 байт · SHA-256 e4625b2fb7670a7535eee818345c5d0c028017cce75a7757cd97e430bb757599 · 9 внутренних сумм · до 2027-03-19T20:15:58Z

### R11-P04 · FAIL

[Run 50534047973](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973) · [job 155926809982](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/job/155926809982) · attempt 1 · 9a1696bd217754e24445772e95b99c6ad6cfb5a4

Отказ на шагах 4, 8. PREPARE. Xorg недоступен при общей загрузке. Выделен профиль Xvfb с двумя деревьями и 11 архивами.

- [Evidence 17328506404](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/artifacts/17328506404) · 8713 байт · SHA-256 7990f4fa1d6a8fa69ca0cb41497bbd9a9cd26290af03d586b9ec1ff60d7817c6 · 10 внутренних сумм · до 2027-03-19T20:09:54Z

### R11-N02 · PASS

[Run 50527483578](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578) · [job 155906274022](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/job/155906274022) · attempt 1 · 3941b4a806ce533dfb8306d52200fbbef5acbe27

12/12 шагов. Два сеанса Xorg, основная проверка Present и явно синхронизированного GLX. Немедленное чтение FAIL, MATE BLOCKED. Единственный профиль Chuwi для ревью, установка запрещена.

- [Outputs 17328195734](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17328195734) · 137032585 байт · SHA-256 db1ac42a15f11d1dcb644b66ced6d1ce1a487cad757df78e228c5305b2cacb3c · 4 внутренних сумм · до 2027-03-19T19:05:08Z
- [Evidence 17327089589](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17327089589) · 1237096 байт · SHA-256 5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904 · 166 внутренних сумм · до 2027-03-19T19:05:08Z

### R11-P03 · PASS

[Run 50526004176](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176) · [job 155901674848](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/job/155901674848) · attempt 1 · f2aaa181bd7dc61fa5c225b7cd6082afc19879a4

12/12 шагов. Сопоставление поставщиков CTF, проверка GEM и VUID на C. Аппаратурой не проверялось.

- [Evidence 17325196271](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17325196271) · 1124869 байт · SHA-256 ecb461415c22f6fad95a7f64736d190aa5fb149737c656f0e37dc2a53edb81f1 · 35 внутренних сумм · до 2027-03-19T18:50:37Z
- [Outputs 17324822301](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17324822301) · 1239 байт · SHA-256 3a97688e4a75f26f6d61545e8691a91c0ce2e8ba130a74c3cd5e6a2035c5bff5 · 2 внутренних сумм · до 2027-03-19T18:50:37Z

### R11-N01 · FAIL

[Run 50520566842](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842) · [job 155884797703](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/job/155884797703) · attempt 1 · 4d1da5050cc39ae8f250f402773af3469a792b42

Отказ на шагах 7, 8. Отказ сеанса при первом сравнении scissor и отсутствие sys/hid.h. Промежуточный набор сохранён только для разбора.

- [Evidence 17325165658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/artifacts/17325165658) · 138175971 байт · SHA-256 7c8b6b77927fd2679f6250b2a149371b2cfee9f9145c86cae4898c381bd5c307 · 142 внутренних сумм · до 2027-03-19T17:59:20Z

### R11-P02 · PASS

[Run 50519405587](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587) · [job 155881150739](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/job/155881150739) · attempt 1 · 39b07572a59d8e4fc4269ed917a8d93bf8882a78

12/12 шагов. Выделены версии 23344 и 23356. Не хватает libtdb.so.1 и libdconf.so.1 в первом профиле рабочего стола.

- [Evidence 17322870203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17322870203) · 2635144 байт · SHA-256 2269280677552aa4d326e8ab010176465e2c4ea337bafe3d05502e6e9a620ad4 · 70 внутренних сумм · до 2027-03-19T17:47:44Z
- [Outputs 17321759596](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17321759596) · 918 байт · SHA-256 47e3f51b19bb32a1d68ba68a53d5a1a58739a0bff6af7fff9d649621dab50692 · 2 внутренних сумм · до 2027-03-19T17:47:44Z

### R11-P01 · PASS

[Run 50518759131](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131) · [job 155879131143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/job/155879131143) · attempt 1 · ba7171156143e33a2571e66c007b83f7f38adfd7

12/12 шагов. Инвентаризация издателей IPS и источников ввода.

- [Evidence 17322675095](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322675095) · 1164246 байт · SHA-256 76005aec728059ab1a8644b019a445c5e3315a794ed9c33369713614bca19f74 · 46 внутренних сумм · до 2027-03-19T17:41:26Z
- [Outputs 17322097949](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322097949) · 802 байт · SHA-256 617bc059b5e3bbbce054969fef2603c236e5cd343096044c229e1cfc33ad6684 · 2 внутренних сумм · до 2027-03-19T17:41:26Z

## GPU-RUN010 · Проверка профилей ядра и частного сервера

### R10-X03 · PASS

[R10-X03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832) run 50496595832 attempt 1 [job 155810574785](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/job/155810574785) · a346bc9f420ed2911c6734275716d9424892d4e9 · PASS. 12/12 шагов. 27/27 стадий, 123/123 hosted, ASan, UBSan и LSan для lfp9.c. Два запуска частного Xorg 21.1.25 с UID 60001, dummy, void, одним ModulePath и одним вызовом xkbcomp на сеанс. Обе карты совпали со всеми 13 120 байтами эталона US/RU. События XTEST, Shift, Caps Lock, Alt+Shift, GLX 1.4, softpipe OpenGL 3.3, RGB и XGetImage пройдены, оба клиента и сервера закрыты с rc=0. R9-B02 закрыт в стенде. DRI3 отсутствует, MATE BLOCKED. На GPU ничего не исполнялось.

[17315421139](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/artifacts/17315421139) 616417 байт, sha256:5752c9d84851917ea1808bc7567e17aacd7f92cb45489a9cdebef36b9c9c674d, 110 внутренних сумм, до 2027-03-19T14:04:47Z · [17314873473](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50496595832/artifacts/17314873473) 10307 байт, sha256:d8eb328c720b736b279283278b8913a90922502eb0590ea0e4571f0f461a2382, 2 внутренних сумм, до 2027-03-19T14:04:47Z

### R10-X02 · FAIL

[R10-X02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188) run 50491909188 attempt 1 [job 155796164325](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188/job/155796164325) · b818decff1a409990be8cd3b36a10677a8664cdb · FAIL. 27/27 стадий, 113/113 hosted, lfp9.c с ASan, UBSan и detect_leaks=1. В Mesa нет предупреждений компилятора, отдельно остаётся сообщение конфигуратора Lua. Первый клиент UID 60001 получил XKB 1.0, GLX, Present, Composite, RANDR и XTEST, DRI3 отсутствует. Сигнал 11 не повторился. Загрузочная карта 13120 байт совпала с эталоном. XkbGetKeyboard вызвал вторую компиляцию. Строгий cmp отверг разницу с байта 33, клиент rc=1, сервер завершён штатно. Инспекция FAIL restart, второй пуск отсутствует.

[17312727606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50491909188/artifacts/17312727606) 586202 байт, sha256:2bfce154d9c0b65d827c0eed43c873a058aaea8f88cba8d4026745ab91ab2b9c, 98 внутренних сумм, до 2027-03-19T13:15:46Z

### R10-X01 · FAIL

[R10-X01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995) run 50484943995 attempt 1 [job 155774834230](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995/job/155774834230) · 90ad682293316b179347260b029f7be9f2379c28 · FAIL. OpenIndiana и hosted PASS, 27/27 стадий, 84 теста. Проверка и итоговый статус FAIL. Xorg запущен с UID 60001, GLX DRISWRAST и XKB. При первом подключении SIGSEGV в EstablishNewConnections+0x140. Клиент завершился с кодом 1 до теста событий. Независимая ошибка инспектора при преобразовании X01 в целое в ninja_review.py. Сеанс и перезапуск не пройдены.

[17310637274](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50484943995/artifacts/17310637274) 501954 байт, sha256:c6d515be74cf111dde2a95b3d645df2cd8df72d0b44f7677b6a550f9bb1c1b94, 96 внутренних сумм, до 2027-03-19T12:02:49Z

### R10-K02 · PASS

[R10-K02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481) run 50477305481 attempt 1 [job 155751484526](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481/job/155751484526) · 62979af4781ef7416d59694345f3d2d27968e8ae · PASS. 12 шагов Actions, 43 этапа с rc=0. Заголовки до VM и при инспекции совпали. По 59 строк и 118 релокаций на каждый из двух статических профилей. Вызова реального драйвера нет.

[17305922164](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481/artifacts/17305922164) 8215693 байт, sha256:cd3d78c1e28e93c18b1a0bfea2d2d5993e6e170f35f9bdff66e9e8ace4af8500, 374 внутренних сумм, до 2027-03-19T10:39:19Z · [17305662858](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50477305481/artifacts/17305662858) 3249 байт, sha256:373157ee99bc9701615ff1037bab8438b357bd35706c7d4b7fc4501fd0b64f8a, 7 внутренних сумм, до 2027-03-19T10:39:19Z

### R10-K01 · FAIL

[R10-K01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839) run 50473607839 attempt 1 [job 155740019456](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839/job/155740019456) FAIL на ab9aaffb840be88dc456cc3561b7ba9c4ccd6189. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. VM и hosted PASS. Статическая инспекция FAIL TABLE_CHECK. Ubuntu не нашла linux/bits.h при обработке drm_mode.h.

Артефакты · [17304980603](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50473607839/artifacts/17304980603) sha256:3929c5f27465f7006605e5b1d16485788de3f72f35a140fc0d7549caa354074d до 2027-03-19T09:59:25Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. 43/43 строк этапов rc=0, 372/372 внутренних сумм. Ошибка до чтения команд. Текст отказа сохранён в evidence/run010/K01-inspection.log.

## GPU-RUN009 · UNIFIED

[Все статусы и артефакты](evidence/run009/actions.json). Предыдущие сборки не перезапускались. Сведения о пакетах, журналах, ELF и доступных частях проверок сохраняет [ведомость](run009/ledger9.py).

### R9-U01 · FAIL

[R9-U01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669) run 50395637669 attempt 1 [job 155484774601](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669/job/155484774601) FAIL на 21a574667f04a34cd86b5167e4a6526dd7d5a678. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. На relocate утилита GNU elfedit не понимает опцию -e illumos, rc=1. Перенос и загрузка не выполнены.

Артефакты · [17275080143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50395637669/artifacts/17275080143) sha256:d70c3db8fbee5e60115806962a840e296d58f32b9dba8cc3fe4c3d61483f0473 до 2027-03-18T21:50:15Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. Общий линк завершён. Встроенный ld 5.11-1.1793 отверг -z relro. Сохранены исходный отказ и контрольная проба без этой опции.

### R9-U02 · FAIL

[R9-U02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949) run 50404989949 attempt 1 [job 155516754140](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949/job/155516754140) FAIL на 63b23833d33341a229aef6a84af9c18721b57b37. Шаги с отказом · 5 Build in disposable OpenIndiana amd64 guest / 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. Инфраструктура. В 22:51 UTC последняя запись anyvm при получении вспомогательного файла запуска, затем тайм-аут 290 минут. Контрольные суммы VM и launcher совпадают с U01. Нативных этапов нет.

Артефакты · [17289936423](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50404989949/artifacts/17289936423) sha256:2ad653ab2d1df0231320b57d08759a0d567c51fe957a275dbb11b238b9d1bfb0 до 2027-03-18T22:49:54Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. 47/47 проверок хоста, отказ инспектора MISSING_TRIALS подтверждён.

### R9-U03 · FAIL

[R9-U03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257) run 50439502257 attempt 1 [job 155632101234](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257/job/155632101234) FAIL на 99395ff2c9d39ddb070b3b8b269330b88a089a3f. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. relocate остановлена на binding replay. В обоих процессах после открытия 14 объектов и поиска 18 символов произошёл SIGABRT в glsl_type_singleton_decref, glsl_types.c:496. Нативный редактор отработал для 25 ELF.

Артефакты · [17291701811](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50439502257/artifacts/17291701811) sha256:9ce270b14a9cf9888b98602b3faa2c2ecba0b58b27cc71a2b640660cdca527c4 до 2027-03-19T03:46:32Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. 51/51 проверок хоста. Пакеты до и после совпали. IPS MATCH в госте. Установлен поставщик drmIoctl через LD_DEBUG, но полный цикл загрузки и выгрузки не прошёл.

### R9-U04 · FAIL

[R9-U04](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623) run 50444441623 attempt 1 [job 155648113586](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623/job/155648113586) FAIL на b520e0ec09073364f1cce1cd98dca1924dcf3d61. Шаги с отказом · 7 Inspect static outputs even after partial failure / 8 Seal evidence and retain original status. 26/27. Оба xkbcomp завершились успешно, но SHA-256 map9.xkm и moved9.xkm различаются. Оригиналы XKM в артефакт не входили.

Артефакты · [17294048280](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50444441623/artifacts/17294048280) sha256:d6fa16385f2403f39e6dcfe13b40f895917406be4186acefca6a5689305affa8 до 2027-03-19T04:39:13Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. Хост 59/59. Проверены 25 ELF, в двух порядках 14 открытий, 18 символов и 14 закрытий. 310/310 адресов GL и три привязки iHD к частному libdrm прошли. Сверены IPS и исправление R9-B03.

### R9-U05 · PASS

[R9-U05](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366) run 50465589366 attempt 1 [job 155714901577](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/job/155714901577) PASS на e740edd1233ffdeab5e572fed3eb1be244d6bc2b. 27/27 в VM. Единая сборка, линковка, перенос, загрузка и завершение на стенде прошли. Снимки 990 строк IPS до и после побайтно совпали.

Артефакты · [17302311923](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/artifacts/17302311923) sha256:7515f2f225f7535237c0e1c16b03b436f3c30ca7e8c37a36c395020be6b2ff94 до 2027-03-19T08:30:52Z. [17301609803](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50465589366/artifacts/17301609803) sha256:431a1f2bd9ded482259726b9f24b76c93133a73b5e7050850eb579cec9c8facf до 2027-03-19T08:30:52Z. Загрузки сверены по размеру, CRC, SHA-256, ссылке на ревизию и внутренним суммам. Хост 66/66. После переноса 25 ELF, два порядка открытия и закрытия 14 библиотек с 18 символами, 310 адресов GL и три привязки iHD проверены. XKM 8/8 по 2208 байт, обе исходные карты в артефакте. Независимый XkmReadFile подтвердил полное совпадение декодированных записей.

## GPU-RUN008 · Прикладной стек без KMOD

Жизненный цикл проверок сохранён в [индексе](evidence/run008/actions.json) и [матрице](docs/RUN008-STACK.md). На каждой ревизии запрошен один запуск, attempt 1. Каждый SHA запроса отделён от кода и записей о ходе разработки. Имена, размеры, ссылки, контрольные суммы и сроки хранения указаны в индексе. Полные исходные журналы находятся в составе ZIP. Последний успешный запуск до серии S — R7-F03, успешная сборка модулей до неё — R7-R01. Это исторические данные.

### R8-S01 · FAIL подготовки

[Run 50333997181](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50333997181) · [job 155268818132](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50333997181/job/155268818132). Запрос 711aece6018e24ac050b6a2989561310dacf1244, код 909443692acd44b63a16c4182e7b32e2197ea10d. [Четыре тайм-аута curl 28](evidence/run008/R8-S01-errors.log) при загрузке libdrm. Гостевой шаг пропущен. Артефакт 17243997931, 9 контрольных сумм. В 5dec1868cecda3ddce9beb19da6e98ac91bc1c98 добавлены источники с обязательной проверкой исходного SHA-256. Неверный хеш прерывает подготовку.

### R8-S02 · FAIL компонентов

[Run 50334724503](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50334724503) · [job 155271420025](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50334724503/job/155271420025). Запрос 27246004b38b7835f6a734f3206df3a920847c5b, код 5dec1868cecda3ddce9beb19da6e98ac91bc1c98. Исходный сервер libdrm ответил. Нативный шаг и контроль хоста завершились, четыре записи ведомости имеют код 0. [18 из 23](evidence/run008/R8-S02-trials.json) проверок успешны, libxkbfile, xkbcomp, Xorg, Mesa и media завершились отказами. Инспектор вернул 1, seal сохранил FAIL. Артефакт 17245034333, 55 контрольных сумм. Исправления 6c5cfb4be73d229aff942bf60547e5dee8134be0 проверены локально перед S03.

### R8-S03 · FAIL двух компонентов, нативная Mesa PASS

[Run 50340139070](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50340139070) · [job 155290204344](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50340139070/job/155290204344). Запрос 0abaebbe2b6b2078ba6675dd1007ed5249b4b6b6, код 6c5cfb4be73d229aff942bf60547e5dee8134be0. Входные архивы проходят проверку по прежним хешам. Завершены все три цепочки. [21 из 23](evidence/run008/R8-S03-trials.json), FAIL на инспекции Xorg и iHD. Пройдены [1580 шагов Ninja Mesa](evidence/run008/R8-S03-mesa.json), ELFs проверены статически, все решения по патчам прослежены. Артефакт 17246864530, 56 контрольных сумм. Исправления B и C на ee8b5105a6d723c64c7ae3dd357f5aace72dd3f2.

### R8-S04 · Отдельный профиль B/C

[Run 50345446740](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50345446740) · [job 155308692203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50345446740/job/155308692203). Запрос b049af0dbb224444d1164aaf5f7139e697f3b556, код ee8b5105a6d723c64c7ae3dd357f5aace72dd3f2. Повтор только B и C без пересборки Mesa. [18 из 19](evidence/run008/R8-S04-trials.json). Xorg, modesetting и Glamor собраны. Остановка INSPECT на iHD. Артефакт 17250981755, 52 контрольные суммы. Исправление C на 9dcd8aa5a7b2fd17d539b2f5a3597b890cd1cbb6.

### R8-S05 · Адресная квалификация C

[Run 50350638097](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50350638097) · [job 155326683666](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50350638097/job/155326683666). Запрос 74f7a730c8c1ec9de52e6c026c3bc51a544abdf8, код 9dcd8aa5a7b2fd17d539b2f5a3597b890cd1cbb6. Без Mesa и Xorg. [8 из 9](evidence/run008/R8-S05-trials.json). R8-C04 · Ninja не принимает абсолютное имя объекта, rc=1. INSPECT FAIL. Артефакт 17250458288, 41 сумма. Исправление 50af70d1a51633102b787d56dede3215b896c69a.

### R8-S06 · Успешная совместная сборка A+B

[Run 50352416630](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50352416630) · [job 155332887424](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50352416630/job/155332887424). Запрос d95fee0c2bb2e9e9d664daeab2b7445d5c9c1e7b, сценарий b513583abef803589dfacdc67260d4465edb6153. [19 из 19](evidence/run008/R8-S06-trials.json). Проверены 47 сумм evidence 17253576949 и 2 суммы outputs 17254450639, оба внешних SHA-256, соответствие r8-review.json. [R8-B02](evidence/run008/R8-S06-desktop.json) устранён в профиле сборки. Исполнение NOT TESTED.

### R8-S07 · 7 из 9, FAIL UAPI и media

[Run 50358992075](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50358992075) · [job 155355771909](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50358992075/job/155355771909). Запрос 23721d7fa3fd6b3ed5102740e6b02696d56b42e1, профиль C. [Пробы](evidence/run008/R8-S07-trials.json) и [диагностика](evidence/run008/R8-S07-errors.log). На двух этапах rc=1. R8-C04 исправлен в 50af70d1a51633102b787d56dede3215b896c69a, сопоставлены 20/20 целей, успешно скомпилированы 18. R8-C05 · GCC требует скобки в двух раскрытиях GETPARAM. R8-C06 · Два объекта mos_bufmgr.c не видят определения SET_PAT в gfx-drm. Артефакт 17255586988 проверен, 42 суммы. Полная компиляция iHD не начиналась. На S01–S06 дополнительно сверены семь метаданных архивов и шесть заданий через Actions.

### R8-S08 · 8 из 9, FAIL media

[Run 50361087984](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50361087984) · [job 155363055636](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50361087984/job/155363055636). Запрос 8abae99f8ec2ead142b636093c5ab936b48acea5 на коде 81512cefe61472273166ccc0403b91589cdfc38d. [Все 20 адресных объектов PASS](evidence/run008/R8-S08-media.json). GETPARAM в объекте 0x80106446 и 0xc0106446. SET_PAT проверен статически. Совпадает отпечаток заголовка. Девять ошибок компиляции объектов на следующих 1527 шагах. Линковка не началась. [Первичные сообщения](evidence/run008/R8-S08-errors.log). Ninja rc=1, INSPECT FAIL. Артефакт 17257966231, 44 суммы.

### R8-S09 · 8 из 9, FAIL линковки

[Run 50367022061](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50367022061) · [job 155383708389](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50367022061/job/155383708389). Запрос a695d2a5c1ce945abb63c2a453c82059f9131447, исходники 1717c46d1f2b50db49b3f1340c06f636acc6f3d5. [Сверены](evidence/run008/R8-S09-media.json) 29/29 адресных входов, 1547/1547 заданий компиляции и отдельный C-объект. Контрольная библиотека bdf-link.so имеет зависимость libdrm.so.2. R8-C07–C10 устранены на уровне компиляции. [R8-C11](evidence/run008/R8-S09-errors.log) · линковщик не разрешил 17 символов CodechalDecodeVc1 и CodechalDecodeVc1G12, ошибка media, rc=1, INSPECT FAIL. Отдельно предупреждение о двойном -z defs. Артефакт 17261001479, 44 суммы. Ведомость успеха не создавалась.

### R8-S10 · Успешная сборка C

[Run 50373607450](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50373607450) · [job 155406642341](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50373607450/job/155406642341). Запрос dcfc864c980e97526da1818d95fe4140b67201d0, исходники ec06fdce0b48b6f2791372cb2c49e3fef3d6d29a. [Все 9 проб](evidence/run008/R8-S10-trials.json) пройдены. [Сверка iHD](evidence/run008/R8-S10-media.json) подтвердила 29 адресных входов, 1543 задания компиляции и динамическую библиотеку iHD_drv_video.so с __vaDriverInit_1_22. Ровно четыре объекта VC-1 отсутствуют относительно S09. R8-C11 закрыт в этом профиле. Evidence 17261099871 и outputs 17263200915, оба SHA-256 и все 43+2 внутренние суммы совпали. Ведомости идентичны. Восемь прежних отказов зафиксированы, повторных попыток одного Run ID нет. Результат ограничен сборкой. Драйвер не загружался, ABI не подтверждён.

## GPU-RUN007 · Раздельные серии

### R7-R01 · PASS 42/42, 190 Rust, отдельные FAIL компонентов

[Run 50310419739](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50310419739) / 1 · [job 155187008673](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50310419739/job/155187008673) · запрос 4032c24b5e754de259997806d14fbd3488e177f6, код bcd4e0dade2eb3cdbce1a56fee5d687c1673bd63. OpenIndiana Hipster 2026.10 amd64. Одна VM. В [индексе](evidence/run007/actions.json) сохранены метаданные, срок доступности, ссылки и SHA-256 архивов 17234776599 и 17235300326. Они проверены после скачивания, 378 + 7 записей. [Сравнение с R5](evidence/run007/R7-R01.json) охватывает исходные ELF, SDK, relocations, CTF и hosted. Дополнительно к 40 этапам R6-R02 выполнены batch-lifetime и components. [Отдельно](docs/RUN007-STACK.md) сохранены отказы GmmLib, iHD, Mesa и Xorg.

### R7-F02 · FAIL до исполнения проб

[Run 50314852176](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50314852176) / 1 · [job 155202162562](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50314852176/job/155202162562) · запрос 330a1f8a54429b3835009c4ca2cbd562bec82c57, код 1226ec891f6ba8886a5576d000f37180446ee079. 15 записей SHA-256 в артефакте 17234693681. [Фрагмент журнала](evidence/run007/R7-F02-runner.log) фиксирует таймаут старта и отказ KVM при автоматическом повторе. Причина первого таймаута не установлена. Подготовка входов и три hosted-теста правки прошли. Гостевой журнал и components.json не получены. Инспекция и финальный контроль закономерно вернули FAIL. Состояние восьми нативных проб этой попытки — NOT TESTED. Разрешения хоста не менялись.

### R7-F03 · PASS 4/4 в профиле F, отдельные FAIL 3/8

[Run 50317118203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50317118203) / 1 · [job 155209986042](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50317118203/job/155209986042) · запрос fda46dd952284d3e5f56b6807f908a1dc29fb848, код dca75cea6ac77cb7526ceb085086f6a2c90e9e1a. 12 внешних шагов, 4 внутренних проверки. Гость OpenIndiana Hipster 2026.10 amd64, illumos-b566148705-dirty. Артефакты 17236870250 и 17234998575 содержат 34 и 2 проверенные записи. Сроки и SHA-256 в [индексе](evidence/run007/actions.json). Восемь проб выполнены после сбоя старта F02. Временная установка инструментов и библиотек в частный префикс, [список пакетов совпал](evidence/run007/stack-check.json).

Собраны libdrm core, Ninja, libva DRM, GmmLib с изменениями SunOS и libva X11/GLX. [Отказы iHD, Mesa и Xorg](docs/RUN007-STACK.md) сохранены. Обязательные этапы профиля F — проверка установленных инструментов, пользовательская сборка, неизменность пакетов и три hosted-теста правки. Отдельно проверены все журналы и зависимости, ELF GmmLib обязателен. KMOD и Rust не пересобирались. Новая сверка macOS-профиля и коррекция стенда Python выполнялись вне нативных сборок.

## GPU-RUN006

Ветка agent/oi-intel-n150-gpu, workflow oi-intel-n150-gpu.yml. Все внешние шаги, коды внутренних этапов, попытки, адреса и сроки хранения доступны в [индексе R6](evidence/run006/actions.json). В артефактах только журналы и ведомости. Версия Guest — OpenIndiana Hipster 2026.10 amd64, illumos-b566148705. Целевое ядро Chuwi остаётся отдельной задачей.

### R6-R01 · PASS 39/39, отдельный FAIL штатного клиента libdrm

[Run 50287340480](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480) / 1 · [job 155108483265](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480/job/155108483265) · [запрос eef6c79dcd756949d3f41005b7d8429d92b1b722](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/eef6c79dcd756949d3f41005b7d8429d92b1b722), проверяемый код 2fb268e88768359b37871064fc7b53c591c01f05.

12/12 шагов Actions, 39 кодов 0, 190 Rust, гостевая сборка и сбор ведомостей завершены с кодом 0. [Сверка R6-R01](evidence/run006/R6-R01.json) подтверждает сохранение 6 контрольных и обеих экспериментальных сборок. Гостевой шаг stack-inventory отвечает за наличие результатов 16 проб. Внутри 9 успешных линковок, отказ при включении xf86drm.h и 6 отсутствующих совпадений по pkg-config. [Причина и границы](docs/RUN006-DESKTOP.md).

| Артефакт | Внутренних сумм | SHA-256 исходного ZIP | Хранение до UTC |
|---|---:|---|---|
| [Evidence 17222829955](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480/artifacts/17222829955) | 368 | `7b7d8e2363e53eed8f37044d694b226c547c69d9b66e77815d0420ade7b9de54` | 2027-03-18T11:37:43Z |
| [Outputs 17224056974](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50287340480/artifacts/17224056974) | 7 | `d635b73020c9cf744d3a681948498caceb65efa76d6a33b241f9a7a8b10c2c44` | 2027-03-18T11:37:43Z |

### R6-R02 · PASS 40/40 и три изолированных клиента

[Run 50291659171](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171) / 1 · [job 155123050490](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171/job/155123050490) · [запрос 89a0cbeb9205d717f6f5ebef48088cf538bd6792](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/89a0cbeb9205d717f6f5ebef48088cf538bd6792), проверяемый код 75b54d3caec81bca4721e3b4abfbcbdd3b5a40c7.

После линковки клиентских программ проверены символы и записи NEEDED. Штатный stack.json одинаков в двух запусках, отказ штатного libdrm сохранён. [Ведомость R6-R02](evidence/run006/R6-R02.json) содержит дополнительные clients, пять контрольных сумм заголовков и признак executed=false. Предыдущие условия сохранены. 12/12 шагов Actions, 40 кодов 0, 190 Rust. Сравнение C11 и Python даёт те же 20 797 переходов в VM и hosted.

| Артефакт | Внутренних сумм | SHA-256 исходного ZIP | Хранение до UTC |
|---|---:|---|---|
| [Evidence 17226332201](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171/artifacts/17226332201) | 369 | `e494fd89f15bf64aa65110093c5eed4a0c5d6f0c918c3d4ab45af8432806e671` | 2027-03-18T12:05:37Z |
| [Outputs 17226072718](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50291659171/artifacts/17226072718) | 7 | `6a58d5b382c9dd3fe077ef3334c3774cdba23489889a79f3dd69016aeaee6262` | 2027-03-18T12:05:37Z |

## GPU-RUN005

[Индекс R5](evidence/run005/actions.json) содержит коды внутренних этапов и внешние шаги GitHub Actions, адреса, идентификаторы и SHA-256 артефактов. Ветка agent/oi-intel-n150-gpu, workflow oi-intel-n150-gpu.yml. Состав выхода ограничен описями и журналами.

### R5-R01 · FAIL

[Run 50275677701](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50275677701) · попытка 1 · [job 155068854155](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50275677701/job/155068854155). Запрос `8c17e13295255ea7e3a317301652c9a35177b587`, код `f1acae9039ae667bd4a96bdf13ad1985c1918eb8`. [Evidence 17219000028](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50275677701/artifacts/17219000028) · 300 файлов по ведомости · SHA-256 `42a9a2940ed5da7010e437acb45dff86bca0928c56f3f015881938211ce63ec5` · до 2027-03-18T10:24:50Z. Outputs отсутствует.

На шаге 5 isolated-link вернул 1. В 32 внутренних записях один ненулевой код. Контрольный i915_illumos.o совпал, при повторной линковке headless итоговый SHA изменился. [Разбор аргументов](evidence/run005/R5-R01-diagnosis.json) показал два изменённых пути при одинаковых флагах и порядке объектов. Локальный символ ELF №1 FILE хранит значение ld -o. До сборки экспериментального варианта программа не дошла. На шагах 7 и 8 отсутствовали входы для проверки и положительного заключения. Полный комплект из шести исходных модулей совпал с R4-R03. Этап hosted завершился успешно, включая 190 исходных тестов Rust и проверки C с санитайзерами.

### R5-R02 · PASS в изолированной среде

[Run 50278544129](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129) · попытка 1 · [job 155078616274](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/job/155078616274). Запрос `6c341cd5f433f25efffeefdf2de3dee0220c4b32`, исправление `ea8bd304f7d38696b726be91f3fed717dce4b527`.

В одноразовом каталоге сборки оригинальный файл перемещается на время линковки и возвращается в finally с проверкой SHA. Контроль и вариант имеют одинаковый выходной путь. Отдельная проверка меняет только имя результата при тех же объектах. Сохранены контроль байтового тождества, запрет изменения proto кандидатом и требование отдельного статического анализа. Проверены три сценария восстановления синтетических файлов.

Все 12 шагов GitHub и 33 внутренних этапа завершились успешно. Гостевой процесс и collect вернули 0. В Ubuntu прошли 190 тестов исходных пакетов Rust, ASan, UBSan и проверка с detect_leaks=1. Три прогона отдельного кандидата Published по 2 теста успешны. Сравнение STT_FILE при замене только ld -o воспроизвело отличие. При прежнем пути 2/2 контрольных ELF совпали побайтово. [Проверенные результаты](evidence/run005/R5-R02.json) и [сверка релокаций](evidence/run005/R5-R02-relocations.json).

| Артефакт | Записей в ведомости | SHA-256 оригинального ZIP | Срок хранения UTC |
|---|---|---|---|
| [Evidence 17219831141](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/artifacts/17219831141) | 367 | `75688e771a25f78a6e6dc51a158748fa362da3018b5b08fa5186a5fb1527f7d8` | 2027-03-18T10:42:43Z |
| [Outputs 17219636562](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50278544129/artifacts/17219636562) | 7 | `e92059046a930440dc7ac7e6ab06a7cb6cc304ab87c471bbde5bca4f89b4ea06` | 2027-03-18T10:42:43Z |

В Evidence есть отдельные ведомости isolated для обеих копий. Outputs содержит шесть исходных описаний ELF и манифест. В состав артефактов не входят исполняемые модули.

## GPU-RUN004

[Журнал, сборочные коммиты и контрольные суммы](docs/RUN004-BUILDS.md) · [Машиночитаемый индекс](evidence/run004/actions.json). Попытка 1 для каждого запроса.

| Этап | Run | Job | Состояние | Результат |
|---|---|---|---|---|
| R4-R01 | [50237934130](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130) | [154943285121](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130/job/154943285121) | failure | Гость прошёл. Тайм-аут hosted. Код Cargo отсутствует |
| R4-R02 | [50242039770](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770) | [154956693305](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/job/154956693305) | success | Весь набор Rust и отдельный эксперимент прошли |
| N4-R01 | [50244297657](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657) | [154964114658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/job/154964114658) | success | Чистый non-DEBUG SDK. Шесть ELF совпали с A1-R02 |
| R4-R03 | [50250384606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606) | [154984062715](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/job/154984062715) | success | Итоговый контроль A0-R06, заполнение CTF и версия unix |

## GPU-RUN003

Сборочный SHA включает запрос `gpu-n150/ci/request.json`. Следующий коммит состояния фиксирует запуск. Ссылки job открывают журналы. Все попытки ниже запускались отдельными push в `agent/oi-intel-n150-gpu`.

| Этап | Run / попытка | Job | Сборочный SHA | Итог Actions | Последняя точка гостя |
|---|---|---|---|---|---|
| A0-R01 | [50140159640](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640) / 1 | [154610176474](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640/job/154610176474) | [aabe5c53bd47c50dc26ccdb680bc83698c8f882a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/aabe5c53bd47c50dc26ccdb680bc83698c8f882a) | failure | transfer / 127 |
| A0-R02 | [50142077816](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816) / 1 | [154616797644](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816/job/154616797644) | [2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f) | failure | toolchain / 137 |
| A0-R03 | [50143111866](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866) / 1 | [154620452877](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866/job/154620452877) | [fe57703d3898004023272e168c8538e5843472ec](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/fe57703d3898004023272e168c8538e5843472ec) | failure | uapi-rust / 1 |
| A0-R04 | [50145664414](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414) / 1 | [154629493061](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414/job/154629493061) | [9b6fd7377cf15bebae0447c1e0c1aeefb65dccae](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/9b6fd7377cf15bebae0447c1e0c1aeefb65dccae) | failure | supplemental-failure / 101 |
| A0-R05 | [50148979518](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518) / 1 | [154641188867](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/job/154641188867) | [b1548eba6d6a73429d0624998b1932d05f4ba277](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b1548eba6d6a73429d0624998b1932d05f4ba277) | failure | supplemental-failure / 1 |
| A0-R06 | [50152252293](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293) / 1 | [154652742548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/job/154652742548) | [6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f) | success | complete / 0 |
| A1-R01 | [50155249865](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865) / 1 | [154663295344](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/job/154663295344) | [c8b5652d8ff75b3f3d3df54147259d2593bcf43a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/c8b5652d8ff75b3f3d3df54147259d2593bcf43a) | success | complete / 0 |
| A1-R02 | [50164333482](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482) / 1 | [154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043) | [be8b145e97255fb7edfcc0d756421c1050608196](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/be8b145e97255fb7edfcc0d756421c1050608196) | success | complete / 0 |

## Команды и фактические коды возврата

Значение 4 для pkg install в OpenIndiana означает отсутствие изменений. Отсутствие команды в списке не считается прохождением.

- **A0-R01** — install-tools=0, refresh=0. Сбор данных MISSING. Проверки на хосте failure.

- **A0-R02** — installed-tools=0. Сбор данных 0. Проверки на хосте failure.

- **A0-R03** — check=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=1. Сбор данных 0. Проверки на хосте failure.

- **A0-R04** — check=0, ddi-abi=1, facade-rust=0, hosted-drm=101, hosted-virtio=101, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A0-R05** — check=0, ddi-abi=1, facade-rust=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A0-R06** — check=0, ddi-abi=0, facade-rust=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A1-R01** — check=0, ddi-abi=0, facade-rust=0, facade-sdk=0, facade-sdk-rust=0, gate-bootstrap=0, gate-setup=0, gate-uts=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A1-R02** — check=0, ddi-abi=0, facade-rust=0, facade-sdk=0, facade-sdk-rust=0, gate-bootstrap=0, gate-setup=0, gate-uts=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

Команды восстановления — в [GPU-STATE.md](../GPU-STATE.md). См. также [разбор ошибок](docs/BUILD_FAILURES_AND_FIXES.md) и [хеши результатов](docs/BUILD_ARTIFACTS_MANIFEST.md).

## R11-P01 · RUN011 · success

[R11-P01 · 50518759131 · job 155879131143](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/job/155879131143) · attempt 1 · ba7171156143e33a2571e66c007b83f7f38adfd7. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17322675095](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322675095) · sha256:76005aec728059ab1a8644b019a445c5e3315a794ed9c33369713614bca19f74 · 46 сумм · 2027-03-19T17:41:26Z
- [17322097949](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50518759131/artifacts/17322097949) · sha256:617bc059b5e3bbbce054969fef2603c236e5cd343096044c229e1cfc33ad6684 · 2 сумм · 2027-03-19T17:41:26Z

## R11-P02 · RUN011 · success

[R11-P02 · 50519405587 · job 155881150739](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/job/155881150739) · attempt 1 · 39b07572a59d8e4fc4269ed917a8d93bf8882a78. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17322870203](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17322870203) · sha256:2269280677552aa4d326e8ab010176465e2c4ea337bafe3d05502e6e9a620ad4 · 70 сумм · 2027-03-19T17:47:44Z
- [17321759596](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50519405587/artifacts/17321759596) · sha256:47e3f51b19bb32a1d68ba68a53d5a1a58739a0bff6af7fff9d649621dab50692 · 2 сумм · 2027-03-19T17:47:44Z

## R11-N01 · RUN011 · failure

[R11-N01 · 50520566842 · job 155884797703](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/job/155884797703) · attempt 1 · 4d1da5050cc39ae8f250f402773af3469a792b42. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17325165658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50520566842/artifacts/17325165658) · sha256:7c8b6b77927fd2679f6250b2a149371b2cfee9f9145c86cae4898c381bd5c307 · 142 сумм · 2027-03-19T17:59:20Z

## R11-P03 · RUN011 · success

[R11-P03 · 50526004176 · job 155901674848](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/job/155901674848) · attempt 1 · f2aaa181bd7dc61fa5c225b7cd6082afc19879a4. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17325196271](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17325196271) · sha256:ecb461415c22f6fad95a7f64736d190aa5fb149737c656f0e37dc2a53edb81f1 · 35 сумм · 2027-03-19T18:50:37Z
- [17324822301](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50526004176/artifacts/17324822301) · sha256:3a97688e4a75f26f6d61545e8691a91c0ce2e8ba130a74c3cd5e6a2035c5bff5 · 2 сумм · 2027-03-19T18:50:37Z

## R11-N02 · RUN011 · success

[R11-N02 · 50527483578 · job 155906274022](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/job/155906274022) · attempt 1 · 3941b4a806ce533dfb8306d52200fbbef5acbe27. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17328195734](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17328195734) · sha256:db1ac42a15f11d1dcb644b66ced6d1ce1a487cad757df78e228c5305b2cacb3c · 4 сумм · 2027-03-19T19:05:08Z
- [17327089589](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50527483578/artifacts/17327089589) · sha256:5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904 · 166 сумм · 2027-03-19T19:05:08Z

## R11-P04 · RUN011 · failure

[R11-P04 · 50534047973 · job 155926809982](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/job/155926809982) · attempt 1 · 9a1696bd217754e24445772e95b99c6ad6cfb5a4. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17328506404](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534047973/artifacts/17328506404) · sha256:7990f4fa1d6a8fa69ca0cb41497bbd9a9cd26290af03d586b9ec1ff60d7817c6 · 10 сумм · 2027-03-19T20:09:54Z

## R11-P05 · RUN011 · failure

[R11-P05 · 50534683518 · job 155928780162](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/job/155928780162) · attempt 1 · 0d18ba03df8e65fce9b22570ee5ad43c626ceeaa. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17328362211](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50534683518/artifacts/17328362211) · sha256:e4625b2fb7670a7535eee818345c5d0c028017cce75a7757cd97e430bb757599 · 9 сумм · 2027-03-19T20:15:58Z

## R11-P06 · RUN011 · failure

[R11-P06 · 50535007885 · job 155929804105](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/job/155929804105) · attempt 1 · 19de3a92accdfaffb52dcd0e367ad293a016913a. См. [статус каждого шага и хеши](evidence/run011/actions.json). OFFLINE ONLY. Аппаратные тесты не проводились.

- [17328347851](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50535007885/artifacts/17328347851) · sha256:7095a42e15babe06fc9c248d64fb2daae4db0714d6b855cc747d4e8c5dc3cc54 · 41 сумм · 2027-03-19T20:19:11Z

## R12-K02 · RUN012 · success

R12-K02 success · 8777fcc210f03aeb3ed15469bc691db8b717960c · [run 50587984869](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869) · [job 156095401458](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/job/156095401458) · attempt 1 · 12/12. [17350637484](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/artifacts/17350637484) sha256:3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c до 2027-03-20T05:50:47Z (549 сумм). [17350144008](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50587984869/artifacts/17350144008) sha256:7ade0ee1c9d5b48c87fce0b38a4e34cdfe98eb74d3187dacfc69975e409ab157 до 2027-03-20T05:50:47Z (2 сумм).


## R12-REPLAY · RUN012 continuation · 21.12.2026

### Attempt 1 — infrastructure failure before guest boot
- Run 50674426561 · job 156365616133 · attempt 1 · request/source 2b30babdd315c80a928c1c8cc9dbcc603333adf7.
- Host preflight SUCCESS. RUN011 source-only snapshot recovered from exact accepted commit/tree a40a4ea9d5807eb0521639d48c67463cc0d875b2 / d75e05beb88b828e806740dee1b4a3fdd888075b.
- Baseline TAR: 448 files, 2,641,920 bytes, SHA-256 b89488643dcd3b1939d039dd656963fdf182ed3bda8fda00f8023928f2004a95.
- Host contract suites: 10 Actions tests + 7 replay-request tests = 17/17 PASS.
- VM failure: nested Azure runner reported KVM False; QEMU refused KVM kernel-module access (Permission denied). OpenIndiana guest did not boot; 374/103 suites NOT RUN.
- Evidence artifact 17384809840, 10,226 bytes, SHA-256 f1ddbc35d118ec5362669383ad0571fd9cc9c982e27c8aedd63d5960acf5d758, ZIP CRC PASS, 16/16 inner hashes PASS.
- Optional K02/J02 artifact downloads in runner returned HTTP 401 and were recorded BLOCKED, no substitution.

### Attempt 2 — TCG fallback, in progress at last update
- Run 50679625274 · job 156381993836 · attempt 1 · source/request 7cf6e114fc0032e1cf1cb8bf0935e6baf519f685.
- Host preflight SUCCESS: pinned AnyVM v0.7.5 has --tcg and --boot-timeout-sec; forced TCG + 1800 seconds, node --check; all Python compile checks; bash -n guest/hosted; 10 Actions + 7 request + 4 TCG override tests = 21/21.
- KVM requirement and local action /dev/kvm access/chmod bypass are conditional only for R12-REPLAY. Other workflow stages retain KVM requirement.
- Guest VM step still in_progress at last check. No regression/TL result yet. No GPU component build, KMOD, driver load or hardware pass-through.


## R12-REPLAY · attempt 2 · failure with test-harness causes
Run 50679625274 · job 156381993836 · attempt 1 · source/request SHA 7cf6e114fc0032e1cf1cb8bf0935e6baf519f685.
- OpenIndiana Hipster 2026.10 amd64 guest booted successfully under TCG. Host preflight 21/21; exact RUN011 source snapshot 448 files, 2,641,920 bytes, SHA-256 b89488643dcd3b1939d039dd656963fdf182ed3bda8fda00f8023928f2004a95.
- run011 75/75 PASS; run012 26/26 PASS; test_actions12 10/10 PASS; replay_request 7/7 PASS; historical TL003/004 PASS.
- TL005/006 baseline: 103 cases, 18 +17 preserved deviations. Fixed replay: 54+49, 0 deviations twice; identical log SHA-256 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4.
- legacy-299 failed only after run004 51/51 and run005 25/25 had passed. ci/ suite: two assembler errors (test_ci.py uses Sun as --64, not GNU gas) and 14 failed assertions due hashlib.file_digest not available in OpenIndiana Python 3.9. Remaining run006–run010 suites were not reached. This is an identified existing test-harness portability defect; 299 remains FAIL until replayed green.
- Attempt2 evidence artifact 17388486673, 55,922 bytes, SHA-256 643c65b9d2253b7a1ded92450c6fc951e394cd82ba72df8e9cea1cf7523a0eb5; CRC PASS; internal 35/35.


## R12-REPLAY attempt 2 · portability correction published
Implementation correction commit f186055ac3de0dc220ae15a7b515b2187003ef58:
- gpu-n150/ci/test_ci.py: both assembler probes use /usr/gcc/14/bin/gcc -m64 -x assembler, not system Sun as --64.
- gpu-n150/ci/seal.py: replace hashlib.file_digest with streaming digest_file() compatible with guest Python 3.9.
- Existing test_transfer now checks digest_file without adding/changing historical test-method count.
- prepare.py preflight compiles test_ci.py before VM startup.
- Next: a single third R12-REPLAY request after verifying no active GPU Actions job.


## R12-REPLAY · attempt 3 · portability fix validation · in progress
Run 50682177638 · job 156390046120 · attempt 1 · source/request f952e1b5ec69b28c603661c79ce354c754c902e1.
- Request: replay legacy 299 + RUN011 75 + RUN012 26 and TL-005/006 baseline/fixed scenarios in one disposable OpenIndiana guest, with no component build.
- Implementation includes portable Python 3.9 SHA and GCC14 assembler tests (commit f186055ac3de0dc220ae15a7b515b2187003ef58).
- Checkout/evidence initialization succeeded; host preflight in progress at last check; guest pending. TCG-only, no KVM, no hardware passthrough.


## R12-REPLAY attempt 3 · OpenIndiana test-harness compatibility

Run 50682177638 / job 156390046120 / source/request f952e1b5ec69b28c603661c79ce354c754c902e1. TCG guest boot and preflight PASS. RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12 PASS. RUN007 26/27 PASS; one ERROR in test_mipi_layout_against_pinned_header: system sys/ccompile.h already defines __packed; layout.c redefines it and -Werror stops compile. RUN008–RUN010 were not reached; legacy 299/374 remains FAIL. RUN011 75/75 and RUN012 26/26 pass; TL005/006 baseline/fixed replay passes 103 cases. Attempt3 evidence 17389126901, 56,154 bytes, SHA-256 d7455d540a529f8e38c8d0551549eaee064c614a03d25f77aa055d841f184590; CRC PASS; internal 35/35. Next one-line source fix: guard only the synthetic fallback __packed macro with #ifndef; do not suppress Werror or remove layout assertions.


## R12-REPLAY attempt 3 corrective WIP

Commit 6027173cb8ebd53a885ff4064a6d0a8985012bcc guards the synthetic layout witness fallback __packed macro. Two local GCC -Werror smoke paths pass (platform macro already defined / fallback definition). Attempt3 itself remains FAILURE and is preserved; attempt4 is required.


## R12-REPLAY attempt 4 · in progress

Run 50684356686 · attempt 1 · source/request SHA 2b256466b66e37f69be001904166984eefab8b92. Tests the guarded fallback __packed macro fix from commit 6027173cb8ebd53a885ff4064a6d0a8985012bcc alongside Python3.9 seal and GCC14 assembler portability changes. Only one active R12-REPLAY TCG VM. Host preflight/guest results pending.


## R12-REPLAY attempt 4 · RUN008 GNU nm selection failure

Run 50684356686 / job 156396898018 / request source 2b256466b66e37f69be001904166984eefab8b92. Artifact 17390530939: 56,641 bytes; SHA-256 6dde74fffb379e0af4e1fd096fe5b293a1eb11044aa1b2843bc1c19759372af1; CRC PASS; internal 35/35.
- RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12, RUN007 27/27 PASS.
- RUN008: 48 tests, 47 pass, one ERROR: test_media_abi.py::test_native_constant_record invoked unqualified nm -C --defined-only; /usr/bin/nm is native Solaris nm because guest PATH places /usr/bin before /usr/gnu/bin. GNU binutils 2.46.1 and /usr/gnu/bin/nm are already present and explicitly checked by guest bootstrap.
- RUN009/010 not reached; legacy 299 and aggregate 374 remain FAIL.
- RUN011 75/75; RUN012 26/26; Actions10, request7, TL003/004 pass; TL005/006 baseline/fixed replay passes 103 cases with expected 18+17 baseline violations and zero in two repeatable fixed runs.
- Next: explicitly select GNU nm and test its --version before applying GNU-only flags; keep all existing constant/symbol assertions and test count unchanged.


## R12-REPLAY attempt 4 · GNU nm selector correction WIP

Attempt4 showed RUN008 test_media_abi.py::test_native_constant_record failed because bare nm resolved native /usr/bin/nm while GNU-only -C/--defined-only flags were passed. GNU nm is present at /usr/gnu/bin/nm and package developer/gnu-binutils 2.46.1 is installed. WIP change explicitly locates /usr/gnu/bin/nm first and validates --version contains GNU; PATH fallback is permitted only for a GNU executable. A local Linux targeted smoke passed 1/1 using GNU nm 2.44. This does not close the OpenIndiana test; a fresh replay is required, with RUN009/010 still outstanding.


## R12-REPLAY attempt 5 · GNU nm fix verification · IN PROGRESS

Run 50736390079 / attempt 1 / job 156561489927 / request/source SHA 85f6f3426f838a88b80304356c55848e7bdf24e5. Code fix SHA: 41ecd402f29a4152f252be75dfaf19a84422162c. Request only the fifth sequential R12-REPLAY. At launch checkout/evidence initialization succeeded; preflight was in progress and guest pending. Subsequent checkpoint records host preflight SUCCESS (21/21 contracts, compile/shell/launcher/TCG/image checks) and guest step IN PROGRESS. This is the only active GPU job. TCG only, no driver/kernel component build, no module load, no device access.


Attempt 5 preflight result · Run 50736390079 / job 156561489927 / source 85f6f3426f838a88b80304356c55848e7bdf24e5. Host preflight passed: 21/21 contracts; Python syntax and shell syntax; AnyVM v0.7.5 TCG + 1800s timeout support; node --check; VM image verified/staged. Guest step is active; results pending.


## R12-REPLAY attempt 5 · completed FAILURE · 21.12.2026

Run 50736390079 / attempt 1 / job 156561489927 / source/request SHA 85f6f3426f838a88b80304356c55848e7bdf24e5; [Actions run](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50736390079). Evidence artifact 17411153779, 57,971 bytes, SHA-256 3e36a25096f5d1f54cefc56c4910360a006452c033ca7af4b778d81a9860d276; CRC PASS and internal manifest 35/35 PASS. Guest booted OpenIndiana Hipster 2026.10 amd64 with pinned AnyVM v0.7.5 TCG; kernel illumos-b566148705. Tool inventory confirms `developer/gcc-14` 14.3.0 and `/usr/gcc/14/bin/gcc`.

- Host preflight 21/21 PASS. RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12, RUN007 27/27, RUN008 48/48, RUN009 70/70 PASS (242 previous tests).
- RUN010 ran 52 tests and failed at `test_tables10.Tables.setUpClass`: `FileNotFoundError: [Errno 2] No such file or directory: 'cc'` at `gpu-n150/run010/test_tables10.py:21`. Five Tables methods did not execute. This is a test harness portability failure; legacy 299 and aggregate 374 remain FAIL.
- RUN011 75/75, RUN012 26/26, Actions10/10, request7/7, TL003/004 PASS. TL005/006 baseline 103 repeats 18+17 historical deviations; fixed 103 has zero deviations twice, identical SHA-256 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4.
- GCC14 RUN010 fix published at commit 4a1a92b34c159a86ca9fd0db323c9facf2190073. No target test claimed until next TCG guest. One Actions job at a time; no hardware.


## Immutable R12-K02 / R12-J02 evidence restored · 21.12.2026

The original GitHub Actions evidence artifacts were reacquired via their original artifact IDs (no repacking/substitution):

- K02: ID 17350637484, 3129012 bytes, SHA-256 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c, ZIP CRC PASS, 550 members.
- J02: ID 17354691728, 937967 bytes, SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce, ZIP CRC PASS, 146 members.

The hashes/sizes match the strict action identity in `gpu-n150/run012/actions12.py`. The old runner-side HTTP 401 is historical; local original artifact retrieval is now PASS. Full-checkout link12 CLI is not yet executed and remains NOT YET QUALIFIED; the earlier narrow helper replay is not promoted. Full verify12 remains BLOCKED by the exact missing RUN011 baseline/history package.


## R12-REPLAY · attempt 6 · GCC14 portability/regression replay · completed SUCCESS

- Run 50748654368 / attempt 1 / job 156600232392 (`native`), source/request SHA 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6; branch agent/oi-intel-n150-gpu. [Actions run](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50748654368). Completed SUCCESS.
- Evidence artifact 17415209698 (73,450 bytes), SHA-256 c14a7c3d9f76937558dced171c6a032acbafa137819506a441b4552b543643f6; CRC PASS; internal SHA256SUMS 37/37. Outputs artifact 17416217252 (1,050 bytes), SHA-256 8a1ad3f7dda49673a9594c653c199b804dca8b5684f697e309e8ff8d7e8cba95; CRC PASS; internal checksum 2/2.
- Guest OpenIndiana Hipster 2026.10 amd64 under pinned AnyVM v0.7.5 QEMU TCG, boot timeout 1800 seconds, no KVM/hardware passthrough. GCC 14.3.0 PASS; RUN010 Tables 5/5; RUN004 51/51; RUN005 25/25; CI9/9; RUN006 12/12; RUN007 27/27; RUN008 48/48; RUN009 70/70; RUN010 57/57; legacy 299/299 with exact counters `previous 242 new 57 skipped 0`; RUN011 75/75; RUN012 26/26; Actions contracts 10/10; request contracts 7/7; TL003/004 PASS.
- TL005/006 baseline 103 scenarios reproduced expected 18 + 17 deviations; fixed 103 scenarios had zero deviations in two byte-identical runs, each output SHA-256 130099c3ceddf45465b9b2d55f34e41d536ef158f859bdcfc5d40941c4bb7f4f. RUN012 replay JSON: overall PASS, failures empty.
- This SUCCESS qualifies the regression replay only. link12-full-cli remained BLOCKED inside attempt 6 because exact K02/J02 archives were not included in its guest transfer; later artifact recovery is a separate subsequent event. verify12-full remains BLOCKED. No kernel build, KMOD, driver load or hardware testing.
- The current branch HEAD at handoff is bd676ef7fc2bf850bba312c7c3b9ccebdf8583f7, not the attempt source/request SHA. The next check is the full-checkout link12 CLI using the recovered exact original K02/J02 archives; retain RELRO FAIL.


## Post-replay continuation · full link12 CLI status and ABI source coverage · 21.12.2026

K02/J02 original artifacts remain verified. Full-checkout link12.py was not run because no project checkout was mounted and the execution container could not resolve github.com. No unauthorized workflow or permission change was made. Status is BLOCKED / NOT EXECUTED; earlier helper replay is partial only. The exact execution contract is recorded in gpu-n150/docs/RUN012-LINK12-CLI-BLOCKER.md.

The drm_core zero caller replay is now attributed to C-only coverage: units12.json includes the CTF shadow translation unit only; the pinned file explicitly says it adds CTF for a Rust module and defines no code/data used by it. K02 consumers records 187 symbols, 202 declarations and zero sites for that TU. This is not absence-of-calls evidence. Rust object/source-bound callsite mapping is still required; runtime ABI remains UNVERIFIED.


---

## 2026-12-24 · GPU-RUN012 RETRY-12 host source-pair qualification · PASS_NON_NATIVE

- Host-only Actions: [51566961025](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51566961025), source commit `633a027ee6c268eacbedbe1600d99a337caf62cf`, job `159375878387`; SUCCESS.
- 51/51 host tests PASS; YAML parse, py_compile, bash syntax, readelf/objdump checks PASS.
- CTF patch 0008 now enters common source tree before A0 export. A0 tree `572a49a1f6603b0f3b3d0505800638da48401ef6`, 1579 paths, manifest SHA-256 `46fd405a2fa4a42ef7c7ae55f3617b53c3bcf4de8f5d34ae92704b6dd905caf1`.
- Actual pinned `gen-flags.sh`, `Makefile.uts` and `COMPILE.tu` were exercised through make argv capture. Positive host GCC smoke: correct `-DKBUILD_BASENAME="drm_facade_ctf"`, exact `-MD -MF <.d>`, nonempty object 1480 bytes and depfile 137 bytes. Negative baseline retained naked quoted basename and reproduced `linker input file not found` under host-only `-fno-pie` compatibility shim. CTF host check = PASS_NON_NATIVE, not native CTF qualification.
- A1 replay tree `292fe8aa08455f31e5641fce7ca18dc7aed7b0b7`, 1594 paths, unchanged manifest SHA-256 `9deffd3894983be248b3fef7d255734e7b58f9fb644b224abb0d777aa3a5da3b`. All 8 intermediate source roots and full A1→A0→pristine reverse proof PASS.
- Artifact ID `17760118722`, 149721 bytes, outer SHA-256 `7e8b23d516867b49d17f4fd64a84381f9a83c1fa5ac81ce67aad9aa91c027928`; local downloaded SHA verified. Machine receipt: `gpu-n150/evidence/run012/host-only/51566961025.json`.
- Last native attempt remains RETRY-11 / Run `51451803844` FAIL at A0 drm_core compile. No native build was performed in this host run. RETRY-12 / attempt 13 is next; immutable request not yet committed at this history update.
- PCI Bus Master ownership/teardown remains P0 OPEN; no physical attach/probe. Driver KMOD acceptance, load/attach, display/KMS, 2D, Mesa/3D, VA-API and physical CHUWI remain NOT TESTED.

