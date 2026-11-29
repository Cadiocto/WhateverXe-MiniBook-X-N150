# RUN153 R5 — инженерный журнал AX101

**Назначение:** append-only история отказов, исправлений и доказательств для validation-цепочки Intel AX101 / OpenIndiana Hipster 2026.10. Новые записи добавляются только в конец. Старые записи не переписываются.

**Рабочая ветка:** ax101-r5-integration-validation  
**Workflow:** wifi-ax101-openindiana.yml  
**Concurrency group:** ax101-run106-exact-october30-openindiana-global (cancel-in-progress=false)  
**Цель:** получить настоящий installable offline driver bundle с .ko, собранным для illumos-c893fd03ad/amd64, и независимо проверить его состав, ABI и контрольные суммы.

## Индекс RUN

| RUN | run_id | commit | attempt | итог | отказавший этап | incident entry | fix entry | следующий RUN |
|---|---:|---|---:|---|---|---|---|---|
| RUN192 | 46194533559 | 46a5679ac8f9a8a8a0f0a14c3ec5b357f23b7d1b | 1 | FAILURE | RUN153_R4_SOURCE_INTEGRATION / target DTrace compile | INC-192 | FIX-001 | RUN193 |
| RUN193 | 46194563371 | 78f700f83b446ac789f6e03097dd6bf0d58692ea | 1 | FAILURE | RUN153_R4_SOURCE_INTEGRATION / target DTrace compile | INC-193 | FIX-001 | RUN194 |
| RUN194 | 46207163770 | 42b429c15452b231bf6ecfcab54add6b2aef1b2a | 1 | FAILURE | RUN153_R4_SOURCE_INTEGRATION / target DTrace compile (fully qualified SDT still rejects args[]) | INC-194 | FIX-002 | RUN195 |

## INC-192 — исходный DTrace отказ

- Время отказа UTC: 2026-11-28T22:33:54Z.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46194533559
- Run: 46194533559, run_number=192, run_attempt=1, branch=ax101-r5-integration-validation, head_sha=46a5679ac8f9a8a8a0f0a14c3ec5b357f23b7d1b.
- Job: build-iwx, ID 141132656425, conclusion=failure. package-recovery ID 141132657156, skipped.
- Steps: 1–5 success; step 6 “Run the single exact October 30 OpenIndiana guest build” failure; steps 7–8 capture/upload evidence success; post-checkout/complete success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46194533559, ID 15283733107, size 3,087,180 bytes, GitHub digest sha256:2ff603cc893df5be8ba49abfe20534b4001d239cf2a1d58386f5239dede53393.
- Проверка artifact: скачан через Actions artifact API; sha256sum совпал с GitHub digest; unzip -tq — PASS.
- Доказательство: guest/ax101-run106-artifacts/failure-summary.txt: stage=RUN153_R4_SOURCE_INTEGRATION, exit_code=1, last_command=dtrace -e -Z -s "$R4/diagnostics/run153-firmware-alive.d" > "$ART/run153-r4-dtrace-compile.log" 2>&1, cwd=/tmp/solnix-wifi, pid=1808.
- Target compiler: guest/ax101-run106-artifacts/run153-r4-dtrace-compile.log: line 11: args[ ] may not be referenced because probe description sdt:::iwx_rx_packet_header matches an unstable set of probes.
- Подтверждённая первопричина: DTrace consumer использовал args[] с wildcard SDT description sdt:::iwx_rx_packet_header; target DTrace отверг нестабильный набор совпавших probes. Это не ошибка C compiler.
- Kernel preflight: target-kernel-identity.txt: OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS.
- Не достигнуты: native C compilation, linking, ELF inspection, .ko, native module load/unload, offline package.
- Сохранённые успешные стадии: source transfer/preparation, patch replay, patch separation negative controls 4/4, canonical integration, static DTrace contract, RX QID exhaustive model 256/256, RX QID negative controls 12/12, guest evidence upload.
- Уточнение: DTRACE_CONTRACT=PASS был только static contract result и не доказывал успешную компиляцию target DTrace.

## INC-193 — повтор того же дефекта после неполного static gate

