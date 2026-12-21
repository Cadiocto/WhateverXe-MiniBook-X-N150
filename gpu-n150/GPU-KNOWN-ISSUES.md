# Открытые вопросы и устранённые отказы

## RUN012 · 20.12.2026 · OFFLINE ONLY

TL-GPU-005/006 исправлены в модели: сохранённая baseline воспроизводит 18 late replies + 17 cadence deviations; исправленное evidence содержит 54+49 сценариев, 0 нарушений. R12-J02 прошёл MATE на собственном Xorg 2/2, Present 16/16, GL_FRONT 20/20 immediate + 20/20 synchronized, clean close 2/2, повторную GLX привязку и XI2/CORE. Всё это softpipe; DRI3=0, Intel GPU acceleration NOT TESTED. Exact link12.py sandbox replay byte-for-byte matches link-J02.json; DDX imports 131/131; RELRO FAIL. Runtime ABI ядра BLOCKED, DSI/BE recovery/DRM hardware/VLD decode не испытаны. K01 и J01 исторические отказы и X01 остаются в истории.

## RUN011 · действующие ограничения

| Код | Наблюдение и граница результата |
|---|---|
| TL-GPU-003 | Воспроизведено 15/15. Теперь 0/15 при двух успешных свежих циклах. [Ожидает проверки TL](docs/RUN011-RECOVERY.md). Протокол аппаратного завершения отсутствует. |
| TL-GPU-004 | Сырые строгие счётчики сохранены. [Исправленная оценка](docs/RUN011-VIDEO.md) проходит восемь частот и выявляет задержки. Ожидает проверки TL. |
| P0 сеанс | Xorg N02 и Present прошли в VM. [Чтение GL_FRONT без glFinish](docs/RUN011-SESSION.md) FAIL 20/20. Недоказаны внутренний порядок обращений к буферу и источник X01. Полный MATE на сервере N02 BLOCKED. На Xvfb P11 два сеанса PASS. У штатного Python VM нет gi.require_version. Частный клиент PASS. |
| P0 ABI | Точные три FMRI получены. [Четыре бинарника на диске](docs/RUN011-ABI.md) совпали с IPS 23344. Неизвестны активная BE, полная конфигурация DEBUG, соответствие загруженным объектам, 26 сигнатур unix и привязки потребителей. Допуск BLOCKED. |
| P0 DRM | Диспетчеризация и [GEM_CREATE](docs/RUN011-DRM.md) проверены в памяти, полный путь исполнения отсутствует. Запрет Gen12 и условия probe сохранены. Published HOLD. |
| P0 VUID | В mouse 1.9.5 две границы клика сливаются в одном цикле чтения. [Автономное исправление](docs/RUN011-INTEGRATION.md) прошло 82 944 случая до PostEvent. Оригинальный модуль N02 сохраняет исходное поведение. |
| P0 ввод и сеть | [21 строка](docs/RUN011-CHECKS.csv), 63 аппаратных графы NOT TESTED. Нужны единственный источник VUID, кнопки, жесты, USB, штатный автозапуск и сохранность AX101. Старый симптом при холодной загрузке не объяснён. |
| P0 дисплей | [Адаптер DSI](docs/RUN011-DSI.md) изолирован. Заглушка порта, чтение реального VBT, инициализация физической панели, мощность, яркость, поворот и возврат на Chuwi открыты. |
| P1 видео | VLD, импорт и показ на Intel, аппаратное декодирование и счётчики VCS не проверены. RELRO FAIL. |
| История | K01, X01, X02 остаются FAIL. Точный источник первого SIGSEGV не установлен. Неудачный локальный запуск LSan при ptrace и исправленная коллизия имени теста сохранены в evidence/run011. |

## RUN010

