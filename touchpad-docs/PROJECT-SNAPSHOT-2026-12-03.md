# PROJECT SNAPSHOT — CHUWI MiniBook X N150 Touchpad Driver for OpenIndiana

**Дата актуализации:** 3 декабря 2026 года  
**Проект:** Native Touchpad Driver for OpenIndiana Hipster 2026.10  
**Репозиторий:** `Cadiocto/WhateverXe-MiniBook-X-N150`  
**Основная рабочая ветка:** `touchpad-standalone`  
**Целевое устройство:** CHUWI MiniBook X N150  
**Целевая ОС:** OpenIndiana Hipster 2026.10 / illumos x86_64  
**Точное ядро физического ноутбука:** `illumos-c893fd03ad`  
**Последняя проверка удалённой ветки:** 3 декабря 2026 года в рамках подготовки этого снапшота

---

## 0. Краткое резюме для нового тимлида

Цель проекта — разработать нативную поддержку встроенного I2C-HID тачпада CHUWI MiniBook X N150 в OpenIndiana Hipster 2026.10. Нужен небольшой, надёжный MVP: курсор перемещается как от обычной мыши (относительные X/Y deltas), работают левая и правая кнопки с корректными down/up. Мы **не** разрабатываем touchscreen-драйвер и не обязаны делать Precision Touchpad, мультитач-жесты, свайпы, прокрутку или palm rejection.

На текущий момент аппаратная разведка продвинулась существенно дальше, чем в первоначальном снапшоте от 2 декабря:

1. Получены полноценные ACPI-таблицы OpenIndiana: 35 бинарных таблиц `.dat`, 14 дизассемблированных `.dsl`, проверка manifest и disassembly завершились PASS.
2. Подтверждена связь PCI-функции Intel `8086:54EB` (BDF `00:15.3`) с ACPI-контроллером `\\_SB.PC00.I2C3`.
3. Дополнительно получен Linux runtime evidence с этого же ноутбука: активный I2C HID endpoint — `\\_SB.PC00.I2C3.TPAD`, `_HID=XXXX0000`, `_CID=PNP0C50`, status `0x0F`; Linux привязал к нему HID `0911:5288` через `i2c_designware.3` / `i2c-3`.
4. Получен настоящий 686-байтовый HID **Report Descriptor** физического тачпада и 2 744 настоящих сырых HID Input Reports. Структура Input Report ID 1 теперь известна, её не нужно угадывать.
5. В отдельном implementation-review пакете уже подготовлены и протестированы переносимые компоненты: pointer core, HID field extractor, DesignWare I2C transaction planner и bounded HID report-layout parser. В отчёте review указано 21/21 host-команда PASS.
6. Удалённая ветка `touchpad-standalone` существует; её текущий HEAD независимо сверён через GitHub: `0f4691717141228b6ab4acac279d2377edbf2994`.

Но **полноценного OpenIndiana kernel-драйвера всё ещё нет**. Ветка содержит только read-only диагностический PCI probe Intel LPSS I2C и инструменты/portable modules. Review-патч с новыми portable компонентами является отдельным локальным патчем из исходного ZIP: он не создан как Git commit и не интегрирован в удалённую ветку. Нет подтверждённой kernel-module build, attach, I2C transfer, физического HID enumeration или работы курсора под OpenIndiana.

**Самый важный инженерный вывод:** следующая работа должна быть уже реализацией нижнего уровня — PCI attach + DDI BAR mapping для `8086:54EB`, read-only DesignWare register identification, корректный lifecycle/rollback и проверка сборки под OpenIndiana. Не возвращаться к повторной общей диагностике. Физически загружать экспериментальный модуль на ноутбук пока нельзя без отдельного разрешения тимлида.

**Кнопки:** в raw capture доказан только Button Usage 1, согласующийся с `BTN_LEFT`. Правый клик остаётся открытым вопросом, но отсутствие отдельного `Button Usage 2` **не доказывает**, что правый клик невозможен: Linux обозначает устройство как `INPUT_PROP_BUTTONPAD`, а clickpad может передавать один аппаратный click signal, после чего драйвер/слой ввода определяет левый или правый клик по координате/зоне. Пользователь подтверждает, что нажимал правую кнопку/правую область; текущие записи при этом не содержат фактического `BTN_RIGHT` transition. Это техническая задача для исследования, а не повод обвинять пользователя или объявлять правую кнопку невозможной.

---

## 1. Роли и организация команды

В проекте строго два уровня управления.

### TEAM LEAD — ChatGPT в отдельном чате

Тимлид:
- определяет архитектуру и технические решения;
- устанавливает приоритеты и критерии приёмки;
- оценивает безопасность аппаратных действий;
- проверяет исходники, diff, tests, build logs и hardware evidence;
- отделяет подтверждённые факты от гипотез;
- принимает или отклоняет изменения;
- выдаёт Implementation Agent следующие задания.

### IMPLEMENTATION AGENT — ChatGPT в другом чате

Исполнитель:
- исследует исходники и аппаратные данные;
- непосредственно пишет/исправляет код;
- портирует необходимые компоненты;
- создаёт deterministic regression tests и negative controls;
- запускает согласованные сборки;
- готовит commits и технические отчёты;
- предоставляет SHA, diff, команды, exit codes, логи и артефакты.

Агент не должен самостоятельно менять архитектуру, платформу, критерии приёмки или ограничения безопасности. Он не GitHub Copilot и не другой GitHub-агент. В прошлой переписке тимлид ошибочно предложил запуск Copilot через PR; пользователь прямо исправил это недоразумение. Та попытка не является реальной сессией Implementation Agent.

**Командная цепочка:** пользователь → Team Lead (этот/новый чат) → Implementation Agent (отдельный чат, где он пишет код) → отчёт исполнителя обратно тимлиду через пользователя.

---

## 2. Главная цель и обязательный MVP

Нужен встроенный тачпад как обычная компьютерная мышь.

| Функция | Требование MVP |
|---|---|
| Движение одним пальцем | ОБЯЗАТЕЛЬНО |
| Относительное движение курсора X/Y | ОБЯЗАТЕЛЬНО |
| Левый клик | ОБЯЗАТЕЛЬНО |
| Правый клик | ОБЯЗАТЕЛЬНО |
| Корректные button down/up | ОБЯЗАТЕЛЬНО |
| Отсутствие застрявших кнопок/дублирования | ОБЯЗАТЕЛЬНО |
| Multitouch | Не требуется для MVP |
| Scroll | Не требуется для MVP |
| Жесты двумя/тремя пальцами | Не требуются |
| Swipe | Не требуется |
| Palm rejection | Не требуется |
| Tap-to-click | Не требуется |
| Полный Precision Touchpad | Не требуется |

### 2.1. Критическое требование: RELATIVE MOTION

HID Report Descriptor физического устройства содержит абсолютные координаты X/Y положения пальца **на поверхности тачпада**. Это нормально на транспортном уровне.

Системный указатель OpenIndiana обязан получать только относительные дельты между последовательными отчётами:
- палец сдвинулся вправо → курсор сместился вправо;
- палец сдвинулся вниз → курсор сместился вниз;
- палец не сдвинулся → курсор не движется;
- первое появление контакта только устанавливает baseline — курсор не прыгает к экранной координате;
- потеря контакта сбрасывает baseline;
- смена Contact ID не должна вызывать ложный большой delta.

Запрещено напрямую передавать абсолютные координаты поверхности как абсолютные экранные координаты. Не использовать touchscreen/absolute pointer path. В архитектуре должен быть отдельный relative-motion state и native mouse event publisher.

### 2.2. Критическое требование: BUTTONS

- Должны публиковаться корректные события нажатия и отпускания левой и правой кнопки.
- Нужно различать аппаратный click signal и logical button interpretation.
- Не объявлять правый клик работающим на основании наличия `BTN_RIGHT` в capabilities: требуется реальное событие down/up.
- Не считать двухпальцевый жест обязательной или приемлемой заменой правой кнопки.
- Не придумывать right-click mapping до изучения фактического clickpad поведения и подтверждения правильного алгоритма.

---

## 3. Целевая система и закреплённые версии

### Целевая платформа

Физический ноутбук:
`CHUWI MiniBook X N150`

Целевая ОС:
`OpenIndiana Hipster 2026.10`

Точное ядро физического ноутбука, подтверждённое OpenIndiana diagnostic archive:

```text
SunOS openindiana 5.11 illumos-c893fd03ad i86pc i386 i86pc
```

Архитектура модулей:
`64-bit amd64 kernel modules`

### Закреплённый upstream source

`illumos-gate`:
`098e95820891f8a83fae679daece7fcf58b7b3a4`

Этот SHA нельзя менять без отдельного решения Team Lead.

**Нельзя смешивать три идентичности:**
1. pinned source commit `098e958...`;
2. бинарное установленное ядро ноутбука `illumos-c893fd03ad`;
3. ядро/headers, под которые фактически собран тестовый модуль в VM.

Они не считаются совместимыми только из-за похожей версии illumos. В конце потребуется отдельная ABI/API совместимость с `illumos-c893fd03ad`.

---

## 4. Репозиторий и фактическое состояние GitHub

Репозиторий:
`https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150`

Рабочая ветка:
`https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/tree/touchpad-standalone`