- Время отказа UTC: 2026-11-28T23:04:52Z; workflow завершился 2026-11-28T23:04:57Z.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46194563371
- Run: 46194563371, run_number=193, run_attempt=1, branch=ax101-r5-integration-validation, head_sha=78f700f83b446ac789f6e03097dd6bf0d58692ea.
- Job: build-iwx, ID 141141277168, conclusion=failure. package-recovery ID 141141278182, skipped.
- Steps: 1–5 success; step 6 “Run the single exact October 30 OpenIndiana guest build” failure; steps 7–8 capture/upload evidence success; post-checkout/complete success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46194563371, ID 15284887136, size 3,087,291 bytes, GitHub digest sha256:955559817aec5f5a344258b4931e19d814de5e1e2eb48855a0300364450c3820.
- Проверка artifact: скачан через Actions artifact API; локальный SHA-256 совпал с GitHub digest; внешний ZIP прошёл unzip -tq; распаковано 154 элементов.
- Доказательство: guest/ax101-run106-artifacts/failure-summary.txt: failure_utc=2026-11-28T23:04:52Z, stage=RUN153_R4_SOURCE_INTEGRATION, exit_code=1, last_command=dtrace -e -Z -s "$R4/diagnostics/run153-firmware-alive.d" > "$ART/run153-r4-dtrace-compile.log" 2>&1, cwd=/tmp/solnix-wifi, pid=797.
- Target compiler: guest/ax101-run106-artifacts/run153-r4-dtrace-compile.log: тот же отказ на line 11 — args[ ] may not be referenced because probe description sdt:::iwx_rx_packet_header matches an unstable set of probes.
- Подтверждённая первопричина: RUN193 не изменила DTrace consumer descriptions. Static checker проверял сигнатуры/arity и наличие событий, но не требовал точного module/function и не отвергал wildcard SDT description. Его два negative controls проверяли только отсутствие source и DTrace script. Это false-negative regression gate, а не новый C compiler failure.
- Guest stage evidence: stage-status.tsv показывает RUN153_R4_SOURCE_INTEGRATION=FAIL; NATIVE_BUILD_PREPARATION, EXACT_NATIVE_GMAKE, NATIVE_COMPILATION, NATIVE_LINKING, ELF_MODULE_INSPECTION и ARTIFACT_PACKAGING остались NOT_RUN.
- Kernel preflight: target-kernel-identity.txt: OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS. Toolchain preflight: /usr/gcc/14/bin/gcc, GCC 14.3.0-oi-4, /usr/bin/ld, GNU Make 4.4.1.
- Последняя команда/exit: failure-summary.txt подтверждает dtrace -e -Z -s ..., exit_code=1. Обёрточный native-build-status.txt отдельно показывает last_command=<none> и last_command_exit_code=0; это не заменяет точные сведения из failure-summary.txt и run153-r4-dtrace-compile.log.
- Actions job log: VM wrapper сообщил run106-native-build.sh FAILED rc=1 и Process completed with exit code 1; это следствие guest DTrace failure.
- Не достигнуты: native C compilation, linking, ELF inspection, .ko, native module load/unload, offline package.
- Сохранённые успешные стадии: source transfer, exact patch replay, patch separation 4/4, canonical integration, generated-C byte identity, RX QID 256/256, RX QID negative controls 12/12, kernel identity preflight, guest evidence upload.
- Сравнение RUN192/RUN193: одинаковая первопричина, одинаковый отказ на step 6 и одинаковый этап RUN153_R4_SOURCE_INTEGRATION. RUN193 добавила builder-preparation gate, но не исправила 15 DTrace consumer descriptions и не усилила static checker.

## FIX-001 — квалификация всех 15 SDT consumers и усиление regression gate

- Время подготовки: 2026-11-29T00:20Z.
- Инциденты: INC-192 и INC-193.
- Первопричина: args[] использовался с wildcard SDT descriptions вида sdt:::<probe>, а static checker не проверял стабильность description.
- Техническое исправление: каждый из 15 DTrace consumers получает полностью заданное описание sdt:iwx:<function>:<probe>:
  - RX packet consumers — function iwx_rx_pkt;
  - notification RX error — iwx_notif_intr;
  - firmware context/ALIVE wait begin/return — iwx_load_firmware.
  args[] и диагностические события сохраняются; DTrace compile gate dtrace -e -Z не удаляется и не ослабляется.