- **P0 · Ядро BLOCKED.** В [K02](docs/RUN010-KERNEL.md) 59/59 записей в каждом профиле, 118 привязок на профиль, GETPARAM и ошибки передачи проверены в памяти. Устройство не открывалось. Для ядра владельца неизвестны точные FMRI трёх пакетов, соответствие активной BE, происхождение dirty, параметры DEBUG и полный ABI. Published HOLD.
- **P0 · R9-B02 закрыт в X03 для стенда.** [Сервер](docs/RUN010-SESSION.md) в X01 дошёл до готовности на :910. Отказ при подключении, принудительный US, доступный для поиска дополнительный каталог из 02-sun-paths.patch, пустой conf.d и прежний путь protocol.txt зафиксированы. В X02 остановила вторая компиляция карты. В X03 два непривилегированных сеанса, ввод и отрисовка через softpipe прошли. Сигнал 11 не повторился, прерванная инструкция X01 неизвестна. DRI3 отсутствует. Четыре компонента MATE отсутствуют в образе. ROTFB ABI 23.0 с новым Xorg не используется.
- **P0 · Дисплей.** [Модель](docs/RUN010-DISPLAY.md) теперь учитывает запрос, отменённый до ответа, и исключает повторное владение трактом. Реальный источник VBT, профиль MIPI, освещение, домены питания, перенос icl_dsi_init и [возврат](docs/RUN010-RECOVERY-PLAN.md) остаются открыты. Восстановление на Chuwi NOT TESTED.
- **P1 · Видео.** Исправлен приём описателя с нецелой шириной. [Сравнение NV12 и P010](docs/RUN010-VIDEO.md) использует эталонные данные в памяти. Отсутствует измерение VLD, декодирования, импорта и показа на 46D4. Сравнение плеера с браузером только запланировано.
- **P1 · Сборка и контроль.** K01 остаётся FAIL после 43 успешных этапов из-за отсутствовавших UAPI. Устранены повторное принятие двух неполных списков заголовков и ошибка разбора профиля X01. В X01 исчезли [14 диагностик Mesa](docs/RUN010-MESA.md), шесть новых относились к softpipe. В X02 и X03 предупреждений компилятора Mesa нет. RELRO FAIL.

Решения по прежним кодам и границы доказательств собраны в [матрице](docs/RUN010-READINESS.md). Разделы ниже отражают состояние на момент соответствующего выпуска.

## RUN009

- **P0 · Ядро BLOCKED.** [Сборочная VM](docs/RUN009-KERNEL.md) 23356 и incorporation владельца 23344 различаются. Нет полных версий трёх пакетов, соответствия активной BE, происхождения dirty и полного ABI. Реальный GETPARAM, PRIME, контексты, управление памятью, IRQ, выполнение и сброс на устройстве остаются открыты. Published HOLD.
- **P0 · Экран BLOCKED.** На входе DSI в OpenIndiana заглушка. Нет идентификации матрицы в OpenIndiana, подтверждения яркости, аппаратной ротации и восстановления. [Модель](docs/RUN009-DISPLAY.md) не управляет оборудованием. R9-D01 исправлен в тесте границ. LeakSanitizer недоступен под ptrace, ASan/UBSan пройдены отдельно.
- **P0 · Рабочий стол и видео.** В новой версии сервера нельзя использовать прежний видео ABI 23.0. Для ввода совпадение XInput по версии не доказывает совместимость символов. Не проверены реальные XKB, старт, DRI3, композитор, завершение кадра, профиль VA и восемь проверок в приложениях. [План](docs/RUN009-READINESS.md) сохраняет отдельные этапы.
- **Исправления исходников.** R9-B01 относится к проверке знакового диапазона MUL, R9-C01 к ложным признакам GETPARAM, R9-C02 к SET_PAT на 46D4. [Условия](docs/RUN009-STACK.md) не снимают аппаратные ограничения. R8-C01 остаётся без подтверждения обмена с ядром.
- **Перенос и GLX.** R8-B04 устранён для UNIFIED. Версия GL у Xorg и libva-glx равна 26.2.7. R8-C12 проверен для трёх привязок частного libdrm в VM. R9-B03 устранён при открытии и выгрузке Mesa без контекста. R9-B02 открыт для конечных каталогов XKB, XKM, xkbcomp и правил запуска сервера. [R9-B04](docs/RUN009-XKB.md) в U04 остановил проверку R8-B03 на заполнении двух полей XKM. После исправления U05 успешно прошла весь перенос, включая 25 ELF и 8/8 XKM. R8-B03 закрыт только для подготовленной копии в этой VM, R9-B02 сохраняется.
- **Защита линковки.** RELRO FAIL на системном ld. Проверки -z defs, -z text и BIND_NOW сохранены. Из [221 предупреждения Mesa](docs/RUN009-STACK.md) осталось 14. Их подавление не применялось.
- **Инфраструктура.** R9-F01 исправлен явным выбором редактора /usr/bin/elfedit. R9-F02 ограничен тайм-аутами и атомарным получением вспомогательных файлов. Первопричина задержки в сети не установлена.

