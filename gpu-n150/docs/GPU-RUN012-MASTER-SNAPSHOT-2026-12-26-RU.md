
# GPU-RUN012 MASTER SNAPSHOT — независимая сверка на 26 декабря 2026

**Сверено:** 2026-12-26 00:51:00 +05:00 (2026-12-25T19:51:00Z)  
**Repository:** Cadiocto/WhateverXe-MiniBook-X-N150  
**Branch:** agent/oi-intel-n150-gpu  
**Target:** OpenIndiana Hipster 2026.10 amd64, Intel N150 / ADL-N, PCI 8086:46D4.  
**Source pins:** illumos-gate c893fd03ad8b8be59f62b9f3a1573835ff5b1b67; illumos-drm f65a9df3079f57a8479cd1d966bcd400e5def710, tree 5b76c9ffaa7515e765dc6e778c56b5c35d144f21.

## 01 — Состояние и ответ «где остановились»

На момент начала сверки удалённая ветка находилась точно на **b659cf561f85ed407162fbe4592a029c61b8e30c**, tree **a57c1cdb0c3e11840825c2e28ea566301bcbc531**. Это последний кодовый commit и последний опубликованный source state. Между ним и контрольным b659cf56 расхождения нет.

Последняя фактически проверенная операция — GitHub Actions host discovery Run **#45**, run 51823981691, attempt 1, source/head b659cf561f85ed407162fbe4592a029c61b8e30c, job 160217200419, SUCCESS. Она последовательно применила production overlay 0010 и candidate 0011 к закреплённому DRM source, экспортировала новые A0/A1 деревья, выполнила обратное применение и записала **DISCOVERY_ONLY**. Это не strict INPUTS_ONLY и не native build.

**Первый незакрытый дефект:** candidate 0011 содержит установленную статическим чтением потерю исходного отрицательного errno при успешном cleanup. Дополнительно duplicate claim оставляет MASTER в состоянии CLAIMED, но текущий unwind может освободить ресурсы до позднего quarantine gate. Отдельно не доказана достаточность GT/GSC quiesce перед снятием MASTER: helper 0011 стоит до i915_gem_suspend_late()/intel_gt_suspend_late(), хотя прежний критерий требовал подтвердить позднюю остановку до снятия Bus Master.

**Первое следующее действие после этой передачи:** исправить семантику первичной ошибки и cleanup status, затем написать fault-injection тесты, реально проходящие через соответствующие production probe/unwind functions. До этого не переустанавливать pins, не запускать новую qualification и не разрешать аппаратный attach.

### Фактическая рабочая среда

- Удалённая GitHub branch/ref и её история доступны; последний HEAD и tree перечитаны через API непосредственно перед публикацией документации.
- Полный локальный git checkout, .git, git status, локальная ветка и незакоммиченные правки отсутствовали в доступной мне runtime-среде. Поэтому чистота чужого worktree неизвестна; «чисто» не утверждается.
- Активные процессы, внешние coding-agent сессии и состояние их локальных worktree не видны. Наличие или отсутствие параллельного агента — **UNKNOWN**. Ни смену агента, ни параллельную разработку я не объявляю.
- В текущей задаче доступен user-supplied master snapshot ZIP и его выборочная Git/proof-выборка. Она не является полным checkout и не доказывает отсутствие дополнительных локальных файлов у другого исполнителя.
- В предыдущем контексте обсуждались попытки собрать дополнительные patch blobs, однако они не стали частью Git ref. На branch после b659 нет нового commit. Их содержимое как полный WIP patch нельзя надёжно восстановить из reachable branch; оно не объявляется отдельной unpublished реализацией. Точный candidate 0011, который может быть проверен, — опубликованный файл из b659 и совпадающий с приложенным proof пакетом.

## 02 — История после последнего журналирования

Оба журнала состояния ранее заканчивались Run #43 и содержали следующий шаг как «добавить реальное ownership в lkpi_pdev». Эта формулировка теперь устарела: source overlay 0011 и его тестовый harness были опубликованы позднее, но журналы не синхронизировали эту работу.