### 4.1. Удалённый HEAD на 3 декабря 2026

<ins>Подтверждён GitHub Branch API в ходе подготовки этого снапшота.</ins>

| Поле | Значение |
|---|---|
| Branch | `touchpad-standalone` |
| Current remote HEAD | `0f4691717141228b6ab4acac279d2377edbf2994` |
| Commit message | `Touchpad: fix HID field test instructions` |
| Commit date | `2026-12-02T05:35:37Z` |
| Parent SHA | `39b49ac6434d1cbc3e9a7a51bad939239f75afeb` |
| Tree SHA | `8b2e7420842ebf457d62e74ec4ea38395a6969b7` |

Этот последний commit исправляет форматирование команд в `touchpad-tools/hid-field/README.md` (экранирование backticks). Он **не** добавляет полноценную реализацию драйвера, не меняет hardware path и не интегрирует локальный implementation patch.

### 4.2. Предыдущий известный baseline

Ранее сохранённый SHA диагностической ветки:
`0f4d8e0a041da34eb90dbd7ff79ac2812e27dc3d`

Commit message:
`Create isolated standalone touchpad diagnostic branch`

В source bundle из implementation-review зафиксирован более поздний текущий на тот момент baseline:
`0f4691717141228b6ab4acac279d2377edbf2994`

Source bundle tree:
`8b2e7420842ebf457d62e74ec4ea38395a6969b7`

21/21 original tracked source files в Git blob manifest совпали с ожидаемыми blob SHA. ZIP самого baseline bundle имел SHA-256:
`4547187c3a9414aac36040e231fe8080fcdd0bebbf3b6a4f01c3ac7cc2383d5d`

### 4.3. Состояние локального рабочего дерева

Текущее локальное `git status` Implementation Agent **неизвестно**. Source bundle из review не содержал `.git`, поэтому из него нельзя получить рабочее дерево, незакоммиченные изменения или локальную ветку агента.

Перед любыми изменениями агент обязан сам проверить:
- `git branch --show-current`;
- `git rev-parse HEAD`;
- `git status --short --branch`;
- `git log -n 10 --oneline --decorate`;
- `git remote -v`;
- `git fetch` и точное сравнение с `origin/touchpad-standalone` без изменения рабочей истории.

Не сбрасывать чужие изменения и не делать force push.

### 4.4. Ошибочная временная ветка и PR

Ранее по недоразумению созданы:
- временная ветка `agent/touchpad-relative-pointer`;
- ошибочный draft PR #1: `https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/pull/1`.

Фактическое состояние, перепроверенное через GitHub:
- PR #1 **CLOSED**;
- PR #1 **NOT MERGED** (`merged=false`);
- закрыт `2026-12-01T23:47:10Z`;
- его head был `agent/touchpad-relative-pointer`, base — `touchpad-standalone`.
- временная ветка всё ещё существует; её head `ecefd66d0a4c729f9e649f224a516eacfbbdfa33`, commit message `Revert mistaken Copilot agent bootstrap`.

Эту ветку не использовать. Не переносить оттуда код без отдельного аудита. Ошибочный `.github/agents/illumos-touchpad.agent.md` удалён revert commit `ecefd66...`. Основная рабочая ветка остаётся `touchpad-standalone`.

### 4.5. Последние известные blob SHA диагностической основы

| Файл | Blob SHA (это НЕ commit SHA) |
|---|---|
| `.github/workflows/build-touchpad-standalone.yml` | `5406f2e74fc4ba9e2645381175710fdfbc5e8c82` |
| `illumos_i2c_diag/intel_lpss_i2c.c` | `b339eada0aaeeab3e6ef8f338af408d08fa39af2` |
| `illumos_i2c_diag/Makefile` | `8e62043481580fc93039c049bbd9917377d2c587` |
| `illumos_i2c_diag/patches/0001-register-intel-lpss-i2c-driver.patch` | `afecc3370ce7d7c79f73dc442b8a5de9171f4a29` |

Эти SHA перенесены из ранее сверенного source baseline; перед внесением патча всё равно нужно проверить текущие файлы на актуальном checkout.

---

## 5. Состав полученных evidence archives и контрольные SHA-256

Следующие архивы были приложены в текущем рабочем контексте, распакованы и просмотрены. Контрольные суммы ниже вычислены по точным загруженным ZIP/TXT-файлам в текущей сессии.

| Файл | Назначение | SHA-256 |
|---|---|---|
| `CHUWI-0911-5288-Raw-HID-Analysis(1).zip` | Разбор raw HID capture, CSV, декодер, descriptor и validation | `fbf727680c01a79f52d6768215d4625181d6d6e9ee16e152b0d2d016b935c919` |
| `chuwi-touchpad-rawhid-run1(1).zip` | Оригинальная 30-секундная запись `/dev/hidraw0` | `a4bcc92b51fb878b61755b0f48fd3fb687c95aa78f127bcf967a31a83acd9500` |
| `chuwi-touchpad-acpi-output-20261202(1).zip` | ACPI dump, DSDT/SSDT binaries, DSL и SHA manifest | `2ce51b22c7cdeb6066a8d14e4274df41e7c8899089e35205f3415504e55fa622` |
| `hj(2)(1).txt` | Terminal transcript ACPI collection, ошибки и успешный запуск | `327cb87331759fe344c4905b6daf019da484286ee2eb11645000bb4defe21802` |
| `chuwi-touchpad-linux-final(1).zip` | Linux runtime ACPI/PCI/I2C/HID/Input evidence | `618390389b6b75e5e7d988e2081226338c4eaebbec94e251228d88e6199e92c1` |
| `chuwi-touchpad-only-run1(1).zip` | Touchpad-only evtest capture и event capabilities | `92270b54a82e0ecad8ae2ff701de91c1385cb71952d4ca957064c3354b0b7854` |
| `chuwi-touchpad-openindiana-final5(1).zip` | Read-only diagnostic snapshot OpenIndiana 2026.10 | `8e686c92d60585786a067d58d5c9f456647934220cb3b48f8de648c7db8f34f9` |
| `touchpad-implementation-review-20261202(2)(1).zip` | Portable code patch, test matrix, logs, implementation checkpoint | `464f01b91757639c2b9f0cc158fbfc1a03935a633410ebb6613d6fa931484211` |
| `ПЕРЕПИСКА С ТИМЛИДОМ ПОЧИТАЙ ПОЛНОСТЬЮ .txt` | Полная переписка/история решений и заданий | `a201cfbc1a185915d9c3d410f58006b5a6a3b470d416017375f5f275ddeca28a` |

**Примечание по истории:** ранняя переписка и первые снапшоты уже содержат устаревшие тезисы (например, «HID Report Descriptor отсутствует»). Эти тезисы были верны на более раннем этапе, но после получения raw HID пакета они superseded. Текущий статус нужно брать из самых поздних evidence и этого снапшота.

---

## 6. Аппаратная идентификация: OpenIndiana + Linux runtime

### 6.1. Целевой PCI I2C controller

По OpenIndiana device tree:

| Поле | Значение |
|---|---|
| PCI Vendor ID | `0x8086` (Intel) |
| PCI Device ID | `0x54EB` |
| BDF | `00:15.3` |
| PCI class code | `0x0C8000` (Serial Bus Controller) |
| ACPI namespace | `\\_SB_.PC00.I2C3` |
| PCI unit address | `15,3` |
| Driver binding в OI snapshot | `driver not attached` |
| Compatible strings | `pci8086,54eb.0`, `pci8086,54eb,p`, `pci8086,54eb`, `pciclass,0c8000`, `pciclass,0c80` |

Это сильное и прямое evidence, что `8086:54EB` — PCI-функция соответствующего ACPI I2C3 controller. Для реализации controller driver выбран именно этот PCI function. Не расширять binding на `54E8/54E9/54EA` без отдельного подтверждения.

В предыдущих diagnostics также обнаружены Intel PCI functions `8086:54E8`, `54E9`, `54EA`, `54EB`, на тот момент все отображались без привязанного драйвера. Ключевым для тачпада является `54EB`, поскольку ACPI I2C3 сопоставлен именно с ним.

### 6.2. BAR0 — важное расхождение

OpenIndiana `prtconf -v` выводит для `pci8086,54eb`:
- `assigned-addresses`: BAR0 `0x80502000`;
- размер `0x1000` (4096 bytes).

В PROM-oriented `prtconf -vp` для той же PCI-функции:
- размер остаётся `0x1000`;
- address field отображается нулевым.

Это расхождение не закрыто. Linux Live при своём boot видит для того же PCI BDF BAR memory base `0x4017003000`, размер 4 KiB; это **Linux runtime address**, не адрес для OpenIndiana и не значение для hard-code.

**Запрет:** не зашивать `0x80502000`, `0x4017003000` или другой physical BAR address в драйвер. Использовать `ddi_dev_regsize()` / штатные PCI resources и DDI mapping; проверять размер/тип ресурса и корректно обрабатывать ошибку.

В OI device tree свойство `interrupts=4` присутствует, но не следует автоматически считать это конечным IRQ/GSI или HID data-ready interrupt. Linux PCI controller IRQ и OpenIndiana property также не равны автоматически IRQ конечного тачпада.