## RUN008

- **P0 · E и D BLOCKED.** [Пакеты 23344 и 23356](docs/RUN008-OWNER-REQUEST.md) не идентифицируют активное dirty-ядро. [Путь DSI](docs/RUN008-DISPLAY.md) остаётся неполным. Нет подтверждения восстановления на этом устройстве.
- **A/B.** R8-B02 устранён в S06. R8-B03 · В девяти ELF частный RUNPATH. R8-B04 · В профиле C libva-glx конфигурировалась с GL 21.3.9, в совместной сборке A+B проверена GL 26.2.7. Требуются квалификация расположения библиотек, разбор предупреждений, проверка GLX, модулей, ввода и XKB перед отдельным обсуждением запуска. [Матрица](docs/RUN008-STACK.md).
- **C.** R8-C01 · Выбор направления GETPARAM не доказывает правильный обмен с ядром. R8-C04 исправлен в S07. R8-C05/C06 устранены в S08. R8-C07–C10 прошли компиляцию в S09. R8-C11 · Отбор производных классов VC-1 блокировал линковку в S09 и исправлен в S10. R8-C12 · iHD экспортирует drmIoctl и импортирует функции libdrm. Фактический выбор символа требует отдельного испытания. Проба RELRO не пройдена. Требуется отдельное решение о встроенной копии xf86drm.c, её предположениях о Linux major, поведении при отсутствии устройств, PAT и согласованности памяти. Отдельная CMRT не квалифицирована.
- **D/F/G.** R8-D01, TL-GPU-002, R8-F01 и R8-G02 устранены в офлайн-инструментах. Последовательные тесты не проверяют межпоточное взаимодействие. Published HOLD. Условия аппаратных проверок не изменились.

## RUN007

- **[R7-E01](docs/RUN007-DSI.md) исправлен в стенде.** Поле длины v3 в блоке 53 считалось с пятью лишними байтами. Проверен независимый контрольный парсер. Разметка реального VBT, обход следующих секций в порте и выбор профиля остаются открытыми.

- **P0 · A, B BLOCKED.** В [происхождении обеих сборок](docs/RUN007-OWNER-REQUEST.md) остаются два неизвестных состояния dirty. В чистых базах менялось согласование возможностей PCIe. Нужны привязки FMRI к активным файлам, отдельная проверка ABI, источника свойств и контролируемого возврата при штатном отказе.
- **P0 · E BLOCKED.** [Путь MIPI DSI](docs/RUN007-DSI.md) заканчивается заглушками. После подтверждения MIPI DSI в macOS открыты вопросы конкретной матрицы и её профиля, выбора источника яркости, корректных ответов DCS, баланса питания и восстановления GOP. Не переносить настройки от похожей машины.
- **P0 · C и D.** [Освобождение в модели](docs/RUN007-RESOURCES.md) не решает задачи DMA, реального импорта и fences. При неизвестном положении устройства освобождение памяти опасно. Интеграция Published на HOLD.
- **F.** [Отказы нативных проб](docs/RUN007-STACK.md) учитывать отдельно от результата Actions. Остаются дефект заголовков libdrm 2.4.109, предупреждения порта 2.4.134, пересмотр RUNPATH и несовпадение контекста патчей Mesa и Xorg. В R7-F03 сборка GmmLib прошла. Для iHD не хватает совместимых определений UAPI и memalign, Mesa ищет LLVMSPIRVLib, Xorg требует font-util. В R7-F02 VM не стартовала. [Зафиксирован отказ KVM при повторе](evidence/run007/R7-F02-runner.log).
- **G · NOT TESTED.** Счётчики временных интервалов не подтверждают выбор Iris, работу композитора, декодирование и стабильность.

## RUN006

