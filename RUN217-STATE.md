# RUN217-RC4 · Tray 1.4.8 · 18 декабря 2026

Решение Technical Team Lead по RC3 + TL31 — HOLD. Новая аппаратная установка не разрешена. Только AX101, без изменений Firmware, чужих драйверов, ОС и старых транзакций. Время контрольных точек Екатеринбург.

## DONE

- 21:42 · pin installed TL31 transaction before staging RC4 · база 78d532a5a110. Tray 1.4.8. Отдельная папка root, BE, база транзакции и входной файл RC4. Пин манифеста, всех 13 заменяемых файлов и родительских связей. Положительные и отрицательные тесты launcher и namespace прошли с локальным объектом Linux. В первом тесте отсутствовала /usr/sbin/route, добавлена проверка отказа и отдельная заглушка внутри namespace. Реальный iwx проверяется в госте. GTK/XEmbed/IPC в 2 темах и 2 масштабах PASS, evidence/rc4-gui.txt.
- 21:39 · persist explicit open permission scoped to one AP · база 4d797b71020d. TL38. Файлы .open отдельно от ключей и их миграции. Неизвестный профиль закрыт по умолчанию. Явный выбор при ручном подключении сохраняется после подтверждения порта. Изменение, отзыв и удаление в сохранённых сетях. Проверка свежести и повтор разрешения после уведомления о начале соединения. Автоматический вход запрещён при конфликте защиты, кэше и частичном скане. 25/25 RC4 на текущем этапе, evidence/rc4-open.txt.
- 21:37 · verify desktop resolver, selected egress and ordinary HTTPS · база 99df93122c28. TL32/33. agent.c 509–535 и 616, net-physical 406–449, net-loc 179–248, route.c 2708–2727. PRIMARY выбирает источник без -i, не подписывает resolv.conf на смену каждой аренды. NWAM отключён. Без доказательства владения файл и PRIMARY сохраняются. Убрано подтверждение одним 204. Обязательны два узла, обычный сайт, NSS, текущий маршрут, проверка TLS и IP_BOUND_IF. Дополнена идентичность. Старые ожидания test_classifier и сертификата явно заменены по TL33.
- 21:34 · report firmware failures even after console gaps · база 9ab4b02e24ee. TL37. Парсер консоли, свойство _ax220_fault только для чтения, счётчики SW_ERR и ошибочного удаления станции до выгрузки модуля. Последний код команды не доказывает её вину. Проверка готовности закрыта при аварии и удержании. tests/test_rc4.py 3/3, повтор радио и TL14 PASS.
- 21:32 · drain assigned BA queues and fence firmware faults · база 25f1c4bef92a. Исправлены границы, выбор очереди по aggqid, ожидание BA, запрет команд и TX после SW_ERR. Ограничение повторов при серии аварий. Сохранены UID и владение DMA до reset.
- 21:28 · prove last aggregation queue survives RC3 station removal · база 3bab6c942304. TL34-A HIGH. Firmware 77 SCD_QUEUE_CONFIG v3, REMOVE_STA v2. В iwx_rm_sta обе петли i < LAST исключали очередь 9 при допустимом диапазоне 2..9. На реальной функции с имитацией прошивки тест rc4_sta.py SRC --baseline возвращает 23. TL34-B. Legacy bgscan выводит qid из tid вопреки динамическому выделению. TL34-C. IRQ SW_ERR не запрещал новые команды до reset. Это не доказывает конкретный триггер аварии ноутбука.
- 21:26 · recover TL31 and isolate hardware evidence · база 937527ed754e. Три обезличенные выборки, фото и решение Team Lead. В отчёте e31ff8b00e8e 929 записей этой загрузки в TIMELINE. Первое локальное подключение через 48,039 с после старта. 15 ALIVE не исключают аварию. TL38 имеет приоритет над прежним запретом.
## IN PROGRESS

Разбор TL32–TL38. Подтверждена конфигурация RC3 с TL31. Исходный iwx 4f22cfd3b1f278b6b7847084ba46e7420720c93956088e280e0f411748cbbc3e, Firmware bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8.

## REMAINING TASKS

Исправления, квалификация Linux и OpenIndiana, откат до RC3 + TL31 и предшественников, единый архив и три отдельных файла.

## CONFIRMED DEFECTS

TL33, TL34, TL37. Текущая загрузка содержит 18 подробных проверок с count=1, десять ACK при неизменном наборе системного DNS и двух разных наборах от DHCP. Видимые на консоли сообщения fatal firmware error и could not remove STA (error 11) в отчёт не попали.

## ROOT CAUSES

reach.check прерывается после одного успешного HTTPS 204, не проверяет getaddrinfo. У parse_kernel отсутствуют обе фразы с консоли. Сведения о прошлых загрузках отделены.

## KNOWN ISSUES

Не установлены источник всех RX ошибок и точная внутренняя причина аварии Firmware.

## OPEN DEFECTS

TL32–TL38, статус HOLD до повторной квалификации.

## HYPOTHESES

IPv4 DNS, выбор маршрута и сбой Firmware могут иметь разные причины. Обновление аренды иногда помогало владельцу. Нет доказательства единственности причины.

## TEST RESULTS

evidence/rc4-first.txt, evidence/rc4-paths.txt. Повтор девяти наборов Python после устранения затенения PASS, в том числе 14 RC4. Пакет и нативный прогон ещё впереди.

## BUILD STATUS

Новая сборка не запущена. Из восьми проверенных запусков все завершились успешно. Последний успешный 50302259848, attempt 1, job 155158974332, SHA 6359f873338ed8f34dec27e2a610e9058fc02c9a. Ссылки, сроки и SHA в ax101-run217/evidence/run-50302259848.json. Последняя неудачная отсутствует.

## FAILED APPROACHES

TL34 отрицательный тест зафиксирован в 25f1c4b. Первый тест отчёта после изменения TL33 поймал затенение identity локальным импортом. Исправлено явным псевдонимом. Старые попытки сохранены ниже.

## NEXT STEPS

Завершить проверку полной цепочки на локальном объекте, TL35/36, квалификация исходников перед нативным прогоном.

## RECOVERY PROCEDURE

Ветка agent/ax101-run217-full-wifi, старт 937527ed754ed1f762fec34a004f24fb68b530cc. Сверить git log -1 -- RUN217-STATE.md, ax101-run217/AGENTS.md, REPLAY-RU.md, историю ci/BUILD и активные Actions. Не дублировать сборки. Синтетические проверки не требуют личных файлов.

## RECOVERY INSTRUCTIONS

Смотреть RECOVERY PROCEDURE и DONE. Рабочий родитель приложения b27ccf28252da47834a0bb10434ce411d12c20ac. Проверочная квитанция evidence/tl31-verified.json. Протокол сохранения в AGENTS.md.

---

# История до RC4

# AX101 RUN217-RC3 · TL31 · 18 декабря 2026

**TL31 · повторная передача на независимое ревью.** HOLD по прежнему RC3 сохраняется до решения Technical Team Lead. RC3 от 6359f87 на ноутбук не устанавливать. База владельца — 49cf4bb с TL22/TL23. Только пользовательская часть AX101, упаковка и проверка. Нативный iwx сохранить. Никаких изменений GPU, USB, тачпада, ОС, Firmware или аппаратуры. Решение о допуске принимает независимый Team Lead, установку разрешает владелец. Время записей Екатеринбург.

## DONE

- 20:06 · publish verified TL31 handoff receipt after final ZIP replay · база 1a98c6bad331. Финальный AX101-RUN217-RC3-TL31-TEAMLEAD-HANDOFF.zip, 45 114 892 байта, SHA-256 8523a850e862ed22c16c8ab261ec09cc1bac1003675404da3202e438c46d89f7. Внутренний снимок состояния 1a98c6bad331a06e8fb4b8f08c28001461a9238b. При повторной упаковке получен тот же ZIP. Все девять предшествующих коммитов TL31 без запусков push. Квитанция в evidence/tl31-verified.json и evidence/tl31-closed.txt.
- 20:00 · record full trial replay and hash-bound update verification · база bc5240427f6a. Прогоны local, package и отдельная проверка исходников из гостя завершились с кодами 0. 325/325. Подмена модуля и трёх полей с пересчитанным внутренним манифестом отклонена. Подробности в evidence/tl31-trial.txt и review/TL31-REPORT-RU.md.
- 19:57 · verify both installers and eight source diffs · база b27ccf28252d. Пробный контейнер. 321/321 Git blob. 8/8 diff. Модуль совпал с гостем. Установщик 1.4.6 совпал с оригиналом из CI. Два запуска упаковки 1.4.7 совпали с новой поставкой. Неверный модуль, SHA драйвера и run отвергнуты. Идентификаторы и проверки в evidence/tl31-package.json и tl31-packaging.txt.
- 19:54 · freeze Tray 1.4.7 profile migration and reproduction suite · база 20c2eb6584b5. Квалификация Linux и оба масштаба Xorg PASS. Дополнено до 21 нового теста. Два варианта 500 циклов с 0 автоматических open, 4 FD и 1 поток до и после. Протоколы и разбор в evidence/tl31-tests.txt и review/TL31-RU.md. Все 8 запусков нативного workflow завершены успешно.
- 19:51 · pin native RC3 provenance and separate Tray 1.4.7 release from held CI installer · база 0b052c1ccd92. Новый код упаковки требует точный SHA нативного модуля, SHA исходников драйвера и run. В replay восстановление исторического установщика отделено от воспроизведения новой версии. Уточнены AGENTS, контроль аналитики отчётов и инструкция обновления.
- 19:49 · select an existing profile explicitly in GTK on policy or key conflict · база ad537a5ad072. GTK выбор без пароля и без варианта по умолчанию. Активация конкретной сохранённой строки, отмена и смена только выбранного ключа проверены. TL31-C HIGH. При изменении ключа или политики после уведомления joining исходная версия передавала устаревший запрос WPA. На одиночной записи обе ошибки воспроизведены и закрыты. См. evidence/tl31-gtk.txt.
- 19:45 · revalidate selected profiles at WPA submission · база 71fd5062b2ff. При конфликте разрешён явный разовый выбор записи из действующего списка. Перед WPA Manager ещё раз проверяет срок выдачи, владельца, разрешения автоматического входа и соответствие ключа. Изменение пароля сохраняется только для выбранного профиля после подтверждения WPA. 19 новых и 126 прежних тестов PASS, см. evidence/tl31-join.txt.
- 19:44 · resolve matching effective keys and policies without rewriting legacy records · база 8e17442a49a1. Profiles.resolve сравнивает эффективный PMK и политику, выдаёт только идентификаторы. Проверяет обе версии файлов, при неполном наборе запрещает автоматический перенос. Запись об отзыве адреса исключает повторное появление через соседний профиль до явного сохранения. Параметры читаются тем же кодом, что в Settings. Данные не переносятся массово.
- 19:43 · reproduce migration, deletion and invalid overlay cases · база 0e35bb1a78f4. На исходниках 6359f87 с добавленным tests/test_tl31.py 9 из 14 утверждений FAIL, исключений нет. TL31-A HIGH. Забытый BSSID возвращается при psk=True через другую запись. TL31-B HIGH. Повреждённая запись уменьшает число кандидатов и может скрыть конфликт. Некорректный PMK проходит get при старой записи поверх которой он записан. Сводка evidence/tl31-red.txt.
- 19:41 · reproduce duplicate legacy profile HOLD on the exact RC3 tree · база e5c62eadab41. Подтверждены ветка, 8 завершённых запусков, архив RC3, 5/5 файлов заключения TL31. Исходный контроль сохранён побайтно. Точные одиночный и конфликтующий контроли ведут себя штатно. Только два одинаковых профиля теряют новый адрес.
## IN PROGRESS

