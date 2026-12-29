# ROTFB №12. Проверка сохранения резервного вывода

Исходный Xorg 1.19.7 имеет Video ABI 23.0. Сборка для другой версии
Xorg требует независимой проверки. Запускать Xorg или заменять
штатный DDX эти инструменты не предлагают.

[Исходная сборка](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/45057199241)
успешна. 29 декабря 2026 г. список артефактов GitHub для этого запуска
вернул ноль записей. Ранее проверенный модуль имел размер 30504 байта
и SHA-256 `db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720`.
Совпадение отдельной архивной копии проверяется командой
`python3 -IB verify.py stock /path/to/offline/illumosfb_drv.so`.
В автономный набор не входит оригинальный бинарник.

## Точные входы

Используйте три распакованных дерева. Клонирование выполняется за пределами
рабочей копии. Названия аргументов ниже обозначают абсолютные пути.

- BUILD12 — [дерево сборки №12](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/tree/26529144cade11fe4210d199e44b1faf72c8b287).
  Нужны четыре файла в rotfb-ddx и .github/workflows/rotfb-ddx-build.yml.
- BASE — [исходники DDX](https://github.com/LuminousMonkey/xf86-video-illumosfb/tree/8ad57812ca2e99be6281f5142101811482026c55).
- GATE — [illumos-gate c893](https://github.com/illumos/illumos-gate/tree/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67).
  Для Linux нужны только usr/src/uts/common/sys/{fbio,kd,visual_io}.h.
- XORG — файл [xorg-server-1.19.7.tar.bz2](https://xorg.freedesktop.org/archive/individual/xserver/xorg-server-1.19.7.tar.bz2).
- HEADERS — корень заголовков X11 и pixman-1, например /usr/include с пакетами
  x11proto-dev, libpixman-1-dev, libxfont-dev и libpciaccess-dev.

## Повтор без загрузки модуля

Из каталога этой инструкции с Python 3, Git и GCC в Linux amd64

```bash
set -euo pipefail
python3 -IB test_inputs.py "$BUILD12" "$BASE"
python3 -IB verify.py host "$BUILD12" "$BASE" "$XORG" "$GATE" "$HEADERS"
```

[Результат](host.txt) воспроизводит оба патча №12 на проверенной базе.
Для всех 15 входных файлов проверены SHA-256. Временная копия создаётся
только из закреплённых файлов. Проверяется полное совпадение полученного C
с исходником сборки №12. В Linux применяется временный xorg-server.h из
шаблона релиза, номер извлекается из configure.ac, другие возможности
не включаются. Добавлены только четыре псевдонима типов illumos и
системные заголовки Linux. Для полного DDX проверен синтаксис.
В отдельном исполняемом C-тесте используются макросы ABI и прототип
shadowUpdateRotate32_270 исходного Xorg. Проверены отказы при смене
версии Xorg, Video ABI и при повреждении каждого входного файла.
Эти результаты ограничены исходниками и заголовками.

## Изолированная OpenIndiana

`bash native.sh "$BUILD12" "$BASE" "$NEW_OUT"` предназначена только для
предварительно подготовленной одноразовой OpenIndiana amd64. Требуются
точный IPS x11/server/xorg@1.19.7-2026.0.0.18, GCC 14, Xorg macros,
autoconf, automake, libtool, pkg-config, GNU make, Git, Python 3,
заголовки xproto, fontsproto и pixman-1. Нужен свежий каталог NEW_OUT.
Скрипт проверяет установленный пакет, SDK и пробник, выполняет исходные
autogen/configure/gmake в отдельном дереве, проверяет ELF и сравнивает
результат с №12. При несовпадении SHA-256 возвращается ошибка, результат
остаётся для анализа. Путь сборки, версии инструментов и заголовков могут
влиять на побайтовое совпадение. Команды установки пакетов, изменения
загрузки и исполнения DDX отсутствуют.

В этой итерации проверен синтаксис shell. Нативная пересборка и
совместимость с фактическим Xorg, загрузчиком, libfb, libshadow и
панелью ещё не проверены. Этот каталог не даёт разрешения на установку.

## Сверка оригинального модуля №12

Архивная копия владельца размером 30504 байта совпала с указанным выше
SHA-256. В репозитории сохраняются только инструмент и численные результаты.
Для повтора передайте путь к отдельной копии в переменной STOCK_ELF.

```bash
python3 -IB verify.py stock "$STOCK_ELF"
python3 -IB verify.py host "$BUILD12" "$BASE" "$XORG" "$GATE" "$HEADERS" --stock-elf "$STOCK_ELF"
python3 -IB test_inputs.py "$BUILD12" "$BASE" "$STOCK_ELF"
```

[Статический анализ](module12.py) после сверки SHA-256 читает ELF64
Solaris AMD64 ET_DYN как массив байтов. В обеих таблицах символов найден
один и тот же illumosfbModuleData размером 24 байта. По записям RELA
типа R_X86_64_RELATIVE из .SUNW_reloc определены IlFbVersRec размером 72
байта и IlFbSetup. Положение каждого проверяемого объекта сверено с
секциями ELF и PT_LOAD. Отдельный C-пробник на заголовках Xorg сверяет
размеры и смещения всех использованных полей.

| Свойство | ROTFB №12 | Заголовки Xorg из исходников |
|---|---|---|
| Версия Xorg | xf86version 11905000, то есть 1.19.5 | XORG_VERSION_CURRENT 11907000, то есть 1.19.7 |
| Класс | X.Org Video Driver | X.Org Video Driver |
| Video ABI | 23.0 | 23.0 |
| Версия DDX | 0.1.0 | 0.1.0 по исходникам DDX |

Установлено расхождение поля версии Xorg. Его причина пока неизвестна.
[Рецепт OpenIndiana](https://github.com/OpenIndiana/oi-userland/blob/c23238b3542128e1f712d7d1ce56b77c0fa6e9bc/components/x11/xorg-server/Makefile)
задаёт 1.19.7, ревизию 18 и тот же хеш исходного tar.bz2. В upstream
1.19.7 файл hw/xfree86/loader/loadmod.c использует xf86version при
выводе сведений о сборке, а при проверке класса сравнивает старшую и
младшую версии ABI. Само расхождение 1.19.5 и 1.19.7 не доказывает
несовместимость. Для устранения неопределённости следует сверить
макросы установленных заголовков точной сборки IPS и результаты
отдельного нативного запуска Xorg. Скрипт native.sh сохраняет
header-macros.txt до строгой проверки версии. Штатный файл не изменялся.