- **P0 · A и E BLOCKED.** В [системных снимках](docs/RUN006-PLATFORM.md) расходятся версии osnet-incorporation. Не установлено соответствие активной BE исходникам, линковке и пакетам. Интерфейс панели UNKNOWN. При подтверждении DSI препятствием станет пустой icl_dsi_init. Доказательств восстановления устройства нет.
- **P0 · B и C.** [Стенды](docs/RUN006-CONTRACTS.md) работают с подготовленными значениями. Доверенного источника данных в ядре нет, экспериментальный модуль отклоняет все ID. Реальные DDI, IRQ, согласованность кеша, DMA, GEM и исполнение не проверены. D на HOLD.
- **P0 · F.** Для [целевого стека](docs/RUN006-DESKTOP.md) открыты типы отображения памяти, PRIME на том же GPU, DRI3, аппаратное исполнение Iris и Glamor, KMS, порт iHD и выбор декодера обоими приложениями. Модель памяти не отменяет ограничения 39-битной DMA.

- **F · Пакеты VM.** Штатная компиляция с xf86drm.h не находит drm.h. Исходная ошибка сохранена в двух сериях. Изолированная пара из SDK годится для двух проверенных клиентов, системный пакет не исправлялся. GLX подтверждён только при линковке через gl. Вопросы клиентских и серверных зависимостей будущего стека остаются открытыми.

## RUN005

- **P0 · [A/E](docs/RUN005-PLATFORM.md) BLOCKED.** Нужны происхождение активного ядра, FMRI в том числе system/kernel/platform, доказательство транспорта панели и проверка восстановления после отдельного допуска.
- **P0 · B.** В изолированном KMOD отсутствует доверенный источник снимка. Внешний wrapper выдаёт отказ для любого ID. Для правомерных старых устройств подтверждён только вызов функции со снимком. Взаимодействие с DDI не проверено.
- **P0 · C/C2.** TL-GPU-001 и перекрытие незанятых резервов устранены только в модели. Требуется независимый повтор [двух исходных отказов](run005/README.md) и отдельная квалификация реального GEM, DDI DMA, devmap, PRIME и fences.
- **P0 · [D](docs/RUN005-PUBLISHED.md).** Прежний diff не обеспечивает сериализацию поколений, ограничение числа входов и верхнюю границу ожидания. Не переносить в рабочее ядро по результату стресс-теста.
- **F.** R5-R01 отклонён при сравнении контрольной линковки. R5-R02 воспроизвёл зависимость от имени выхода и прошёл точную сверку при одинаковом пути. В локальном стенде LSan не работает под ptrace, полный режим выполняется на hosted runner. [Журнал](GPU-BUILD-HISTORY.md).

## RUN004

- **P0.** [Проверка R4-R03](docs/RUN004-TARGET-ABI.md) объясняет единственное измеренное отличие секций VM и Chuwi через UTS_VERSION. Сохраняются четыре разных полных SHA, пробелы v1 по первой .data и pkg, неизвестный diff dirty и отсутствие проверки загруженных объектов. TARGET RUNTIME ABI UNVERIFIED.
- **Ограничение диагностики.** v1 отклонил завершающие нули unix CTF. В VM получено совпадение 5 структур и 414 смещений с ctfdump. Для Chuwi доступно косвенное сопоставление хешей CTF и родителя. Оригинальный v1 сохранён для проверки уже выданного снимка.

- **P0.** В [отказе Gen12](docs/RUN004-ADLN.md) возможна потеря MASTER. Отказ должен предшествовать ранней консоли и любым побочным эффектам. Рабочая блокировка сохранена.
- **P0.** [Stolen, DMA и lifetime](docs/RUN004-MEMORY.md) проверялись моделями. Нет прав на диапазоны, подтверждения GGTT и доказанного безопасного перехода [ROTFB](docs/RUN004-FRAMEBUFFER.md). Интерфейс панели неизвестен.
- **P0.** [Ожидание Published](docs/RUN004-WITHDRAW.md) может быть неограниченным в модели при конкуренции. Изолированное предложение не меняет upstream. Фактический тайм-аут R4-R01 сохранён.

## Контроль исходных рисков