READY FOR INDEPENDENT TEAM LEAD REVIEW — HARDWARE ACCEPTANCE PENDING. Программные испытания закончены. Ожидается независимое решение по TL31. Установка на ноутбук не проводилась.

## REMAINING TASKS

Повторное независимое ревью Technical Team Lead, затем только при допуске и согласии владельца испытания согласно review/HARDWARE-RU.md и review/TL31-RU.md.

## CONFIRMED DEFECTS

TL31, TL31-A/B/C HIGH. См. записи DONE. Старые профили RUN215 содержат пароль, RUN216 и RC2 содержат PMK. Обе версии используют отдельные файлы по BSSID. Изменения подтверждены в модели.

## OPEN DEFECTS

Отказ TL31 устранён в программном контроле. Решение HOLD по 1.4.6 не отменялось. На реальном AX101 остаются открыты степень ускорения, поведение при смене BSSID, все причины RX/TX ошибок, питание и длительная работа.

## HYPOTHESES

Наличие дублей именно на телефоне владельца не установлено. Нет доступа к его профилям и нет необходимости их получать.

## TEST RESULTS

Из финального ZIP проверены три манифеста (110, 22, 17), 321 Git blob, восемь патчей на стадии сборки, неизменность всех 15 резервных файлов и 232 файлов исходных журналов. Базовые 304/304 и дополнительные 21/21, контроль Team Lead, 11/11 отказов на старом коде и PASS на TL31, C с ASan/UBSan, TL14, TL22/TL23, оба повтора по 500 циклов, Xorg GTK3 обе темы, XEmbed, IPC, гостевой код, проверка метаданных, воспроизведение обоих установщиков и полная модель восстановления до RUN215 PASS. По 14 прерываний с D1 и без D1. Два масштаба проверены до упаковки, стандартный повторён из окончательной поставки. Подробности и SHA журналов финального прогона в evidence/tl31-closed.txt.

## BUILD STATUS

Tray 1.4.7 и упаковка — b27ccf28252da47834a0bb10434ce411d12c20ac, установщик SHA-256 c0e3189bbe26b5b032b22936f4490b4b0e1dfc084fac44feb57dd53cf8ba1d8b. Точный iwx из [50302259848](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50302259848), attempt 1, [job 155158974332](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50302259848/job/155158974332). Код 6359f873338ed8f34dec27e2a610e9058fc02c9a, iwx 4f22cfd3b1f278b6b7847084ba46e7420720c93956088e280e0f411748cbbc3e. Нативный прогон Python относится только к 1.4.6. Новая сборка iwx не проводилась. Логи, сроки, ссылки и SHA-256 всех четырёх контейнеров в ax101-run217/evidence/run-50302259848.json. Последняя успешная сборка — 50302259848. Последняя неудачная — отсутствует среди восьми проверенных запусков. Не менять ci/BUILD.

## FAILED APPROACHES

Прежнее условие len(group)==1 отвергало равные профили. Два первоначальных теста гонки на дублях не достигали joining на старой версии, поэтому для изоляции убрана лишняя запись. Повтор доказал две отправки WPA в старом коде. Ошибка вывода утилиты tail после двух завершённых стресс-тестов не относится к их результатам. Повторы проверяются отдельными кодами выхода. Остальная история ниже.

## NEXT STEPS

Передать проверенный архив независимому Team Lead. После решения сверить коммит и сумму установщика. Не ставить ZIP из Actions. Для следующего шага сверить AGENTS.md и последние записи о состоянии. Не менять приложение или драйвер без нового подтверждённого основания.

## RECOVERY INSTRUCTIONS

Ветка agent/ax101-run217-full-wifi. После git fetch сверить git log -1 -- RUN217-STATE.md, ax101-run217/AGENTS.md, историю ci/BUILD и активные Actions. Точка входа TL31 e5c62eadab419d98d6d9abe5d88838f3ad086fdb. Сборка приложения из b27ccf28252da47834a0bb10434ce411d12c20ac по ax101-run217/REPLAY-RU.md. Точный контроль из корня Git — python3 -B ax101-run217/tests/profile-check.py ax101-run217. Старый журнал в evidence/tl31-original.log. Для полной поставки из распакованного архива выполнить bash replay.sh. Дополнительная сверка двух архивов и клона project документирована в review/Controls/tl31-closed.py. Диагностику и фото владельца не публиковать.

---

# История RC3 до HOLD TL31

# AX101 RUN217-RC3 · TL24–TL30 · Tray 1.4.6

**READY FOR INDEPENDENT TEAM LEAD REVIEW — HARDWARE ACCEPTANCE PENDING**

**HARDWARE ACCEPTANCE PARTIAL — CONTINUE DEVELOPMENT** (решение TL по RC2). RC3 на ноутбук не устанавливать. Только AX101, API 77, OpenIndiana Hipster amd64. Сохранять 49cf4bb и предков, без изменений ядра, видео, тачпада и накопителей. Время записей Екатеринбург.

## DONE