| UTC | Commit / операция | Реальный результат |
|---|---|---|
| 2026-12-25 09:55:42 | bc06193a63c84b99192ad590b92dbef335f11bfc | Последний commit, который обновил оба журнала по Run #43. |
| 2026-12-25 17:38:11 | d1f6a847ab034b9a63b8a093061eef8568bb8b2a | Добавлены candidate patch 0011, test_lkpi_busmaster_integration_patch.py, runner и изменения CI staging/контрактов. Сам commit не доказывает apply/build. |
| Run #44, 17:38:16Z | 51823159695, head d1f6a847..., job 160214581665 | FAILURE на шаге 5: git apply --check для 0011, private.d/pci.txt:6, exit 1. Шаг 6 был skipped. Артефакта нет. Этот FAIL остаётся в истории. |
| 2026-12-25 17:44:58 | b659cf561f85ed407162fbe4592a029c61b8e30c | Исправлен фрагмент patch 0011 для private.d/pci.txt, обновлены stage-pair / A0/A1 discovery pins. |
| Run #45, 17:45:04Z | 51823981691, head b659cf56..., job 160217200419 | SUCCESS, stage = DISCOVERY_ONLY. Patch series применена и обращена в пределах host source replay; generated A0/A1 trees and manifests recorded; Bus Master production-source test harness passed. |

Commit e2c5c065c8828f0f0649bd0c77c6bdc3507a8e68 и следующий d4bca0d7234a562cd287ab21b5f9610ba04b850b присутствуют в истории ветки. Первый зафиксировал STOP и FMA/teardown review; второй добавил owner stop/source audit report. Они не потеряны. Далее be623b4f... и 0054a8f... содержали RESUME и WIP journal mirrors; эти commits — исторические журнальные записи, не доказательство незакоммиченной рабочей копии. Ветка продолжает ту же работу, handoff тогда не был выполнен.

## 03 — P0 review candidate 0011

### Идентичность candidate

Path: gpu-n150/patches/0011-linuxkpi-pci-busmaster-owner-teardown.patch  
Git blob: f7d36071d3e3b00fdae808e961927935171fd9e2  
SHA-256: fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133  
Размер: 21,316 bytes.

Патч изменяет пять upstream paths:
1. usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c
2. usr/src/uts/common/io/linuxkpi/include/linux/pci.h
3. usr/src/contrib/linux/drivers/gpu/drm/i915/i915_driver.c
4. usr/src/contrib/linux/drivers/gpu/drm/i915/display/intel_vga.c
5. usr/src/uts/common/io/linuxkpi/private.d/pci.txt

Изменения в private.d/pci.txt добавляют зависимости mod_hold_dev_by_devi и mod_rele_dev_by_devi. Точный pinned illumos-gate sys/modctl.h действительно объявляет:
- строка 610: extern struct dev_ops *mod_hold_dev_by_devi(dev_info_t *);
- строка 611: extern void mod_rele_dev_by_devi(dev_info_t *);
Следовательно, ранее высказанное в переписке сомнение «такого API нет» было ошибочным. Символы существуют в закреплённом Gate header. Это не доказывает native linker resolution текущего модуля; новой native сборки с 0011 не было.

Patch 0011 добавляет per-lkpi_pdev состояния UNCLAIMED, CLAIM_IN_PROGRESS, CLAIMED, RELEASE_PENDING, QUARANTINED; mutex сериализации PCI_COMMAND; checked claim/release/readback; отказ generic public writes в PCI_COMMAND кроме ограниченного VGA I/O decode API; привязку module hold; quarantine gate перед devres/BAR/config/wrapper cleanup; i915 claim и GT/GSC quiesce.

### P0-A — потеря ошибки инициализации

**Вердикт: CONFIRMED STATIC DEFECT; не аппаратное наблюдение.** Отчёт эксперта подтверждён просмотром exact patched i915_driver.c SHA-256 a4a4d94ee541ae587f2ed688b527fd6e10dab821f13a553046609a30ccf54e74.