| Приоритет | Состояние | Подтверждение и следующий шаг |
|---|---|---|
| P0 · Реальное ядро | Открыто | А1 проверена на чистой базе. Фактические изменения c893fd03ad-dirty неизвестны, хеши и часть CTF проверены, нужна цепочка происхождения активной BE. [Текущий анализ](docs/RUN004-TARGET-ABI.md) |
| P0 · Имена и private API | Статически сопоставлены, нужна проверка фактической системы | По krtld прямые зависимости linuxkpi для alloc_pages и specfs для makespecvp и specfind имеют приоритет. Нужна проверка фактического связывания и семантики вызовов. Нулевое число неразрешённых импортов не подтверждает семантику |
| P0 · KFPU и CTF | Ограниченное покрытие | В объектах присутствует явный XMM. Управление возможностями CPU и границы KFPU проверены статически. Сохранить маску, отдельно проверить IRQ и вложенность до изменения кода. CTF есть только у drm_core из шести обязательных ELF. [Разбор](docs/ELF_CTF_VALIDATION.md) |
| P0 · ADL-N | Запрещён вход в probe | 46D4 известен исходным Linux-таблицам. Действует блокировка Gen12, физического alias нет. Никаких опытов на boot GPU |
| P0 · Владение памятью и экраном | Открыто | Нет верификации stolen выше 4 GiB, RMRR, IOMMU/DMA, GGTT/PPGTT, IRQ, GT, GuC и HuC. Не определены eDP или DSI, не подтверждён перехват framebuffer. Не загружать драйвер |
| P0 · Доступ пользователей | Открыто | GEM, PRIME, USERPTR, fences, контексты, исполнение команд, DRM/KMS и Mesa Iris не испытаны. Требуется исключить программный путь, сохранить аппаратную композицию и поворот как критерии |
| P0 · Восстановление | Открыто | Владелец создал резервные копии и BE. Практическое восстановление не подтверждено. [Аппаратный журнал](GPU-HARDWARE-TESTS.md) |
| P0 | В плане | VA-API decode, питание, сон, восстановление после зависаний. Vulkan и кодирование необязательны. См. [дорожную карту](GPU-ROADMAP.md) |

## Инфраструктура и распространение

- Отказы R01–R05 и их исправления приведены в [журнале](docs/BUILD_FAILURES_AND_FIXES.md). Обе hosted-группы проходят на Linux. Линковка этих дополнительных пользовательских тестов на OI остаётся отдельным ограничением. Не добавлять фиктивные реализации функций ядра.
- Воспроизводимость измеряется отдельно для фиксированной среды и пути. Не считать другой build root, toolchain, изменённые headers или совпадающий номер релиза доказательством побайтового совпадения.
- Модули, локальный IPS и firmware отсутствуют в публичной поставке. До распространения нужен отдельный разбор лицензий с фактическими единицами трансляции, составом staticlib и объектами, уведомлениями и доступностью исходников. Не переиспользовать прежние общие пометки лицензирования как разрешение для смешанного бинарника.
- По истечении срока Actions оригинальные архивы могут стать недоступны. Хранить поставку TL и использовать опубликованные сводки, SHA и журнал. Контрольные суммы исходных архивов и распакованного содержимого имеют разный смысл.


## R12-REPLAY infrastructure finding · 21.12.2026

**R12-REPLAY attempt 1 (run 50674426561) BLOCKED before guest boot.** The GitHub Actions runner is nested under Azure/Microsoft virtualization and reported KVM unavailable. The pinned AnyVM v0.7.5 attempted QEMU with KVM and QEMU returned "Could not access KVM kernel module: Permission denied". This is an infrastructure failure, not a regression-test result.

**Scoped workaround:** attempt 2 injects AnyVM --tcg and --boot-timeout-sec 1800 only for the R12-REPLAY stage. The prepare stage skips the /dev/kvm permission check and the local action's chmod/access request only for this stage. All other GPU stages remain KVM-gated. Host preflight has passed; guest boot/test status is still IN PROGRESS.

**Optional evidence downloads:** K02/J02 Actions artifact API downloads from the guest runner returned HTTP 401; no actions:read permission was requested and no credentials were forwarded into the guest. The stage must record them BLOCKED and not substitute evidence. Their exact original ZIPs are retained separately in the owner handoff / prior input packages.