- 19:06 · verify final RC3 handoff and publish SHA-256 receipt · база da842ee61fa7. AX101-RUN217-RC3-TEAMLEAD-HANDOFF.zip, 44640979 байт, SHA-256 e8926d3243ec558a4496e8ef5ca761a1b06737a9aab26ac1f226451c00eff7b7. Внутренний снимок da842ee61fa7bbece486d2bb48dcc229ca59aafe. Проверка готового ZIP, раздельные replay.sh local и package, автономная диагностика, 500 циклов, сверка исходников гостя, четыре ZIP и повторная упаковка PASS. Этот коммит добавляет только квитанцию и состояние.
- 19:01 · qualify RC3 for independent review after full archive replay · база cbcc87852256. Полный последовательный bash replay.sh из пробного ZIP завершён. REPLAY_LOCAL, GUEST_SOURCE_MATCH, REPLAY_EVIDENCE, REPLAY_PACKAGE PASS. Результаты evidence/rc3-replay-trial.txt. Проверены три манифеста, все четыре контейнера GitHub, воспроизводимость упаковки, исправления прежних HOLD, новые контроли, диагностика и rollback.
- 18:57 · verify offline tools, guest replay and recovery from trial ZIP · база 8b21193b7f91. Проверены три манифеста, 301 Git blob, точный установщик, обратное восстановление Git через state.diff, дополнительная нагрузка и повтор по гостевым исходникам из ZIP. Сводка evidence/rc3-trial-offline.txt. Индикатор PRIVATE KEY в исходниках R5 относится к строке формирования PEM из переменной в cache-submit.py, содержимого ключа в этой строке нет.
- 18:55 · validate native payload, replay guest files and rollback through RUN215 · база 91f8997296ff. modload=0, modunload=0, 121 проверка Python в госте плюс платформенные контракты и транзакция с ошибкой записи модуля. Два повтора package.py идентичны CI. Из настоящего установщика 304/304 и обе цепочки отката PASS. Сверены все 4 изменённых файла гостя. Вторая проверка на них в Linux включая TL14, TL23, RC3 и семь мутаций PASS. См. review/Controls/guest-check.sh, evidence/rc3-payload.txt, evidence/rc3-verified.json.
- 18:53 · record native OpenIndiana success and four verified artifact hashes · база 449978e660b5. Сверены attempt 1 и SHA исходников по полному журналу, четыре ZIP по GitHub digest и CRC. iwx 4f22cfd3b1f278b6b7847084ba46e7420720c93956088e280e0f411748cbbc3e. Установщик 43fbbaa1dcac1243c5e5979fb40da522473500ad22399f336f13ec17a12dc785. Сохранились шесть предупреждений BASH_XTRACEFD о трассировке и предупреждение runner о Node 20. Артефакты и сроки в evidence/run-50302259848.json.
- 18:16 · support RC3 reports in the offline analyzer and stress 500 recoveries · база 78e003e173ae. RC3-04 MEDIUM. Автономный инструмент из Diagnostics.zip читает 1.4.4–1.4.6 и учитывает portal. Подтверждены отказ старой версии, повтор из отдельного архива и чтение RC2 без ошибок. 10 свежих UMAC, медиана 10797 мс, p95 10952 мс в RC2. В review/Controls/rc3-long.py 500 OFF/ON, 500 новых BSSID, 500 потерь, 500 прерванных поисков, 1000 WPA и ноль автоматических open, число дескрипторов и потоков не выросло. См. evidence/rc3-diagnostics.txt. Деревья app, ci, driver, tests, package.py и update совпадают с 6359f87.
- 18:13 · verify exact source replay and GitHub host artifact · база a483e28c54b1. REPLAY_LOCAL=PASS на точном дереве сборки. 301 Git blob, 7 исходных diff, контроль неизменности предков, GitHub host 17229126480 по SHA-256 и ZIP PASS. В evidence/rc3-source-6359f87.txt и review/TEST-MATRIX-RU.md сопоставлены результаты и ограничения.
- 18:11 · track native job 155158974332 · база 6359f873338e. Проверен удалённый SHA и статус in_progress, журнал и метаданные evidence/run-50302259848.json. Во время ожидания повтор локальных проверок на точном дереве сборки.
- 18:11 · qualify TL24 to TL30 on OpenIndiana · база 3af93d21d861. Семь запусков проверены, активных нет. Единственное изменение сборки после квалификации — маркер ci/BUILD. Кандидат восстанавливается через git log -1 --format=%H -- ax101-run217/ci/BUILD.
- 18:10 · pass archive controls and GTK before native qualification · база ec7a5f599257. REPLAY_LOCAL=PASS после восстановления, обратные контроли 7 отказов из 7 на 49cf4bb, 7/7 мутаций C отклонены, TL14 и TL22/TL23 перепроверены. Повторены оба масштаба Xorg и темы GTK, два прогона XEmbed и IPC. Результаты evidence/rc3-replay.txt. Добавлены критерии аппаратной проверки.
- 18:09 · qualify the final local payload and record engineering findings · база e538b1754d9b. Проверены оба qualify.sh, 183 + 46 + 38 + 18 + 19 сценариев из содержимого пакета, обе цепочки через RC2 и TL14 до 215 с 14 прерываниями каждая. Установщик на этом этапе с тестовыми объектами. Детали evidence/rc3-local.txt и review/ENGINEERING-RU.md.
- 18:07 · trace boot, DHCP time and TX completion codes · база a181d185d260. Таймлайн RC2 в review/PERFORMANCE-RU.md. От 15,23 до 56,04 с не зафиксирована попытка WPA. Первое ready ручное. Две группы tx_fail около потерь 95 и 222, последние коды 0x82/0x83, предел повторных передач. 13 ierrors не разложены по причинам. Время настоящей радиосвязи RC3 не измерялось.
- 18:05 · retry interrupted discovery with bounded spacing · база 4eb96b439a7f. RC3-03 HIGH. При занятости или прерывании первого поиска Tray откладывал поиск на 90 с без соединения. Восстановление с включённым авто и безопасным состоянием использует 3, 6, 12, 24 с. Запрет на старые результаты сохранён. Отказ до исправления и 19 успешных тестов в evidence/rc3-backoff.txt. Восстановление RC3 описано в review/RECOVERY-RU.md.
- 18:02 · align RSN admission and invalidate old foreground hints · база d8d5b9268fb0. RC3-01 HIGH. UMAC не проверял групповой шифр, хотя helper просит CCMP. RC3-02 MEDIUM. Переход в SCAN без iwx_init мог использовать старую границу времени. Обе ошибки воспроизведены и закрыты. Контроли в evidence/rc3-edge.txt. Дополнительные 6400 прогонов настоящих WL_SCAN и диспетчера, обе темы GTK, два масштаба, XEmbed, IPC и разовый вызов браузера через заглушку Gio PASS.
- 17:57 · qualify the 285 inherited tests, 18 additions and rollback chain · база 8e7dfcdad974. Архив с локальным тестовым объектом, без загрузки модуля. Проверены 14 прерываний для каждого режима D1, обе цепочки отката, GTK и XEmbed 100%, повтор TL14, 7 отказов на RC2 и 7 мутаций C. Воспроизведение в review/replay.sh и review/Controls. Сводка evidence/rc3-preflight.txt.
- 17:55 · pin the installed RC2 transaction and isolate RC3 rollback · база 82a4e1538df6. Tray 1.4.6, маркер RC3.146, отдельные /root/AX101-RUN217-RC3-Installer, var/opt/ax101-run217-rc3 и BE. Проверка 49cf4bb, его manifest и всех after/before до RUN216. Расширена цепочка transaction217.py. В test217.py обновлено только значение строки выпуска. Предварительно пройдены 13 запусков и защищённая проверка от UID 0 с ожидаемыми отказами до установки. Полные проверки в работе.
- 17:53 · TL27 remove redundant polling waits on verified transitions · база 67365700ff3a. Два отдельных чтения порта сохраняются. Убрана фиксированная пауза между ними, учащён опрос при активной ассоциации и выдаче адреса. Только исчерпанный поиск после final допускает досрочный отказ. Адаптивный поиск и backoff ограничены. В illumos agent.c, select.c и defaults.c выявлены случайный отложенный старт до 1999 мс и сбор OFFER по умолчанию 3 с. Общие параметры не изменены. 18 тестов PASS. Реальная скорость открыта.
- 17:52 · TL28 TL30 separate system DNS and bind portal launch to manual RUN · база bc0f57817033. Проверки DNS и HTTP(S) остаются на iwx0. Для открытой сети HTTP 511 либо два согласованных перехвата при отсутствии HTTPS 204 разрешают единственный запуск фиксированного адреса в браузере после ручного выбора. Ошибка TLS сама по себе этого не делает. Повтор через 10 с. При отказе системных DNS отдельно проверяется DNS из подтверждённого ACK, без объявления рабочего интернета. 15 тестов PASS.
- 17:50 · TL26 resolve compatible mobile profiles and persist after WPA · база e16062d9869e. Уникальный владелец SSID + совместимый WPA2-PSK, приоритеты и запреты привязаны к исходному профилю. Без копирования ключей для сменного BSSID. Сохранение после двух подтверждений порта нового RUN до DHCP. Несовместимость, неоднозначность и открытая сеть исключены. Исправлен повторный выбор прежней ESS при потере интернета. 9 новых и 142 прежних теста PASS. scan217 с настройками CI PASS, 100000 FW, 250000 RX, 10000 OFF/ON, конкурентные 20000 RX.
- 17:48 · publish join phase diagnostics and enforce explicit open intents · база 885fe70196c2. В _ax219_join версии 146 публикуются фаза MLME, port_valid, счётчики таймера и состояние поиска. Отказ автоматическому open в Controller и helper. Пять тестов приложения и 20000 переходов C PASS. Для TL14 добавлена только заглушка вызова таймера в старом стенде, контроль таймера выполняется в rc3_join.py.
- 17:46 · TL24 TL29 TL30 bound discovery and recover stalled management frames · база 36735e9f0202. Сохранён patch, исходные хеши, tests/rc3_join.py. После final поиск без цели приостанавливается до следующего WL_SCAN. Один повтор management после IEEE80211_TRANS_WAIT, с проверкой состояния и teardown через прежний callout. Разовое право открытой сети гасится при потере связи или stop. Исправлен висячий else в iwx_init_task. Пройдены локальная компиляция трёх объектов, TL14 и 20000 циклов ASan/UBSan. Нет вывода о физической причине пропуска первого ответа.
- 17:44 · TL25 retire intentional link transitions before recovery · база 115ee0d7b7b1. Реальные функции Manager до изменения воспроизвели два отказа. Сброшена ссылка на старое радио при переключении и OFF, отказ поиска исчезнувшего AP не увеличивает число ошибок пароля. tests/test_stability.py, test_manager, test_rc2, test_tl22, test_tl12_recovery — 99 PASS, включая 25 циклов.
- 17:43 · isolate OFF penalties and missing AUTH clock · база da577ce25085. Обезличенные интервалы в evidence/rc3-baseline.txt. 5/5 первых попыток после ON начались при published=1, с ложной потерей и штрафом 40 с. 95 не объясняется одним published. Во всех шести изменился канал, epoch не вырос. В GLD отсутствует вызов if_watchdog для ic_mgt_timer. ieee80211_output.c назначает IEEE80211_TRANS_WAIT, ieee80211.c должен отсчитывать его в AUTH/ASSOC. На фото 24 успешных ALIVE, отдельные routed и dhcpagent, сообщения накопителя и рабочего стола не доказывают ошибку AX101.
- 17:41 · restore RC2 baseline and pin RC3 recovery protocol · база 7a8247b9e32c. Сверены HEAD GitHub, 7 запусков, активных нет. Изолирована текущая загрузка, 1639 событий, 24 ALIVE, 10 link_up, 9 link_down.
## IN PROGRESS

Разработка и программная квалификация RC3 завершены. Ожидается независимое решение Technical Team Lead. Аппаратной приёмки RC3 ещё не было.

## REMAINING TASKS

Независимое ревью. Только после решения Team Lead и явного согласия владельца — установка RC3 поверх 49cf4bb и аппаратная приёмка по review/HARDWARE-RU.md.

## CONFIRMED DEFECTS

В RC2 подтверждены 6/10 неудачных авто, включая первые пять после ON, повторные запросы пароля и несовпадение двух источников DNS при исправном интернете. Устранены воспроизводимые программные причины и дополнительные RC3-01–04. См. review/ENGINEERING-RU.md и TEST-MATRIX-RU.md. Из этих исправлений не следует, что физическая причина каждого отказа установлена.

## OPEN DEFECTS

Подтверждённые отказы исправлены на стенде. Открыты фактическая доля автоподключений, источник 13 ierrors, доступность DNS при иных системных настройках, портал, нагрузка и питание. Проверить по review/HARDWARE-RU.md после допуска.

## HYPOTHESES

Нет доказательства потери конкретного кадра AUTH либо ASSOC. По телеметрии выбор BSS состоялся, RUN не наступил. Два набора DNS в ACK и один неизменный набор системных проб, 0/10 PRIMARY. Точный источник текущего resolv.conf не установлен. Нет доказательства связи ierrors с UMAC.

## TEST RESULTS