1. В i915_driver_hw_probe(), приблизительно строки 629–639, ошибка i915_pcode_init() или intel_dram_detect() сохраняется в ret и ведёт в err_opregion. Там, строки 649–655, ret = i915n_release_busmaster(dev_priv). Если cleanup возвращает 0 (в том числе если claim не был активен и helper идемпотентно возвращает 0), исходный отрицательный errno теряется. Дальше cleanup продолжает выполнение и функция возвращает ret около строки 664, то есть 0. Инициализация, которая должна была завершиться ошибкой, может выглядеть успешной.
2. В i915_driver_probe(), out_cleanup_gem, примерно строки 1026–1037, cleanup сначала присваивает ret = i915n_release_busmaster(i915). При нуле выполняются i915_gem_suspend(), i915_gem_driver_remove(), i915_gem_driver_release(). Затем в out_cleanup_hw, около строк 1054–1056, ret = i915_driver_hw_remove(i915) перезаписывает первоначальную ошибку. Успешный teardown может привести к возврату 0 в конце probe. Это затрагивает ошибку intel_display_driver_probe() около строки 1010 и i915_driver_register() около 1014, а также ошибки, приходящие в общий cleanup.
3. При ошибке release код возвращает cleanup errno и/или выключает do_release, сохраняя quarantine. Но исходная причина ошибки при этом не представлена отдельно. Система не различает первичный отказ и отказ уборки.
4. i915_pci_probe() в i915_pci.c около строк 998–1000 возвращает любой ненулевой результат i915_driver_probe(). В patched lkpi_pci_attach() отрицательный ret считается отказом, ноль — успехом, а положительное значение только логируется и трактуется как DDI_SUCCESS (строки около 1711–1725). Положительное errno/ошибочный код поэтому также может пройти как attach success. Linux probe-контракт должен быть строго 0 success / negative error; положительное значение следует отклонять и нормализовать.
5. Есть дополнительный статический риск: duplicate lkpi_pci_busmaster_claim() при state CLAIMED возвращает -EALREADY, но не переводит state в quarantine. В i915_driver_hw_probe() этот результат не считается уже-owned состоянием и может попасть в err_mem_regions, освобождая память/GGTT до позднего lkpi_pci_attach() quarantine gate. Для обычного одного вызова путь маловероятен, но контракт duplicate claim уже поддержан тестами и должен быть fail-closed.

Headless и display: общие i915_driver_hw_probe(), i915_driver_probe(), i915_pci_probe() и LKPI attach применяются к обеим компоновкам. Display-only ветви включают VGA decode и headless framebuffer условные секции; обе headless/display i915 translation-unit выборки входят в Run #45 A0/A1 manifests, но этот запуск не компилировал их нативно. Возвратный дефект находится в общих участках и не ограничивается display mode.

**Минимальный план исправления (код сейчас не меняется):**
- Сохранить primary_error неизменным с первого отказа; завести отдельные cleanup_error и/или release_error.
- Cleanup success не должен переписывать исходный errno. Cleanup failure не должен скрываться; при непроверенном MASTER остановить teardown и зафиксировать quarantine.
- Duplicate claim должен быть либо явно распознан вызывающим кодом как already-owned с запретом освобождения, либо сразу делать state terminal/quarantined; нельзя продолжать обычный unwind.
- lkpi_pci_attach должен принимать строго нулевой probe result как успех, отрицательный как ошибку, а положительный трактовать как protocol violation/ошибку.
- Regression должна fault-inject i915_pcode_init() и intel_dram_detect() после предшествующего claim, сделать Bus Master release успешным, и убедиться, что i915_driver_hw_probe() возвращает исходный отрицательный код. Второй тест — отказ intel_display_driver_probe()/intel_irq_install() после GEM, cleanup success сохраняет первичный errno. Третий — release error / FMA failure прекращает unsafe free и удерживает quarantine. Четвёртый — positive probe return должен отвергаться в LKPI.

### P0-B — порядок остановки GPU перед снятием MASTER

**Вердикт: открытый safety вопрос; прежний критерий не доказан и формально не заменён.**