**Do not generalize:** TCG is CPU software emulation, no Intel GPU pass-through, no hardware acceleration and no physical Chuwi testing. The workaround is not a GPU driver success.


## R12-REPLAY attempt 2 · existing regression harness portability defects
OpenIndiana 2026.10 guest booted under TCG. The 374 wrapper stops in legacy-299 after run004 51/51 and run005 25/25 passed:
- two test_ci.py assembler smoke tests execute as --64, which resolves to the native Sun assembler rather than GNU gas and rejects the GNU option;
- seal-negative tests reach seal.py, which calls Python 3.11+ hashlib.file_digest, but the pinned OpenIndiana guest runs Python 3.9. This causes a traceback before assertions can inspect the intended structured failure.
Corrective patch: use the pinned GCC 14 compiler driver (/usr/gcc/14/bin/gcc -m64 -x assembler) to assemble the fixtures, and implement streaming SHA-256 in seal.py using hashlib.sha256() and chunked reads. No driver build/load or kernel change is involved. Keep 299 FAIL until a fresh replay passes all original expected counts.


## R12-REPLAY attempt 2 · test harness portability defects
OpenIndiana 2026.10 guest booted under TCG. The 374 wrapper stops in legacy-299 after run004 51/51 and run005 25/25 passed:
- two test_ci.py assembler smoke tests execute as --64, which resolves to the native Sun assembler rather than GNU gas and rejects the GNU option;
- seal-negative tests reach seal.py, which calls Python 3.11+ hashlib.file_digest, but the pinned OpenIndiana guest runs Python 3.9. This causes a traceback before assertions can inspect the intended structured failure.
Corrective patch: use the pinned GCC 14 compiler driver (/usr/gcc/14/bin/gcc -m64 -x assembler) to assemble the fixtures, and implement streaming SHA-256 in seal.py using hashlib.sha256() and chunked reads. No driver build/load or kernel change is involved. Keep 299 FAIL until a fresh replay passes all original expected counts.


## R12-REPLAY attempt 3 · layout witness macro collision

OpenIndiana <stdint.h> includes <sys/ccompile.h>, which already defines __packed; synthetic gpu-n150/run007/layout.c defines it again. The build therefore fails on macro redefinition under -Werror. Fix by guarding only the synthetic fallback macro with #ifndef __packed / #endif, preserving the platform native macro and fallback attribute on other platforms. Keep -Werror, upstream header SHA, output size, offsetof and wire-layout assertions unchanged. Do not mark the 374 inherited suite PASS until a fresh replay reaches run008–run010 and passes all expected counts.


## R12-REPLAY attempt 3 fix published

Synthetic VBT layout witness now wraps the fallback __packed attribute macro in #ifndef __packed. It preserves OpenIndiana's native __packed definition and does not lower -Werror. Local Linux -Werror smoke passed both pre-defined and fallback cases; this is not OpenIndiana verification. Await attempt4.


## R12-REPLAY attempt 4 · GNU nm executable shadowing

gpu-n150/run008/test_media_abi.py::Declarations.test_native_constant_record runs nm -C --defined-only. The OpenIndiana guest PATH is set as /usr/gcc/14/bin:/opt/onbld/bin/i386:/opt/onbld/bin:/usr/bin:/usr/sbin:/usr/gnu/bin, so bare nm resolves to native Solaris /usr/bin/nm, not GNU nm. It exits nonzero on GNU-only options. The guest bootstrap already verifies /usr/gnu/bin/nm exists; developer/gnu-binutils 2.46.1 is installed. The test should explicitly prefer /usr/gnu/bin/nm, and validate --version contains GNU before invoking -C --defined-only. Use PATH lookup only as a fallback and accept it only when the executable identifies itself as GNU. Preserve the C++ fixture, getparam() checks and invalid-output negative checks. Do not add a new test method or weaken assertions. RUN008's 47 passed / 1 error is a test harness portability failure; RUN009–RUN010 still need full execution.


## R12-REPLAY attempt 4 · GNU nm selection WIP correction

