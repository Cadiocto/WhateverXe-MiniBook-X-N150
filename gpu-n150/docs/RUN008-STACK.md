# RUN008 · Матрица квалификации OpenIndiana amd64

## Изоляция и воспроизведение

[RUN007](RUN007-STACK.md) завершил сборку libdrm 2.4.134, libva 2.22.0 с DRM/X11/GLX, GmmLib 22.5.5 и Ninja 1.12.1. R7-F03 подтвердил отсутствие LLVMSPIRVLib при поиске Meson, остановку autoreconf на font-util и ошибки linux/types.h и memalign при компиляции iHD. Привязка установленных пакетов к текущей загрузке ядра остаётся отдельной задачей.

[Сценарий](../run008/build.py) в чистой VM создаёт /var/tmp/oi-gpu.native/components/prefix. В нём lib, include, pkgconfig и share/aclocal. Приоритет за этим префиксом, затем /usr/clang/21 и системными amd64. Заголовки libdrm в prefix/include/drm сравниваются с пятью оригиналами порта. Путь задаётся явно. Системный SDK 2.4.109 не исправляется этой сборкой. Любой install адресован частному каталогу. Два списка IPS считываются до и после. Их идентичность проверяет набор пакетов. Она не доказывает тождество ABI или каждого файла ОС.

Успешные библиотеки восстанавливаются в начале зависимых задач из тех же проверенных исходников, поскольку прежние VM уничтожены и Actions выдаёт только свидетельства. Образы и двоичные файлы не переносятся между попытками. Для [дополнительных входов](../run008/deps.json) проверяются Git blob Makefile и SHA-256 дистрибутива. В [индексе исходников](../run006/stack-pins.json) зафиксированы portmesa 8d14454d, portx 3bdfde4c, libdrm bb26ce69, GmmLib 6ea2f1d6, libva 217da1c2, media d3c30f6d и полные SHA. Используются [точные деревья и архивы](../run007/stage.py). Допустимо зеркало с идентичной суммой. Подмена содержимого завершает подготовку с ошибкой.

## A · Граф зависимостей Iris