Helper i915n_quiesce_gt_for_busmaster() выполняет для каждого GT:
1. intel_gsc_uc_flush_work(&gt->uc.gsc) — flush GSC worker; функция void.
2. intel_gt_set_wedged(gt) — запрещает новые submissions и переводит GT в wedged path; функция void. Внутренние reset/retire действия не дают helper-у проверяемого aggregate error result.
3. intel_gt_wait_for_idle(gt, I915_GEM_IDLE_TIMEOUT) — возвращает int, и timeout/error передаётся наружу. При неуспехе helper просит release с quiesced=false, что должно переводить owner state в quarantine.

Эти операции не равны полной поздней остановке и освобождению GT. В normal remove последовательность candidate:
- i915_driver_unregister(), синхронизация RCU;
- i915_gem_suspend();
- GVT/display/IRQ/HPD cleanup;
- i915n_release_busmaster();
- после этого i915_gem_driver_remove().

Pinned i915_gem_driver_remove() вызывает i915_gem_suspend_late(); она вызывает intel_gt_suspend_late() в gem/i915_gem_pm.c, а тот выполняет late suspend/wait-for-suspend и UC suspend. Следовательно, candidate release расположен раньше этого позднего этапа. Error path out_cleanup_gem ещё более ранний: он вызывает release до i915_gem_suspend() и i915_gem_driver_remove().

Ранее записанный критерий RETRY-16: снять MASTER после полного GT/GEM quiescence, включая поздний suspend, но до освобождения DMA-capable backing/engine resources. В branch history нет утверждённого Project Owner решения, отменяющего этот критерий. Ни flush GSC + wedge + wait_idle, ни simple reorder не доказаны эквивалентными ему.

Разделение путей:
- **Частично инициализированный GT:** helper обходит только созданные GT, но завершённость UC/GSC init, reset lifecycle и lifetime всех DMA-capable structures до release не подтверждена тестом.
- **Штатный remove:** до release есть unregister и ранний GEM suspend, однако intel_gt_suspend_late ещё впереди — расхождение с прежним критерием.
- **Ошибка после GEM init:** out_cleanup_gem снимает MASTER до i915_gem_suspend; этот путь наиболее явно требует исправления.
- **Timeout:** helper не продолжает нормальный release, вызывает release без quiesced proof, должен установить quarantine. Проверен extracted-function harness, не реальная GT.
- **FMA/readback failure:** state machine переводит в quarantine и запрещает повторный config access; реальное DDI fault lifecycle/native runtime не проверялись.

### Quarantine / ownership: что показано и что нет

По тексту production overlay:
- Foreign wrappers отклоняются до PCI config access.
- Pre-existing MASTER не принимается за собственный и не очищается; claim уходит в quarantine.
- Изменяется только MASTER bit, readback проверяет MASTER и остальные PCI_COMMAND bits.
- Generic public writes в PCI_COMMAND запрещаются; VGA выделен в отдельный serialized API, меняющий только PCI_COMMAND_IO и проверяющий сохранность MASTER.
- lkpi_pci_detach() и lkpi_pci_release() имеют quarantine checks до lkpi_devres_release_all(), BAR unmap, config teardown, FMA fini, wrapper put. В i915 unsafe remove ставит do_release=false, а i915_driver_release() рано возвращается.
- Module hold API и header declaration существуют в exact pinned Gate. Но helper логирует неуспех mod_hold_dev_by_devi() и всё равно оставляет флаг quarantine. В таком случае сохранение devres/config/BAR без гарантированного module text hold не доказано. Это отдельный P0 риск: hold failure должен приводить к гарантированно fail-closed стратегии, а не только к diagnostic log.
- Те, кто наблюдает quarantine по пути attach/detach/release, не доказывают, что all DRM/GEM/GT references, workqueues, DMA contexts и driver text имеют корректный refcount/lifetime. Это требует native integration/runtime tests.
- Double release после UNCLAIMED идемпотентен (возвращает 0); release из QUARANTINED отказывает. pci_clear_master()/generic void wrappers не дают caller-у полноценного error propagation.

## 04 — Qualification и evidence: уровни не смешивать

### Run #43 — строгая host qualification для 0010