The attempt4 stack trace comes from test_media_abi.py using unqualified nm -C --defined-only. On the guest, /usr/bin precedes /usr/gnu/bin, and /usr/bin/nm is native Solaris nm; GNU binutils 2.46.1 is already installed. Correct the test to select /usr/gnu/bin/nm explicitly and validate that nm --version identifies GNU before applying GNU-only flags. Any fallback executable from PATH must pass the same identity check. Preserve all GETPARAM/negative tests and original test count; no assertion weakening. Local Linux smoke 1/1 is not an OpenIndiana PASS.


## Attempt 5 · GNU nm fix under OpenIndiana validation

The fix in commit 41ecd402f29a4152f252be75dfaf19a84422162c is in active replay `50736390079` / job `156561489927`. Preflight passed 21/21; guest step is in progress. No OpenIndiana result yet. Keep attempt4 failure preserved until the attempt5 artifact proves the same test and all remaining tests pass.


## RUN012 attempt 5 · RUN010 compiler selection · 21.12.2026

Attempt 5 (run 50736390079 / job 156561489927; request/source SHA 85f6f3426f838a88b80304356c55848e7bdf24e5) booted OpenIndiana Hipster 2026.10 amd64 under TCG. Earlier suites RUN004–RUN009 passed 242/242. RUN010 failed at `gpu-n150/run010/test_tables10.py:21` during `test_tables10.Tables.setUpClass`: subprocess could not find `cc`. The run executed 52 tests with one class setup ERROR; all five methods in Tables were not executed. This is not a demonstrated production GPU defect. Guest inventory confirms pinned `/usr/gcc/14/bin/gcc`, package `developer/gcc-14` 14.3.0.

**Correction published:** commit `4a1a92b34c159a86ca9fd0db323c9facf2190073` sets the fixture compiler using the already accepted resolver from `ci/test_ci.py`: `GCC14 = os.environ.get('GPU_GCC14', '/usr/gcc/14/bin/gcc')`. Retained exact options `-Werror -Wall -O1 -fno-pic -fno-pie -m64 -x c -c`; no fixture, table, ordering, value, size, offset, assertion or test count changes. The RUN012 guest qualifier now checks GCC14 14.3.0, runs Tables and requires 5/5 before the full legacy test chain. Until the next guest replay reports Tables 5/5, RUN010 57/57, `previous 242 new 57 skipped 0`, legacy 299 and aggregate 374 remain NOT QUALIFIED. Earlier attempt failures remain historical.

## K02/J02 immutable evidence retrieval · status update 21.12.2026

The original optional Actions artifacts that had returned HTTP 401 from the guest runner were retrieved separately through GitHub using their original artifact IDs and verified against their expected identities. K02 ID 17350637484: 3129012 bytes, SHA-256 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c, ZIP CRC PASS, 550 members. J02 ID 17354691728: 937967 bytes, SHA-256 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce, ZIP CRC PASS, 146 members. This resolves original archive availability for a controlled CLI replay; it does not mean full link12 CLI has passed. Do not equate the narrow-helper output match with full-checkout CLI qualification.

## RUN012 attempt 6 · regression replay accepted · 21.12.2026

Attempt 6 (run 50748654368 / job 156600232392 / source SHA 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6) completed SUCCESS in OpenIndiana Hipster 2026.10 amd64 under AnyVM v0.7.5 QEMU TCG. Evidence 17415209698 (73,450 bytes, SHA-256 c14a7c3d9f76937558dced171c6a032acbafa137819506a441b4552b543643f6, CRC PASS, 37/37); outputs 17416217252 (1,050 bytes, SHA-256 8a1ad3f7dda49673a9594c653c199b804dca8b5684f697e309e8ff8d7e8cba95, CRC PASS, 2/2). GCC14 14.3.0 PASS; Tables 5/5; RUN004 51/51, RUN005 25/25, CI 9/9, RUN006 12/12, RUN007 27/27, RUN008 48/48, RUN009 70/70, RUN010 57/57; legacy 299/299 PASS; explicit previous 242 new 57 skipped 0; RUN011 75/75; RUN012 26/26; Actions10, request7, TL003/004; TL005/006 fixed103 zero deviations twice identical. Earlier attempts 1–5 remain recorded with their original failure causes.

