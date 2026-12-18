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