- Workflow .github/workflows/oi-n150-stage-pair-discovery.yml
- Run number 43, run id 51766052586, attempt 1, job 160032142998
- Head SHA 2dd089b33b26dc7dfc1f650e458d4f5b0a95ef60
- Conclusion SUCCESS; режим INPUTS_ONLY, без VM/native guest
- FMA checked-config suite 15/15; standalone Bus Master model 19/19; A01 contracts 29/29; CTF flags 5/5; QEMU/KVM host controls 6/6; auxiliary suites recorded in original log
- Artifact 17840838308, 154,658 bytes, SHA-256 f3f1e7524bdf56c880ac5fc3a0ca078be4f100fbe9abd9516b401a0b162cee9c, expires 2027-01-24T09:52:33Z
- Это принят Run #43 для source составов с 0010, не покрывает 0011.

### Run #44 — apply check failure

- Run number 44, id 51823159695, attempt 1, head d1f6a847ab034b9a63b8a093061eef8568bb8b2a, job 160214581665
- Step 5 FAILURE: git apply --check на patch 0011 отказал на usr/src/uts/common/io/linuxkpi/private.d/pci.txt:6, exit code 1. Step 6 skipped. Artifact отсутствует.
- Сохранённый отказ не переписывается результатом следующего run.

### Run #45 — discovery only для 0011

- Run number 45, id 51823981691, attempt 1, head b659cf561f85ed407162fbe4592a029c61b8e30c, job 160217200419
- SUCCESS, но INPUTS.json явно указывает DISCOVERY_ONLY. Был применён порядок 0008 → 0009 → 0010 → 0011 перед A0 export; затем 0001–0007 и A1-inventory.diff для A1. Reverse proof вернул upstream base.
- A0: tree d82c70b5ba53dfaba70f5d5c983448a154b3a554, 1579 путей, manifest SHA-256 6d12b5d31f35332bfad4064905117c5ec7ceea6085182fe94bbda2432d561fe6.
- A1: tree aa97d4fe63b8226402c1a35d44535b156e5b3ab4, 1594 пути, manifest SHA-256 eec0e0a403ceb19eb11c6ad7cdac1afc5286d9f84291a357100b6c2e54760e26.
- Patch 0011 SHA-256 совпадает с текущим файлом: fa1480476cbf7a6635ed14bf82708e16b93acb572adf31caf92e781834ce5133. Stage script SHA-256 a16a387dfbb44c9bc78215d563f73147b6bfb82c80626d9f0fa4c21982a637ea.
- CTF flags validation PASS и host GCC smoke помечен PASS_NON_NATIVE; native compiler not run.
- Bus Master harness: 6 unittest methods passed; внутри compiled C fixture — 21 scenarios / 97 assertions. Эти уровни нельзя суммировать. Harness извлекает отдельные production functions из applied pinned source и компилирует их с deterministic host stubs. Он не запускает полноценный LKPI attach/remove/i915 probe path и не квалифицирует native DDI/runtime.
- Artifact 17863572448, 156,009 bytes, SHA-256 8f04d249a318fc798be4c624ac47ee51c949846c3c5dda0151a1d1a2c640964f, expires 2027-01-24T17:45:30Z.

### RETRY-16 native A0/A1

- Request commit 4b744524663df3d6158b2b886872a5ccf244623b; Run number 16, id 51654331012, attempt 1, job 159667841653, SUCCESS.
- Это OpenIndiana amd64 guest с KVM, последовательные A0/A1 compile/link + independent static acceptance. Headless/display i915 objects: A0 158/292; A1 165/299. В A1 добавлены ADL-N objects; module/ELF/CTF checks passed for that older source set.
- Evidence artifact 17798652918, 7,894,598 bytes, SHA bfbb75e6bf19518ac5f14cd61ad1eeda4f9ec8a60111b899859bbfed608658fc, expires 2027-03-24T19:37:52Z. Outputs artifact 17797773771, 210,952,943 bytes, SHA 918ecae8019ef6df3c482820d8450af2c7954cb3d14d0a48aad550c6decf6ff0, expires same. Supplied proof reports 327 and 2383 internal checksum entries verified.
- RETRY-16 compiled older set with CTF 0008/0009. It does not contain 0010/0011 and cannot prove DDI FMA compatibility, 0011 linker symbols, or current candidate source ABI. runtime_abi=UNVERIFIED; no driver load/probe, no GPU passthrough/hardware.