### 6.3. Не путать с SMBus

В OpenIndiana существует рабочий `i2cnex` под:
- PCI `8086:54A3`, BDF `00:1F.4`;
- driver `pchsmbus0`;
- `i2cnex` controller instance и port instance.

Это Intel SMBus, а не I2C3/LPSS controller `8086:54EB`. Наличие `i2cnex` под SMBus не означает, что он обслуживает тачпад. Нельзя размещать HID client под SMBus `54A3`.

### 6.4. Linux runtime: активный endpoint определён

Архив `chuwi-touchpad-linux-final` — это Linux Live environment на том же CHUWI MiniBook X N150. По его sysfs evidence:

- OS: Ubuntu 24.04.3 LTS;
- kernel: `7.0.0-43-generic`;
- PCI controller: `0000:00:15.3`, Intel `8086:54EB`;
- Linux driver: `intel-lpss` / `i2c_designware.3`;
- I2C adapter: `i2c-3`, Synopsys DesignWare I2C adapter;
- child I2C HID device: `i2c-XXXX0000:05`;
- Linux HID driver: `i2c_hid_acpi`, далее HID multitouch handling.

Linux ACPI sysfs показывает:

```text
/sys/bus/acpi/devices/XXXX0000:05/hid=XXXX0000
/sys/bus/acpi/devices/XXXX0000:05/cid=PNP0C50
/sys/bus/acpi/devices/XXXX0000:05/path=\\_SB_.PC00.I2C3.TPAD
/sys/bus/acpi/devices/XXXX0000:05/status=15
```

`15` decimal = `0x0F`. Устройство физически связано с:

```text
0000:00:15.3/i2c_designware.3/i2c-3/i2c-XXXX0000:05
```

**Важное обновление:** в Linux runtime текущего capture активен именно `TPAD`. `TPD0` на I2C3 показан с `status=0`; не продолжать говорить, будто выбор TPAD/TPD0 неизвестен для Linux. Однако OpenIndiana не выполнила штатную ACPI I2C endpoint enumeration, поэтому активный child node/status на OpenIndiana отдельно ещё не подтверждён.

Linux runtime HID identity:
- Bus: I2C (`0x18`);
- VID: `0911`;
- PID: `5288`;
- Version: `0100`;
- HID name: `XXXX0000:05 0911:5288`;
- physical path: `i2c-XXXX0000:05`;
- `/dev/hidraw0`;
- Linux input driver path: `hid-multitouch`.

Эти Linux данные подтверждают идентичность устройства в Linux session. Они не означают, что OpenIndiana уже прочитала его HID Descriptor или перечислила child.

---

## 7. ACPI evidence: полученные таблицы и содержимое

### 7.1. Успешная ACPI collection 2 декабря

Скрипт:
`collect-acpi-tables.ksh`

Финальный запуск завершился:

```text
ACPI_TEXT_DUMP=PASS
ACPI_DSDT_BINARY=PASS
ACPI_DAT_TABLE_COUNT=35
ACPI_DSL_TABLE_COUNT=14
IASL_DISASSEMBLY=PASS
SHA256_MANIFEST=PASS
ACPI_COLLECTION=PASS
```

В ACPI archive присутствуют 35 непустых бинарных таблиц `.dat`, 14 непустых `.dsl` и SHA256 manifest. DSDT бинарник получен; DSDT DSL размером примерно 3.7 MB. Ранний сбой с `nawk: nonterminated character class` и ошибки «output path already contains outputs» относятся к предварительным попыткам; они не являются результатом финальной collection.

В `acpi-summary.txt` присутствует пустой файл, и `acpidump summary is empty` предупреждение появлялось в transcript, но это **не означает**, что ACPI dump не получен: `acpidump.txt`, `acpidump-summary.stdout.log`, непустые `.dat`/`.dsl` и manifest существуют. Итоговый collector отметил PASS.

### 7.2. Ограничение дизассемблирования

iASL выдал предупреждение, что некоторые external control-method references не разрешены при отдельном disassembly DSDT. Для правильного разрешения могут потребоваться дополнительные SSDT и сведения о числе аргументов external methods.

Следовательно:
- таблицы реально получены и их AML разобран;
- статическую структуру DSDT можно анализировать;
- PASS disassembly **не означает**, что все AML methods исполнялись в работающей системе;
- PASS disassembly не даёт автоматически вычисленные runtime `_CRS`, EC variables и GPIO/IRQ values.

ACPI collector был read-only: не выполнял I2C transactions, MMIO writes, device resets или firmware writes.

### 7.3. Подтверждённый статический TPAD объект

В DSDT есть:
`\\_SB.PC00.I2C3.TPAD`

Статически описано:

| Поле | Значение в AML |
|---|---|
| `_HID` | `XXXX0000` |
| `_CID` | `PNP0C50` |
| `_S0W` | `0x03` |
| `BADR` в `_INI` | `0x2C` |
| `SPED` в `_INI` | `0x00061A80` = 400000 Hz |
| `HID2` | `0x20` |
| `_STA` | код возвращает `0x0F` через `If (Ones)` |

`_CRS` для современного OSYS path (`OSYS >= 0x07DC`) возвращает:

```asl
ConcatenateResTemplate (I2CM (0x03, BADR, SPED), SBFI)
```

Это означает по статическому AML:
- I2C SerialBus resource для bus index 3;
- slave address `0x2C`;
- nominal connection speed 400 kHz;
- `ResourceSource` у helper `I2CM` указывает на `\\_SB.PC00.I2C3`;
- `SBFI` — `Interrupt(ResourceConsumer, Level, ActiveLow, ExclusiveAndWake, ...)` resource.

В TPAD шаблоне также есть `SBFG` GPIO Interrupt template, но современный `_CRS` путь возвращает `SBFI`, а не `SBFG`. Поэтому нельзя автоматически объявлять TPAD interrupt типом `GpioInt`.

`INT2` устанавливается через `INUM(0x090E000C)`. Реальный вычисленный interrupt number/value и его соответствие OpenIndiana interrupt routing ещё не установлены.

### 7.4. Отличающийся динамический TPD0 объект

`\\_SB.PC00.I2C3.TPD0` — отдельный объект, не синоним TPAD.

Его поля и ресурсы зависят от firmware/EC state, включая:
- `SDS3`;
- `TPDT`;
- `TPDM`;
- `TPDB`;
- `TPDH`;
- `TPDS`.

`_STA` TPD0 возвращает `0x0F` только если `TPDT != 0` и `I2CN & 1` истинно; в противном случае `0`.

AML switch для `TPDT` меняет HID/address/HID2 и speed. Например, ветки с 6/7 используют HID2 `0x20` и address `0x2C`; ветка 5 выбирает address из `TPDB`, а скорость из `TPDS` (100 kHz / 400 kHz / 1 MHz). `_CRS` TPD0 может возвращать I2C SerialBus плюс GPIO Int или стандартный Interrupt в зависимости от `TPDM`.

Linux runtime текущей машины показывает `PNP0C50:03` с path `\\_SB_.PC00.I2C3.TPD0`, `status=0`. Значит, для Linux boot TPD0 отключён. В OpenIndiana TPD0 runtime status ещё отдельно не подтверждён, поскольку ACPI I2C child enumeration отсутствует.

### 7.5. Другие объекты, которые не перепутать

- `ALS0` под I2C3 — ambient light sensor. В DSDT у него есть первоначальные общие значения, но `_INI` меняет HID на `CPLM3218`; runtime status Linux — 0. Это не наш touchpad.
- `GDIX1002` — отдельный Goodix touchscreen. Он не относится к проекту тачпада.
- В DSDT есть похожие `TPD0`, `TPL1`, `XXXX0000` в scopes `I2C0`, `I2C1`, `I2C2`; это нельзя путать с нужным I2C3 child.

### 7.6. Чего ACPI evidence пока не даёт

Не подтверждены для OpenIndiana runtime:
- вычисленный runtime `_CRS` у активного TPAD child;
- финальный числовой IRQ/GSI / interrupt controller mapping;
- итоговый decoded `ResourceSource` mapping в терминах `i2cnex` port;
- фактический GPIO pin, если он вообще требуется для активного пути;
- runtime power/clock/reset sequencing LPSS;
- физическое измерение тачпадного interrupt.

Статические AML значения нельзя подменять вычисленными runtime resources без исполнения соответствующего firmware flow или другой достоверной runtime evidence.

---

## 8. Реальный HID Report Descriptor и raw HID capture

### 8.1. Происхождение данных

Оригинальная запись выполнена в Linux Live на встроенном тачпаде через:
`/dev/hidraw0`

Устройство resolution file:

```text
HID_NAME=XXXX0000:05 0911:5288
HID_PHYS=i2c-XXXX0000:05
HID_ID=0018:00000911:00005288
NODE=/dev/hidraw0
```

Сборщик выбрал именно встроенный I2C touchpad и исключил Goodix touchscreen и USB mouse. Не выполнялись I2C writes, HID feature requests, MMIO writes или EC writes.

### 8.2. Целостность raw capture