- Новый helper: run106-support/apply-r4-dtrace-stability.py применяет отдельный CI-only overlay только после проверки исходного R4 ZIP SHA/CRC/manifest. Исходный RUN153-R4-OVERLAY.zip.b64 не меняется. После трансформации helper обновляет extracted-tree manifest.json и SHA256SUMS, добавляет ci-dtrace-stability-overlay.txt и проверяет их повторно.
- Усиленный contract test: tests/test-run153-dtrace-contract.py проверяет provider/module/function/name, сверяет каждый probe с соответствующим C function region и DTRACE_PROBE call, сохраняет проверку аргументной arity и добавляет negative control, который заменяет стабильный RX header description на sdt:::iwx_rx_packet_header; такой mutant обязан быть отклонён.
- Интеграция: prepare-builder.sh применяет overlay и запускает усиленный static test до VM transfer; native-build.sh сохраняет overlay record и новые markers; package-run153-r4.py повторно применяет тот же transform при сборке offline bundle, сверяет guest-compiled DTrace script с packaged source, включает журнал и helper; verify-run153-r4-bundle.py независимо проверяет qualified probes, внутренний manifest/SHA256SUMS и journal; workflow запускает syntax/py_compile checks и прикладывает journal в Actions artifact.
- Изменённые/добавленные файлы в этом fix commit:
  - .github/workflows/wifi-ax101-openindiana.yml;
  - run106-support/apply-r4-dtrace-stability.py (новый);
  - run106-support/prepare-builder.sh;
  - run106-support/tests/test_prepare_builder_r4_overlay.py;
  - run106-support/native-build.sh;
  - run106-support/package-run153-r4.py;
  - run106-support/verify-run153-r4-bundle.py;
  - run106-support/RUN153-R5-ENGINEERING-JOURNAL.md.
- Локальные проверки, действительно выполненные при подготовке:
  - python3 -m py_compile run106-support/apply-r4-dtrace-stability.py — PASS;
  - synthetic extracted-overlay positive test — PASS, 15/15 consumers qualified;
  - synthetic wildcard negative control — PASS (mutant rejected);
  - synthetic post-overlay manifest and SHA256SUMS verification — PASS.
- Проверки, ожидающие RUN194: полный test_prepare_builder_r4_overlay.py на authoritative archive; shell syntax/py_compile для всех изменённых workflow/package scripts на runner; реальный OpenIndiana dtrace -e -Z compile. До RUN194 target DTrace compiler status остаётся NOT_RUN.
- Commit SHA: этот journal/code entry входит в один fix commit, который запускает RUN194. GitHub назначает SHA после создания commit object; точное значение совпадёт с head_sha RUN194 и будет зафиксировано по Actions API в следующем append-only checkpoint. Journal-only commit не создаётся.
- Project invariants: AX101 PCI 8086:54F0, subsystem 8086:0244, function 00:14.3, revision 0x370, RF ID 0x10c000, MAC SO/RF HR1, iwx_cfg_so_a0_hr_b0 не меняются; firmware iwx-so-a0-hr-b0-77 / API77 не меняется; Solnix 1cee7021091f3df92b7816ece2902ff59b37f1be, illumos-gate 098e95820891f8a83fae679daece7fcf58b7b3a4, builder 25a7144f849eec4c6c31303b41dfd2593ef59cfd остаются pinned; target kernel illumos-c893fd03ad/amd64 не меняется; production branch не затрагивается; acceptance gates не ослабляются.
- Следующий запуск: только один RUN194 после завершения RUN193, проверки текущего branch HEAD, всех queued/in_progress runs и concurrency group.

## Матрица состояния после RUN193 (до RUN194)

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | PASS | RUN193 artifact target-kernel-identity.txt |
| NATIVE C BUILD | NOT RUN | RUN193 stage-status.tsv: NATIVE_COMPILATION=NOT_RUN |
| LINK / ELF | NOT RUN | RUN193 stage-status.tsv: NATIVE_LINKING и ELF_MODULE_INSPECTION=NOT_RUN |
| .ko | NOT RUN | native compilation/linking не достигнуты; .ko не подтверждён |
| OFFLINE BUNDLE | NOT RUN | RUN193 artifact — guest evidence, не installable binary bundle |
| PHYSICAL PCI / firmware / scan / WPA2 / network | NOT RUN / UNVERIFIED | В этих RUN физический ноутбук не тестировался; исторические hardware logs не заменяют новый физический тест |

---

Конец текущей записи. Все следующие инциденты и исправления добавлять ниже, не редактируя существующие разделы.


## INC-194 — полная квалификация SDT description не разрешает args[] на нестабильном probe