1. Установленный компилятор LLVM 21.1.8 сам по себе не предоставляет LLVMSPIRVLib. Для него выбран [SPIRV-LLVM-Translator 21.1.13](https://github.com/isoriano1968/oi-userland/blob/8d14454d6d44bde1874b726b0b761873507448a8/components/developer/spirv-llvm-translator-21/Makefile) с заголовками cb42dec3 и CMake LLVM той же основной ветки. Проверять pkg-config и исполняемый llvm-spirv раздельно.
2. [libclc 21.1.8](https://github.com/isoriano1968/oi-userland/blob/8d14454d6d44bde1874b726b0b761873507448a8/components/developer/libclc-21/Makefile) получает приватный llvm-spirv для целей spirv-mesa3d- и spirv64-mesa3d-. [SPIRV-Tools 2026.4](https://github.com/isoriano1968/oi-userland/blob/8d14454d6d44bde1874b726b0b761873507448a8/components/x11/spirv-tools/Makefile) имеет отдельный набор SPIRV-Headers 1.4.363.0. Это входы компилятора. Vulkan и ANV не собираются.
3. [Рецепт Mesa](https://github.com/isoriano1968/oi-userland/blob/8d14454d6d44bde1874b726b0b761873507448a8/components/x11/mesa/Makefile) применён к профилю Gallium iris, X11, GLX dri, EGL, GBM, mesa-clc, precomp-compiler и static-libclc=all. Сохранены Python-зависимости из F03. Для успеха нужны также ELF64 iris_dri.so, libEGL.so.1, libGL.so.1 и libgbm.so.1 с анализом динамической секции. Запуск Iris, GLX и EGL с реальным DRM не входит в эту серию.

## B · Xorg и Glamor

Порядок включает util-macros 1.20.2, font-util 1.4.2, xtrans 1.6.0, libxkbfile 1.2.0, libfontenc 1.1.9, libXfont2 2.0.9, libxcvt 0.1.3, xcb-util-errors 1.0.1 и xkbcomp 1.5.0. Рецепты взяты из [дерева X11](https://github.com/isoriano1968/oi-userland/tree/3bdfde4c7b5c0877a4f9f826b95cf602dac2b0c9/components/x11). Первая самостоятельная проверка Xorg может использовать штатные интерфейсы GL/EGL/GBM. Для подтверждения всей связки нужен отдельный контроль линковки именно с полученной Mesa. Нужны сервер, modesetting_drv.so, libglamoregl.so, включённые DRI3/Present, проверка выбора GL и последующий тест композиции.

### Контекст патчей

[Старые 10 неполных совпадений](../evidence/run008/patches.json) охватывали 9 патчей. В [новом профиле](../run008/port.py) все вызовы patch для Mesa и Xorg требуют --fuzz=0. Смещение без потери контекста допустимо. Скрипт проверяет точное количество входных патчей 22 и 34. Правка без единственного совпадения вызывает отказ. [Повтор](../run008/patch_audit.py) сопоставляет фактический журнал и принятые решения.

| Исходный участок | Решение |
|---|---|
| EGL platform_drm.c | Заменить только диагностическую печать с gbm_format_get_name на числовой формат. Не менять выбор визуала |
| Mesa context.c | Привязать деструктор к объявлению one_time_fini и исключить второй вызов через atexit под HAVE_NOATEXIT |
| freedreno, nouveau, vc4 | Не входят в профиль Iris |
| Xorg 14-signal-handler, два фрагмента со сдвигом −2161 строк | Не менять SIGIO и DRI по такому совпадению. Поведение сигналов требует отдельной проверки |
| Xorg 18-hotkey и 26-add-input-dev-in-multi-session | Не изменять обработчики ввода и HAL |
| Xorg 22-record-regset | Снять конфликт ERR из sys/regset.h под __sun непосредственно перед уникальным перечислением в record.c |

## C · iHD и GmmLib

В двух вариантах media_compile_flags_linux.cmake обнаружены явные определения LINUX и __linux__. Их удаляет ограниченная правка рабочей копии. Проверяется база команд CMake. Запрещены определения ОС Linux и ложный linux/types.h. Для двух мест вызова memalign под __sun подключается stdlib.h с __EXTENSIONS__. [Проверены заголовки](../evidence/run008/headers.json) VM по базе b5661487. В папку UAPI рабочей копии iHD переносятся пять сверенных заголовков libdrm. Это проверяет путь к настоящим декларациям и может выявить недостающие интерфейсы. Семантика ioctl и работа Linux-специфичных подсистем остаются отдельными проверками. [Компиляционная проба](../run008/interface.cpp) проверяет типы, размер и смещения без открытия устройства.

Для проверки полноты GmmLib требуются 42 уникальные единицы эталона, включая AssertTracer.cpp, совпадение с compile_commands.json и списком объектов link.txt, ELF64, SONAME и экспорт InitializeGmm. Для iHD требуется отдельный ELF iHD_drv_video.so с точкой входа VA. Для аппаратного декодирования [матрица MATE и видео](RUN007-DESKTOP-TESTS.md) требует все четыре кодека отдельно в браузере и проигрывателе, контроль рендерера и профиля, пропусков, загрузки CPU, артефактов и стабильности композиции. Все восемь проверок NOT TESTED. Кодирование отложено.

## R8-S02 · 18 из 23 этапов стенда, итог FAIL

OpenIndiana Hipster amd64, GCC 14.3.0. Все 13 новых архивов получены и сверены. Этапы включают начальную и заключительную инвентаризации, поэтому 18 не является числом библиотек. [Сводка с SHA-256 каждого журнала](../evidence/run008/R8-S02-trials.json), [пять отказов](../evidence/run008/R8-S02-errors.log) и [решения по патчам](../evidence/run008/R8-S02-patches.json) проверяются по каталогу evidence/R8-S02-17245034333 в ZIP.

| Компонент | До частного префикса, pkg-config | После S02 | Вывод |
|---|---|---|---|
| LLVM / Translator | llvm-config 21.1.8, LLVMSPIRVLib не найден | llvmspirvlib 21.1.0.0, libLLVMSPIRVLib.so.21.1 | PASS. Номер интерфейса отличается от версии архива 21.1.13 |
| libclc / SPIRV-Tools | Оба отсутствуют в пути поиска | 0.2.0 / 2026.4.1 | PASS. Установлены оба spirv-mesa3d-.spv и spirv64-mesa3d-.spv |
| Mesa 26.2.7 | Системные gl, egl, gbm 21.3.9 | Meson нашёл обе библиотеки SPIR-V, выбрал iris, EGL DRI2/3, GLX dri и GBM | FAIL. На позиции 113/1580 три ошибки типа RGTC. Старые библиотеки остались системными |
| util-macros / font-util / xtrans | Все три не найдены | 1.20.2 / 1.4.2 / 1.6.0 | PASS. Новые заголовки и макросы доступны в префиксе |
| libfontenc / libXfont2 | Не найдены | 1.1.9 / 2.0.9 | PASS |
| libxcvt / xcb-util-errors | Не найдены | 0.1.3 / 1.0.1 | PASS |
| libxkbfile / xkbcomp | xkbfile не найден | Не получены | FAIL. У libxkbfile нет ./configure. xkbcomp сообщил об отсутствии xkbfile. Наличие xkbcomp проверять по исполняемому файлу, его .pc не обязателен |
| Xorg | Системный интерфейс 1.19.7 из предыдущего обследования | Остановлен на 16-dixmods-deps.patch | FAIL до autoreconf. Патч ожидал строку -lproject из намеренно не выбранного 07-dtlogin-userinfo. Последующие решения в этом журнале UNVERIFIED |
| libdrm / Ninja | 2.4.109 для DRM | 2.4.134 / 1.12.1 | PASS для частной библиотеки и сборочного инструмента |
| libva с DRM, X11 и GLX | libva не найден | интерфейс 1.22.0 | PASS. Клиент использует прежний GL. Вывод о новой Mesa делать нельзя |
| GmmLib | igdgmm не найден | 12.5.0 | PASS. Из выпуска 22.5.5 получена libigdgmm.so.12 с InitializeGmm |
| Проба UAPI | Не применимо | Объект amd64, импорт memalign | PASS. Проверены объявления и статические размеры. Функции не вызывались |
| Intel Media Driver с CMRT | Нет квалифицированного драйвера | Проверены флаги 1568 записей CMake, собран вспомогательный iHD_drv_video_SSE4 | FAIL. Обнаружение устройств в cmrtlib требует DRM_MAJOR и реализации drmParseSubsystemType. iHD не получен |

Отметка «не найден» относится к реальному запросу pkg-config в гостевой системе. Наличие libLLVMSPIRVCodeGen.a и других библиотек backend LLVM в системе не заменяет Translator. В S02 запрашивался libepoxy, хотя в списке IPS уже имеется libepoxy 1.5.10. В следующей пробе проверяется имя epoxy. Проверка [полных путей GmmLib](../evidence/run008/R8-S02-objects.json) пересобирает соответствие всех 42 исходников, параметров -c и -o и объектов фактической строки линковки, включая AssertTracer.cpp. Проверены семь преднамеренных искажений. В обычном выводе параллельной сборки строка AssertTracer.cpp отсутствует, поэтому подсчёт строк прогресса был недостаточен.

### Исправления перед S03

- В [u_format_rgtc.c](https://github.com/chaotic-cx/mesa-mirror/blob/mesa-26.2.7/src/util/format/u_format_rgtc.c) проверяется blob 49c37b4fb965872d1e6b80442b7fa7849c39278c. На этой платформе int8_t обозначает char. Указатель на массив char[4] несовместим с указателем на signed char[4] в rgtc.h. Исправлены три локальных массива и оба указателя назначения для знакового кодека. Математика и беззнаковые поля сохранены. Снижение строгости GCC из внешнего рецепта не применялось. Вывод Ninja сохраняет до восьми независимых отказов с обязательным ненулевым кодом при ошибке.
- [libxkbfile](https://github.com/isoriano1968/oi-userland/blob/3bdfde4c7b5c0877a4f9f826b95cf602dac2b0c9/components/x11/libxkbfile/Makefile) теперь использует Meson. Для Xorg извлечено правило формирования sdksyms и добавлена точная зависимость сервера от libm без встраивания dtlogin или смены прав доступа. Патч 31, касающийся прав сеанса, исключён.
- В [CMakeLists.txt](https://github.com/intel/media-driver/blob/d3c30f6dddb43bd7b1b0a4d38a0d0ba47dda5726/CMakeLists.txt) подкаталог cmrtlib опционален. Для проверки собственно iHD установлен BUILD_CMRTLIB=OFF. Общая сборка c CMRT остаётся FAIL. Драйверу не присваивается номер устройства Linux. Поддержка обнаружения и семантики устройств в CMRT требует отдельного порта.

## R8-C01 · Контракт пользовательской библиотеки и ядра

[Сравнение исходников](../evidence/run008/media-abi.json) выполнено отдельно от команды сборки. Из текста mos_bufmgr.c после удаления строковых литералов и комментариев получены 29 имён DRM_IOCTL и 21 имя I915_PARAM. Подстрока DRM_IOCTL_I915_GEM_APERTURE встречается в сообщении об ошибке, поэтому в эти 50 не включена. Все 50 определений найдены в обоих наборах заголовков. 47 из них специфичны для i915 и дополнительно сравнивались с заголовком целевого порта. Это анализ прямых определений. Макросы не разворачивались до чисел, ветви условной компиляции не выбирались.

Обнаружено одно различие в токенах. У [media-driver](https://github.com/intel/media-driver/blob/d3c30f6dddb43bd7b1b0a4d38a0d0ba47dda5726/media_softlet/linux/common/os/i915/include/uapi/i915_drm.h#L496) и в [целевом i915](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/contrib/linux/include/uapi/drm/i915_drm.h#L496) I915_GETPARAM использует IOWR. [gfx-drm](https://github.com/isoriano1968/gfx-drm/blob/bb26ce690675927f69915c2d7a6bda180f3214b6/usr/src/uts/common/drm/i915_drm.h#L485) использует IOW и указывает собственный copyout. [Обработчик i915](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/contrib/linux/drivers/gpu/drm/i915/i915_getparam.c#L206) действительно использует put_user для результата через вложенный указатель. [Диспетчер частных ioctl](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/uts/common/io/drm/drm-core/src/ioctl.rs#L242) предусматривает поиск по номеру с учётом пересечения направлений при копировании. Поэтому из различия автоматически не следует отказ ENOTTY. Применимость собранной таблицы, числовое кодирование, размеры, работа косвенного результата и путь возврата в реальном ядре UNVERIFIED. Нужен изолированный контроль одного и того же amd64 ABI в обеих сборках перед обсуждением допуска.

В media_driver/cmake/linux/media_feature_flags_linux.cmake по умолчанию включён ENABLE_XE_KMD. Он добавляет отдельные исходники xe с интерфейсом DMA-BUF sync_file и зависимостью linux/types.h. Это дополнительный путь к Linux Xe KMD, отличный от выбранного i915. Встроенный i915/xf86drm.c также содержит запасной номер устройства 226. Для OpenIndiana необходимо исключить предположения о нумерации Linux и подтвердить использование нативного libdrm. Наличие libdrm в каталоге не устанавливает, какая реализация фактически будет вызываться. Ни один ioctl не выполнялся.

## R8-S03 · 21 из 23 этапов стенда, итог FAIL

### A · Нативная сборка PASS

[Завершены все 1580 команд Ninja](../evidence/run008/R8-S03-mesa.json) в OpenIndiana. Идентификаторы от 1 до 1580 идут без разрывов. Включены Gallium iris и OpenGL, GLX dri, EGL DRI2/DRI3 и GBM. Собраны libiris_per_hw_ver120.a, libiris.a и libgallium-26.2.7.so. В выводе pkg-config после установки в частный префикс gl, egl и gbm равны 26.2.7. В конфигурации Vulkan Drivers NO, Video APIs NO. Строка Encoding YES относится к встроенной конфигурации кодеков Mesa. Отдельная работа по кодированию не проводилась, кодировщик и аппаратный путь не проверены.

| Выход | Что установил elfdump |
|---|---|
| lib/dri/iris_dri.so | Установленная ссылка на libdril_dri.so, SONAME libdril_dri.so. В зависимостях libgbm.so.1 и libLLVM.so.21.1. Для поставки нужен также Gallium |
| lib/libEGL.so.1 | Нужны libgallium-26.2.7.so, libgbm.so.1, libdrm.so.2, libxcb-dri3.so.0, libxcb-present.so.0 и другие зависимости |
| lib/libGL.so.1 | Нужны Gallium, DRM, X11, XCB GLX, DRI3 и Present. Отдельный системный GLVND в этой конфигурации не используется |
| lib/libgbm.so.1 | Нужны libdrm.so.2 и libexpat.so.1, а также системные библиотеки |

[Анализатор](../run008/desktop.py) восстанавливает состав из оригинального лога. Удаление последнего шага, замена Iris на softpipe, потеря DRI3 и другой загрузчик отклоняются. В S03 осталось 221 предупреждение компилятора, из них 177 о сравнении знаковых и беззнаковых значений, 30 о знаке указателя, 8 о char как индексе, 4 об устаревших объявлениях, 2 о потере квалификаторов. Журнал r8-mesa.log сохранён целиком. Требуется отдельный разбор предупреждений. Это проверка сборки. Не было вызовов GL, загрузки через Xorg, подтверждения ускорения, определения renderer или сравнения с программным рендерером.

### B и C · Следующие ошибки

См. [сводку](../evidence/run008/R8-S03-trials.json), [отказы](../evidence/run008/R8-S03-errors.log) и [аудит патчей](../evidence/run008/R8-S03-patches.json). Оба компонента XKB собраны, xkbfile 1.2.0, xkbcomp 1.5.0. Найден epoxy 1.5.10. Все 10 прежних фрагментов учтены без применения с fuzz. В xorg-dix-config.h.txt подтверждены DRI3, PRESENT, GLXEXT, GLAMOR и GLAMOR_HAS_GBM. GLX_DRI отдельно не определён. Конфигурация использовала GL, EGL и GBM 21.3.9 и частный libdrm 2.4.134. Сервер не слинкован. Из [патча 06](https://github.com/isoriano1968/oi-userland/blob/3bdfde4c7b5c0877a4f9f826b95cf602dac2b0c9/components/x11/xorg-server/patches/06-make_xkm_output_dir.patch) вызов Xorg_mkdir компилируется с MAKE_XKM_OUTPUT_DIR, определение требует SUNSOFT. Указанный --enable-modesetting не распознаётся этим configure, его наличие не квалифицирует драйвер.

При отключённом отдельном CMRT сборка iHD остановилась уже внутри драйвера. В media_mem_decompression_next.cpp три обращения к AllocationInfo требуют отсутствующей структуры SResidencyInfo. В cm_innerdef_os.h выбран Linux SYS_gettid. [GmmLib](../evidence/run008/R8-S03-objects.json) снова имеет 42 объекта и корректную строку линковки.

### Исправления перед S04

План ограничен B/C. Цепочка A в этой VM не компилируется. XKB получает заранее созданный каталог под prefix с правами 0700 и путь к приватному xkbcomp. Патч 06 с изменением идентификатора группы не нужен. Результат modesetting проверяется по выходному ELF, удалён неизвестный ключ configure. Для iHD используется профиль i915 без отдельной подсистемы Linux Xe KMD. Под __sun не обнуляется отсутствующее поле WDDM. Сохраняются очистка всей поверхности и проверка ресурсов. Получение идентификатора выполняется в исходниках через объявленную в [sys/lwp.h](https://github.com/OpenIndiana/illumos-gate/blob/b56614870515295c253babb2b10fffdd3c60fdbe/usr/src/uts/common/sys/lwp.h) функцию _lwp_self. Для выявления разных мест отказа Ninja сохраняет до десяти неуспешных заданий iHD с неизменным требованием rc=0.

## R8-S04 · 18 из 19 этапов, итог FAIL iHD

B получила нативные Xorg 21.1.25, modesetting_drv.so и libglamoregl.so. [Повтор анализа](../evidence/run008/R8-S04-xorg.json) подтверждает три ELF, два SONAME модулей, modesettingModuleData, glamoreglModuleData, glamor_egl_init и импорт GBM через libglamoregl. Сервер связан с libdrm.so.2, libpciaccess.so.0, libXfont2.so.2. Включены COMPOSITE, DRI3, PRESENT, GLXEXT, GLAMOR, GLAMOR_HAS_GBM, XTRANS_SEND_FDS. GLX_DRI не определён. Включение COMPOSITE не говорит о работе композитора MATE. Модуль modesetting получает часть интерфейсов от сервера, их разрешение во время загрузки UNVERIFIED.

**R8-B02.** Сопоставление S03 и S04 даёт consistent=false. В S04 Xorg видит 21.3.9 через pkg-config и /usr/lib/xorg/modules/dri/amd64 через DRI_DRIVER_PATH. В S03 у Iris другой каталог /var/tmp/oi-gpu.native/components/prefix/lib/dri. Обе VM после выхода уничтожены. Одинаковый SONAME GBM не доказывает выбор новой библиотеки. Это основание для первой объединённой проверки A+B. В ней поставка Mesa предшествует настройке Xorg. Должны совпасть версия, расположение трёх .pc и фактический DRI_DRIVER_PATH. Контрольный .so компонуется с точными путями и -z defs, без вызова библиотек.

C прошла исправленные места S03. База CMake содержит 1547 команд. [Первые десять отказов Ninja](../evidence/run008/R8-S04-errors.log) к позиции 841/1549 состоят из трёх файлов с linux/fb.h и семи файлов с 23 диагностиками char-subscripts. Это число сообщений за данный пробег, полнота оставшихся файлов не доказана. В общий upstream-объект Intel входят в том числе исходные единицы с названиями encode. Проект не добавлял пути аппаратного кодирования, тесты или критерии приёмки кодирования.

### Исправления перед S05

В [адаптере](../run008/va_port.py) проверяются хеши двенадцати файлов 24.4.4. Используются явные знаковые байты для индексов с сохранением значения −1 и целочисленное продвижение для выражения индекса. Флаги -Werror сохранены. Обе реализации GetDisplayInfo в исходниках Intel пытались открыть Linux fb0 и при отсутствии ответа подставляли 1280×720. В ветви __sun читаются только размеры экрана из уже существующего контекста VA_DISPLAY_X11 при наличии дисплея и корректного номера. При отсутствии данных оставляются нулевые размеры и возвращается ошибка. Код вызова Intel не использует результат как запрет декодирования. Требуется отдельная проверка потребителей метаданных. Это не выбор режима или определение физических размеров матрицы. В [заголовке libva](https://github.com/intel/libva/blob/217da1c28336d6a7e9c0c4cb8f1c303968a675f1/va/va_backend.h) сверены display_type, x11_screen и native_dpy. Для libX11 в OI указан SONAME libX11.so.4 по S03.

В C сначала компилируются отказавшие файлы и системные реализации из фактической базы CMake. Отсутствие хотя бы одного из десяти обязательных исходников считается ошибкой. Сборка общего объекта продолжается только при успешном завершении этого шага.

## R8-S05 · R8-C04, отказ до компиляции

Ninja отверг абсолютный путь из базы CMake. В S07 список выходов сверяется с полным графом ninja -t targets all и передаются точные имена целей. Сопоставление по одному имени файла недопустимо из-за нескольких вариантов сборки. До успешного прохода нельзя считать исправленными отказы S04.

## R8-S06 · Совместный префикс A+B

[1580 из 1580](../evidence/run008/R8-S06-mesa.json) шагов Ninja. [Результат](../evidence/run008/R8-S06-desktop.json) согласован по DRI_DRIVER_PATH и каталогу Iris /var/tmp/oi-gpu.native/components/prefix/lib/dri. Xorg видит GL, EGL и GBM версии 26.2.7 и libdrm 2.4.134. В журнале desktop проверены точные пути к четырём библиотекам при линковке с -z defs, семь импортов, в том числе glXQueryVersion и gbm_create_device, и зависимости Gallium от LLVM 21.1, libSPIRV-Tools, DRI3, Present, Sync и xshmfence. [Старые спорные патчи](../evidence/run008/R8-S06-patches.json) проверены повторно. R8-B02 закрыт для сборки. Пакеты IPS до и после совпадают.

GLXEXT включён, GLX_DRI отдельно не определён. Осталось 221 предупреждение Mesa тех же пяти классов. Пути частного префикса, выбор драйвера загрузчиком и реальная загрузка модулей Xorg нуждаются в отдельном подтверждении. Временный префикс уничтожен вместе с VM. Связка не устанавливалась, исполняемые графические клиенты не запускались.

## C · Что требуется iHD для 46D4

[Проверка исходников](../evidence/run008/decode-source.json) охватывает шесть файлов в двух закреплённых деревьях. В [media_sysinfo_g12.cpp](https://github.com/intel/media-driver/blob/d3c30f6dddb43bd7b1b0a4d38a0d0ba47dda5726/media_driver/linux/gen12/ddi/media_sysinfo_g12.cpp#L539-L575) идентификатор 46D4 привязан к adlnGt1Info с IGFX_ALDERLAKE_N и hasLLC=0. В коде фабрик выбраны MediaLibvaCapsG12 и CodechalInterfacesG12Tgllp. InitAdlnMediaSku использует InitTglMediaSku. Статические флаги не гарантируют доступность VAProfile.

| Кодек | Флаг в таблице TGL при наличии hasBsd | Единица в журнале S04 | Проверка браузера и плеера |
|---|---|---|---|
| H.264 | FtrAVCVLDLongDecoding | decode_avc_pipeline_m12 | NOT TESTED |
| HEVC | FtrIntelHEVCVLDMainDecoding | decode_hevc_pipeline_m12 | NOT TESTED |
| VP9 | FtrVP9VLDDecoding | decode_vp9_pipeline_m12 | NOT TESTED |
| AV1 | FtrIntelAV1VLDDecoding8bit420 | decode_av1_pipeline_g12 | NOT TESTED |

[Буферный менеджер i915](https://github.com/intel/media-driver/blob/d3c30f6dddb43bd7b1b0a4d38a0d0ba47dda5726/media_softlet/linux/common/os/i915/mos_bufmgr.c#L5563-L5567) начинает с hasBsd=0. Изменение требует успешного GETPARAM и ненулевого ответа I915_PARAM_HAS_BSD. [Обработчик](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/contrib/linux/drivers/gpu/drm/i915/i915_getparam.c#L46-L49) ищет I915_ENGINE_CLASS_VIDEO, экземпляр 0. Поэтому различие R8-C01 относится и к обнаружению декодера. Без ответа устройства нет доказательства выбора VCS, версии профиля, правильных кадров или преимуществ по загрузке CPU.

[Аудит S04](../evidence/run008/R8-S04-decode.json) различает восемь записей Ninja о компиляции и флаги в десяти напечатанных командах с ошибками. Данных о каждой успешной команде из того журнала нет. Четыре искажения доказательств отклоняются при повторе. В том запуске iHD не слинкован.

## Граница переноса S06

[Статическая сверка девяти выходов](../evidence/run008/R8-S06-paths.json) обнаружила /var/tmp/oi-gpu.native/components/prefix/lib во всех девяти RUNPATH. Так устроена проверка в одноразовой VM. Перенос в другую среду с такими путями не квалифицирован. Также проверены значения pcfiledir, точная строка линковки четырёх библиотек и пять отказов на изменённых входах. Перед возможной отдельной проверкой развёртывания потребуется согласовать постоянные пути, закрыть зависимости LLVM, SPIRV-Tools и Gallium, проверить выбор фактически загруженных библиотек и исключить смешение с системным GL.

## R8-S07 · Проверка двадцати объектов

Выполнены все 20 адресных заданий, 18 PASS, 2 FAIL. R8-C04 закрыт. В обоих вариантах mos_bufmgr.c не хватает одного и того же расширения. Все десять файлов, на которых остановилась S04, на этом шаге скомпилированы. Парный контроль UAPI остановлен на предупреждении GCC ещё до извлечения символа. [Отказы](../evidence/run008/R8-S07-errors.log) сохранены.

## Перед R8-S08 · Только профиль C

- R8-C05. В [sys/ioccom.h](https://github.com/OpenIndiana/illumos-gate/blob/b56614870515295c253babb2b10fffdd3c60fdbe/usr/src/uts/common/sys/ioccom.h#L71-L81) параметр номера y подставляется после побитового ИЛИ без скобок. В частном заголовке обрамлено только сложение номера команды, такое же уточнение в контрольном IOWR. Номер и направление каждой операции сохранены. -Wall и -Werror оставлены.
- R8-C06. [Сопоставлены](../evidence/run008/SET_PAT.json) основной дескриптор расширения, GEM_CREATE_EXT и структура SET_PAT. Из исходного Intel UAPI извлекаются определение номера 2 и структура с исходной лицензией. Объявление совпадает с [целевым портом](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_create.c#L397-L430), где есть обработчик с ограничением max_pat_index. Нативно проверить размер 40 байт, смещения 0/32/36 и совпадение заголовка пробы с iHD. Реальное значение индекса кэша и поддержка на устройстве неизвестны. Логика выделения, проверки и возврата ошибки Intel не заменялась.
- Проверка линковки. В [списке флагов SunOS](https://github.com/OpenIndiana/illumos-gate/blob/b56614870515295c253babb2b10fffdd3c60fdbe/usr/src/man/man1/ld.1) и [трансляторе опций](https://github.com/OpenIndiana/illumos-gate/blob/b56614870515295c253babb2b10fffdd3c60fdbe/usr/src/cmd/sgs/libld/common/util.c#L439-L455) есть --no-undefined и --no-whole-archive. Для SunOS выбран -z record с -z defs, -z text и -z now, без GNU --gc-sections. Проверка возможности -z relro использует пробную линковку с фатальными предупреждениями, без запуска. Отсутствие поддержки требует отдельного решения перед развёртыванием. Сохраняются параметры защиты стека и требование разрешения символов. Список команд Ninja до линковки показывает план. Подтверждение фактического выхода требует отдельного результата ELF.