Из итогового ZIP проверены 304/304 на файлах установщика, Linux ASan/UBSan, отрицательные мутации, TL14 и TL22/TL23, новая MLME и восстановление, две конфигурации отката до 215. На CI OpenIndiana 121 тест Python, платформенные проверки, реальная компиляция, modload=0 и modunload=0. В Xorg отдельно GTK3 и IPC, две темы и два масштаба. Квитанция evidence/handoff-50302259848.txt. Сведения о запуске и артефактах evidence/run-50302259848.json. Повтор из упаковки не измеряет радио или питание.

## BUILD STATUS

Последняя успешная RC3 6359f873338ed8f34dec27e2a610e9058fc02c9a, [run 50302259848](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50302259848), attempt 1, [job 155158974332](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50302259848/job/155158974332), success. URL, SHA-256 и expires_at для каждого ZIP в ax101-run217/evidence/run-50302259848.json, журнал и копии в архиве. Срок Evidence до 17 января 2027, остальных до 18 марта 2027 UTC. Предыдущий успех RC2 49cf4bb3d0e2477ac54a67d825f559409a6dcec9, 50238632072 attempt 1 job 154945576727. Последняя неудачная сборка — отсутствует в восьми запусках серии. История локальных ошибок, исходных HOLD и отрицательных контролей сохранена.

## FAILED APPROACHES
Дополнительный Linux-прогон TX по извлечённым файлам гостя потребовал также неизменённый if_iwxreg.h. Заголовок из базового дерева сверяется по SHA-256. Сохранены исходный отказ и повтор.
RC3-04. Первый прогон из Diagnostics.zip завершился Unreadable or unsupported report. Внешний разборщик принимал только 1.4.4 и 1.4.5. Отрицательный журнал сохранён. Исправление не входит в системный Tray.
При первом повторе из архива проверка имени BE ожидала RC2. Исправлен префикс теста. Проверка повторного SCAN теперь отличает время предыдущего прохода от нового, в первой фикстуре предполагался ноль после предыдущего перехода.

Прямой запуск scan217.py без настроек CI остановлен ограничением LeakSanitizer под ptrace. С ASan/UBSan по ci/qualify.sh пройден. Первой компоновке стенда TL14 не хватало ax219_clear, добавлена производственная функция. Выключение одного из двух последовательных обнулений open_once оказалось эквивалентной мутацией. Проверка реального перехода в AUTH вместо SCAN отвергает дефект. Из полного запуска новых тестов на RC2 исключены 6 ошибок отсутствующих API, в отрицательном контроле учитываются только 7 настоящих отказов утверждений.

## NEXT STEPS

Передать на независимое ревью. Сверить доверенный SHA-256 с evidence/handoff-50302259848.txt и прочитать 00-START-HERE-RU.md. Тестирование на физическом ноутбуке допускается только после решения Team Lead и разрешения владельца.

## RECOVERY INSTRUCTIONS

Получить agent/ax101-run217-full-wifi, git log -1 -- RUN217-STATE.md, сверить дерево и запуски Actions по изменениям ci/BUILD и workflow. Не создавать дубль 50302259848. Прочитать ax101-run217/AGENTS.md, review, evidence, REPLAY-RU.md и этот раздел. Стартовый HEAD 7a8247b9e32c888828445b799ab8e7f82d826031. Снимок кода 6359f873338ed8f34dec27e2a610e9058fc02c9a. Приложение, driver, tests, ci, update и package.py не менялись после старта. Последующие проверки, автономный анализатор и документация в state.diff. В доверенном комплекте выполнить sha256sum -c SHA256SUMS, python3 -B verify-handoff.py ../AX101-RUN217-RC3-TEAMLEAD-HANDOFF.zip и bash replay.sh. В GitHub сверить evidence/run-50302259848.json и rc3-verified.json. По квитанции в следующем коммите сверить итоговый SHA. Не помещать в Git личные материалы и бинарные копии.

---

# Архив предыдущих решений и квалификации

# AX101 RUN217-RC2 · TL22 и TL23 · Tray 1.4.5

**READY FOR INDEPENDENT TEAM LEAD REVIEW — HARDWARE ACCEPTANCE PENDING**

Ветка agent/ax101-run217-full-wifi, восстановлена от c5f165ff9cec3df59e453bd8e8ded80216e3c1d7. Аппаратная база 5b55fad8f2b2d32cecb30b3398c51d6642333bb1, RUN217 + TL14 / Tray 1.4.4. Не менять GPU, тачпад, ядро или Firmware 77. Аппаратная приёмка владельцем после разрешения Team Lead.

## DONE

- 12:04 · Итоговая квитанция после упаковки. AX101-RUN217-RC2-TL22-TL23-TEAMLEAD-HANDOFF.zip · 41423584 байт · SHA-256 683d4b3e2b5ca5562cb37509020795df21973022bfb3bc513a60c3833d9a92b4. Состояние в архиве 66eb668353d39d29fe782ade7715313e7ff88a89. Файлы сборки неизменны. Выходные данные воспроизведения в ax101-run217/evidence/handoff-50238632072.txt.
- 12:01 · prepare TL22 and TL23 for independent review · база ce63be3963d8. После исправлений повторены исходные контрпримеры, локальные и нативные тесты и весь replay из предварительного архива. Контрольные суммы, исходники, старая ошибка XEmbed, результаты отрицательных тестов и инструкции сохранены. Монтаж на ноутбук не выполнялся.
- 11:59 · cross-check nested manifests against Git and CI · база 89ff839a04c7. Добавлена автономная проверка review/verify-handoff.py для единого ZIP. Пробная поставка проверена на совпадение трёх манифестов, исходных тестов TL, job и попытки, четырёх артефактов, модуля, установщика и команд. Единственное срабатывание проверки ключей в cache-submit.py соответствует выражению формирования PEM, данных ключа нет.
- 11:57 · verify guest module, reproducible installer and rollback to RUN215 · база 4aeabf8f8e7f. Модуль и установщик сверены с исходниками и CI. Две повторные упаковки идентичны. Сохранены SHA-256 точной строки установки и установщика, сведения о госте и результатах проверок. Нативный запуск с синтетической исходной системой отделён от испытаний в Linux.
- 11:55 · verify native run 50238632072 and all four artifact digests · база 8cd48dc5e9f1. Job 154945576727 завершён успешно. AX101_CI подтверждает попытку 1 и SHA. Проверены четыре ZIP. Предупреждения BASH_XTRACEFD в трассировке shell и переход GitHub с Node.js 20 на 24 сохранены в журнале.
- 11:19 · match six diffs and downloaded CI qualification to 49cf4bb · база 872dfff6b24b. Повтор из Sources.zip подтвердил 282 файла Git и воспроизводимость шести diff. Проверена загрузка ZIP квалификации CI 17201096235, срок и SHA в реестре запуска. Нативный шаг 9 выполняется.
- 11:16 · track native run 50238632072 and verify the submitted tree · база 49cf4bb3d0e2. Сверены удалённый ref и дерево исходников 49cf4bb3d0e2477ac54a67d825f559409a6dcec9. Статус job 154945576727 при записи — in_progress.
- 11:16 · qualify TL22 and TL23 in native OpenIndiana · база 3e91ec084b4b. Сборка по результатам полного локального повтора. Тестовые и производственные файлы неизменны с 9a49755, добавлены свидетельства и переключатель CI.
- 11:14 · record TL22 and TL23 review matrix and repeated Xorg tests · база 9a497554fe4a. Зафиксированы условия, уровни доказательств, риски, команды воспроизведения и границы аппаратной приёмки. Проверены итоговые снимки 217-watchdog и сохранена утверждённая компоновка.
- 11:13 · require fresh challenges after a late BMISS · база a4a86b216ec4. TL23c HIGH. После 180 с без исходного RX первый запоздалый BMISS использовал старые попытки. При первой смене уровня доказательств цикл начинает счёт заново. Повторное уведомление внутри цикла срок не продлевает. Добавлен тест реальной функции iwx_rx_bmiss и проверка вывода в госте.
- 11:11 · show uncertain radio without a stale signal and verify rollback · база 0effab6b11dd. Обычный GTK и 125% успешно прошли XEmbed и IPC. TL23b низкая. При визуальной проверке обнаружены обрезка текста и старый уровень сигнала на карточке. Сокращён статус и убран RSSI на время проверки. Исходная геометрия сохранена.
- 11:07 · reject seven watchdog mutations and wait for the XEmbed handshake · база ef506ca5cae7. Добавлены отрицательные контроли 335cd5f и семь мутаций, новый статус GTK и стенд ожидания фактического XEmbed до 6 с вместо фиксированной секунды. Исходная проверка встраивания остаётся обязательной.
- 11:05 · bind UMAC intent to RUN and keep discovery on a blind receiver · база 869d01a2e1f7. TL22a HIGH. До запроса helper могла исчезнуть ассоциация и произойти подмена UMAC на foreground. Сверяем epoch и started_ns. TL23a HIGH. Самопроверка при отсутствии исходных признаков могла навсегда отложить survey. Режим 2 сохраняет поиск без мутаций, режим 1 защищает короткую серию проверок на домашнем канале. Стоимость TX-меток 40960 байт на адаптер.
- 11:03 · bound sparse RX and BMISS recovery without releasing UMAC · база 387be36ee601. Кандидат TL23 различает принятый запрос, отказ отправки и одиночную передачу SUCCESS текущего RUN. Фильтр MAC ID, защита survey и отдельная индикация неопределённости. Версия 1.4.5, ревизия TL22-TL23 в BUILD и tl=23 в ALIVE.
- 11:00 · prove unbounded watchdog branches on the preserved source · база fd234110f9c9. ieee80211_output.c принимает probe в очередь до подтверждения доставки. iwx_rx_tx_cmd различает SUCCESS, DIRECT_DONE и отказ. В старом ax218_due без трёх beacon нет probes, при ошибке SEND_MGMT нет прогресса.
- 10:58 · separate UMAC discovery from DHCP grace and repair · база d715eba14485. После 60 с ожидания остаётся только разовое уведомление того же RUN. Пауза не продлевается. Измерение backoff привязано к поколению. Ручной и фоновый survey разделены с renew и WPA.
- 10:54 · isolate survey starvation from late lease notifications · база 0eab4acbe7fa. TL22. Время истекало только в ветке manual. Пока late не пуст, ручной запрос переадресуется в poll, а автоматический путь с unconfirmed выходит до discover. При blocked даже часы восстановления не запускаются.
- 10:52 · record Team Lead HOLD and reproduce both blockers · база c5f165ff9cec. Замечания по 335cd5f открыты. SHA комплекта ревью 3e3726cb274b4702e8f06c33fd6da319708c75a5bd8c372b63d5d091725d6e17, девять файлов сверены. Неизменённые воспроизведения добавлены в tests.