## 05 — Earlier RUN012 gates / preserved limitations

- **C07:** PASS for complete RUN011, including records11, based on the 23-Dec expert baseline recheck. This is historical RUN011 closure, not RUN012 acceptance.
- **C08:** remains OPEN/BLOCKED for end-to-end RUN012 replay. Derived input identity does not reconstruct the missing original historical owner package/82-patch history.
- **C12:** R12-K02/J02 evidence inputs individually verified (K02 549/549, J02 145/145). Full link12.py CLI remains BLOCKED: recorded attempt fails on missing gpu-n150/evidence/run011/owner.json in the exact closure. Do not equate evidence checks to full CLI PASS.
- **C13 RELRO:** FAIL. The evidence says the tested OpenIndiana linker accepts -z now but emits no PT_GNU_RELRO, and explicitly rejects -z relro. This was a DDX/userland linker experiment, not final module ELF. BIND_NOW does not equal RELRO.
- **C15:** 142 C function prototypes / Rust bindings / no_mangle definitions have name and argument-count correspondence; source-contract matrix has 142 rows. It does not prove exact parameter type, widths/signedness, qualifiers, nullable semantics, callback machine ABI, private Rust layout, relocation coverage, final linked identity or runtime ABI. drm_debug C volatile uint32 vs Rust AtomicU32 access/representation requires further review. ABI review REQUIRED; runtime ABI and private layout UNVERIFIED; object relocation coverage BLOCKED.
- **verify12.py:** it exists at gpu-n150/run012/verify12.py; a stale memory that it was absent is wrong. The full verifier remains BLOCKED because exact expected GPU-RUN011-TEAM-LEAD.zip (390,537,260 bytes, SHA-256 6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024) and its authoritative root history/patch/raw evidence are missing. Historical sub-group regressions do not reconstruct this package.
- **Rust GemCore/Reservation/FFI:** patch 0001 checks reservation owner identity before consuming/refunding a charge. Its source intent is valid and the earlier host source-contract tests passed 9/9; this is not a two-GemCore runtime proof. The native RETRY-16 compilation predates 0010/0011 but includes A1 patches 0001–0007; actual cross-instance runtime accounting, Rust object ABI and live FFI remain unverified.
- **CPU PA width:** remains unknown for the actual target. Source inventory/parser and bounded models do not replace a real platform-derived PA value. Do not infer PA width from BAR/PPGTT/GGTT.
- **PCI provenance:** parser/property/bridge ancestry code exists in the source patches and was included in Run #45 tree discovery; actual target NPE property values, upstream bridge ancestry and full native PCI resource provenance have not been collected on OpenIndiana N150.
- **GGTT:** source structures and offline models exist; actual target aperture size, PTEs, memory map, DMA ownership, pin lifetime and runtime translation are not proven.
- **Framebuffer/display:** offline source/model guards preserve scanout/fb reservation intent, but no real N150 framebuffer, stolen-memory reservation, GGTT scanout, console or display-preservation operation is qualified. Display/KMS remains untested.

## 06 — Permissions, safety boundary and hardware readiness

Current governing instruction for this snapshot limits work to GitHub/source/evidence reading, documentation and journaling only. No CI, re-run, replay, VM, native build, module load/install, PCI config/MMIO, DMA, GPU submission, driver attach/probe or action on the CHUWI was requested or performed.

Published remains **HOLD**. Historical one-shot authorization for RETRY-16 is exhausted and does not authorize a new build or runtime trial. Run #45 was a host workflow push triggered by the earlier code commit; it is not authorization for new runs. Do not alter or weaken VT-d/DMA, DMAR, DRHD/RMRR, PCI ownership, BAR/config handles, GGTT/PPGTT, framebuffer/ROTFB, boot console, backup BEs, Wi-Fi, touchpad or USB.

