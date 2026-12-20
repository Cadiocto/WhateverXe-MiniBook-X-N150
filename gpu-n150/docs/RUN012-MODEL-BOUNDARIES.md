# GPU-RUN012 · Границы offline-моделей и фактического исполнения

Дата: 21 декабря 2026 года  
Ветка: `agent/oi-intel-n150-gpu`  
Режим: **OFFLINE ONLY** · **Published HOLD**

Этот документ фиксирует, что именно проверяют текущие offline-модели RUN012, и что нельзя выводить из их PASS. Ни один раздел ниже не подтверждает execution на физическом GPU Intel 8086:46D4.

## 1. GEM lifetime

Исходники:
- `run011/gem11.c` / `run011/upstream/i915_gem_create.c` — ограниченная копия create handler.
- `run012/gem12.c` — адаптер поверх этой копии.
- `run012/scanout12.c` — синтетическая связка GEM batch и scanout model.

Проверяемые контракты:
- ABI layout для конкретного `DRM_IOCTL_I915_GEM_CREATE` request;
- allocation/init/handle/copyout failure paths, copyout-held reference и last-close;
- два моделируемых descriptor handles с generation/serial tickets;
- range/alignment/overflow checks для виртуального view;
- refcount удержание view/job, invalidation acknowledgement, render/idle/cancel/quiesced order;
- scanout front/pending/retained transitions, generation, retirement и возврат состояния.

Явные ограничения:
- `gem12.c` объявляет себя single-threaded adapter.
- File, devmap, queue и process descriptor callbacks моделируются структурами в памяти.
- Нет реального ioctl entry, illumos `devmap`, DDI DMA handle, DMA sync/unbind, IOMMU, GGTT/PPGTT mapping, IRQ, engine submission, fence wait, GPU reset или hardware callback.
- `scanout12.c` явно не содержит register/ioctl/device callback/worker thread. Vblank/render/idle/quiesced являются синтетическими событиями.
- Результат ASan/UBSan относится к host C harness, не к ядру и не к устройству.

**Значение PASS:** локальная модель освобождает выделенные объекты во всех заданных последовательностях и отклоняет stale/foreign tickets. Это не квалификация реального GEM/KMS/PRIME/USERPTR или конкурентного исполнения.

## 2. GETPARAM и SET_PAT

`param12.c` включает выбранные pinned handlers, но объявляет все device fields и callbacks синтетическими. Engine presence, GT, display, reset capabilities, PXP/HuC/GUC и PAT table заданы тестовым fixture. `put_user`/copy_from_user также заглушены в том же процессе.

**Значение PASS:** проверены выбранные handler branches, request layout, user-copy failure order, неизвестные/неподдержанные IDs и boundary conditions. Не подтверждены реальное ядро, ABI активных модулей, доступность engine в реальном GT, PAT programming или page attributes на железе.

## 3. MIPI DSI / VBT / rotation / backlight

`panel12.h` ограничивает вход специально помеченным `$VBT synthetic` и конкретным synthetic BDB revision 256; parser отклоняет неизвестные blocks и не имеет panel host, DCS transport, GPIO, PMIC, I2C/SPI, power domain или backlight I/O. `panel12.c` содержит synthetic route graph, generation/token/readback и обратный порядок ownership. `native_projection12` — compile-only projection: комментарий исходника явно говорит, что ничего не регистрируется в DRM core.

Проверяемый enum cross-check в upstream Linux:
- `intel_vbt_defs.h`: BDB block IDs 40 (LFP options), 43 (LFP backlight), 52 (MIPI config), 53 (MIPI sequence), 58 (generic DTD).
- `intel_dsi_vbt_defs.h`: sequence IDs — 0 END, 1 DEASSERT_RESET, 2 INIT_OTP, 3 DISPLAY_ON, 4 DISPLAY_OFF, 5 ASSERT_RESET, 6 BACKLIGHT_ON, 7 BACKLIGHT_OFF, 8 TEAR_ON, 9 TEAR_OFF, 10 POWER_ON, 11 POWER_OFF. Element IDs include END=0, SEND_PKT=1, DELAY=2, GPIO=3, I2C=4, SPI=5, PMIC=6.
- Synthetic sequence order `{10,1,2,3,6,7,4,5,11}` согласуется с указанными числовыми ID для выбранного fixture, но не доказывает, что это заводская sequence конкретной панели Chuwi.

Upstream cross-checks (использовать как справочные источники, не как доказательство фактического VBT ноутбука):
- https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/i915/display/intel_vbt_defs.h
- https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/i915/display/intel_dsi_vbt_defs.h
- https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/i915/display/intel_dsi_vbt.c

**Значение PASS:** parser/ownership state machine отвергает некорректные synthetic fixtures, а модель геометрии проверяет обе выбранные математические трансформации. Не подтверждены реальный VBT Chuwi, выбранный DSI port/host, panel ID, реальные lane timings, DCS packet payloads, PHY state, clocks, power/reset, PWM source, brightness или hardware rotation.

## 4. Mesa / Xorg / GLX / Present

R12-J02 — реальный результат disposable OpenIndiana amd64 VM, но renderer зафиксирован как `softpipe`, DRI3 отсутствует. MATE/Present/GL_FRONT/XI2 результаты относятся к Xorg в VM и CPU rendering path.

**Значение PASS:** программный renderer, Xorg/GLX/Present userland и тесты ввода в VM выполнили конкретные сценарии J02. Не подтверждаются Iris, Glamor, GBM, DRI3, Intel command submission, GPU fences, scanout на 46D4, hardware compositing или устройство панели.

## 5. VA-API / iHD

`media12.py` явно не делает `dlopen` чужих бинарников на host. Он сравнивает сохранённые N02 архивы, ELF symbol/load records, RUNPATH/provider identities и присутствие четырёх decoder link units. В результирующем evidence `profiles=UNQUERIED`, `hardware=NOT TESTED`.

**Значение PASS:** статическая ELF/source inventory согласована с исходными архивами. Не подтверждены `vaInitialize`/driver loading на целевом OpenIndiana, profile query, VLD execution, VCS occupancy, surface import, sync/display или playback в player/browser.

## 6. Что требуется для перехода к runtime

До любого будущего отдельного допуска нужны:
1. точные loaded kernel/package/module identity и полный runtime ABI DDI/CTF;
2. реальная дисплейная идентификация (VBT, panel profile, DSI host, PHY, power, PWM) без догадок о похожей модели;
3. real kernel GEM/DRM/KMS lifetime и DMA mapping/fence/IRQ design, совместимый с illumos и текущими запретами;
4. исполняемый без вмешательства в штатную BE независимый rollback plan;
5. сохранение всех 21 функций до/с GPU/после возврата — физические колонки остаются NOT TESTED;
6. отдельное разрешение на hardware phase. До него любые device claims остаются BLOCKED/NOT TESTED.

