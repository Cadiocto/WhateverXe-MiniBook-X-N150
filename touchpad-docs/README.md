# Документация проекта: нативный драйвер тачпада CHUWI MiniBook X N150

**Обновлено:** 6 декабря 2026 года  
**Репозиторий:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Рабочая ветка:** `touchpad-standalone`  
**Целевая ОС:** OpenIndiana Hipster 2026.10, x86_64  
**Целевой illumos commit:** `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Ожидаемый Git tree:** `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`

Корневой README репозитория относится к проекту WhateverXe/macOS и намеренно не изменён. Эта документация описывает отдельный проект нативного touchpad driver.

## Текущие документы

- [Phase E checkpoint](PHASE-E-CHECKPOINT-2026-12-06.md) — что реализовано, какие тесты пройдены и что пока не подтверждено.
- [Master handoff](MASTER-HANDOFF-2026-12-06.md) — аппаратная идентификация, архитектура, ограничения, история и порядок продолжения.
- [Исторический проектный snapshot от 3 декабря](PROJECT-SNAPSHOT-2026-12-03.md) — сохранён для истории; его статусы и старый kernel pin устарели и не являются текущей точкой истины.

## Аппаратная идентификация

Linux runtime evidence с физического CHUWI MiniBook X N150 подтверждает цепочку:

`PCI 0000:00:15.3 (8086:54EB) → Intel I²C3 / i2c-3 → ACPI XXXX0000:05 → HID 0911:5288`.

ACPI endpoint: `\\_SB.PC00.I2C3.TPAD`; `_HID=XXXX0000`, `_CID=PNP0C50`, `_STA=0x0F` в захваченном Linux boot.

AML содержит кандидатные значения address `0x2C`, speed `400000 Hz`, HID descriptor register `0x20`. В OpenIndiana драйвер обязан использовать фактически evaluated `_CRS`, а не полагаться на безусловно зашитые значения. TPAD GPIO-to-GSI mapping остаётся неизвестным.

Исторический HID Report Descriptor имеет размер 686 байт и SHA-256 `f10d3395fce4e4b7ee3718623f52df1ff7176634f5f918ff5abfd7c55172f599`. В историческом capture было 2744 reports: Report ID 1 наблюдался, Report ID 2 присутствовал в descriptor, но не был зафиксирован в capture. Эти данные не являются live OpenIndiana HID traffic.

## Текущий статус

**Phase E: локальный production-driver candidate и i2cnex framework candidate подготовлены и host-tested. Точная target-tree интеграция и kernel build ещё не выполнены.**

В Phase D/E подготовлены ACPICA `_STA`/`_CRS` adapter, I²C SerialBus/GPIO normalizer, i2cnex firmware endpoint API, two-phase client publication, Intel LPSS I²C3 PCI/DDI provider candidate, DesignWare planner/PIO executor/probe, BXT timing и IC_TAR retarget helpers, семь упорядоченных патчей и regression tests.

Phase E исправила controller naming, BXT timing profile (133 MHz, SCL fall 208 ns, SDA fall 171 ns, SDA hold 42 ns), HCNT/LCNT, SDA_HOLD, безопасный IC_TAR retarget, firmware reservation accounting, lock/identity handling и cleanup.

Host-side evidence: базовые portable checks 17 PASS / 0 FAIL; BXT timing 4 cases PASS; IC_TAR retarget 7 groups / 11 scenarios PASS; cleanup fault injection 3 PASS; firmware lifecycle model PASS; ASan/UBSan PASS. Это не kernel build и не hardware validation.

## Что пока НЕ подтверждено

- Полный checkout illumos-gate на точном target commit в рабочей среде.
- Применение всех семи патчей к полному target tree.
- Компиляция modified i2cnex и production I²C3 provider.
- ELF/CTF/module verification production provider.
- Реальный PCI attach, MMIO и I²C transaction на ноутбуке.
- HID-over-I²C client и чтение HID Descriptor Register Block.
- Live HID input reports.
- Native VUID/STREAMS publisher.
- Физическое движение курсора и работа физических кнопок.

## Следующий этап — Phase F

1. Получить полный immutable illumos source строго на commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` и проверить tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`.
2. Применить семь Phase D/E patches по `PATCH-APPLICATION-ORDER.md` в чистое exact source tree.
3. Исправить фактические API/build/lifecycle integration defects.
4. Собрать затронутые kernel objects и production provider.
5. Проверить ELF, symbols, CTF, PCI aliases и packaging.
6. После kernel-build gate перейти к HID-over-I²C, затем native VUID/STREAMS.

## Workflow и безопасность

Существующий `.github/workflows/build-touchpad-standalone.yml` — Stage 1 diagnostic workflow. Он не подтверждает production driver. В Phase E он не запускался и не менялся. Production build workflow нельзя объявлять готовым до exact-tree integration.

На момент checkpoint в GitHub Actions для `touchpad-standalone` было 0 queued и 0 in-progress runs. Scheduled automation остаётся выключенной.

Физический MMIO/I²C, установка модуля на ноутбук и изменение GPIO/IRQ не разрешены автоматически; для этого потребуется отдельное разрешение.

## Где находится Phase E исходный пакет

Полный локальный пакет Implementation Agent: `CHUWI-PHASE-E-LOCAL-IMPLEMENTATION-2026-12-06.zip`, SHA-256 `a505d72a033e40c52cb0e72ea33e581402bd00a9c903288fe1a71d2b09d81a29`. Он использовался как основание этого checkpoint. Бинарный пакет-кандидат ещё не размещён в GitHub repository; он не должен выдаваться за интегрированный target source. После exact-tree проверки исходники, patches, тесты и build evidence будут опубликованы единым согласованным changeset.

## Правило актуальности

Разделяйте статусы `reviewed`, `host-tested`, `exact-tree applied`, `kernel-built`, `module-verified`, `hardware-tested` и `physically accepted`. Любое утверждение должно подтверждаться конкретным source, log или воспроизводимым тестом.