This is regression replay PASS, not complete GPU-RUN012 acceptance. link12-full-cli was correctly BLOCKED in this run because the two original archives were recovered after its transfer was prepared. They are now available and verified by original artifact ID, size, outer SHA and internal manifest; full-checkout CLI remains the next task. Full verify12 remains BLOCKED on the absent exact RUN011 owner package and root history/evidence. RELRO FAIL, runtime ABI UNVERIFIED, driver load/hardware NOT TESTED, Published HOLD.

## Post-replay follow-up · link12 CLI and drm_core coverage · 21.12.2026

- K02/J02 original archive retrieval and integrity checks are PASS (original artifact IDs, exact sizes, outer hashes, CRC, unique member inventories and inner SHA-256 manifests verified). The full-checkout link12.py CLI remains BLOCKED / NOT EXECUTED: this execution runtime has no source checkout and cannot resolve github.com; adding a host-only Actions stage or permissions would change .github/workflows/**, outside the current authorized path set. Do not call the old narrow-helper replay a full CLI result.
- drm_core zero caller-site result is a proven inventory/method coverage gap: only CTF facade TU drm_facade_ctf.c is in the current C replay plan; original K02 record contains 187 symbols / 202 declaration occurrences and 0 sites. The pinned Rust module implementation is not represented by this C-only ELF relocation parser. It is not evidence that Rust drm_core has no callers. Rust object/source-bound callsite analysis remains open; ABI review REQUIRED, runtime ABI UNVERIFIED.
- Full verify12.py remains BLOCKED. RELRO FAIL; hardware NOT TESTED; Published HOLD.


## RUN012 continuation · source transfer and Rust object evidence · 21.12.2026

- Full link12.py CLI remains BLOCKED / NOT EXECUTED. GitHub REST returned the exact recursive tree and dependency blob content, but this runtime cannot materialize the returned bytes into a local source tree. An API read or helper replay is not a full CLI result. See docs/RUN012-LINK12-CLI-BLOCKER.md.
- The source-level Rust facade has an exact 143-declaration / 143-definition name-set match. This closes only the source declaration/definition inventory question. No source-bound drm_module.a, Rust relocatable object or final module was recovered in the inspected artifacts; machine-level callsites, relocations and link output remain unverified. Keep ABI review REQUIRED and runtime ABI UNVERIFIED.
- The locally available Team Lead archive is the 0aa803 identity (3,715,318 bytes); the different 13150e identity is an older recorded but unavailable package. Do not treat the hashes as interchangeable.
- verify12-full remains BLOCKED on the exact RUN011 owner package and historical root evidence. RELRO remains FAIL. Published HOLD; no build/load/hardware test.


## 2026-12-21 · GPU-RUN012 continuation findings

The following IDs are the current continuation view; earlier issue history is retained.

| ID | Severity | Component | Current status |
|---|---|---|---|
| C12-IMPORT-CLOSURE | BLOCKER | RUN012 link12 full CLI | BLOCKED: invoked; exact runtime data closure incomplete; first failure is missing owner.json. |
| C15-DDI-TYPE-ALIASES | MAJOR | C/Rust FFI | PARTIAL: 142 names and parameter counts align; pinned external DDI aliases not yet fully expanded. |
| C15-DRM-DEBUG-REPRESENTATION | MAJOR | C/Rust global | REVIEW REQUIRED: C volatile u32, Rust binding u32, Rust definition AtomicU32; no ABI defect claimed without further proof. |
| C07-C08-OWNER-PACKAGE | BLOCKER | RUN011 verification | BLOCKED: exact original owner ZIP unavailable; do not reconstruct. |
| C13-RELRO | MAJOR | Linker/ELF | FAIL: PT_GNU_RELRO absent in captured DDX test; -z relro rejected. |
| OI-DRIVER-SOURCE-SCOPE | BLOCKER | Production source ownership | Production upstream implementation is outside the presently authorized write paths; no external source writes made. |
| GPU-RUNTIME-EXECUTION | BLOCKER | Hardware execution | NOT QUALIFIED: target build, runtime ABI and physical hardware proof are explicitly gated. |

Machine-readable details and evidence references: `evidence/run012/source-defect-backlog.json`. No issue above is marked fixed by documentation-only evidence.