- Время отказа UTC: 2026-11-29T01:09:26Z; workflow завершился 2026-11-29T01:09:34Z.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46207163770
- Run: 46207163770, run_number=194, run_attempt=1, branch=ax101-r5-integration-validation, head_sha=42b429c15452b231bf6ecfcab54add6b2aef1b2a.
- Job: build-iwx, ID 141172393537, conclusion=failure. package-recovery ID 141172395234, skipped.
- Steps: 1–5 success; step 6 “Run the single exact October 30 OpenIndiana guest build” failure; steps 7–8 capture/upload evidence success; post-checkout/complete success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46207163770, ID 15289316006, size 3,093,679 bytes, GitHub digest sha256:b5c5d5a00f35ef2a8c20ebd41783846f88b140b81500983a13f4b36fa7517246.
- Проверка artifact: ZIP скачан через Actions artifact API; локальный SHA-256 совпал с GitHub digest; unzip -t — PASS; внешний архив содержит 157 entries; guest-artifacts.tar.gz успешно перечислен и распакован (141 entries). Файл guest/ax101-run106-artifacts/failure-summary.txt совпадает с копией из вложенного tar.
- Доказательство: guest/ax101-run106-artifacts/failure-summary.txt: failure_utc=2026-11-29T01:09:26Z, stage=RUN153_R4_SOURCE_INTEGRATION, exit_code=1, last_command=dtrace -e -Z -s "$R4/diagnostics/run153-firmware-alive.d" > "$ART/run153-r4-dtrace-compile.log" 2>&1, cwd=/tmp/solnix-wifi, pid=809.
- Target compiler: guest/ax101-run106-artifacts/run153-r4-dtrace-compile.log: line 11: args[ ] may not be referenced because probe description sdt:iwx:iwx_rx_pkt:iwx_rx_packet_header matches an unstable set of probes.
- Точная причина: FIX-001 заменил wildcard sdt:::probe на fully-qualified sdt:iwx:function:probe, но сохранил args[]. Полная квалификация сужает probe description, однако не меняет stability самого illumos SDT probe. Typed args[] translation всё равно запрещена для этого нестабильного probe. RUN194 доказала, что прежняя гипотеза “fully-qualified description делает args[] допустимым” неверна. Это DTrace contract failure, не ошибка C compiler.
- Regression gap: static checker отвергал wildcard description, но не отвергал args[] после квалификации. Его negative controls были только missing source, missing DTrace script и wildcard mutant; отсутствие args[] не проверялось.
- Дополнительное доказательство: guest/ax101-run106-artifacts/command-journal.log содержит вызов dtrace -e -Z -s ... и failure-summary.txt с exit 1. native-build-status.txt/last-command.txt показывают <none> и wrapper last_command_exit_code=0; это не отменяет фактический command/exit из failure-summary.txt.
- Kernel: guest/ax101-run106-artifacts/target-kernel-identity.txt и target-kernel-preflight-before-tools.txt подтверждают OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS. Внешний RUN153-R4-FAILURE-SUMMARY.txt содержит fallback KERNEL_MATCH=NOT_CONFIRMED; приоритет имеет подробный guest identity/preflight, оба подтверждают совпадение.
- Builder/toolchain: guest boot и OpenIndiana environment прошли; GCC 14.3.0-oi-4, /usr/bin/ld, GNU Make 4.4.1 доступны. VM extra script завершился rc=1 из-за DTrace compile failure.
- Не достигнуты: NATIVE_BUILD_PREPARATION, EXACT_NATIVE_GMAKE, NATIVE_COMPILATION, NATIVE_LINKING, ELF_MODULE_INSPECTION, .ko, native modload/modunload, ARTIFACT_PACKAGING.
- Сохранённые PASS: exact source transfer; builder-preparation; workflow step 5 CI diagnostics/replay harness; pinned upstream checkout; patch replay/canonical integration; patch-separation negative controls 4/4; DTrace static contract и старые negative controls 3/3; RX QID exhaustive 256/256 и negative controls 12/12; kernel preflight; guest evidence upload.
- Сравнение с RUN193: тот же failure stage и та же категория DTrace args[] stability. RUN193 compiler видел sdt:::iwx_rx_packet_header; RUN194 видел sdt:iwx:iwx_rx_pkt:iwx_rx_packet_header. Module/function qualification исправила wildcard matching, но не стабильность probe и не устранила args[] restriction.
- Подтверждено: target DTrace compiler не принимает args[] для этого SDT probe. Гипотеза для следующего исправления: заменить args[n] на raw argN, явно привести каждое значение к точному скалярному типу из соответствующего DTRACE_PROBE C signature и снова выполнить dtrace -e -Z на OpenIndiana. До RUN195 это остаётся UNVERIFIED.

## FIX-002 — typed raw argN для нестабильных SDT probes