| Поле | Значение |
|---|---|
| Capture duration | 30 секунд |
| Всего HID reports | 2 744 |
| Device node | `/dev/hidraw0` |
| Все Report IDs | `0x01` |
| Длина каждого raw packet | 30 bytes (включая Report ID prefix) |
| Бинарная запись | `hid-input-records.bin` |
| Сверка binary/TSV | 2 744 записи, byte/timestamp parity PASS |
| Внутренний manifest | 8/8 PASS |
| Original raw ZIP SHA-256 | `a4bcc92b51fb878b61755b0f48fd3fb687c95aa78f127bcf967a31a83acd9500` |

Первый Report зарегистрирован примерно на 1434 ms, последний — примерно на 29997 ms. Медианный интервал между reports около 7 ms, максимальный gap 702 ms. Это один реальный capture, но не гарантия фиксированной periodic report rate.

### 8.3. Настоящий HID Report Descriptor

Файл:
`touchpad-report-descriptor-0911-5288.bin`

Размер:
`686 bytes`

SHA-256:
`f10d3395fce4e4b7ee3718623f52df1ff7176634f5f918ff5abfd7c55172f599`

Этот файл уже получен с реального устройства через Linux sysfs/hidraw capture. Он ещё не добавлен в удалённую ветку как постоянная golden fixture.

**Не путать:** это HID **Report Descriptor**, который описывает layout Input/Output/Feature reports. Это не 30-byte HID-over-I2C Descriptor register block. Физический 30-byte HID-over-I2C Descriptor register block и его offsets/lengths пока не считаны. Поэтому окончательные HID transport register offsets / max input/output lengths нельзя подставлять из общих предположений.

### 8.4. Результат разбора 686-byte descriptor

Reviewed bounded parser разобрал descriptor:
- 319 HID items;
- 46 fields;
- 46 usage entries;
- 12 report keys / groups across Input, Output, Feature;
- multiple Report IDs;
- nested Finger collections.

#### Input Report ID 1

- 29-byte payload + 1 Report ID prefix byte = 30 bytes total.
- 232 payload bits.
- Five Finger collections, each 40 bits / 5 bytes.
- Each Finger block:
  - Confidence: 1 bit;
  - Tip Switch: 1 bit;
  - padding: 2 bits;
  - Contact ID: 4 bits;
  - X: 16 bits;
  - Y: 16 bits.
- Finger block payload bit offsets: `0, 40, 80, 120, 160`.
- Contact Count: payload bit offset `200`, width `8`.
- Button usages 1/2/3: payload bit offset `208`, each width `1`.
- Scan Time: payload bit offset `216`, width `16`.

Координаты:
- X logical range `0..1156`, width 16 bits;
- Y logical range `0..619`, width 16 bits.

**Offsets отсчитываются от bit 0 report payload; Report ID prefix byte не включён в offset.**

#### Input Report ID 2

- 8-byte payload + 1 Report ID prefix byte.
- Mouse-compatible report.
- Descriptor описывает relative X/Y, wheel, AC Pan и кнопки.
- В предоставленной 30-секундной raw HID записи Report ID `0x02` не появился ни разу.

Следовательно, относительный HID report есть в descriptor, но его фактическая передача при данной capture сессии не доказана. Не строить MVP исключительно на предположении, что Report ID 2 обязательно выдаётся устройством.

### 8.5. Наблюдаемые raw Input Report values

Во всех 2 744 пакетах:
- Contact Count values: `{1: 2264, 2: 278, 3: 202}`;
- Contact Count = 0 не встретился;
- Contact Count точно совпал с количеством Finger Confidence bits в **2744/2744** reports;
- до 3 одновременных контактов действительно зафиксировано;
- descriptor описывает 5 Finger collections, но это не доказывает одновременную работу всех пяти.

Tip Switch active finger-count distribution:
`{0: 35, 1: 2232, 2: 276, 3: 201}`.

Ограничение: в этой raw записи нет ни одного packet с Contact Count 0. Поэтому raw trace не доказывает чистый переход к состоянию «все пальцы убраны». Linux evdev capture event5 показывает Tracking ID `-1`, `BTN_TOUCH=0` и последующие новые Tracking ID, то есть Linux обработанный input path регистрировал lift/re-touch; но это другой уровень записи, не сырые reports.

### 8.6. Finger slot evidence

По raw analysis:
- Slot 0: Tip Switch active в 2706 reports; Contact ID `{0:2737, 1:5, 2:2}`; X `0..1156`, Y `0..619`.
- Slot 1: Tip Switch active в 479 reports; Contact ID `{1:479, 2:1}`; X `108..775`, Y `12..477`.
- Slot 2: Tip Switch active в 202 reports; Contact ID `{2:202}`; X `186..305`, Y `242..506`.
- Slot 3 и 4: в этой сессии Tip Switch active не наблюдался.

Эта информация позволяет реализовать реальный report parser и выбор primary contact. Для MVP достаточно одного контакта, остальные игнорировать безопасно.

---

## 9. Левая и правая кнопки — текущий доказательный статус

Этот вопрос нельзя упрощать до «правой кнопки нет».

### 9.1. Что доказано

Raw HID Report ID 1 имеет три Button Usage bit, но в 2 744 зафиксированных reports:
- Button Usage 1 active: 436 reports;
- Button Usage 2: 0 assertions;
- Button Usage 3: 0 assertions;
- 31 полных press/release pulse для Usage 1;
- длительность pulse в этой записи: 57–150 ms.

Эти Usage 1 transitions согласуются с тем, что Linux event5 выдавал `BTN_LEFT` down/up.

В Linux input sysfs `event4` и `event5` оба объявляют button capabilities `BTN_LEFT` и `BTN_RIGHT`. Однако наличие capability не означает, что в trace были события обоих типов.

Event5 evtest capture содержит реальные `BTN_LEFT` press/release переходы. `BTN_RIGHT` transition в этой записи не найден.

Event4 — отдельный mouse-compatible relative interface того же HID parent:
- capabilities: `BTN_LEFT`, `BTN_RIGHT`;
- `REL_X`, `REL_Y`, wheel/hwheel;
- в сохранённом event4 evtest файле присутствует только device header/capabilities и строка `Testing ...`; фактических `REL_X/REL_Y` или `BTN_RIGHT` events там нет.

### 9.2. Важное свойство clickpad

Linux event5 имеет:
`PROP=5`

То есть свойства включают `INPUT_PROP_POINTER` и `INPUT_PROP_BUTTONPAD`. Это buttonpad/clickpad style device. В таком устройстве пользователь может механически нажимать поверхность, а ОС/драйвер интерпретирует положение/зону клика как левую или правую кнопку. Для такой схемы один аппаратный click bit вполне может быть нормальным; отдельный raw Button Usage 2 не обязателен.

Пользователь подтвердил, что действительно нажимал правую сторону/правую кнопку тачпада при сборе данных. Это принято как сообщение о физическом действии пользователя. Но приложенные raw HID и evdev capture **не показывают итоговый `BTN_RIGHT` transition**. Нельзя заключить из этого, что физическое действие не выполнялось или что правый клик невозможен.

### 9.3. Текущий инженерный вывод

<ins>Правый клик — НЕ подтверждён и НЕ опровергнут.</ins>

Возможные механизмы, которые надо исследовать на source/protocol level:
1. один physical click bit + координатная зона (clickpad bottom/right zone) → software `BTN_RIGHT`;
2. mouse-compatible Report ID 2 с отдельным right-button bit, который в текущей capture не появился;
3. HID/OS driver-specific buttonpad interpretation;
4. другая firmware mode / feature / report behavior.

Не зашивать произвольное правило «правый клик — два пальца». Не кодировать правый клик просто потому, что `BTN_RIGHT` присутствует в capability bitmap. Сначала понять кнопку и координатную логику по descriptor, Linux driver behavior (только reference), raw packet locations at click moments and/or another narrow evidence pass if truly needed. Повторять полный сбор данных без нового конкретного вопроса не требуется.

---

## 10. Диагностика OpenIndiana: что видит текущая целевая ОС

Архив:
`chuwi-touchpad-openindiana-final5(1).zip`

Сбор собран 2 декабря 2026 года на целевой OpenIndiana, read-only. Transcript указывает:
- не было I2C scan/transfer;
- не было MMIO/EC/firmware writes;
- не было device reset;
- не было module load/unload;
- не было `devfsadm`;
- не менялись driver aliases;
- произвольные ACPI AML methods не выполнялись.

Archive manifest verification завершилась PASS; collector отметил `OPENINDIANA_COLLECTION_COMPLETE=YES`.

### 10.1. Device tree

- `pci8086,54eb` присутствует;
- `driver not attached`;
- ACPI namespace `\\_SB_.PC00.I2C3`;
- `unit-address='15,3'`;
- `vendor-id=0x8086`, `device-id=0x54EB`;
- `assigned-addresses` и PCI properties есть;
- не обнаружен дочерний HID-I2C endpoint `TPAD`/`XXXX0000` в `/devices`.

### 10.2. Input stack

В OpenIndiana на diagnostic snapshot:
- XInput показывает виртуальный pointer/XTEST и внешнюю USB mouse;
- встроенный touchpad как рабочий input device не обнаружен;
- `synclient` не видит synaptics properties / Synaptics device;
- `libinput` не установлен.

Отсутствие `libinput` или CLI `i2c*` утилит не означает отсутствие I2C kernel framework. Здесь важно именно то, что controller driver и touchpad child не привязаны.