## IN PROGRESS

Программная квалификация и упаковка завершены. Ожидается решение независимого Team Lead.

## OPEN DEFECTS

По 49cf4bb известных блокирующих программных отказов в проверенных сценариях не осталось. HOLD независимого ревью 335cd5f остаётся в силе для старого кандидата. Новая версия предназначена только для повторного ревью. Допуска на ноутбук нет. Реальные DHCP, AP loss под нагрузкой и при энергосбережении, RF OFF и создание BE на ноутбуке не проверены.

## HYPOTHESES

Воспроизведены программные сценарии. Неизвестны частота пропуска BMISS, отказ очереди, прохождение DHCP и длительность восстановления в эфире.

## TEST RESULTS

- Окончательный ZIP. Сквозная сверка 71/19/17 записей трёх манифестов и 282 файлов Git, повторная упаковка идентична. После прерывания окружения повторены отдельные режимы local и package, GTK3, XEmbed, IPC. Оба режима и повторные тесты интерфейса PASS. Анализ диагностики и state.diff PASS.
- Пробная поставка прошла REPLAY_LOCAL, REPLAY_EVIDENCE и REPLAY_PACKAGE. Обе цепочки возврата завершились на RUN215. См. evidence/tl22-tl23-trial.txt.
- Проверка пробного ZIP по всем 282 объектам Git PASS. ANALYSIS, DIAGNOSTICS_MATCH, STATE_APPLY и HANDOFF_CROSSCHECK PASS. Проверка создана после сборки и не меняет исполняемые компоненты.
- modload и modunload по 0, ядро совпало. На извлечённом гостевом C повторены TL14, TL23 и 17 мутаций. Пакет 183+46+38+18 PASS. Откат до RUN215 с двумя вариантами D1 и 14 прерываниями на каждый PASS. См. evidence/tl22-tl23-payload.txt и tl22-tl23-verified.json.
- Нативная OpenIndiana, 49cf4bb, EXACT_NATIVE_GMAKE, KRTLD_NATIVE_MODLOAD и NATIVE_RUN217 PASS. См. evidence/native-50238632072.txt.
- 49cf4bb, локальный REPLAY_LOCAL=PASS с отрицательными контролями. На runner HOST_QUALIFICATION=PASS и RUN217_APPS=PASS, включая TL23_BMISS, TL23_BOUNDED и TL23_TX_EPOCH. См. evidence/tl22-tl23-source-49cf4bb.txt.
- 9a49755 REPLAY_LOCAL=PASS, 285 Python, ASan/UBSan, TL14, 9 новых мутаций, две темы GTK3 и 2 масштаба, транзакции до RUN215 PASS. См. evidence/tl22-tl23-before-native.txt.
- GTK3 в Xorg, Adwaita и Adwaita dark, 100% и 125%, XEmbed сверху и снизу и 200 IPC на масштаб PASS. См. evidence/tl23-gtk.txt.
- До исправления сработал assert при первой проверке после позднего BMISS. После исправления получены новые запросы и RX предотвратил ложный разрыв. Укороченные и чужие BMISS отвергнуты. Все 9 новых и 8 прежних мутаций отвергнуты. См. evidence/tl23-bmiss.txt.
- REPLAY_LOCAL=PASS с обратным diff 335cd5f, TL22_TL23_NEGATIVE_PAIR, 183+46+38+18, два варианта D1 и 14 границ прерываний до RUN215 PASS. Подробности evidence/tl22-tl23-preflight.txt.
- bash qualify PASS. Семь мутаций TL23 отклонены. Первый прогон Xorg при одновременных тестах прервался на is_embedded после 1 с, причина задержки не доказана. См. evidence/tl22-tl23-local.txt.
- На 869d01a три FAIL и один ERROR в дополнительных проверках. Теперь 18 PASS, 11 resume PASS, 100000 уведомлений, 250000 RX, 10000 ON/OFF, concurrent TX и TL14 PASS. См. evidence/tl22-tl23-edges.txt.
- tl23_radio.py, ASan/UBSan, переход в SCAN ровно один раз на 14 и 13 с синтетического времени, 5000 циклов. TL14, 8 прежних мутаций, TX epoch и gcc GNU17 PASS. См. evidence/tl23-first.txt.
- Старый C, tests/tl23_radio.py FAIL. За 180 с получено 0 вызовов и 178 отказов соответственно, losses=0. Повторно PASS Python 38+35+11+23+17.
- TL22 на старом коде 12/12 FAIL, после исправления 12/12 PASS. Независимый тест 19 scan вместо 0. В стенде устранён повтор epoch отключения при возврате AP. См. evidence/tl22-verification.txt.
- 12 дополнительных сценариев на старом приложении воспроизводят дефекты, включая смену поколения, отмену и потерю связи, см. evidence/tl22-matrix-red.txt.
- Старые 267 PASS по ревью. Вновь на 335cd5f TL22 FAIL, 0 вызовов за 18 запросов. TL23 REPRODUCED, обе ветви 180 с без выхода из RUN на C гостя. Журнал evidence/tl22-tl23-red.txt.

## BUILD STATUS

