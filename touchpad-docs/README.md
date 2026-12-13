# Документация проекта: нативный драйвер тачпада CHUWI MiniBook X N150

**Обновлено:** 7 декабря 2026 года  
**Репозиторий:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Рабочая ветка:** `touchpad-standalone`  
**Целевая ОС:** OpenIndiana Hipster 2026.10, x86_64  
**Целевой illumos commit:** `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67`  
**Ожидаемый Git tree:** `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`

Корневой README репозитория относится к проекту WhateverXe/macOS и намеренно не изменён. Эта документация описывает отдельный проект нативного touchpad driver.

## Актуальные документы

- [Phase H takeover checkpoint — 7 декабря](PHASE-H-TAKEOVER-AUDIT-2026-12-07.md) — проверка handoff-пакета, текущего remote HEAD, workflow Run #10, regressions и точный статус готовности.
- [Phase E checkpoint — 6 декабря](PHASE-E-CHECKPOINT-2026-12-06.md) — историческое состояние Phase E.
- [Master handoff — 6 декабря](MASTER-HANDOFF-2026-12-06.md) — аппаратная идентификация, архитектура и исторические решения.
- [Проектный snapshot от 3 декабря](PROJECT-SNAPSHOT-2026-12-03.md) — сохранён для истории; его старые статусы не являются текущей точкой истины.

## Аппаратная идентификация

Linux runtime evidence с физического CHUWI MiniBook X N150 подтверждает цепочку:

`PCI 0000:00:15.3 (8086:54EB) → Intel I²C3 / i2c-3 → ACPI XXXX0000:05 → HID 0911:5288`.

ACPI endpoint: `\\_SB.PC00.I2C3.TPAD`; `_HID=XXXX0000`, `_CID=PNP0C50`, `_STA=0x0F` в захваченном Linux boot.

AML содержит исторические кандидатные значения address `0x2C`, speed `400000 Hz`, HID descriptor register `0x20`. В OpenIndiana драйвер обязан использовать фактически evaluated `_CRS`, а не полагаться на безусловно зашитые значения. TPAD GPIO-to-GSI mapping остаётся неизвестным.

Исторический HID Report Descriptor имеет размер 686 байт и SHA-256 `f10d3395fce4e4b7ee3718623f52df1ff7176634f5f918ff5abfd7c55172f599`. В историческом capture было 2744 reports. Эти данные не являются live OpenIndiana HID traffic.

## Текущее состояние — Phase H takeover

**Production driver и installable package пока не готовы.** Handoff-пакет Phase H проверен: SHA-256 совпал с ожидаемым, ZIP integrity PASS, внутренний манифест — 524/524 файлов без расхождений. Последовательные host regressions прошли.

В handoff сохранены Phase D/E/F/G/H, патчи 0001–0013, candidate kernel overlay, host HID/HMT/pointer/VUID components, тесты, журналы и отчёты. Но Phase H исходники/патчи пока не интегрированы в текущее удалённое дерево как production implementation. Текущие проверки не заменяют exact-tree patch application или kernel build.

### Подтверждённое runner evidence

GitHub Actions Run #10 [47340897950](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/47340897950) получил полный illumos source и проверил commit `c893fd03ad8b8be59f62b9f3a1573835ff5b1b67` и tree `9d4100ed5e07833d4ccabb21341749c11dbfb6ee`. В рамках этого запуска был собран и проверен только Stage 1 read-only diagnostic module `intel_lpss_i2c.ko`. Сам nightly завершился кодом 1 из-за глобальной Perl/XSubpp проблемы; workflow отдельно подтвердил diagnostic module. Это не сборка нативного HID touchpad driver.

### Что ещё не выполнено

- Применение патчей 0001–0013 к полному exact target tree с `git apply --check` и фактическим apply.
- Production kernel HID Core, Input Report polling/dispatch, kernel HMT/pointer pipeline.
- Native STREAMS/VUID publisher и device endpoint.
- Полный production target build, ELF/CTF/dependency verification.
- Настоящий install package, installer, uninstaller и rollback.

### Регрессионные проверки handoff

Sequential suite: native adapter 9 cases; DDI host syntax 3 objects against mock headers; raw I²C V1 contract 24 checks; runtime DSM contract 16 checks; `tp_iichid` source contract 19 checks; GPIO-less polling 6 checks; Phase G 17 PASS / 0 FAIL. Patch parsing in the suite is explicitly `git apply --stat only`, not full-tree application.

## Безопасность

Физический MMIO/I²C, GPIO/IRQ, загрузка модуля и установка на ноутбук не выполнялись. Они остаются NOT RUN и не разрешены этой работой. Не устанавливать и не загружать handoff-архив как production driver.

## Актуальность

Разделяйте статусы `candidate`, `host-tested`, `exact-tree applied`, `kernel-built`, `module-verified` и `hardware-tested`. Любое утверждение должно подтверждаться конкретным source, log или воспроизводимым тестом. Подробный актуальный статус находится в [Phase H takeover checkpoint](PHASE-H-TAKEOVER-AUDIT-2026-12-07.md).