### 10.3. Interrupt evidence

OpenIndiana intrstat window собран при движении тачпада. Среди видимых известных активных handlers были `i8042`, `iwx`, `xhci`; отдельного I2C3/touchpad handler в текущем состоянии не было. Это ожидаемо при отсутствующем I2C3 driver и не доказывает, что устройство не имеет interrupt pin.

Linux PCI IRQ (например, Linux `lspci` IRQ value) не использовать как OpenIndiana IRQ/GSI. `PCI INT_LINE 0xff` также не является допустимым значением для механического назначения ISR.

---

## 11. Текущий код в удалённой ветке

### 11.1. `illumos_i2c_diag/intel_lpss_i2c.c`

Это read-only diagnostic PCI module, не полноценный controller driver.

Он:
- получает базовые PCI properties;
- использует PCI register set 1 как BAR0;
- получает BAR size через DDI;
- выполняет DDI MMIO mapping;
- читает выбранные DesignWare registers;
- best-effort пытается выделить interrupt resource только для диагностики (без ISR и без enable);
- публикует snapshot через kstat;
- освобождает resources на detach/failure.

Известные read-only offsets:

| Register | Offset |
|---|---:|
| `DW_IC_STATUS` | `0x70` |
| `DW_IC_TXFLR` | `0x78` |
| `DW_IC_RXFLR` | `0x7C` |
| `DW_IC_COMP_TYPE` | `0xF4` |
| `DW_IC_COMP_VERSION` | `0xF8` |
| `DW_IC_COMP_PARAM_1` | `0xFC` |

В коде ожидаемый `COMP_TYPE` check — `0x44570140`.

Он **не**:
- выполняет I2C transactions;
- не инициализирует DW controller;
- не включает I2C controller;
- не меняет clocks/reset/power;
- не устанавливает полноценный ISR;
- не регистрирует I2C provider;
- не создаёт I2C child/client;
- не читает HID descriptor;
- не выдаёт pointer events.

PCI binding alias намеренно не закреплён, потому что исходный модуль создавался как диагностический probe. После подтверждения PCI identity alias нужно добавить на отдельном согласованном этапе.

### 11.2. Registration patch и Makefile

`illumos_i2c_diag/Makefile` собирает отдельный модуль `intel_lpss_i2c`.

`illumos_i2c_diag/patches/0001-register-intel-lpss-i2c-driver.patch` добавляет:

```make
DRV_KMODS += intel_lpss_i2c
```

в `usr/src/uts/intel/Makefile.intel` после `intel_nhm` и перед `ip`. Контекст патча был проверен относительно pinned illumos baseline.

Наличие registration patch само по себе не означает, что модуль успешно собран или загружен.

### 11.3. Workflow

Файл:
`.github/workflows/build-touchpad-standalone.yml`

Известные настройки:
- GitHub Actions;
- `vmactions/openindiana-vm@v1`;
- OpenIndiana release `202610-build`;
- x86_64;
- RAM 8192 MB;
- 4 CPU;
- timeout 360 minutes;
- clone/checkout pinned illumos SHA `098e95820891f8a83fae679daece7fcf58b7b3a4`;
- application of module registration patch;
- копирование C и Makefile;
- `nightly` build;
- сохранение logs / artifact.

Это тяжёлая полная nightly сборка, а не короткая компиляция одного модуля.

### 11.4. CI статус по фактическим сведениям

В предоставленных материалах нет подтверждённого успешного Run ID, exit code, build artifact или логов успешного kernel build для touchpad module.

В ходе текущей проверки GitHub Actions runs по exact HEAD `0f469171...` вернули пустые результаты для событий `push`, `workflow_dispatch`, `pull_request`. Последний commit менял только `touchpad-tools/hid-field/README.md`, а workflow path trigger отслеживает `illumos_i2c_diag/**` и сам workflow, поэтому этот последний doc-only commit не является запуском сборки.

Не заявлять `CI PASS`, пока не предъявлены конкретный Run ID, workflow, job logs, exit code и artifact.

---

## 12. Портируемые компоненты из implementation-review (локальный patch)

### 12.1. Исходный baseline

Review bundle создан на базе `touchpad-standalone` commit:
`0f4691717141228b6ab4acac279d2377edbf2994`

Tree:
`8b2e7420842ebf457d62e74ec4ea38395a6969b7`

21/21 tracked files blob manifest matched. Bundle не содержит `.git` и не является новым commit.

### 12.2. Изменённые и новые файлы патча

Точный patch меняет 10 файлов:

**Изменены (5) — Pointer Core:**
- `touchpad-tools/pointer-core/tp_pointer_core.h`
- `touchpad-tools/pointer-core/tp_pointer_core.c`
- `touchpad-tools/pointer-core/test_tp_pointer_core.c`
- `touchpad-tools/pointer-core/test-pointer-core.py`
- `touchpad-tools/pointer-core/README.md`

**Добавлены (5) — HID Layout Parser:**
- `touchpad-tools/hid-layout/tp_hid_layout.h`
- `touchpad-tools/hid-layout/tp_hid_layout.c`
- `touchpad-tools/hid-layout/test_tp_hid_layout.c`
- `touchpad-tools/hid-layout/test-hid-layout.py`
- `touchpad-tools/hid-layout/README.md`

Также в baseline уже были portable компоненты `touchpad-tools/hid-field/` и `touchpad-tools/dw-i2c/`, а также ACPI collector. Review patch не является новой реализацией всех этих модулей — он использует их при host validation.

### 12.3. Pointer Core — что реализовано

- В `tp_pointer_sample_t` добавлен `uint64_t contact_id`.
- Хранится identity последнего primary contact.
- Delta выдаётся только если baseline существует и Contact ID совпадает.
- Первое появление нового contact identity устанавливает baseline, не создавая jump.
- Lift/re-touch устанавливает новый baseline.
- A→B contact switch без пустого report не создаёт ложного огромного движения.
- Button edge handling остаётся независимым от смены contact identity.
- Обработка ошибок/недостатка event capacity атомарна: состояние не обновляется частично до успешной публикации.
- Тесты проверяют stable A motion, A→B без пустого report, первый B sample, lift/re-touch, отсутствие duplicate button press и `ENOSPC` preservation.
- Negative control `NEGATIVE_CONTROL_CONTACT_IDENTITY_BASELINE=CAUGHT`.

Это переносимая логика и тесты; это ещё не native input publisher OpenIndiana.

### 12.4. HID Field Extractor — что реализовано

Portable bitfield extractor:
- извлекает значения HID field по offset/width;
- поддерживает signed/unsigned interpretation;
- строгие C tests с `-Werror`;
- используется parser/test harness.

Это библиотечный компонент; пока не связан с физическим I2C transport в OpenIndiana.

### 12.5. DesignWare I2C Planner — что реализовано

Portable transaction planner:
- планирует FIFO operations;
- START / RESTART / STOP;
- TX/RX accounting;
- ошибки и bounded transaction plans.

Он не управляет реальными MMIO registers и не заменяет native controller provider. Его следует использовать как проверяемую модель для будущей DesignWare driver state machine.

### 12.6. Bounded HID Layout Parser — что реализовано

Отдельный bounded parser добавлен потому, что существующий illumos parser не предоставляет полный per-field layout/offset/nested collection model, нужный для безопасного parsing I2C HID report.

Parser умеет:
- Short Items 0/1/2/4 byte data sizes;
- проверять границы Long Items прежде чем пропустить их;
- Input/Output/Feature, Collection/End Collection;
- Usage Page, Logical Min/Max, Report Size/ID/Count, Push/Pop;
- Usage, Usage Minimum/Maximum;
- сохранять field type, Report ID, payload bit offset, width, count, signed bounds, flags, usage ranges и вложенный collection path;
- хранить constant padding явно;
- separate bit cursors для Input/Output/Feature;
- fail-closed unsupported/reserved constructs;
- не использовать dynamic allocations.

Пределы parser:

| Resource | Limit |
|---|---:|
| Descriptor size | 4096 bytes |
| Items | 1024 |
| Fields | 128 |
| Usage entries | 256 total / 64 local |
| Report IDs | 32 |
| Report keys | 96 |
| Collection depth | 8 |
| Global PUSH depth | 8 |
| Report Size | 1–32 bits |
| Report Count | 1–256 |
| Payload per report key | 1024 bytes |

**Важное ограничение review patch:** его parser fixtures были синтетическими. На момент review в patch ещё не было добавлено 686-byte descriptor реального CHUWI `0911:5288`. Следующий шаг должен добавить реальный descriptor как permanent golden fixture и проверить точно известные Report ID / offsets / lengths / logical ranges. Это уже возможно, потому что настоящий descriptor теперь приложен.

---

## 13. Host-side tests из implementation-review

Отчёт `IMPLEMENTATION_CHECKPOINT.md` от 2 декабря указывает:

**Full matrix: 21 commands / 21 PASS / 0 FAIL.**