Before any later hardware qualification the owner will need a separate explicit authorization after:
1. correcting and host-testing P0 return/error propagation;
2. proving the exact quiesce/late-suspend criterion for normal remove and each unwind path;
3. verifying quarantine and module/resource lifetime under injected FMA/readback/hold failures;
4. strict INPUTS_ONLY qualification of the exact newly pinned source bytes;
5. separate native A0/A1 build, ABI/symbol/CTF/package gate;
6. a distinct owner decision for module load, PCI probe/attach and controlled hardware action.

## 07 — STOP / RESUME decisions and rejected shortcuts

- Historical Project Owner STOP and independent audit commits e2c5c065... / d4bca0d7... remain part of history. Later RESUME commits be623b4f... / 0054a8fd... superseded the old transfer intention; no agent handoff occurred in verified history.
- The accepted standalone model (19/19) was not used as a substitute for production integration. The production integration candidate and its extracted-function harness are separate deliverables and separate evidence.
- Run #44 failure was not erased by Run #45. Run #45 discovery did not promote itself to strict PASS.
- A successful cleanup must not zero out the primary error. A simple change to ret is not enough; primary errno and cleanup status must be independent.
- A simple reorder that moves release after all cleanup is not acceptable either: the safety boundary is between confirmed quiescence and the first DMA-capable backing/free. Need function-by-function proof that all GT request/UC/engine activity is stopped, all late-suspend work is complete, and no active DMA path remains before clearing MASTER.
- No change to source, patch, test, workflow, request or control hashes is included in this snapshot. No new qualification was launched.

## 08 — Restore and continue

1. Checkout exactly agent/oi-intel-n150-gpu, verify HEAD/tree from GIT-MANIFEST.json, read both AGENTS files and these state documents. Do not overwrite another agent's uncommitted workspace; inspect actual worktree and process state before editing.
2. Reproduce the two candidate defects in a focused host regression using source-faithful extraction or a minimal compile harness for i915_driver_hw_probe, i915_driver_probe, i915_pci_probe, and lkpi_pci_attach. Inject primary failure + successful cleanup, primary failure + failed release, duplicate claim, positive probe value and hold failure.
3. Only after a failing regression is captured, design the smallest source change: immutable primary error, separately checked cleanup return, fail-closed duplicate ownership and hold failure. Keep the GT suspend ordering issue open until a complete contract is established.
4. Add exact per-path teardown tests: partially initialized GT; normal remove; post-GEM error unwind; timeout; FMA failure. Include evidence that no request, GSC work, engine, DMA mapping or GEM backing can remain active when MASTER is cleared, without releasing resources before that proof.
5. Re-derive A0/A1 tree+manifest pins for exact modified bytes. Run discovery only if explicitly authorized; independently inspect the manifests and reverse proof; restore strict mode, then run strict host INPUTS_ONLY on those same bytes.
6. Obtain separate approval for native OpenIndiana qualification. Only after exact native compile/link, symbol/ABI/CTF/package checks and P0 lifetime evidence may the owner consider module load or hardware.
7. Keep this snapshot's ACTIONS.json, source input manifest and SHA sums alongside all original proof logs. Save expiring host artifacts before 2027-01-24 and native RETRY-16 artifacts before 2027-03-24.

## 09 — Evidence classification

| Claim | Classification |
|---|---|
| branch HEAD/tree, commit parents, file blobs and sizes | GitHub API metadata + read-back |
| Run #43/#44/#45 job identity, step state, artifact size/expiry/digest | GitHub Actions API metadata |
| patch 0011 SHA, candidate source bytes, host test counts, A0/A1 manifests | user-provided evidence snapshot, checksummed ZIP, and independent local reading of included bytes |
| P0-A error overwrite and P0-B ordering mismatch | independent static source/control-flow analysis; not runtime observation |
| module hold function declarations | exact pinned Gate header inspection |
| module hold native link/load/lifetime | NOT QUALIFIED |
| physical N150 PCI/PA/GGTT/framebuffer values | UNKNOWN / NOT MEASURED |
