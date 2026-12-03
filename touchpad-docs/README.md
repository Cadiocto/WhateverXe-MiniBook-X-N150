# Документация проекта: драйвер тачпада CHUWI MiniBook X N150

**Состояние на:** 3 декабря 2026 года  
**Репозиторий:** [Cadiocto/WhateverXe-MiniBook-X-N150](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150)  
**Рабочая ветка:** [`touchpad-standalone`](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/tree/touchpad-standalone)  
**Целевая система:** OpenIndiana Hipster 2026.10, x86_64  
**Ядро физического ноутбука:** `illumos-c893fd03ad`

Это отдельная документация самостоятельной работы над нативным драйвером тачпада. Основной README репозитория относится к WhateverXe и не заменяется документацией этого проекта.

## Главный документ передачи проекта

**[Полный PROJECT SNAPSHOT — 3 декабря 2026](PROJECT-SNAPSHOT-2026-12-03.md)**

В нём собраны аппаратные данные, ACPI и Linux runtime evidence, HID Report Descriptor и raw capture, анализ кнопок, состояние GitHub и исходников, результаты тестов, исследованный illumos I2C framework, архитектура, риски, приоритеты, критерии приёмки и ограничения безопасности. Документ сохранён целиком; этот README — краткая точка входа.

## Текущий статус

**Статус проекта: аппаратная разведка и portable foundation завершены частично; полноценный OpenIndiana kernel driver ещё не реализован и не подтверждён.**

### Подтверждено фактическими материалами

- Целевое I2C PCI-устройство: Intel `8086:54EB`, BDF `00:15.3`, связанное с ACPI-контроллером `\\_SB_.PC00.I2C3`.
- На Linux этого ноутбука активен endpoint `TPAD`: HID `XXXX0000`, CID `PNP0C50`, HID-устройство `0911:5288`, через `i2c_designware.3` / `i2c-3`.
- ACPI-коллекция OpenIndiana содержит 35 непустых бинарных таблиц `.dat` и 14 непустых `.dsl`; контроль manifest/disassembly прошёл.
- Статический AML для `TPAD` описывает I2C address `0x2C` и speed `400000 Hz`. Это подтверждённое статическое описание; оно само по себе не доказывает runtime enumeration в OpenIndiana.
- Получен реальный HID **Report Descriptor** размером 686 байт и 2 744 raw Input Reports. Capture integrity и соответствие binary/TSV подтверждены.
- В descriptor определены Input Report ID 1 и ID 2. В raw capture наблюдался ID 1; ID 2 в этой сессии не зафиксирован.
- Implementation-review сообщил 21/21 успешную host-команду для portable-компонентов. Эти проверки не являются сборкой kernel-модуля или проверкой физического устройства.

### Сильные выводы, но не аппаратная приёмка

- Отсутствие нужного ACPI I2C resource enumeration в illumos — один из ключевых блокеров для появления native I2C client под I2C3.
- Для дальнейшей реализации нужен корректный DDI PCI/I2C controller provider и ACPI-to-I2C child bridge; нельзя подменять I2C3 SMBus-контроллером.
- Устройство имеет признаки clickpad/buttonpad. Один наблюдавшийся hardware button usage не доказывает невозможность логического правого клика.
- BAR нужно получать и отображать через DDI; адреса BAR из снимков OpenIndiana/Linux не должны быть зашиты в код.

### Не подтверждено / остаётся открытым

- Успешная OpenIndiana kernel-module build именно для целевого ядра и ABI.
- PCI attach, корректный BAR mapping, идентификация реального controller в OpenIndiana.
- Финальный IRQ/GSI, регистрация и доставка прерываний для TPAD.
- Создание native I2C client node под I2C3, HID-over-I2C transactions и физическое чтение отчётов в OpenIndiana.
- Native input/VUID publication, относительное движение системного курсора и отсутствие начального скачка.
- Фактические down/up события правой кнопки и точный механизм определения правого клика.
- Текущий local git status и незакоммиченные файлы Implementation Agent.

## Текущее состояние кода и тестов

На зафиксированном baseline в ветке есть read-only диагностический PCI probe Intel LPSS I2C и инструменты/portable foundations. Он не реализует полный controller provider, I2C transport, HID client и mouse event publisher.

Portable implementation-review patch подготовлен отдельно и не был интегрирован в baseline на момент снапшота. Его нельзя считать частью удалённой ветки, пока это не подтверждено отдельным commit/diff.

На baseline commit `0f4691717141228b6ab4acac279d2377edbf2994` были проверены GitHub Actions события `push`, `pull_request` и `workflow_dispatch`; запусков для этого SHA не обнаружено.

## Следующий технический порядок

1. Получить от Implementation Agent фактический local checkpoint: branch, HEAD, `git status`, modified/untracked files, локальный patch и CI run IDs. Ничего не сбрасывать и не удалять.
2. Проверить и аккуратно интегрировать portable patch только после review; добавить реальный 686-byte Report Descriptor как golden fixture и deterministic tests.
3. Реализовать узкий PCI/DDI Stage 1 для `8086:54EB`: attach/detach/rollback, динамический BAR mapping, read-only DesignWare identification/status. Пока без MMIO writes и I2C transfers.
4. После согласования выполнить один OpenIndiana guest build; не запускать параллельные длительные CI.
5. Затем — native provider, ACPI bridge, HID-over-I2C, HID parsing и native relative mouse publisher.
6. Физическая загрузка экспериментального модуля и любые аппаратные операции — только после отдельного разрешения Team Lead.

## Неизменные ограничения

- Не менять pinned illumos-gate: `098e95820891f8a83fae679daece7fcf58b7b3a4`.
- Не трогать Wi-Fi/AX101, ROTFB, Goodix touchscreen и внешнюю USB mouse implementation.
- Не сканировать I2C-адреса; не выполнять произвольные MMIO/EC/I2C writes, reset/power/clock операции или произвольный ACPI AML.
- Не загружать экспериментальный драйвер на физический ноутбук без отдельного разрешения.
- Не запускать параллельные длительные CI builds.
- Host tests, kernel build, module load и physical input acceptance — разные уровни доказательств.

## Правило актуальности

Этот документ — зафиксированный checkpoint на 3 декабря 2026 года. При следующем запросе статуса нужно заново сверить GitHub branch HEAD, commits, local working tree исполнителя и Actions. Не считать старые данные автоматически актуальными.