Проверки включали:
- Pointer-core Python regression — PASS;
- Pointer-core strict C build/test — PASS;
- HID field extractor strict C build/test — PASS;
- DesignWare planner Python regression — PASS;
- DesignWare planner strict C build/test — PASS;
- ACPI collector shell syntax — PASS;
- ACPI collector Python tests — 7/7 PASS;
- HID-layout parser strict C + Python harness — PASS;
- 31 positive/negative fixture groups — PASS;
- Contact identity negative control — CAUGHT;
- Usage range ordering negative control — CAUGHT;
- ASan + UBSan для portable modules — 4/4 PASS;
- GCC `-fanalyzer` для pointer core и HID layout parser — оба exit 0;
- `patch --dry-run -p1` на clean extraction baseline ZIP — PASS.

Strict compile flags для portable C tests:
`-std=c99 -Wall -Wextra -Werror -pedantic`

### Что это доказывает

- Portable components компилируются и проходят заявленные deterministic host tests.
- Contact identity baseline logic не допускает определённый false-delta при смене контакта.
- Bounded parser корректно обрабатывает synthetic fixtures и заявленные negative cases.
- DesignWare planner планирует операции по своей модели.

### Чего это НЕ доказывает

- kernel module build;
- PCI driver binding;
- успешный DDI attach/detach;
- BAR mapping на целевой системе;
- фактические DesignWare Component ID/version/parameter values;
- реальный I2C transfer;
- HID reset/SET_POWER;
- чтение HID-over-I2C Descriptor;
- physical interrupt delivery;
- OpenIndiana HID client enumeration;
- native STREAMS/VUID events;
- относительное движение Xorg курсора;
- физическую работу левого/правого click на OpenIndiana.

21/21 PASS — это host portable validation, не готовность драйвера.

---

## 14. Исследованный illumos framework и upstream candidates

### 14.1. I2C controller provider API

В pinned illumos-gate `098e95820891f8a83fae679daece7fcf58b7b3a4` подтверждены исходники:
- `usr/src/uts/common/sys/i2c/controller.h`;
- `usr/src/uts/common/sys/i2c/client.h`;
- `usr/src/uts/common/sys/i2c/i2c.h`;
- `usr/src/uts/common/io/i2c/nexus/i2cnex.c`;
- `i2cnex_ctrl.c`;
- `i2cnex_device.c`;
- `i2cnex_client.c`;
- `usr/src/uts/intel/Makefile.intel`.

Важное уточнение по пути: ранее предполагавшийся `usr/src/uts/common/io/i2c/i2cnex.c` на pinned ref не существовал. Правильная реализация расположена в `usr/src/uts/common/io/i2c/nexus/`.

Provider API включает:
- `I2C_CTRL_PROVIDER_V0`;
- `i2c_ctrl_ops_t`;
- `i2c_ctrl_register_t`;
- `i2c_ctrl_register_alloc/free`;
- `i2c_ctrl_register/unregister`;
- `i2c_ctrl_io_success/error` и timeout helpers.

Для `I2C_CTRL_TYPE_I2C` существенны callbacks:
- `i2c_port_name_f`;
- `i2c_prop_info_f`;
- `i2c_prop_get_f`;
- `i2c_io_i2c_f`.

SMBus callbacks/translation не заменяют native I2C request. Провайдер обязан корректно реализовать native I2C operation.

### 14.2. I2C client API

Есть:
- `i2c_client_init/destroy`;
- `i2c_client_claim_addr`;
- `i2c_client_addr`;
- `i2c_bus_lock/unlock`;
- `i2c_reg_handle_init/destroy`;
- `i2c_reg_get/put`;
- SMBus client helpers.

`i2c_client_init()` связывает `dev_info_t` и `reg[]` property клиента с зарегистрированным controller/port framework. Но generic register helper не автоматически реализует HID-over-I2C protocol: для него требуется корректная последовательность команд, lengths, report handling и interrupt path.

### 14.3. ACPI resource enumeration blocker

В раннем diagnostic log OpenIndiana ранее фиксировались предупреждения:
`ACPI resource type (0X13) not yet supported`
`ACPI resource type (0X11) not yet supported`

В ACPI resource type mapping:
- `0x13` — I2C SerialBus;
- `0x11` — GPIO.

В pinned `usr/src/uts/intel/io/acpica/acpi_enum.c` соответствующий enumeration switch не содержит обработки этих resource types. Это согласуется с отсутствием firmware-enumerated I2C HID child в OI tree.

Нужен корректный ACPI-to-i2cnex enumeration bridge:
- получить firmware-enumerated TPAD endpoint;
- разобрать его `_CRS` I2C SerialBus descriptor;
- разрешить `ResourceSource` к правильному I2C3 provider/port;
- передать slave address / bus speed / interrupt resources;
- создать I2C client device node под I2C3 port;
- обеспечить attach/detach и address ownership;
- исключить двойную enumeration `TPAD` и `TPD0`.

Не создавать отдельный самодельный I2C mini-nexus внутри LPSS driver. Не размещать child под `pchsmbus0` / PCI `54A3`.

### 14.4. GPIO/interrupt

Исследован generic illumos GPIO provider API, но не подтверждён подходящий interrupt consumer path, полностью закрывающий конкретный TPAD routing. При этом современный TPAD `_CRS` статически возвращает `SBFI` standard Interrupt resource, а не GPIO resource. Для динамического TPD0 режим зависит от `TPDM`.

Нельзя заранее проектировать только GPIO consumer, пока не доказано, что активный TPAD path использует GpioInt. Нужны runtime resource interpretation и exact interrupt routing. ISR не должен блокирующе выполнять I2C transaction; нужен deferred worker.

### 14.5. Input/VUID integration research

Изучались pinned illumos:
- `hidparser.h`;
- `hid_parser_driver.h`;
- `hidparser.c`;
- `usbms.c`;
- `consms.c`;
- `mouse8042.c`.

Выводы:
- illumos HID parser имеет частичную поддержку Report IDs, но не предоставляет нужный полный field-by-field bit offsets + nested collection paths API;
- parser interfaces тесно связаны с HID/USB types; standalone I2C HID client interface не подтверждён;
- `usbms.c` показывает STREAMS/VUID мышиную схему, но привязан к USB HID transport;
- `consms` / mouse stack может служить архитектурным примером, но direct reuse для I2C требует адаптации;
- нативный mouse pointer publisher для I2C-HID остаётся отдельной реализационной задачей.

### 14.6. Upstream code and license guardrails

Кандидаты:

**Linux:**
- `i2c-designware` / `i2c-designware-pci`;
- `i2c-hid` / `i2c-hid-acpi`.

Эти реализации обычно GPL-2.0-or-later. Использовать как technical reference допустимо, но не копировать GPL code в CDDL project без отдельного решения о лицензии.

**OpenBSD:**
- `dwiic`;
- `ihidev`;
- `ims`;
- `imt`.
BSD/ISC-style файлы могут быть пригодны к адаптации, но license нужно проверить для каждого выбранного файла/заголовка, сохранить copyright и license notices. Нельзя считать весь каталог совместимым без проверки.

Полный файл-за-файлом license audit до переноса исходников ещё не завершён.

---

## 15. Предполагаемая архитектура драйвера

Не собирать всё в один C-файл. Разделить на функциональные слои:

### Layer P0 — Intel LPSS / DesignWare I2C PCI controller provider

- bind только к подтверждённому PCI function `8086:54EB`;
- attach/detach lifecycle;
- BAR resources через DDI;
- безопасный DDI mapping;
- controller reset/clock/power — только после отдельного документированного решения;
- DesignWare register map;
- FIFO state machine;
- native I2C transactions;
- START/RESTART/STOP;
- TX/RX accounting;
- NACK/arbitration/bus errors/timeout/recovery;
- bounded polling или interrupt + deferred worker;
- register provider via `i2c_ctrl_register()`;
- resource ownership, rollback and detach.

Первый маленький кусок реализации — не весь provider сразу, а PCI attach + BAR mapping + approved read-only register snapshot, затем сборка. Контроллерные writes и реальные транзакции — позже после review.

### Layer P1 — ACPI I2C endpoint enumeration

- активный Linux reference endpoint: `TPAD`;
- static AML HID/CID/address/speed known;
- корректное чтение/предоставление `_CRS`;
- ResourceSource resolution к I2C3;
- I2C port/client enumeration;
- interrupt resources;
- duplicate endpoint guard vs `TPD0`.

### Layer P2 — HID-over-I2C transport/client

- сначала прочитать реальный I2C HID Descriptor block;
- проверить его register offsets/lengths/max payloads;
- корректная SET_POWER/RESET procedure;
- чтение report descriptor с физического устройства (сравнить с golden fixture);
- Input Report delivery / interrupt path;
- HID report length/ID validation;
- no arbitrary Feature requests.

### Layer P3 — HID parser and contact selection

- использовать bounded `tp_hid_layout` + `tp_hid_field`;
- добавить actual descriptor 686-byte fixture;
- parse Report ID 1 report (30 bytes total);
- выбрать primary finger/contact;
- сохранить Contact ID / synthetic contact generation token;
- первый contact устанавливает baseline;
- lift/reset baseline;
- смена ID без jump;
- malformed/truncated packets reject fail-closed.

### Layer P4 — Relative pointer core + native input publisher

- существующий `tp_pointer_core`;
- publish relative X/Y only;
- left and right button down/up;
- no absolute screen coordinates;
- использовать нативный illumos STREAMS/VUID mouse path после доказанного source/API design;
- correct teardown and no stuck button on error/detach.