- Время подготовки: 2026-11-29T01:24Z.
- Инцидент: INC-194.
- Первопричина: args[] — typed translation, запрещённая target DTrace для нестабильных SDT probes независимо от полного module/function/name.
- Техническое исправление: новый helper run106-support/r4_dtrace_raw_args.py разбирает реальные DTRACE_PROBE1..6 вызовы в authoritative source/if_iwx_illumos.RUN153-R4.c, извлекает типы аргументов и разрешает только проверенные scalar integer types. Он заменяет args[n] на явно приведённый raw ((type)argN). Неизвестный/pointer/aggregate type, неверная arity, отсутствующий consumer, wildcard description, непроверенный cast или оставшийся args[] останавливают подготовку.
- Диагностические события и форматируемые поля сохраняются; меняется только способ чтения probe arguments. dtrace -e -Z -s ... остаётся обязательным и выполняется до native C build. Исходный RUN153-R4-OVERLAY.zip.b64 не изменяется; CI-only extracted overlay обновляет собственный manifest и SHA256SUMS.
- Усиление contract test: overlay tests/test-run153-dtrace-contract.py импортирует копию raw-argument helper; требует все 15 qualified consumers, точное соответствие функции и C probe signature, отсутствие args[], правильные typed argN и arity. Negative controls проверяют wildcard description, возврат args[], arg99 вне arity и неправильный cast.
- Новый host-side regression: run106-support/tests/test_r4_dtrace_raw_args.py. Локально выполнено: R4_DTRACE_RAW_ARGS_POSITIVE=PASS; R4_DTRACE_RAW_ARGS_NEGATIVE_CONTROLS=4/4 PASS; python3 -m py_compile r4_dtrace_raw_args.py tests/test_r4_dtrace_raw_args.py — PASS.
- Изменённые файлы в одном fix commit:
  - run106-support/apply-r4-dtrace-stability.py;
  - run106-support/r4_dtrace_raw_args.py (новый);
  - run106-support/tests/test_r4_dtrace_raw_args.py (новый);
  - run106-support/prepare-builder.sh;
  - run106-support/native-build.sh;
  - run106-support/tests/test_prepare_builder_r4_overlay.py;
  - run106-support/package-run153-r4.py;
  - run106-support/verify-run153-r4-bundle.py;
  - .github/workflows/wifi-ax101-openindiana.yml;
  - этот журнал.
- Workflow step 5 теперь запускает raw-argument regression и полный prepare-builder regression; native step повторно проверяет Python/shell syntax. Package builder и independent verifier требуют raw-argument helper, отсутствие args[], contract negative controls и совпадение guest/package DTrace source.
- Проверки, выполненные локально: helper Python compilation — PASS; host synthetic positive — PASS; четыре raw-argument negative controls — PASS. Target OpenIndiana DTrace compile, полный authoritative prepare-builder regression, shell syntax изменённых scripts, native C build и linking ещё не запускались в этой ревизии; их результат будет зафиксирован по RUN195 artifact. Никакого DTrace/native PASS заранее не заявляется.
- Commit message: AX101 RUN195: use typed raw DTrace SDT arguments. Commit SHA определяется Git object после создания; точный SHA будет зафиксирован по head_sha RUN195 в следующей append-only записи.
- Project invariants: AX101 8086:54F0 / subsystem 8086:0244 / PCI 00:14.3 / revision 0x370 / RF 0x10c000 / MAC SO / RF HR1 / iwx_cfg_so_a0_hr_b0 не меняются; firmware iwx-so-a0-hr-b0-77, API77 не меняется; Solnix 1cee7021091f3df92b7816ece2902ff59b37f1be, illumos-gate 098e95820891f8a83fae679daece7fcf58b7b3a4, builder 25a7144f849eec4c6c31303b41dfd2593ef59cfd остаются pinned; target kernel illumos-c893fd03ad/amd64 не меняется; production branch не затрагивается; concurrency group и cancel-in-progress не меняются; acceptance gates не ослабляются.
- Следующий запуск: один RUN195, только после проверки завершённого RUN194, текущего branch HEAD и свободной global concurrency group.

## Матрица состояния после RUN194

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | PASS | RUN194 artifact guest/ax101-run106-artifacts/target-kernel-identity.txt |
| NATIVE C BUILD | NOT RUN | RUN194 stage-status.tsv: NATIVE_COMPILATION=NOT_RUN |
| LINK / ELF | NOT RUN | RUN194 stage-status.tsv: NATIVE_LINKING и ELF_MODULE_INSPECTION=NOT_RUN |
| .ko | NOT RUN | DTrace gate остановил выполнение до native build |
| OFFLINE BUNDLE | NOT RUN | RUN194 artifact — guest evidence, не installable binary bundle |
| PHYSICAL PCI / firmware / scan / WPA2 / network | NOT RUN / UNVERIFIED | RUN194 выполнялся в VM; физический ноутбук не тестировался |