Последняя успешная сборка [50238632072](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50238632072) · попытка 1 · [job 154945576727](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50238632072/job/154945576727) · [журнал](https://api.github.com/repos/Cadiocto/WhateverXe-MiniBook-X-N150/actions/jobs/154945576727/logs) · исходники 49cf4bb3d0e2477ac54a67d825f559409a6dcec9. Полная запись в ax101-run217/evidence/run-50238632072.json. SHA-256 ниже относятся к ZIP GitHub.

- [17202997714 · AX101-RUN217-Module](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50238632072/artifacts/17202997714) · sha256:2ab385db9dbf10acfc7684c9d825824ed3e381f6f46af0bec890c61a5e8fab13 · до 2027-03-18T06:16:21Z
- [17202912023 · AX101-RUN217-Installer-for-review](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50238632072/artifacts/17202912023) · sha256:4f68d706d6b595c196fccac49d9f9eafcce36ee2556566d946229417f0fab73f · до 2027-03-18T06:16:21Z
- [17202837127 · AX101-RUN217-Evidence](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50238632072/artifacts/17202837127) · sha256:7056e869abe3e95e84f605bea955173baf08b3477507aeb5772056dbb7d9c38b · до 2027-01-17T06:54:15Z
- [17201096235 · AX101-RUN217-qualification](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50238632072/artifacts/17201096235) · sha256:f453d76dfdf6bf1510b64f68ca68e576ac594d88807132ab17765b05c23ab51b · до 2027-03-18T06:16:21Z

SHA-256 внутри контейнеров. Модуль 3a210f04859e86986dbdbf70e7d283d513313d8a62ea1a188e1d34619b7da35e. Установщик ac5e76e78594e3460d492101b4d17cf913e6e259d28d768db28228417b7a234f. Журнал af8995bf4f18b5d1bee27f6f3c8434cad06a291447423eab5c388f503903bbba.

Последняя неудачная сборка отсутствует среди семи проверенных запусков RUN217. Предыдущий успех 50180273429 по 335cd5f получил HOLD. Первая неудача XEmbed и отрицательные контроли зафиксированы отдельно от нативных запусков.

## NEXT STEPS

Team Lead проверяет поставку с указанной внешней суммой и оба контрпримера. До разрешения сохранить установленную связку RUN217 + TL14. После допуска владелец выполняет план из HARDWARE-RU.md.

## RECOVERY INSTRUCTIONS

Получить эту ветку. Проверить git log -1 -- RUN217-STATE.md и git log -1 -- ax101-run217/ci/BUILD. Прочитать ax101-run217/AGENTS.md, REPLAY-RU.md, evidence и review. Перед запуском проверить Actions по SHA правок BUILD и workflow. Продолжить активный run, не дублировать. Из корня выполнить python3 -B ax101-run217/tests/repro_scan_after_dhcp.py ax101-run217. Старый отрицательный контроль watchdog — python3 -B ax101-run217/tests/repro_radio_watchdog.py GUEST, где GUEST есть ax101-run106-artifacts из Evidence 17177198053 сборки 50180273429. Далее см. журнал выше и .github/workflows/ax101-run217.yml. Новая версия собрана. CI не перезапускать без изменения исходников. Для проверки на извлечённом ZIP выполнить bash replay.sh и python3 -B verify-handoff.py с путём к исходному ZIP. Для восстановления из GitHub получить исходники коммита 49cf4bb3d0e2477ac54a67d825f559409a6dcec9, использовать evidence/run-50238632072.json, сохранить исходные 4 ZIP, сверить SHA-256, затем получить текущие документы и квитанцию из HEAD ветки. Перед аппаратными испытаниями дождаться решения Technical Team Lead.

---

# Архив до HOLD по 335cd5f. Прежние статусы не применяются

# AX101 RUN217-RC2 · Tray 1.4.5 · OpenIndiana

**READY FOR INDEPENDENT TEAM LEAD REVIEW — HARDWARE ACCEPTANCE PENDING**

Программный кандидат RC2 предназначен для независимого повторного ревью. Решение о допуске к ноутбуку остаётся за Technical Team Lead, аппаратная приёмка за владельцем. Предыдущий HOLD по TL14 относится к a232c8a, установленный и испытанный исходный вариант указан ниже. Заключения Team Lead по RC2 ещё нет. Никаких действий на системе владельца не выполнялось.

Ветка agent/ax101-run217-full-wifi, отдельные контрольные точки RC2. Последний коммит с этой записью доступен через git log -1 -- RUN217-STATE.md. Рабочий родитель 5b55fad8f2b2d32cecb30b3398c51d6642333bb1, итоговая документация 587d1371eb12f7b28e3f51f529bb9bc59c200f82, CI 50149304881. Версия 1.4.4. Аппаратно подтверждены работа домашних 2,4/5 ГГц, фоновое обнаружение новой точки и программное переключение. Изменения RC2 требуют новой аппаратной проверки. Личные отчёты и фото исключены из Git.

## Расследование

Два запуска RUN217 показали INIT_REBOOT после смены сети, refresh во время незаконченной транзакции, код 124, поздний BOUND с прежними адресом и шлюзом, отказ DNS. В illumos-gate c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 см. dhcpagent/{states.c refresh_smach,init_reboot.c stop_init_reboot,defaults.c,agent.c,release.c,packet.c send_pkt_internal}, libipadm/common/ipadm_addr.c i_ipadm_refresh_dhcp, ifconfig.c и in.routed/table.c. Смена отпечатка аренды допускала ложную готовность. Фактический обмен DHCP-пакетами старый отчёт не записал. В iwx_rx_bmiss отправляется probe, а вызова секундного if_watchdog в порте нет. Пропуск уведомления, помехи и потери данных требуют проверки в эфире. В старой версии GLD возвращались только два счётчика ошибок. Старые 91/31 нельзя однозначно привязать к scan.

## DONE

Итоговый закрытый архив AX101-RUN217-RC2-TEAMLEAD-HANDOFF.zip, 38743813 байт, SHA-256 `eaf93f2f7cb3426a23553e3f41a36d67500e9fb5c99412901f2dc40e83725006`. Внутри находится контрольная точка 34c389053b8ad442b63b6d7e0cfd68323fa23961. После упаковки добавлена только эта квитанция и evidence/handoff-receipt.txt, иначе изменился бы хеш самого архива. Из окончательного ZIP повторены полный bash replay.sh, диагностика и восстановление state.diff. Побайтовое совпадение при повторной упаковке подтверждено. Результат FINAL_REPLAY_REPACK=PASS. Контейнер передаётся приватно. Установка только после разрешения Team Lead и владельца.

Итоговые исходники 335cd5f308a60bdf6faad13f3a9618c215c7c059. Все последующие записи относятся только к состоянию и доказательствам. Сверены ELF, Firmware, ZIP, полный откат и offline replay установочных и тестовых файлов из предварительной сборки архива. Результаты в ax101-run217/evidence/archived-replay.txt, verified-payload.json и run-50180273429.json. Журнал ниже в обратном порядке. Ранние планы и промежуточные оценки заменены итоговыми результатами.

• 04:48 · verify native module, reproducible ZIP and full rollback chain · база fe699ade181c. Сверены ядро, Firmware и ELF. Оба прогона package.py совпали с ZIP и командой из Actions. Проверены штатная развёртка, отказ при порче или изменении файлов, прерывания, восстановление обеих конфигураций с точными предыдущими версиями и версия в сообщении отката.

• 04:47 · record passing OpenIndiana build 50180273429 attempt 1 · база 5afcbc208983. GitHub подтвердил success. Целостность четырёх контейнеров Actions проверена по digest и unzip, идентичность попытки по AX101_CI.

• 04:11 · verify production snapshot against the second native source · база 5dc183f75cd8. Исходники 335cd5f получены из Git, сверены с локально проверенными файлами 72527a3, архив создан по SHA, журналы сохранены.

• 04:09 · track native job 154751034452 · база 335cd5f308a6. Записаны SHA и текущий run с URL журнала. После сборки переиздать его JSON с attempt и всеми digest.

• 04:09 · verify live ACK routes, scoped recovery, UMAC drain, activation and rollback · база 3484941b7924. Разрешён запуск CI на точном коммите изменения ci/BUILD.

• 04:09 · verify first native run and retain disqualification · база ac905d856cd0. Первый RC2 CI 50173337071 прошёл. Подтверждена попытка 1 по AX101_CI. Отдельно проверены все четыре архива и содержимое. Кандидат исключён из-за RC2-04–11.

• 03:56 · freeze reviewed payload and record 267 host checks · база 72527a3cda91. Код 72527a3 зафиксирован. Сценарии, контрольные суммы исходников, реестр дополнительных дефектов и план аппаратной проверки сохранены.

• 03:53 · record unassigned route warnings and per-boot milestones · база 2372329c1d28. RC2-11, диагностика. Строка in.routed о недостижимом next hop терялась до разбора. Пишем лишь метку route_context и время без адреса и без отнесения к Wi-Fi. OBSERVED добавляет раздельные часы первой регистрации этапов текущей загрузки. STAGES привязывает попытку по instance и op.

• 03:52 · identify the actual rollback parent after file verification · база 0602c7575875. RC2-10, средняя. После корректного отката на TL14 строка ROLLBACK=PASS называла RUN216. Новый тест воспроизвёл неверное сообщение. Уточнена идентификация восстановленной связки, включён контроль сообщения в обоих стендах.

• 03:51 · pin 18 illumos blobs and document recovery boundaries · база 9935dcb850fa. В review/ENGINEERING-RU.md записан аудит TL15–21, включая пределы доказательства Xid, поведение GET_TAG и ограничения радио. Сохранены отпечатки точных исходников C.

• 03:48 · repeat offline controls, real IPC and installer overlay · база e2b5c9297d4c. В Git добавлены сценарии воспроизведения, проверки ELF, GUI и контроля первой итерации. Доказаны три отказа политики, ошибка IPC и незавершённый drain на первой итерации. Текущий код проходит.

• 03:46 · handle already consumed empty activation marker · база 72c65dac2135. RC2-09. Проверяем st_nlink=0 только для уже удалённого пустого обычного activate с владельцем и закрытым режимом. Общие проверки файлов сохранены.

• 03:45 · capture activation race and add radio mutations · база e08c50b817a8. RC2-09, средняя. В настоящем IPC после O_EXCL основной процесс успел прочитать и удалить пустой activate до fstat. Повторено детерминированно. Граница теста зависимостей dhcpinfo в box уточнена для Linux.

• 03:41 · match illumos classless defaults and all active gateways · база d2c095f23826. RC2-08 high. По bound.c:546–595 валидная опция 121 имеет приоритет над Router. Исправлен разбор ClasslessRoute из dhcpinfo и проверка полного набора активных шлюзов iwx0. Без доказанного маршрута не подтверждать готовность.

• 03:40 · assert independent deadline drain and verify native dhcpinfo CLI · база 9b2605108b59. Проверка 960 ветвей teardown дополнена отдельным счётчиком времени жизни нового таймера. Старая проверка двух BA сохранена, исходники 216 не изменены. Включена гостевая проверка имён Xid, Yiaddr, Router и DNSserv без DHCP START на lo0. В инсталляторе проверяется команда.

• 03:38 · drain active UMAC before direct AUTH and ASSOC transitions · база 49b4d05d70f4. RC2-07 high. net80211 ieee80211_input.c:2867,2924 переводит RUN непосредственно в AUTH/ASSOC после DEAUTH/DISASSOC. Действующий AX217 мог пережить разбор станции, так как ожидание final ранее охватывало только SCAN. Тот же drain применяется ко всем выходам из RUN, сверяет конкретное ожидаемое состояние. Дополнительный stop таймера перед окончательным detach, включая ветвь без IFF_RUNNING.

• 03:37 · verify ACK address and router, reject late RUN and avoid primary · база 4eb39d612466. Убрано принудительное назначение primary. В свежем BOUND и после продления сверяются Yiaddr, Router и два Xid через /sbin/dhcpinfo -i iwx0. Без достоверного ACK статус не готов. Внесены хешированные признаки Xid и предложенного DNS, отбрасывание изменившихся DNS до запуска сетевой проверки. Late больше не переносится между RUN.

• 03:35 · reproduce primary, stale gateway and late epoch gaps · база 9620bf27bb5c. RC2-04 high. Повторный primary может изменить выбор другой PIF по states.c:553–575. RC2-05 high. Одного onlink недостаточно при подмене шлюза в одной подсети. RC2-06 medium. Окно поздней готовности привязано только к сети и могло пережить RUN той же сети. Воспроизведены три отрицательных контроля на первой итерации.

• 03:34 · record exact DHCP timing and source replay · база cd8a5dbea54f. TL19. В agent.c:1009, select.c:82 и agent.h:80 есть 0–1999 мс до DISCOVER, далее defaults.c:54 и select.c:139 устанавливают штатное окно OFFER 3 с. Ранее TL14 мог скрыть эту цену возвратом прежнего ACK. Системные параметры не изменены. В inittab и dhcpinfo.c конкретного illumos поддержаны привязанные к iwx0 поля Yiaddr, Xid, Router, DNSserv.

• 03:31 · pair UMAC begin and end in offline analyzer · база b2304e0786ac. RC2-03. Прежний автономный анализатор требовал associated у scan_end. Tray записывает этот признак у scan_begin. Исправлена привязка в отдельном инструменте по загрузке, экземпляру, op и допустимому времени. Новый инструмент не входит в устанавливаемый пакет.

• 03:30 · track native job 154726927708 · база 04ab1f9c9a64. Записаны SHA и текущий run с URL журнала. После сборки переиздать его JSON с attempt и всеми digest.

• 03:29 · qualify TL15-21 DHCP epochs, radio recovery and isolated upgrade · база ff3fe41b882e. Разрешён запуск CI на точном коммите изменения ci/BUILD.

• 03:29 · retain TL14 negative controls and qualify RC2 locally · база 4e0c6570a7fa. Два воспроизводимых отрицательных контроля на подлинном приложении 5b55fad8 заменой только тестов. Подтверждена защита от позднего результата после отмены и проверено opt-in DNS переключение.

• 03:28 · pin TL14 and isolate transactional RC2 upgrade · база 681946fbf6f7. TL14 SHA и все заменённые файлы сверяются до установки. Раздельные BE, каталоги и журналы. Проверяется новая storage.py. Новая цель rollback RC2 → TL14 → TL13 → RC3 → 215. Прежняя прошивка неизменна.

• 03:26 · preserve observable passive monitor path · база d87b2047bf9a. RC2-02. Изменение импорта обходило точку подстановки snapshot, старый тест перестал видеть второй замер. Восстановлен единый вход пассивного наблюдения через priv.snapshot без новых привилегий.

• 03:25 · qualify cross-network DHCP and recovery · база df2258a23f67. В диагностике разделены kstat iwx и link, добавлены счётчики драйвера, тайминги этапов и хеш DNS, OFF/leave прекращают локальную DHCP-транзакцию. tests/test_rc2.py включён в обе платформы.

• 03:23 · bind readiness to RUN and isolate DNS failover · база 84c4c487e566. В контроллере durable guard по boot, RUN, времени запуска и сети. При смене сети START сразу после двух согласованных ответов вместо четырёх секунд ожидания. Пять двойных отказов DNS за 120 с допускают поиск только с opt-in. Обнаружен дополнительный дефект RC2-01. После ошибки DHCP интерактивная пауза могла блокировать восстановление даже при потере AP. Отделена от ручной паузы.

• 03:21 · scope DHCP restart to validated iwx0 generation · база 6a6186fbaeae. TL15/20. Введена команда fresh. DROP отменяет таймеры, пишет кеш в release.c. После проверки прежнего IP, маршрута, состояния и поколения очищается только защищённый файл iwx0.dhc, затем START без EXTEND. Новые поля статуса Sent, Recv и bad. Версия 1.4.5.

• 03:19 · persist recovery policy and build history · база cece22d93cd6. Закреплён AGENTS.md в области Wi-Fi. Все четыре прежних CI завершены. Метка старта RUN в ABI для защиты от повторного attach. Хэши и деревья сверены при получении refs.

• 03:17 · exercise radio clock and targeted v15 fallback · база 12c5cc29cac8. Включены tests/rc2_radio.py и расширение umac217.py. Продолжение таймера после кратких помех и остановка rearm в shutdown.

• 03:16 · guard RUN liveness and expose GLD counts · база f93d99d7f878. Патч таймера RUN, epoch, статистики и однократной подсказки канала. Ожидание timer после drain задач. Нашли фиксированную паузу в 4 с до DHCP из 11,231 с оперaции.

## IN PROGRESS

Ожидается независимое ревью. Воспроизвести bash replay.sh из проверенной поставки. Если получен допуск, сверить родителя, SHA-256 и план review/HARDWARE-RU.md, согласовать одну аппаратную проверку с владельцем.

## OPEN DEFECTS

Остаётся аппаратная проверка API 77, реального iwx0 dhcpinfo GET_TAG, статуса после DROP, DNS, доставки broadcast, потери beacon, защитных интервалов UMAC, энергопотребления и отката через BE. Реальный выигрыш по времени не измерялся.

Известных блокирующих отказов на текущем программном стенде не осталось. Аппаратные ограничения перечислены в review/HARDWARE-RU.md. Первая итерация 04ab1f9 исключена.

## HYPOTHESES

Fallback на прошлый ACK возможен по исходникам, потеря OFFER, фильтрация RX и фактический момент выключения точки не установлены. Оценивать отдельно исправность радио, адреса и интернета.

## TEST RESULTS

Из распакованного архива получены REPLAY_LOCAL, REPLAY_EVIDENCE, REPLAY_PACKAGE, DIAGNOSTICS_MATCH и STATE_APPLY со статусом PASS. Проверены четыре одинаковые последовательности SHA-256 после применения и регенерации патчей, байты исходников и модуль гостя. Предупреждение BASH_XTRACEFD сохранено.

• gmake, modload и modunload 0. На OI прошли CLI dhcpinfo, UDP/TCP IP_BOUND_IF, Python, откат с временным родителем. После CI Linux на настоящем модуле 183 + 46 + 38 и вся цепочка отката PASS. В журнале дочерних сценариев Bash осталось историческое предупреждение BASH_XTRACEFD=9, влияет на трассировку. Четыре результата сверены при replay.

• Успешный job 154751034452 на SHA 335cd5f. SHA-256 и сроки хранения в evidence/run-50180273429.json.

• Все 260 файлов и пять полных патчей второй итерации сведены побайтно. REPLAY_LOCAL=PASS, в том числе отрицательные контроли на 5b55fad8 и 04ab1f9.

• 04ab1f9. Нативно сборка, линковка, загрузка, выгрузка, проверки гостя PASS. Локально ci/verify.py, cmp iwx и ZIP PASS. Отпечатки в evidence/first-native.txt.

• 72527a3. Повтор из архива, 255 Git blob, пять diff, ASan/UBSan, проверки UMAC и RX/TX, 183 + 46 + 38, tmpfs, GTK на двух масштабах и 400 IPC PASS. На стенде до CI используется модель компоновки модуля. См. evidence/rc2-host-72527a3.txt.

• 38 тестов RC2 и анализатор PASS. Прежняя версия не регистрировала route_context и не выводила OBSERVED. Первое появление признака в логе не равно времени аппаратного события.

• Два варианта tmpfs, по 14 границ прерывания, проверка версии RUN217 + TL14 / Tray 1.4.4 и фактического образа PASS.

• Проверены 18 Git blob c893fd03ad, анализатор и диагностика loopback. Привязка gethrtime к boot и таймеры n80211 проверены по исходникам.

• На e2b5c929 локальный replay с пятью diff и 241 blob, ASan/UBSan, 8 мутаций радио, 183+46+36 тестов приложения, транзакции с моделью модуля, GTK3 и XEmbed в двух масштабах, 2 × 200 IPC, SIGKILL, реальный DNS/TLS на loopback и анализатор PASS. Журнал evidence/rc2-host-repeat.txt.

• 36 тестов RC2, включая unlink при создании и чтении, отказ жёсткой ссылки, PASS.

• 8/8 мутаций радио отклонено. Повтор C и установщика на стенде прошёл. В GTK повтор IPC-03 упал, новый тест раннего unlink воспроизводит. См. evidence/rc2-latest.txt.

• До исправления оба отрицательных контроля option 121 и второго устаревшего gateway FAIL. После исправления 34 PASS. В evidence сохранены оба результата.

• Обнаружена неполная структура в mock 216. Исходная ошибка сборки и повтор 960/960 PASS с ASan/UBSan, 14 мутаций и stop в evidence/rc2-teardown.txt.

• Тест реального iwx_newstate_task прежде падал на aborts==1. После правки PASS по 8 комбинациям DEAUTH/DISASSOC, включая пропажу final и смену состояния. libdhcputil dhcp_inittab.c:1822 печатает Xid как unsigned decimal.

• 32 проверки tests/test_rc2.py PASS, в том числе три исходных FAIL, расхождение маршрутов и Xid, старые DNS, сбой dhcpinfo.

• Независимая повторная проверка tests/test_rc2.py на 04ab1f9. FAIL test_primary_not_inherited, test_same_prefix_wrong_router, test_epoch_swap_during_late. Проверка маршрута инъецирует противоречие данных.

• Чистый Sources.zip 04ab1f9 прошёл сверку 227 blobs, четыре базы патчей, REPLAY_LOCAL, 14 мутаций TL14 и 10 RX. См. evidence/replay-04ab1f9.txt.

• python3 -B ax101-run217/diagnostics/analysis_test.py PASS. На приватном входе сводка теперь различает 14 завершённых UMAC вместо 0. Медиана 10 675 мс, p95 10 871 мс. Это время полного survey на TL14, не оценка RC2.

• qualify.sh 216 и 217 PASS. Обновлённый tests/test_rc2.py 27 PASS. Два FAIL на 5b55fad8 (RC2.test_old_ack_tag_on_legacy_refresh RC2.test_pause_no_pin) воспроизведены и сохранены. Слоты Actions повторно проверены.

• На Linux с ld -r для стенда прошли 183+46, изолированная команда, ошибки места, BE и 14 границ прерывания × D1 on/off. Оба GTK/Xorg XEmbed IPC при 100 и 125% прошли, служебный tail после тестов вернул ошибку параметров. В evidence/rc2-stand.txt сохранены метки.

• Первый FAIL test_passive_monitor сохранён. После исправления bash ax101-run217/tests/regress.sh ax101-run216 PASS 115/115.

• 24 теста RC2 PASS. Первичная фикстура повторно выдавала номер RUN при втором WPA. Контроллер отверг его. Сохранены исходный FAIL в evidence/rc2-fixture-first.txt, отдельный отрицательный тест старого RUN и исправленная модель увеличения эпохи, см. rc2-app.txt.

• python3 -B tests/test217.py и test_resume.py прошли 35+11. Старые фикстуры без epoch не квалифицируют новое доказательство.

• Проверены agent.c 680–756 и 973–1008, release.c 227, dhcpagent_util.c 244, ifconfig.c 4310. Код 2 отличается от тайм-аута вызова и не считается доказательством получения адреса.

• Проверка GitHub Actions для четырёх SHA запуска и последнего WIP. Активных RUN217 не обнаружено.

• rc2_radio.py на производственных функциях 20 000 итераций ASan/UBSan PASS. umac217.py PASS, включая 20 000 конструкторов, одну подсказку и полное повторное сканирование.

• Локальная qualify.sh 217 с первым патчем прошла, см. evidence/rc2-first.txt. Новые ветви ещё требуют инъекций.

## BUILD STATUS

Последняя успешная [50180273429](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50180273429), попытка 1, [job 154751034452](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50180273429/job/154751034452), SHA 335cd5f308a60bdf6faad13f3a9618c215c7c059. Модуль 17177292856, установщик 17177309490, свидетельства 17177198053, host 17174233057. URL, SHA-256 и expires_at каждого контейнера в ax101-run217/evidence/run-50180273429.json. Истечение первого артефакта 2027-01-16 23:46:42 UTC. SHA-256 установочного ZIP b927143d58f8c126da326caaf77b5540ae7f9cd46b534ed9e579b53a6fd558ad, iwx efd3a6579b26cc0af2798249f493f11285104f38903e8485372d58594b51434b.

Последняя неудачная сборка отсутствует среди шести проверенных запусков RUN217. Предыдущий успешный CI 50173337071 не допущен к установке по итогам дополнительного ревью. Отрицательные тесты и неудачные подходы сохранены.

## NEXT STEPS

Ожидается независимое ревью. Воспроизвести bash replay.sh из проверенной поставки. Если получен допуск, сверить родителя, SHA-256 и план review/HARDWARE-RU.md, согласовать одну аппаратную проверку с владельцем.

## RECOVERY INSTRUCTIONS

Читать ax101-run217/AGENTS.md, REPLAY-RU.md, review/{ENGINEERING-RU,TEST-MATRIX-RU,HARDWARE-RU,RECOVERY-RU}.md и evidence. Исходники и тесты извлекаются из Git по SHA сборки. Файлы GitHub скачать до expires_at, проверить digest из JSON и head SHA. В журнале задания найти AX101_CI. Альтернативный источник тех же четырёх контейнеров — Logs.zip/ci закрытой поставки. Перед новой сборкой проверить активные запуски по SHA изменения BUILD. Не повторять CI для документации. Сохранить исходные TL14 и все более ранние транзакции. Не устанавливать поверх RC3 напрямую.

Получить agent/ax101-run217-full-wifi, git log -1 -- RUN217-STATE.md, git diff 5b55fad8 -- ax101-run217. Коммит текущего снимка определяется по Git, в журнале указаны его родители. Проверить .github/workflows/ax101-run217.yml и ax101-run217/ci/{stage.py,qualify.sh,verify.py}. В чистой копии распаковать входные пакеты по workflow и выполнить bash ax101-run217/ci/qualify.sh R5 wifi-ax101 OLD216 HEADERS/usr/src ax101-run216. Порядок восстановления исходников до driver/apply.py включительно из qualify.sh. Патч RC2 строится относительно RUN216, контроль путей и SHA в driver/source.json. Сборку запускает только изменение ax101-run217/ci/BUILD. Никогда не загружать личные данные.

---

# Архивный статус TL14, не применять к RC2

# AX101 RUN217 · OpenIndiana Hipster amd64 · Tray 1.4.4

**READY FOR INDEPENDENT TEAM LEAD REVIEW — HARDWARE ACCEPTANCE PENDING**

Ветка `agent/ax101-run217-full-wifi`. Цель — устойчивая работа iwx0 на Intel AX101, сохранение рабочей сети при обновлении списка, восстановление и управляемое переключение сетей. Эта контрольная точка после сборки меняет только RUN217-STATE.md. SHA вершины с этой записью доступен через `git rev-parse HEAD`. Для материалов сборки использовать именно SHA исходников ниже.

| Параметр | Значение |
|---|---|
| Резерв RUN216-RC3 + TL13 | 9736c0c4a3353559dce46621dfbc54497444048f |
| Предыдущий этап | ab19fd892475592a22d858716fb2ac9fdf9cfa00, CI 50127684075, job 154566264862, success |
| Возобновление | 749e0585af97e945ba271451fa1930ac2025e1c5 |
| Исправления | 20a74b5b3517bac640fe95c3ccd8b35be1adf85d |
| Исходники приложения и модуля | 5b55fad8f2b2d32cecb30b3398c51d6642333bb1 |
| Дерево ax101-run217 | 66fa25fad6077656729013f05c4e26fc051d2bf1 |
| OpenIndiana | illumos-c893fd03ad, заголовки c893fd03ad8b8be59f62b9f3a1573835ff5b1b67 |
| Нативный [CI 50149304881](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50149304881) | job 154642327827, success |
| Артефакты | qualification 17160568544, Evidence 17162818796, Module 17162873707, Installer-for-review 17162778915 |
| iwx SHA-256 | 9838a29d39f5e06c60ca7dfe59758ca70d9ed8754324469abc76728f19ed8908 |
| AX101-RUN217-Installer.zip SHA-256 | 763b1f758fb891d51c1e2e9de5c9365f6da68a36f0723259ce7614e6d0b7f7cb |
| INSTALL-RUN217.txt SHA-256 | 4b4f250b721f5d3b35119e15e37870c4aac381f6fbaa28cb8981361ee411ef7b |
| Установленная firmware API 77 SHA-256 | bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8 |

## Повторное ревью TL14

Кандидат a232c8a2fc85aacf502460339edd00daa92b99c0 заблокирован независимым ревью. При приёме 1df242cfc31522a419777b37d2e4354a72279eea, тест и фиксация HOLD в f31e6231becfcfa0fa27fcf8cf9ae26196630583. На старом сгенерированном C с SHA-256 d4c0c46422e8cee701cefe8dce6b4ea56cd824302a5c7ed817f1f147199ebba7 оба исходных теста повторили ошибку. Новый C имеет SHA-256 91886577292e0cbf8ea4c5de1179dd637907385cd152c85e793fa0e2753d65c6. Патч run217.patch имеет SHA-256 c2685bda83c2b2f1cce1283ba1ec46c7c9bbe2a7be4dd1f69e8bbce047ba9ea3.

Введено исключительное владение слотом до валидного final или успешной остановки. Обработаны раннее завершение, поздний повтор, потеря связи, OFF/ON и ошибки до и после публикации. Защищён чужой PENDING в кольце команд. Для v15 при UMAC_SCAN индексы 0–3 чередуются последовательно. Идентичный повтор через полный оборот по самому сообщению неотличим. Физическое применение индексов на AX101 требует проверки. Приложение, установочные скрипты, рабочие версии RC3 и TL13 не менялись.

В tests/test_tl14_scan_slot.py оба результата PASS с new_submit=0. В tests/tl14.py пройдены 20 000 последовательных проходов и граничные события. TL14_LIFECYCLE=PASS проверен в госте и на Linux. Проверки в приватном комплекте дополнительно используют net80211, iwm_il_scan, iwx_init, iwx_ioctl, iwx_stop и iwx_il_quiesce_softc. Пройдены 2000 сценариев выбора BSS и ожидания, 18 вариантов остановки, обнаружены 14 намеренных нарушений. Доставка радиособытий на стенде имитирована. Сведения и исходные отрицательные контроли находятся в TL14-RU.md, TL14-review и Controls. При повторении не принимать старые строки FAIL из отрицательного контроля за результат кандидата.

## Выполнено

Восстановлена разработка без изменения прежних версий. Проверены UMAC v15 во время RUN и его отмена, границы TX/BA и коротких RX, программная остановка, повторная проверка ABI, канал и частота через libdladm, привязка IPv4 DNS/HTTPS, защита от устаревших результатов, отказ альтернативной AP, различение приостановки и потери сети, журнал и GTK. Старая обработка неполного TX в 40 байт при требуемых 48 снимала дескриптор. На кандидате этот контроль проходит.

Локально обе qualify.sh пройдены, в серии приложения 183 прежние и 46 новых проверок. Дополнительно выполнены C с ASan/UBSan, GTK3/Xorg, XEmbed, Gio, IPC, тесты TL01–13, loopback TLS/DNS, profiles и beadm. В OpenIndiana пройдены компиляция, ELF, modload и modunload, 35 + 11 новых тестов и 62 проверки прежних контрактов, UDP и TCP IP_BOUND_IF на lo0, журнал, временная транзакция с нативным iwx и имитацией родительской установки.

Проверены SHA-256 всех четырёх контейнеров Actions. Две локальные упаковки с тем же модулем побайтно совпали с ZIP и строкой установки из CI. Проверены запуск, отказ при порче, изменение после установки, восстановление при 13 границах прерывания, пофайловые отказы и цепочка RUN217 → TL13 → 1.4.2 → RUN215 с D1 и без D1 во временном дереве. Операции BE на стенде имитируются.

## Повторение

Подготовить входы по ax101-run217/REPLAY-RU.md и workflow. X — каталог ax101-run217, H — usr/src указанного illumos-gate. Для однозначности запуск из корня репозитория

    X="$PWD/ax101-run217"
    H="$PWD/headers/usr/src"
    bash ax101-run216/ci/qualify.sh r5-runner-inputs wifi-ax101 old216 "$H"
    bash "$X/ci/qualify.sh" r5-runner-inputs wifi-ax101 old216 "$H" ax101-run216
    python3 -B "$X/tests/wlan_layout.py" "$H/lib/libdladm/common/libdlwlan.h"
    python3 -B "$X/tests/tl13-illumos.py" "$X/update" "$H/cmd/profiles/profiles.c"
    python3 -B "$X/ci/verify.py" guest/ax101-run106-artifacts old216 dist217 5b55fad8f2b2d32cecb30b3398c51d6642333bb1 50149304881
    python3 -B "$X/package.py" out 5b55fad8f2b2d32cecb30b3398c51d6642333bb1 dist217/iwx 5b55fad8f2b2d32cecb30b3398c51d6642333bb1 50149304881

В приватном TEAMLEAD-HANDOFF из корня распакованного комплекта на Linux предусмотрен `bash replay.sh` для полного повторения на готовых входах. Не смешивать iwx от разных ревизий.

## Что осталось

Следующий шаг — независимое ревью. Установку на ноутбук не выполнять до допуска. Проверить эфир 2,4/5 ГГц, новый AP и трафик во время survey, реальную задержку старта, WPA, DHCP, потери, смену AP, другой интерфейс и VPN, программный OFF и reboot с последующим ON, MATE, выдачу отчёта, реальную BE. Полный suspend/resume не подключён. Физический RF-kill и энергопотребление не измерялись. Причины прежних auth_timeout и двух отклонённых журналов на устройстве однозначно не установлены. При отсутствии финального события отмены слот UMAC защищён от повторного использования до завершения или остановки устройства. Реальные отчёты, фото, ключи и данные сетей хранить приватно. При замечаниях сохранить прежний кандидат, внести исправления отдельным коммитом и повторить квалификацию нового дерева.