---

## 16. Что точно знаем / что пока под вопросом

### 16.1. Подтверждено фактическими архивами и/или GitHub

1. Устройство — CHUWI MiniBook X N150.
2. Целевая ОС — OpenIndiana Hipster 2026.10.
3. Физическое ядро — `illumos-c893fd03ad`.
4. PCI function `8086:54EB` существует на `00:15.3`.
5. В OpenIndiana device tree эта function связана с ACPI `\\_SB.PC00.I2C3`.
6. В OpenIndiana `8086:54EB` не имеет driver binding.
7. OI `pchsmbus0` / `i2cnex` относится к отдельному SMBus `8086:54A3`.
8. Linux runtime на этом ноутбуке действительно использует I2C3 через DesignWare controller.
9. Linux runtime endpoint активен как `TPAD`, `XXXX0000`, `PNP0C50`, status 0x0F.
10. Linux runtime `TPD0` на I2C3 отключён (`status=0`).
11. Linux HID identity — I2C `0911:5288`, version 0100.
12. Реальный 686-byte HID Report Descriptor получен.
13. Реальные 2 744 raw Input Reports получены и manifest/payload parity прошли.
14. Raw Report ID 1 layout известен; Contact Count коррелирует с Confidence bits во всех 2 744 packets.
15. До трёх контактов физически наблюдалось в capture.
16. Button Usage 1 зарегистрирован, соответствует левому click path.
17. Linux input layer объявляет event4 relative mouse-compatible interface с REL_X/REL_Y и BTN_LEFT/BTN_RIGHT capabilities.
18. Linux event5 объявляет multitouch/absolute interface и `INPUT_PROP_BUTTONPAD`.
19. `BTN_LEFT` transitions реально записаны; `BTN_RIGHT` transition в приложенной записи не записан.
20. ACPI output успешно собран: 35 `.dat`, 14 `.dsl`, final collector PASS.
21. На удалённой `touchpad-standalone` текущий HEAD `0f4691717141228b6ab4acac279d2377edbf2994` проверен 3 Dec 2026.
22. Portable host components в local review package прошли 21/21 commands.
23. Local implementation patch проходит `patch --dry-run` против exact baseline source bundle.

### 16.2. Сильные выводы (но контекст всегда указывать)

1. `8086:54EB` — требуемый I2C3 LPSS/DesignWare controller: подтверждено ACPI/PCI сопоставлением и Linux runtime driver path.
2. В Linux текущей конфигурации выбран endpoint `TPAD`, а не TPD0.
3. HID-over-I2C — фактический транспорт тачпада в Linux.
4. TPAD ACPI статически настроен на 0x2C и 400 kHz; Linux runtime physical path согласуется с I2C3.
5. Device is buttonpad/clickpad-style; один hardware click bit может быть преобразован в left/right на уровне software by click location/zone.
6. Report ID1 достаточно для чтения finger contact positions and button usage 1; Report ID2 может быть mouse-compatible relative path, но его активность в этой записи не наблюдалась.
7. Для MVP можно реализовать relative pointer from surface X/Y; не обязательно ждать Report ID 2.

### 16.3. Неизвестно / требует дальнейшего доказательства

**OpenIndiana controller:**
- почему OI не отображает LPSS controller attached;
- корректное состояние BAR mapping в driver attach;
- реальные Component Type / Version / Parameter values на физическом OI;
- clocks, reset, power state;
- корректная и безопасная init sequence;
- TX/RX FIFO capabilities;
- реальная I2C transaction success;
- I2C IRQ delivery.

**ACPI-to-I2C enumeration:**
- active endpoint runtime OI status;
- decoded OI `_CRS` / serial bus resource;
- exact ResourceSource → i2cnex port mapping;
- OpenIndiana interrupt/GSI mapping;
- whether GPIO path is needed in current firmware mode;
- endpoint device-node creation and lifecycle.

**HID-over-I2C:**
- 30-byte HID-over-I2C Descriptor register block;
- register addresses and max input/output lengths;
- SET_POWER/RESET behavior on physical endpoint;
- physical Report ID2 activity;
- actual HID input path from OI;
- interrupt delivery/worker behavior.

**Buttons:**
- exact physical right click interpretation;
- clickpad right-zone behavior;
- how Linux would emit `BTN_RIGHT` for the user’s actual physical gesture;
- whether Report ID2 is required or click location + Usage1 is sufficient;
- button release behavior after errors or device loss.

**Input integration:**
- final native STREAMS/VUID path and API for I2C HID;
- exact mapping to Xorg cursor under OI;
- whether VUID stream can be registered as native mouse device without USB-specific coupling.

**Compatibility/build:**
- OpenIndiana guest kernel build for the actual module;
- ABI/API compatibility with installed `illumos-c893fd03ad`;
- module load/attach and physical runtime test (not yet permitted).

---

## 17. Следующие приоритеты

### P0 — Вернуть исполнителя в реальное состояние разработки

Попросить Implementation Agent первым действием сообщить:
- фактическую локальную branch;
- local HEAD;
- `git status`;
- diff/изменённые файлы;
- что изменено локально после зависшей сессии;
- есть ли локальный output/patch/source bundle;
- были ли реальные CI runs (ID, status, logs);
- что он делал после последнего сообщения и текущий blocker.

Нельзя принимать «продолжаю исследование» как ответ. Не нужно снова просить его делать общий ACPI/Linux inventory: материалы уже приложены.

### P1 — Интегрировать/проверить уже готовый portable code после review

- проверить текущую ветку и clean/dirty status;
- применить локальный implementation patch на временной локальной копии exact baseline;
- сравнить diff по каждому из 10 файлов;
- добавить настоящий `touchpad-report-descriptor-0911-5288.bin` в `touchpad-tools/hid-layout/fixtures/`;
- написать fixture test для exact report keys, ID1/ID2 lengths, finger offsets, X/Y bounds, Contact ID, Contact Count, Button page/field offsets, relative X/Y, truncated descriptor;
- прогнать существующие regression tests и negative controls повторно.

Никакой remote commit/push до review Team Lead.

### P2 — Начать настоящий kernel PCI module Stage 1

Сделать небольшой driver slice для `8086:54EB`:
- корректный PCI binding;
- attach/detach;
- BAR size/type через DDI resources;
- `ddi_regs_map_setup()` с правильным access attributes;
- безопасное чтение только утверждённых DW identification/status registers;
- kstat/log snapshot при необходимости;
- полный rollback в случае каждой attach failure;
- detach cleanup в обратном порядке;
- no MMIO writes, no reset/power/clock changes, no I2C transactions.

Представить Team Lead точный register table (offset/width/read value/interpretation), код и diff.

### P3 — Один согласованный OpenIndiana guest build

Только после локальных deterministic checks и review:
- один build workflow run, без параллельных длинных CI;
- сохранить Run ID, run number, workflow, commit SHA;
- сохранить guest build logs, compiler output, exit code, artifact;
- доказать, что собирался `intel_lpss_i2c`, а не только unrelated kernel targets;
- не считать сборку физическим attach.

### P4 — После приёмки Stage 1: native provider

Разработать DW provider поверх pinned I2C framework, сначала model/fake-register tests. Только после этого обсуждать реальную controller initialization и I2C transfer; никакой произвольной транзакции на физическом устройстве до согласования.

### P5 — ACPI bridge → HID-over-I2C → VUID

Только после provider:
- firmware endpoint/client enumeration;
- прочитать physical I2C HID Descriptor;
- проверять report descriptor с реального устройства против 686-byte fixture;
- parse ID1;
- relative pointer core;
- native VUID mouse publisher;
- отдельно закрыть clickpad/right-click mechanism;
- физическая проверка на реальной OpenIndiana.

---

## 18. Первый следующий приказ Implementation Agent (готовый текст)

```text
TEAM LEAD DIRECTIVE — RESUME FROM VERIFIED CHUWI TOUCHPAD SNAPSHOT

ROLE
You are the Implementation Agent. I am the Team Lead in another ChatGPT chat.
You write code, run agreed tests/builds, and report exact evidence. Do not change architecture or acceptance criteria without approval.
Do not confuse yourself with GitHub Copilot.

PROJECT
Cadiocto/WhateverXe-MiniBook-X-N150
Working branch: touchpad-standalone
Verified remote HEAD on 2026-12-03:
0f4691717141228b6ab4acac279d2377edbf2994
Pinned illumos-gate:
098e95820891f8a83fae679daece7fcf58b7b3a4
Target OpenIndiana kernel:
illumos-c893fd03ad

FIRST: STATE CHECKPOINT
Before editing, report:
- local branch, HEAD, git status;
- latest 10 commits;
- exact remote HEAD and divergence;
- local changed files / untracked files;
- any existing uncommitted implementation patch;
- any actual CI Run IDs and statuses.
Do not reset, rebase destructively, force-push, or discard any change.

EVIDENCE ALREADY AVAILABLE — DO NOT REPEAT GENERAL DATA COLLECTION
- OpenIndiana ACPI archive: 35 DAT / 14 DSL, collection PASS.
- PCI 8086:54EB at 00:15.3 maps to ACPI _SB.PC00.I2C3; OI driver is not attached.
- Linux runtime selects _SB.PC00.I2C3.TPAD, HID XXXX0000/CID PNP0C50, child i2c-XXXX0000:05, HID 0911:5288.
- TPAD static AML: I2C address 0x2C, speed 400 kHz; active in Linux. TPD0 is disabled in Linux runtime.
- Real 686-byte HID Report Descriptor SHA256:
f10d3395fce4e4b7ee3718623f52df1ff7176634f5f918ff5abfd7c55172f599
- 2,744 real raw ID=1 Input Reports, each 30 bytes total, binary/TSV parity PASS.
- Input Report ID 1: 29-byte payload; five 40-bit finger blocks; X/Y 16-bit; Contact ID 4-bit; Contact Count bit offset 200; three button bits start at 208; scan time offset 216.
- Input Report ID 2 is descriptor-defined relative mouse report, but was not observed in raw capture.
- Only Button Usage 1 was captured. Right-click is unresolved, not proven impossible. Linux event5 advertises BTN_RIGHT capability but actual recording has no BTN_RIGHT transition; clickpad INPUT_PROP_BUTTONPAD is present.
- Local portable implementation review patch reported 21/21 host commands PASS. It is not integrated into remote branch and was not committed.

TASK 1 — REVIEW PORTABLE PATCH AND REAL FIXTURE
Review the supplied touchpad-implementation.patch against exact source baseline 0f4691717141228b6ab4acac279d2377edbf2994.
Do not commit/push yet.
Add the real 686-byte Report Descriptor to touchpad-tools/hid-layout/fixtures/ and deterministic tests for exact counts, report IDs/lengths, field offsets, logical ranges, contact identity, button fields, Report ID 2 relative layout and malformed/truncated input.
Preserve all existing tests and negative controls.

TASK 2 — START REAL KERNEL IMPLEMENTATION
Implement a small, isolated PCI driver stage for 8086:54EB:
- proper DDI PCI binding;
- attach/detach and full rollback;
- obtain BAR resources via DDI, verify type and size;
- DDI BAR mapping, no hard-coded physical BAR address;
- read-only DesignWare identification/status snapshot only;
- no MMIO writes, no controller enable, no clock/reset/power modifications, no I2C transactions.
Use the pinned illumos APIs. Keep code separated from portable parser/planner.

TEST / REPORT
Run deterministic host tests first. Then prepare exactly one agreed OpenIndiana guest build if the local review passes.
Report exact files, unified diff, command lines, exit codes, build logs, module artifact, commit SHA only if a commit is explicitly approved. Do not call host tests a kernel build or compilation physical success.

FORBIDDEN
- Do not change pinned illumos-gate.
- Do not touch Wi-Fi/AX101, ROTFB, Goodix touchscreen or USB mouse code.
- Do not scan I2C addresses.
- Do not perform arbitrary MMIO/EC/I2C writes.
- Do not load experimental module on the physical laptop yet.
- Do not create/push/merge PR or commit without Team Lead review.
- Do not run parallel long CI builds.
- Do not return to a general investigation loop. Start with the actual code and show checkpoint evidence.
```

---

## 19. Критерии приёмки по уровням

Результаты должны разделяться на независимые gates:

1. **Static checks** — lint/source checks, no dangerous writes, DDI lifecycle audit.
2. **Portable deterministic unit tests** — pointer, HID field/layout, I2C planner; negative controls; ASan/UBSan; analyzer.
3. **OpenIndiana guest build** — module compiles under pinned source/build environment; exact logs and artifact.
4. **Module installation/load on compatible test system** — separate approval, kernel identity must match or be explicitly ABI-checked.
5. **Physical OpenIndiana laptop validation** — only after explicit approval and safe test procedure.

Final physical MVP PASS requires:
- internal built-in touchpad appears as input device in OpenIndiana;
- one-finger movement moves system cursor relatively;
- initial contact does not jump;
- surface coordinates are never used as screen coordinates;
- left click down/up works;
- right click down/up works by proven physical/software method;
- no stuck buttons after lift, error, suspend/detach;
- resources/interrupt/deferred workers released on detach;
- no regression in unrelated system devices.

Build PASS is not hardware PASS. Module load PASS is not input PASS. HID packet parser PASS is not cursor PASS.

---

## 20. Безопасность и абсолютные запреты

Не выполнять без отдельного разрешения Team Lead:
- I2C address scan / перебор всех адресов;
- произвольные MMIO writes;
- unknown I2C register writes;
- arbitrary EC writes;
- неподтверждённые controller reset/clock/power sequences;
- запуск произвольных ACPI AML methods;
- изменение BIOS/UEFI/firmware;
- загрузку экспериментального драйвера на физическом ноутбуке;
- изменение массовых PCI aliases/driver bindings;
- создание client nodes на SMBus вместо I2C3.

Не изменять:
- pinned illumos-gate SHA `098e95820891f8a83fae679daece7fcf58b7b3a4`;
- Wi-Fi/AX101 production branch и Wi-Fi driver;
- ROTFB branch/patches;
- Goodix touchscreen implementation;
- внешнюю USB mouse stack;
- unrelated display/graphics code.

Не запускать параллельные 6-hour CI builds. Сначала локальные deterministic checks и согласование одного запуска.

Не commit/push/open PR/merge без review Team Lead.

---

## 21. Состояние Implementation Agent

Из истории переписки: агент зависал около трёх часов без своевременного checkpoint. Тимлид потребовал немедленно прекратить бесконечное исследование и выдать фактический отчёт. В последующих материалах появились portable components и review bundle, но они были предоставлены как отдельный локальный source/patch archive, а не как remote commit.

На момент этого снапшота **нет подтверждённого текущего статуса живой сессии агента**: неизвестно, отвечает ли он, что осталось у него в local workspace и нет ли локальных незакоммиченных изменений. Новый тимлид должен первым действием запросить у него actual state checkpoint, а не запускать новую длинную задачу вслепую.

Не считать карточки задач/сообщения «изучено» доказательством работы. Нужны файлы, diff, SHA, логи и exit codes.

---

## 22. Итоговый статус проекта на 3 декабря 2026

**Где мы продвинулись:** аппаратная идентификация и протокол тачпада в Linux практически перестали быть гипотезой. Получены полные ACPI таблицы, runtime endpoint mapping Linux, фактический HID Report Descriptor и сырые HID reports. Portable pointer/parser/planner foundation подготовлен и host-tested.

**Где мы ещё не продвинулись:** полноценный OpenIndiana PCI/I2C controller kernel driver, firmware I2C client enumeration, HID-over-I2C transport, native VUID mouse publishing и физическое движение курсора на OpenIndiana пока не реализованы/не доказаны.

**Главный блокер сейчас — не нехватка общей диагностики тачпада. Главный блокер — отсутствие рабочего I2C3 controller provider/ACPI I2C child bridge в OpenIndiana.** Поэтому следующая задача — не новая большая диагностика и не ещё один parser, а маленький реально собираемый PCI/DDI driver stage для `8086:54EB`.

**Правый клик остаётся отдельным открытым техническим пунктом.** Сырые HID данные показывают один Button Usage, но устройство buttonpad/clickpad и Linux advertises relative mouse interface с BTN_RIGHT capability. Нужно выяснить реальную схему logical right click; не исключать её заранее и не заявлять готовой без события down/up.

**Команда для получения следующего актуального checkpoint:** `снапшот`. При следующем запросе снапшота необходимо заново проверить remote HEAD, последние commits, фактические изменения агента и CI; данные этого документа не считать неизменными.

---

## 23. Первичные материалы, по которым составлен этот снапшот

- `chuwi-touchpad-openindiana-final5(1).zip` — exact OpenIndiana kernel, PCI device tree, BAR properties, input tree, interrupt observation, OI ACPI tables.
- `chuwi-touchpad-acpi-output-20261202(1).zip` — 35 binary ACPI tables, 14 DSL, DSDT/SSDT evidence and hashes.
- `hj(2)(1).txt` — terminal transcript of ACPI collection, final PASS markers.
- `chuwi-touchpad-linux-final(1).zip` — Linux runtime ACPI status, PCI, I2C topology, HID identity and input devices.
- `chuwi-touchpad-rawhid-run1(1).zip` — original 2,744 raw HID Input Reports.
- `CHUWI-0911-5288-Raw-HID-Analysis(1).zip` — decoder, decoded CSV, real descriptor, integrity report and summary.
- `chuwi-touchpad-only-run1(1).zip` — evtest input events/capabilities for the touchpad-only session.
- `touchpad-implementation-review-20261202(2)(1).zip` — code patch, implementation checkpoint, test logs, summary/results and manifest.
- `ПЕРЕПИСКА С ТИМЛИДОМ ПОЧИТАЙ ПОЛНОСТЬЮ .txt` — decisions, directives, previous checkpoints and the end-of-chat right-click discussion.
- Live GitHub branch API / commit check for `touchpad-standalone`, performed 2026-12-03.

**Этот документ предназначен для передачи новому чату тимлида.** При старте нового чата сначала принять роль Team Lead, прочитать этот snapshot целиком и сохранить цепочку управления. Первый запрос исполнителю — exact local Git checkpoint и текущий статус, затем переход к маленькой PCI/DDI реализации на существующем baseline.