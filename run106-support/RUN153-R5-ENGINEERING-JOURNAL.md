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
| RUN195 | 46212130554 | 111cf28f8396b32c293b47cb5eb3b1172cb11473 | 1 | FAILURE | SCANFIX_HOST_REGRESSION / stale literal RX QID assertions | INC-195 | FIX-003 | RUN196 |
| RUN196 | 46217363218 | 95d2eff5c1a2028976cc2eb8d6d968d3da32cacb | 1 | FAILURE | SCANFIX_HOST_REGRESSION / incomplete R4 RX QID adaptation | INC-196 | FIX-004 | RUN197 |
| RUN197 | 46223219701 | f81cf31b20fd0f9abc11a8b1961df3d870983d56 | 1 | FAILURE | HOST_OFFLINE_BUNDLE_PACKAGING / Git blob SHA1 compared as SHA256 | INC-197 | FIX-005 | RUN198 |
| RUN198 | 46227107204 | fc44790af875d0afb25442b039c0e06b7cd116db | 1 | FAILURE | HOST_OFFLINE_BUNDLE_PACKAGING / DTrace probe prefix substring false positive | INC-198 | FIX-006 | RUN199 |
| RUN199 | 46233644056 | 81b5c4116e4b949e57a4199ee97ef795f0e59903 | 1 | FAILURE | HOST_REGRESSION / DTrace probe map not exported at module scope | INC-199 | FIX-007 | RUN200 |
| RUN200 | 46233770525 | 424620d0ae730a44391add0d691f4f0ea82f1f05 | 1 | FAILURE | HOST_REGRESSION / parser rejected literal `s` in probe token | INC-200 | FIX-008 | RUN201 |
| RUN201 | 46239851041 | b9f0d9b6e132014ca09b46370fcffa94a4597cce | 1 | FAILURE | HOST_REGRESSION / literal-s fixture used escaped backslash-n | INC-201 | FIX-009 | RUN202 |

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


## INC-195 — legacy scanfix assertions несовместимы с семантикой RUN153 R4

- Время отказа UTC: 2026-11-29T02:11:02Z; workflow завершился 2026-11-29T02:11:08Z.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46212130554
- Run: 46212130554, run_number=195, run_attempt=1, branch=ax101-r5-integration-validation, head_sha=111cf28f8396b32c293b47cb5eb3b1172cb11473.
- Job: build-iwx, ID 141187973318, conclusion=failure. package-recovery ID 141187974840, skipped.
- Steps: 1–5 success; step 6 “Run the single exact October 30 OpenIndiana guest build” failure; steps 7–8 capture/upload evidence success; post-checkout/complete success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46212130554, ID 15290897663, size 3,381,374 bytes, GitHub digest sha256:4dda28d0ba41871dc9388b0346aa63d0300f0b1c9d39dada0d28ffd7396c3211.
- Проверка artifact: ZIP скачан через Actions artifact API; локальный SHA-256 совпал с GitHub digest; unzip -tq — PASS; вложенный guest-artifacts.tar.gz успешно перечислен и распакован.
- Job logs: получены через Actions job logs API; 2,940 строк. Лог подтверждает RUN153_R4_DTRACE_COMPILE=PASS, затем SCANFIX_HOST_REGRESSION, после чего Python regression завершился ошибкой.
- Точный failure evidence: guest/ax101-run106-artifacts/failure-summary.txt: stage=SCANFIX_HOST_REGRESSION, exit_code=1, last_command=tee "$ART/scan-regression-final.log". command-journal.log показывает запуск python3 /tmp/run106-inputs/wifi-ax101/scanfix-implementation/scanfix-implementation/tests/scan-regression.py с tee и pipeline rc=1.
- Точные ошибки в guest/ax101-run106-artifacts/scan-regression-final.log:
  - test_03_unsolicited_qid_bit_is_normalized: AssertionError в check_rx_contract, строка 213, потому что тест требовал буквальную строку qid = raw_qid & ~IWX_RX_QID_UNSOLICITED;.
  - test_04_invalid_qid_never_indexes_txq: ValueError, строка 310, потому что тест искал буквальную строку if (qid >= IWX_NUM_TX_QUEUES).
  - Всего Ran 35 tests: 10/10 legacy negative controls прошли; 23/25 обычных тестов прошли; один FAIL и один ERROR.
- Подтверждённая причина: устаревшие строковые ожидания RUN107 scan-regression не были обновлены под фактическую семантику RUN153 R4. В итоговом R4 source guest/ax101-run106-artifacts/run153-r4-if_iwx_illumos.c функция iwx_rx_pkt() захватывает raw_qid, отдельно извлекает unsolicited, нормализует qid через IWX_RX_QID_QUEUE_MASK, отвергает IWX_RX_QID_RESERVED_MASK, проверяет host queue условием if (!unsolicited && qid >= IWX_NUM_TX_QUEUES) до ring = &sc->txq[qid] и пропускает command completion для unsolicited через if (handled && !unsolicited). Старый тест ожидал более раннюю буквальную форму и не распознавал эквивалентную R4 реализацию.
- Независимая проверка источника: фактический run153-r4-if_iwx_illumos.c из RUN195 artifact прошёл локальный semantic checker assert_r4_qid_contract; это не заменяет повторный полный scan regression в следующем guest.
- Доказательство сохранённой корректности R4 QID: guest/ax101-run106-artifacts/run153-r4-rx-qid-regression.log — exhaustive raw qid byte model 256/256 и negative controls 12/12 PASS; run153-r4-offline-gates.log — negative controls 5/5 PASS.
- DTrace: guest/ax101-run106-artifacts/run153-r4-dtrace-stability-overlay.txt показывает status=PASS, 15 qualified consumers, args_array_references=0, raw argument negative controls 4/4; run153-r4-source-identity.txt содержит RUN153_R4_DTRACE_COMPILE=PASS. Target OpenIndiana DTrace compiler впервые прошёл после FIX-002. Это не native C build.
- Kernel preflight: guest/ax101-run106-artifacts/target-kernel-preflight-before-tools.txt и target-kernel-identity.txt подтверждают OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS. Внешний RUN153-R4-FAILURE-SUMMARY.txt содержит fallback KERNEL_MATCH=NOT_CONFIRMED, но подробные guest identity/preflight и job log подтверждают совпадение.
- Диагностическая оговорка: native-build-status.txt сообщает exit_code=1, last_stage=SCANFIX_HOST_REGRESSION, но last_command=<none> и last_command_exit_code=0; last-command.txt также <none>. Эти два sidecar поля не отражают реальный pipeline failure. Для причины использованы failure-summary.txt, command-journal.log, полный job log и scan-regression-final.log.
- Guest wrapper сообщил VM_EXTRA_SCRIPT ... run106-native-build.sh FAILED rc=1; это отказ host-side source regression внутри OpenIndiana guest, не DTrace, не native C compiler и не artifact transfer.
- Не достигнуты: NATIVE_BUILD_PREPARATION, EXACT_NATIVE_GMAKE, NATIVE_COMPILATION, NATIVE_LINKING, ELF_MODULE_INSPECTION, .ko, native modload/modunload и ARTIFACT_PACKAGING.
- Сохранённые PASS: source transfer и builder preparation; pinned Solnix checkout; patch stack/replay; RUN153 R4 canonical integration; DTrace static contract 6/6 negative controls; raw argument negative controls 4/4; реальная target DTrace compilation; RX QID model 256/256 и negative controls 12/12; offline gates negative controls 5/5; kernel match; guest evidence upload.
- Подтверждённая первопричина — устаревшие literal assertions в regression test. Гипотеза о дефекте production RX QID logic не подтверждена; имеющиеся R4 source и RX QID evidence показывают, что тест не соответствует фактической реализации. Native C compilation не запускалась.

## FIX-003 — R4-aware semantic adapter для recovered scan regression

- Инцидент: INC-195.
- Первопричина: старый recovered RUN107 test требовал конкретные source substrings, тогда как RUN153 R4 законно использует отдельную маску очереди, явную проверку reserved bits и host-only queue bound guard. Исправление не должно менять рабочую RX логику или ослаблять отрицательные контроли.
- Техническое решение: immutable scanfix archive и production C source не переписываются. После распаковки архива CI адаптирует только временную копию scan-regression.py: две устаревшие literal assertions заменяются вызовами semantic contract helper.
- Новый wifi-ax101/ci/scanfix_r4_contract.py проверяет raw qid capture, отдельное извлечение unsolicited bit, одну из двух допустимых форм qid normalization, reserved-bit rejection, host-only TX queue bound, порядок обоих guard checks до sc->txq[qid] и suppression command completion для unsolicited notification.
- Новый wifi-ax101/ci/adapt-scanfix-regression-for-r4.py выполняет ровно две ожидаемые замены, требует единственный main guard, прекращает работу при отсутствующем/дублированном anchor, помещает contract module рядом с extracted test и печатает SHA-256 адаптированного теста и helper.
- Новый wifi-ax101/ci/test_scanfix_r4_regression_adapter.py: 10/10 tests PASS; 6/6 QID negative controls PASS (raw qid, unsolicited flag, reserved bits, host queue guard, guard-before-index ordering, completion suppression); 2/2 adapter negative controls PASS (missing normalization anchor и duplicate guard anchor).
- Локальная проверка: python3 -m py_compile всех трёх новых Python files — PASS; host test — 10/10 PASS; semantic contract на фактическом run153-r4-if_iwx_illumos.c из RUN195 artifact — PASS; shell fragment для новых guest commands прошёл bash -n и sh -n. Полный native-build.sh и workflow syntax gates для новой ревизии будут подтверждены RUN196 до запуска VM.
- Изменения в одном fix commit:
  - .github/workflows/wifi-ax101-openindiana.yml — host-side py_compile и adapter regression gate в step 5; лог сохраняется в wifi-ax101-artifacts/scanfix-r4-adapter-tests-host.log;
  - run106-support/native-build.sh — guest-side py_compile/test, adaptation извлечённого test script, проверка semantic contract, сохранение original/adapted scripts и logs в guest evidence;
  - wifi-ax101/ci/scanfix_r4_contract.py — новый semantic contract helper;
  - wifi-ax101/ci/adapt-scanfix-regression-for-r4.py — новый fail-closed adapter;
  - wifi-ax101/ci/test_scanfix_r4_regression_adapter.py — новый host regression/negative-control suite;
  - этот журнал.
- Ожидаемый guest gate после адаптации остаётся строгим: Ran 35 tests, все 35 PASS, SCANFIX_NEGATIVE_CONTROLS=10/10, затем существующие RUN107 mbuf/DMA regression gates. Ни один тест не удаляется и количество negative controls не уменьшается.
- Target DTrace compiler уже PASS в RUN195 и DTrace script/source не меняются; RUN196 повторно выполнит обязательный dtrace -e -Z до native C build.
- Commit message: AX101 RUN196: align scan regression with R4 RX QID contract. Точный commit SHA будет взят из head_sha единственного RUN196 после создания Git object; SHA заранее не угадывается и не подменяется.
- Project invariants: AX101 PCI 8086:54F0 / subsystem 8086:0244 / PCI 00:14.3 / revision 0x370 / RF 0x10c000 / MAC SO / RF HR1 / iwx_cfg_so_a0_hr_b0 не меняются; firmware iwx-so-a0-hr-b0-77, API77 не меняется; Solnix 1cee7021091f3df92b7816ece2902ff59b37f1be, illumos-gate 098e95820891f8a83fae679daece7fcf58b7b3a4, builder 25a7144f849eec4c6c31303b41dfd2593ef59cfd остаются pinned; target kernel illumos-c893fd03ad/amd64 не меняется; production branch не затрагивается; acceptance gates не ослабляются.
- Concurrency перед подготовкой commit: все repository runs со статусами queued/in_progress/waiting/pending — 0; validation HEAD был 111cf28f8396b32c293b47cb5eb3b1172cb11473; production HEAD 5b3cdf5eea7d4decbdd655c77ab4c57a73f8f2c3. Основной workflow сохраняет global group ax101-run106-exact-october30-openindiana-global, cancel-in-progress=false. Packaging-recovery workflow в репозитории использует ту же group с cancel-in-progress=true, но не запускается этим набором изменённых путей; active/queued runs отсутствовали, файл concurrency не изменялся.
- Следующий запуск: один RUN196, вызванный этим fix commit после успешного compare-and-swap update validation branch.

## Матрица состояния после RUN195

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | PASS | RUN195 artifact guest/ax101-run106-artifacts/target-kernel-preflight-before-tools.txt |
| NATIVE C BUILD | NOT RUN | RUN195 stage-status.tsv: NATIVE_COMPILATION=NOT_RUN |
| LINK / ELF | NOT RUN | RUN195 stage-status.tsv: NATIVE_LINKING и ELF_MODULE_INSPECTION=NOT_RUN |
| .ko | NOT RUN | SCANFIX_HOST_REGRESSION остановил выполнение до native build |
| OFFLINE BUNDLE | NOT RUN | RUN195 artifact содержит source/guest evidence, не installable binary bundle |
| PHYSICAL PCI / firmware / scan / WPA2 / network | NOT RUN / UNVERIFIED | RUN195 VM: RUN153_R4_HARDWARE_VALIDATION=NOT_RUN_IN_BUILD_VM; физический ноутбук не тестировался |


## INC-196 — повторный отказ SCANFIX после FIX-003

- Время отказа UTC: 2026-11-29T03:18:41Z; workflow завершён 2026-11-29T03:18:47Z.
- RUN: 196; run_id=46217363218; run_attempt=1; head_sha=95d2eff5c1a2028976cc2eb8d6d968d3da32cacb; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46217363218
- Job: build-iwx, ID=141204387378, conclusion=failure. package-recovery ID=141204388246, skipped.
- Step outcomes: steps 1–5 success; step 6 “Run the single exact October 30 OpenIndiana guest build” failure; steps 7–8 capture/upload evidence success; post-checkout and complete success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46217363218, ID=15293346971, size=3,398,886 bytes, GitHub digest sha256:27a8dc28ab64466b343ceb7253b583fc9811f3616bcf335137af20dcd110ec1a.
- Artifact verification: downloaded via Actions artifact API; local sha256sum exactly matched GitHub digest; ZIP integrity unzip -tq PASS; 180 ZIP entries. Artifact page: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46217363218/artifacts/15293346971
- Exact failure evidence: guest/ax101-run106-artifacts/failure-summary.txt: failure_utc=2026-11-29T03:18:41Z, stage=SCANFIX_HOST_REGRESSION, exit_code=1. command-journal.log records the failing pipeline: AX101_SOURCE_ROOT=/tmp/solnix-wifi/src/ports/wifi python3 /tmp/run106-inputs/wifi-ax101/scanfix-implementation/scanfix-implementation/tests/scan-regression.py 2>&1 | tee /tmp/ax101-run106-artifacts/scan-regression-final.log; Python regression returned 1.
- Exact diagnostic: guest/ax101-run106-artifacts/scan-regression-final.log: test_03_unsolicited_qid_bit_is_normalized failed in check_rx_contract(), line 214: assert "if (qid >= IWX_NUM_TX_QUEUES)" in rx -> AssertionError. The R4 source uses the guarded predicate if (!unsolicited && qid >= IWX_NUM_TX_QUEUES).
- Adapter evidence: scanfix-r4-adapter-tests-guest.log reported 10/10, QID negative controls 6/6, adapter negative controls 2/2. The adapter had replaced only the normalization assertion and test_04 lookup; it left the second/third legacy RX assertions inside check_rx_contract() and the separate test_03 assertion untouched. The synthetic host fixture did not contain those anchors.
- Additional false-positive gap confirmed while preparing the fix: old NC01 mutated qid = raw_qid & ~IWX_RX_QID_UNSOLICITED, which is absent in the R4 source; old NC10 mutated if (qid >= IWX_NUM_TX_QUEUES), also absent. Both mutants could remain unchanged and still appear to pass because the stale check_rx_contract() assertion failed for unrelated reasons.
- Failure-summary last_command is the tee wrapper; command-journal identifies the Python pipeline. last-command.txt contains <none> and native-build-status.txt reports last_command_exit_code=0 despite the workflow's recorded failure. Treat the detailed Python log and failure-summary as authoritative; record this sidecar inconsistency rather than claiming the sidecar identifies the failing process.
- Preserved PASS: exact candidate transfer; pinned Solnix checkout; RUN87/RUN128 adaptation; patch/generator replay; canonical R4 integration; generated-C identity; RUN153_R4_SOURCE_INTEGRATION; DTrace stability overlay and raw-argument negative control; real OpenIndiana target DTrace compile (RUN153_R4_DTRACE_COMPILE=PASS in run153-r4-source-identity.txt; compiler log is empty on success); offline gates 5/5; RX QID model 256/256 and RX QID negative controls 12/12; 34 of 35 scan regression tests.
- Kernel preflight: target-kernel-identity.txt records OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS.
- Not reached: NATIVE_BUILD_PREPARATION, EXACT_NATIVE_GMAKE, NATIVE_COMPILATION, NATIVE_LINKING, ELF_MODULE_INSPECTION, ARTIFACT_PACKAGING; no .ko was created. This is not a C compiler failure.
- Confirmed root cause: incomplete R4 adaptation anchor set and an under-specified synthetic regression fixture. Hypothesis: none needed. UNVERIFIED: native compile/link, module ABI, .ko, offline bundle, physical hardware tests.

## FIX-004 — complete R4 scan-regression adaptation and exact archive regression

- Исправляемый инцидент: INC-196 (RUN196, run_id=46217363218).
- Первопричина: FIX-003 адаптировал только два legacy-паттерна, тогда как authoritative scan-regression.py содержал ещё RX guard assertions in check_rx_contract(), отдельный test_03 normalization assertion, и два устаревших RX negative-control mutants.
- Изменённые файлы:
  - wifi-ax101/ci/scanfix_r4_contract.py: assert_r4_qid_contract(), qid_guard_offset(), adapt_scan_regression_text().
  - wifi-ax101/ci/test_scanfix_r4_regression_adapter.py: полный legacy fixture, 8 QID negative controls, 6 adapter negative controls, проверка authoritative archive.
  - run106-support/native-build.sh: guest gate и source identity markers обновлены на 17/17, 8/8, 6/6 и ARCHIVE_ADAPTATION=PASS.
  - .github/workflows/wifi-ax101-openindiana.yml: host gate проверяет те же маркеры до VM.
  - run106-support/RUN153-R5-ENGINEERING-JOURNAL.md: эта запись и строка RUN196 в индексе.
- Техническое исправление: адаптер теперь требует ровно по одному точному вхождению полного старого RX assertion block, test_03 normalization assertion, test_04 guard lookup, NC01 normalization mutant и NC10 guard mutant. Полный assertion block заменяется вызовом semantic helper. Helper принимает только R4 mask IWX_RX_QID_QUEUE_MASK, требует raw-qid capture, unsolicited flag, reserved-bit rejection и host queue guard до opcode dispatch и TX-ring indexing; completion suppression сохраняется. NC01 теперь мутирует R4 mask, NC10 — фактический R4 host guard. TX-side legacy assertion остаётся отдельной и неизменной.
- Новый archive regression восстанавливает восемь scanfix-archive-parts/*.b64, проверяет SHA-256 f108bbabc11e37457a4fc4b2a49308ef69f1aba384d933c916582b6267f342c2, находит единственный authoritative tests/scan-regression.py, применяет адаптер и компилирует результат. Host workflow выполняет этот тест до запуска VM; guest повторяет его перед полной 35-test scan regression.
- Локальные результаты: python3 -m py_compile helper/test PASS; test_scanfix_r4_regression_adapter.py 17/17 PASS; QID negative controls 8/8 PASS; adapter negative controls 6/6 PASS; archive adaptation/compile PASS при подаче исходного scan-regression.py, извлечённого из проверенного RUN196 artifact. Локальный Python — 3.13; отдельного Python 3.9 runtime в этой среде нет, но код использует совместимый с 3.9 синтаксис.
- Проверка фактического R4 source из RUN196 artifact: test_03, test_04, NC01 и NC10 выполнены отдельно — 4/4 PASS; adapted test SHA-256 df3bd504aa37573d01e650efb15dc2285a8f8985df634b044f5fac26bc860b95.
- Полная 35-test regression на локальной неполной копии source tree не объявляется PASS: в локальной копии отсутствовала часть уже интегрированных upstream patches. Полные 35 тестов должны пройти в следующем exact OpenIndiana guest run.
- Shell syntax для полного native-build/workflow локально не заявляется PASS; изменены только grep/echo acceptance markers. RUN197 обязан пройти существующие sh -n native-build.sh, извлечение inner script + bash -n, а также host/guest Python gates до VM.
- Target DTrace: RUN196 доказал реальный OpenIndiana DTrace compile PASS; DTrace source не менялся. RUN197 должен повторно выполнить dtrace -e -Z на target guest до native C compilation. Native C compile/link пока NOT_RUN.
- Commit message: AX101 RUN197: complete R4 scan regression adaptation.
- Commit SHA: будет равен head_sha единственного commit, запускающего RUN197; точный SHA фиксируется из Actions API после push в следующей append-only записи. Второй journal-only commit не создаётся.
- Invariants подтверждены неизменными: только ax101-r5-integration-validation; production/main не изменяется; AX101 8086:54F0 / subsystem 8086:0244 / 00:14.3 / revision 0x370 / RF 0x10c000 / SO-HR1 / iwx_cfg_so_a0_hr_b0; firmware iwx-so-a0-hr-b0-77, API77; kernel illumos-c893fd03ad/amd64; pinned Solnix, illumos-gate и OpenIndiana builder; concurrency group ax101-run106-exact-october30-openindiana-global, cancel-in-progress=false.
- Следующий запуск: RUN197, один push-trigger после этого исправления.

## Статусная матрица после RUN196 / перед RUN197

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | PASS | RUN196 guest/ax101-run106-artifacts/target-kernel-identity.txt |
| NATIVE C BUILD | NOT RUN | RUN196 guest/ax101-run106-artifacts/stage-status.tsv: NATIVE_COMPILATION NOT_RUN |
| LINK / ELF | NOT RUN | RUN196 stage-status.tsv: NATIVE_LINKING / ELF_MODULE_INSPECTION NOT_RUN |
| .ko | NOT RUN | RUN196 failure-summary.txt; packaging stage not reached |
| OFFLINE BUNDLE | NOT RUN | RUN196 artifact is diagnostic/source evidence, no installable binary bundle |
| PHYSICAL PCI / firmware / scan / WPA2 / DHCP / DNS / Internet | NOT RUN / UNVERIFIED | RUN153_R4_HARDWARE_VALIDATION=NOT_RUN_IN_BUILD_VM; no new physical laptop log |

## INC-197 — host packager отклонил неизменённые physical scan acceptance files из-за неверного алгоритма hash

- Время UTC: workflow создан 2026-11-29T04:05:11Z, job завершён 2026-11-29T04:38:59Z, workflow завершён 2026-11-29T04:39:00Z.
- RUN: 197; run_id=46223219701; run_attempt=1; commit=f81cf31b20fd0f9abc11a8b1961df3d870983d56; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46223219701
- Job build-iwx: ID=141222367142, conclusion=failure. Job package-recovery: ID=141222368189, conclusion=skipped.
- Outcomes: steps 1–6 success, включая точный OpenIndiana guest build; step 7 “Capture target guest evidence and package RUN153 R4” failure; step 8 upload evidence success; post-checkout и Complete job success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46223219701; ID=15295907295; size=5,232,306 bytes; GitHub digest sha256:a4e1be913e8b65b40f1105ad3b6bfa3d4fd41c342c0a231079125bc769886f84.
- Независимая проверка artifact: скачан через GitHub Actions artifact API; локальный SHA-256 совпал с GitHub digest; unzip -tq PASS; внешний ZIP содержит 246 entries; guest-artifacts.tar.gz распакован без ошибки (231 tar entries, 227 regular files). В artifact сохранена копия журнала до INC-197.
- Точный host failure из job log, step 7: команда python3 "$GITHUB_WORKSPACE/run106-support/package-run153-r4.py" --repo ... --artifacts ... --run-id 46223219701 --commit f81cf31b20fd0f9abc11a8b1961df3d870983d56 --branch ax101-r5-integration-validation --runner-kernel ... --builder-commit 25a7144f849eec4c6c31303b41dfd2593ef59cfd завершилась exit 1.
- Точная диагностика: “RUN153 R4 PACKAGE BLOCKED: preserved physical scan script identity mismatch”.
- Доказательство в repository source: package-run153-r4.py, строки 293–296, сравнивал sha_file(path) с 40-символьными константами 207014beb6b3babecccc2c1546780465e9b28546 и e51c4ed5417edfc8ec95ccbbd1b318caf7ae83f0. sha_file() возвращает SHA-256 (64 hex), а обе ожидаемые величины являются Git blob SHA-1 (40 hex). GitHub Contents API независимо подтвердил эти же blob SHA для wifi-ax101/tests/run128-physical-ax101-validation.sh и wifi-ax101/tests/run128-physical-ax101-scan.d соответственно. Следовательно, сообщение об identity mismatch было ложным отрицанием из-за смешения алгоритмов, а не доказательством изменения физических acceptance scripts.
- Последняя команда и exit code: host step 7, python3 run106-support/package-run153-r4.py ..., exit_code=1. Диагностика находится в Actions job log около 2026-11-29T04:38:56Z. Гостевой failure-summary.txt внутри tar пустой; native-build-status.txt фиксирует guest exit_code=0 и last_stage=ARTIFACT_PACKAGING. Это ожидаемо для host-side packaging failure, но workflow не сохранил отдельный host failure summary; FIX-005 добавляет такой capture.
- Достигнутые guest stages: RUN153_R4_SOURCE_INTEGRATION=PASS; target DTrace dtrace -e -Z compile PASS; scan regression 35/35 PASS; scan negative controls 10/10 PASS; R4 RX QID model 256/256 и negative controls 12/12 PASS; NATIVE_BUILD_PREPARATION=PASS; EXACT_NATIVE_GMAKE=PASS; NATIVE_COMPILATION=PASS (gmake_exit=0); NATIVE_LINKING=PASS; ELF_MODULE_INSPECTION=PASS; guest ARTIFACT_PACKAGING=PASS.
- Native module evidence: guest artifact file iwx, 432,728 bytes, ELF64 little-endian, ET_REL, EM_AMD64; module SHA-256=95b88ff0311f5b1fe4d2731d1274037613dcf963bbded57ad3df37db268d2a19; dynamic dependency misc/mac; ELF_TEXTREL_PRESENT=YES (требует отдельного review, не скрывать). Firmware payload iwx-so-a0-hr-b0-77, 1,500,532 bytes, SHA-256=bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8. krtld modload_exit=0, module ID=274, controlled modunload_exit=0.
- Ограничение названия: OpenIndiana guest выдал native module file "iwx" без суффикса .ko. Это реальный ELF module artifact, но literal file named *.ko не создавался. Не переименовывать illumos module без проверки install semantics.
- Отдельное guest attach observation: add-drv.txt сообщает “devfsadm: driver failed to attach: iwx”, exit status 1, при том что driver был добавлен. Причина отказа attach не установлена; гипотеза о том, что QEMU VM не содержит AX101 PCI device, остаётся UNVERIFIED. Это не physical laptop PASS и не причина host packager failure.
- Kernel: target-kernel-identity.txt подтверждает OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS.
- Host offline bundle: не создан. Независимый bundle verifier не запускался. Final artifact ZIP содержит guest diagnostics/evidence, но не installable offline bundle.
- Не достигнуто: host package ZIP creation, independent offline bundle verification, final offline delivery. Physical PCI/BAR/DMA/IRQ/firmware ALIVE/NVM/MAC/RF/GLDv3/scan/ESSID/BSSID/WPA2/DHCP/DNS/Internet не проверялись на ноутбуке.
- Сохранённые результаты: exact builder/kernel identity; DTrace target compiler; native C compile/link/ELF; native module modload/unload; firmware API77 payload hash; all existing guest regression gates; complete guest evidence artifact.
- Подтверждённая первопричина: сравнение SHA-256 с Git blob SHA-1 в host packager. Гипотеза о причине guest devfsadm attach failure не подтверждена. UNVERIFIED: literal .ko naming/installer ABI closure, TEXTREL acceptability, physical hardware tests.

## FIX-005 — разделить Git blob identity и SHA-256 integrity в offline packager

- Исправляемый инцидент: INC-197 (RUN197, run_id=46223219701).
- Первопричина: package-run153-r4.py использовал sha_file() (SHA-256) для проверки двух 40-hex Git blob IDs. Это гарантированно не могло совпасть даже при неизменённых файлах.
- Изменённые файлы:
  - run106-support/package-run153-r4.py: добавлен git_blob_sha(path), вычисляющий SHA-1 Git blob object ID с префиксом "blob <size>\0"; две проверки physical scan script/DTrace переключены на этот helper. sha_file() остаётся SHA-256 для payload, manifest и SHA256SUMS.
  - run106-support/tests/test_package_run153_r4_identity.py: новый host regression suite — две проверки реальных Git blob identities, проверка различия SHA-256/SHA-1 и negative control для изменённого physical scan script.
  - .github/workflows/wifi-ax101-openindiana.yml: новый identity regression gate выполняется в host step 5 до запуска QEMU; step 7 сохраняет package-run153-r4.log и RUN153-R4-FAILURE-SUMMARY.txt при host packager failure.
  - offline bundle packager дополнительно включает regression test в source/ для аудита.
  - этот append-only journal.
- Regression/negative controls: локальная проверка алгоритма на временном файле — GIT_BLOB_SHA_HELPER_FIXTURE=PASS, GIT_HASH_OBJECT_EQUIVALENCE=PASS, SHA1_VS_SHA256_NEGATIVE_CONTROL=PASS, MUTATION_IDENTITY_NEGATIVE_CONTROL=PASS (4/4). GitHub Contents API подтвердил, что оба pinned значения совпадают с фактическими Git blob SHA текущего validation HEAD. Полный test_package_run153_r4_identity.py запускается в RUN198 до VM и обязан показать R4_PACKAGE_GIT_BLOB_IDENTITY=PASS 2/2 и R4_PACKAGE_IDENTITY_NEGATIVE_CONTROLS=PASS 2/2.
- Shell/Python проверки: helper fixture и алгоритмические negative controls выполнены локально; полная py_compile и реальный host regression test включены как обязательный RUN198 pre-VM gate. bash -n для изменённого step-7 shell block выполняется до commit; полный target OpenIndiana DTrace source не менялся, RUN197 уже подтвердил dtrace -e -Z PASS и RUN198 повторит этот gate.
- Target/toolchain: native OpenIndiana GCC 14.3.0-oi-4 gmake и target DTrace compile не менялись. Новый fix затрагивает только host packaging identity check; native guest build будет повторён одним RUN198 после commit.
- Commit message: fix(ax101): compare RUN153 physical scan identities as Git blob IDs.
- Commit SHA: GitHub назначит SHA после создания единственного commit с этим исправлением, regression test и журналом; точное значение будет зафиксировано в следующей append-only записи по Actions API (head_sha RUN198).
- Project invariants: AX101 8086:54F0 / subsystem 8086:0244 / PCI 00:14.3 / revision 0x370 / RF 0x10c000 / MAC SO / RF HR1 / iwx_cfg_so_a0_hr_b0 неизменны; firmware iwx-so-a0-hr-b0-77 и API77 неизменны; target kernel illumos-c893fd03ad/amd64 неизменён; Solnix 1cee7021091f3df92b7816ece2902ff59b37f1be, illumos-gate 098e95820891f8a83fae679daece7fcf58b7b3a4 и builder 25a7144f849eec4c6c31303b41dfd2593ef59cfd остаются pinned; production branch не меняется; concurrency group ax101-run106-exact-october30-openindiana-global и cancel-in-progress=false не меняются; acceptance gates не ослаблены.
- Следующий запуск: один RUN198, вызванный одним fix commit после повторной проверки пустой очереди.

## Матрица состояния после RUN197

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | PASS | guest/ax101-run106-artifacts/target-kernel-identity.txt |
| NATIVE C BUILD | PASS | stage-status.tsv: NATIVE_COMPILATION=PASS; native-compile-exit.txt: gmake_exit=0 |
| LINK / ELF | PASS | stage-status.tsv: NATIVE_LINKING и ELF_MODULE_INSPECTION=PASS; iwx.elf-header.txt, iwx.dynamic-acceptance.txt |
| .ko | UNVERIFIED | реальный illumos ELF module находится в файле iwx; literal *.ko filename не создан |
| OFFLINE BUNDLE | FAIL | host packager заблокирован identity check; final ZIP и независимая verification не созданы |
| PHYSICAL PCI / firmware / scan / WPA2 / DHCP / DNS / Internet | UNVERIFIED | RUN153_R4_HARDWARE_VALIDATION=NOT_RUN_IN_BUILD_VM; guest devfsadm attach failed; ноутбук физически не тестировался |



## INC-198 — bundle verifier ошибочно посчитал префиксное имя DTrace probe дубликатом

- Время UTC отказа: 2026-11-29T05:35:42Z; workflow завершён 2026-11-29T05:35:46Z.
- RUN: 198; run_id=46227107204; run_attempt=1; head_sha=fc44790af875d0afb25442b039c0e06b7cd116db; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46227107204
- Job build-iwx: ID=141234541760, conclusion=failure. Job package-recovery: ID=141234542568, conclusion=skipped.
- Step outcomes: steps 1–6 success, включая exact OpenIndiana guest build; step 7 “Capture target guest evidence and package RUN153 R4” failure; step 8 upload evidence success; post-checkout и Complete job success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46227107204; ID=15297830079; size=8,409,293 bytes; GitHub digest sha256:f3d8880ef28077523ddd7ced5050254d31717450ca489200365367d1bf6ea7b8.
- Artifact verification: artifact скачан через Actions artifact API; локальный SHA-256 совпал с GitHub digest; внешний ZIP integrity (unzip -tq) PASS; 251 entries. Внешний ZIP распакован, guest-artifacts.tar.gz распакован без ошибки (231 entries). Файлы проверены из artifact именно run_id=46227107204/head_sha=fc44790af875d0afb25442b039c0e06b7cd116db.
- Точная host failure summary: RUN153-R4-FAILURE-SUMMARY.txt: NATIVE_BUILD_OUTCOME=success; FAILURE_STAGE=HOST_OFFLINE_BUNDLE_PACKAGING; LAST_COMMAND=python3 run106-support/package-run153-r4.py; EXIT_CODE=1.
- Точная диагностика: RUN153-R4-OFFLINE-VERIFY.txt и package-run153-r4.log: “RUN153 R4 BUNDLE VERIFY BLOCKED: DTrace consumer is not exactly qualified: iwx_firmware_alive_sc_uc_wake”. Job log step 7 показывает wrapper: “RUN153 R4 PACKAGE BLOCKED: independent bundle verifier failed: ...”; workflow step 7 завершился exit 1.
- Подтверждённая первопричина: verify-run153-r4-bundle.py проверял наличие probe через str.count(f"sdt:iwx:{function}:{name}") == 1. Имя iwx_firmware_alive_sc_uc_wake является префиксом отдельного имени iwx_firmware_alive_sc_uc_wake_return; строковый count короткого имени возвращает 2, хотя его точное DTrace declaration присутствует ровно один раз. В реальном DTrace script из candidate bundle обе строки существуют отдельно: sdt:iwx:iwx_rx_pkt:iwx_firmware_alive_sc_uc_wake и sdt:iwx:iwx_rx_pkt:iwx_firmware_alive_sc_uc_wake_return. Это false positive в offline verifier, не дефект DTrace source и не отказ target DTrace compiler.
- Доказательство: внешний artifact/guest/ax101-run106-artifacts/run153-r4-firmware-alive.d и inner candidate bundle/run153-firmware-alive.d содержат 15 fully qualified consumers, без sdt::: и args[]. Старый substring count короткого probe равен 2; exact declaration count — 1. RUN153-R4-OFFLINE-VERIFY.txt фиксирует отказ именно на коротком имени.
- Достигнутые guest stages: RUN153_R4_SOURCE_INTEGRATION=PASS; RUN153_R4_DTRACE_COMPILE=PASS на OpenIndiana target; SCANFIX_HOST_REGRESSION и существующие source/model regressions PASS; NATIVE_BUILD_PREPARATION=PASS; EXACT_NATIVE_GMAKE=PASS; NATIVE_COMPILATION=PASS (gmake_exit=0); NATIVE_LINKING=PASS; ELF_MODULE_INSPECTION=PASS; guest ARTIFACT_PACKAGING=PASS. Step 7 host verifier — единственный отказавший этап.
- Kernel: target-kernel-identity.txt подтверждает OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS.
- Native module: guest file iwx, 432,728 bytes, ELFCLASS64, little-endian, ET_REL, EM_AMD64; SHA-256=95b88ff0311f5b1fe4d2731d1274037613dcf963bbded57ad3df37db268d2a19; dynamic dependency misc/mac; krtld modload_exit=0 и controlled modunload_exit=0. В illumos artifact имя модуля — iwx без суффикса .ko; не переименовывать его без проверки native install semantics. Literal *.ko filename этим RUN не создан.
- Firmware: payload iwx-so-a0-hr-b0-77, API77, 1,500,532 bytes; SHA-256=bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8.
- Остаточный ELF риск: elf-relocation-policy.txt подтверждает ELF_TEXTREL_PRESENT=YES. Это не причина RUN198 package failure и не скрывается; требуется отдельное обоснование/проверка relocation policy до окончательной доставки.
- VM attach observation: add-drv.txt сообщает “driver failed to attach: iwx” (devfsadm exit status 1), несмотря на успешный controlled krtld modload/modunload. Причина не установлена; гипотеза об отсутствии AX101 PCI device в QEMU остаётся UNVERIFIED. Это не physical laptop test.
- Не достигнуты: успешная независимая offline bundle verification и final offline delivery. Candidate ZIP был собран, но verifier отказал до PASS. Физические PCI/BAR/DMA/IRQ/firmware ALIVE/NVM/MAC/RF/GLDv3/scan/ESSID/BSSID/WPA2/DHCP/DNS/Internet на ноутбуке не проверялись.
- Сохранённые PASS: builder/kernel identity; pinned Solnix/illumos/builder; R4 canonical patch integration; DTrace stability overlay и 6/6 negative controls; raw-argument negative controls; реальная target DTrace compilation; scan regression 35/35 и negative controls 10/10; RX QID 256/256 и 12/12 negative controls; native C compile/link/ELF; controlled modload/modunload; API77 firmware payload SHA; guest evidence upload.
- Подтверждённая причина: substring false positive в bundle verifier. Гипотезы о причине devfsadm attach failure и приемлемости TEXTREL не подтверждены. UNVERIFIED: literal .ko naming/install semantics, TEXTREL policy closure, independent final bundle verification, physical hardware tests.

## FIX-006 — точный парсер DTrace probe declarations в offline verifier

- Исправляемый инцидент: INC-198 (RUN198, run_id=46227107204).
- Первопричина: str.count() сравнивал подстроку имени probe, а не отдельное полное объявление; короткое iwx_firmware_alive_sc_uc_wake ошибочно совпадало с iwx_firmware_alive_sc_uc_wake_return.
- Изменённые файлы:
  - run106-support/verify-run153-r4-bundle.py: добавлены parse_dtrace_probe_declarations() и validate_dtrace_probe_consumers(); DTrace declarations разбираются построчно через anchored fullmatch, проверяются provider/module/function/name, уникальность, полный expected set из 15 probes, отсутствие wildcard и args[]. Подсчёт подстрок удалён.
  - run106-support/tests/test_verify_run153_r4_bundle.py: новый regression suite. Он содержит prefix-collision positive case и шесть negative controls: missing declaration, duplicate declaration, wrong function, wildcard probe, args[] и malformed declaration.
  - run106-support/package-run153-r4.py: regression suite выполняется на synthetic fixture и на фактическом post-overlay DTrace script; тест включается в source/ offline bundle.
  - .github/workflows/wifi-ax101-openindiana.yml: py_compile и regression suite запускаются в host step 5 до QEMU/VM; обязательные PASS markers проверяются fail-closed.
  - этот append-only журнал.
- Локальные проверки: exact parser на реальном RUN198 candidate DTrace script — PASS, 15/15 exact declarations; воспроизведение старой ошибки prefix count — 2, exact declaration — 1; regression positive case PASS; negative controls 6/6 PASS; Python py_compile PASS. Новый target OpenIndiana DTrace compiler в этом fix не менялся; RUN198 уже подтвердил dtrace -e -Z PASS, RUN199 повторит target compiler gate до native C build.
- Shell syntax: изменённый host command block состоит из bash-safe python3/grep команд; bash -n отдельного эквивалентного блока — PASS. Полный workflow YAML и target shell checks будут проверены RUN199 до VM.
- Package verifier: candidate inner ZIP из RUN198 был создан и CRC-valid; до исправления независимая verifier execution остановилась на substring false positive. RUN199 должен собрать bundle заново с новым verifier/test, затем выполнить независимую verification и SHA256SUMS/manifest checks.
- Commit message: fix(ax101): parse RUN153 DTrace consumers by exact declaration.
- Commit SHA: будет зафиксирован по head_sha единственного RUN199, вызванного этим fix commit; это исключает самоссылочный SHA внутри commit, содержащего собственный journal.
- Project invariants: AX101 PCI 8086:54F0 / subsystem 8086:0244 / PCI 00:14.3 / revision 0x370 / RF 0x10c000 / MAC SO / RF HR1 / iwx_cfg_so_a0_hr_b0 неизменны; firmware iwx-so-a0-hr-b0-77 и API77 неизменны; target kernel illumos-c893fd03ad/amd64 неизменён; Solnix 1cee7021091f3df92b7816ece2902ff59b37f1be, illumos-gate 098e95820891f8a83fae679daece7fcf58b7b3a4 и builder 25a7144f849eec4c6c31303b41dfd2593ef59cfd остаются pinned; production branch не меняется; concurrency group ax101-run106-exact-october30-openindiana-global и cancel-in-progress=false не меняются; acceptance gates не ослаблены.
- Следующий запуск: ровно один RUN199, вызванный этим fix commit после повторной проверки пустой очереди.

## Матрица состояния после RUN198

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | PASS | guest/ax101-run106-artifacts/target-kernel-identity.txt |
| NATIVE C BUILD | PASS | stage-status.tsv: NATIVE_COMPILATION=PASS; native-compile-exit.txt: gmake_exit=0 |
| LINK / ELF | PASS | stage-status.tsv: NATIVE_LINKING и ELF_MODULE_INSPECTION=PASS; iwx.elf-header.txt, iwx.dynamic-acceptance.txt |
| .ko | UNVERIFIED | реальный ELF module iwx присутствует, но literal .ko filename не создан; modload/modunload PASS |
| OFFLINE BUNDLE | FAIL | candidate ZIP создан, но independent verifier остановился на ложном substring mismatch; финальная verification не прошла |
| PHYSICAL PCI / firmware / scan / WPA2 / DHCP / DNS / Internet | UNVERIFIED | VM devfsadm attach failed; физический ноутбук не тестировался |


## INC-199 — regression test не нашёл module-level DTrace probe map

- Время UTC отказа: 2026-11-29T06:28:50Z; workflow завершён 2026-11-29T06:28:53Z.
- RUN: 199; run_id=46233644056; run_attempt=1; head_sha=81b5c4116e4b949e57a4199ee97ef795f0e59903; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46233644056
- Job build-iwx: ID=141254766263, conclusion=failure. Job package-recovery: ID=141254767356, conclusion=skipped.
- Step outcomes: steps 1–4 success; step 5 “Test CI diagnostics and exact replay checker harness” failure; step 6 “Run the single exact October 30 OpenIndiana guest build” skipped; steps 7–8 evidence capture/upload success; post-checkout/Complete job success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46233644056; ID=15299161836; size=2,281,568 bytes; GitHub digest sha256:4ab50c75b7fcdb5693e8b56ffe073dfdaa4ffa0b88ba7ad50c04512c4a9420df.
- Artifact verification: artifact скачан через Actions artifact API; локальный SHA-256 совпал с GitHub digest; ZIP integrity PASS; внешний ZIP содержит 15 host-evidence files. Внутри RUN199 guest-artifacts.tar.gz отсутствует, что согласуется с тем, что VM step был skipped.
- Последняя команда отказа: python3 run106-support/tests/test_verify_run153_r4_bundle.py 2>&1 | tee wifi-ax101-artifacts/r4-bundle-verifier-tests-host.log; exit 1 (pipefail). Точная диагностика в r4-bundle-verifier-tests-host.log и job log: AttributeError: module 'r4_bundle_verifier' has no attribute 'DTRACE_PROBE_FUNCTIONS' (test line 42; verifier module loaded successfully).
- Подтверждённая первопричина: FIX-006 добавил точный parser и test, но ожидаемый mapping probe_functions остался локальной переменной внутри verify-run153-r4-bundle.py::main(). Новый regression test импортирует verifier как module и ожидает module-level DTRACE_PROBE_FUNCTIONS; экспорт не был создан. Это дефект wiring теста/верификатора, не DTrace compiler error и не native C failure.
- Host checks, достигнутые до отказа: exact R5 transfer validation PASS; diagnostics/replay harness PASS; scanfix adapter suite и negative controls PASS; package identity tests R4_PACKAGE_GIT_BLOB_IDENTITY=PASS 2/2 и R4_PACKAGE_IDENTITY_NEGATIVE_CONTROLS=PASS 2/2; Python py_compile verifier/test PASS. Regression test execution FAIL на отсутствующем module attribute.
- Не достигнуты в RUN199: OpenIndiana VM boot; target kernel preflight; DTrace compiler; native build preparation; native C compilation; linking; ELF inspection; module load/unload; offline package creation/verification. NATIVE_BUILD_OUTCOME=skipped; RUN153_R4_GUEST_EVIDENCE=MISSING.
- Причина подтверждена traceback и source layout. Гипотезы отсутствуют. UNVERIFIED для RUN199: target DTrace/native build/package, поскольку VM не запускалась.
- Сохранённые результаты предыдущего RUN198 остаются отдельными доказательствами: target kernel match PASS; target DTrace compile PASS; native C/link/ELF PASS; controlled modload/modunload PASS; host offline packager был заблокирован другим verifier false positive INC-198. Эти PASS не переносить на RUN199.
- Следующий fix обязан экспортировать точную карту как module-level constant и использовать её же в main(), чтобы verifier и regression test проверяли один контракт.

## FIX-007 — экспортировать единый DTrace probe map из verifier

- Исправляемый инцидент: INC-199 (RUN199, run_id=46233644056).
- Первопричина: карта 15 ожидаемых DTrace consumers была объявлена внутри main(), тогда как тест импортирует verifier как модуль.
- Изменённые файлы:
  - run106-support/verify-run153-r4-bundle.py: карта перенесена в module-level DTRACE_PROBE_FUNCTIONS; main() использует эту же константу при validate_dtrace_probe_consumers(). Парсер и exact-set validation не ослаблены.
  - run106-support/tests/test_verify_run153_r4_bundle.py: добавлена явная проверка, что verifier экспортирует dict ровно из 15 ожидаемых probe declarations; затем выполняются prefix-collision positive test и 6 negative controls.
  - этот append-only журнал.
- Локальные regression checks после исправления: Python py_compile обоих файлов PASS; тест на реальном DTrace script из проверенного RUN198 candidate bundle PASS, 15/15 exact declarations; старый prefix count воспроизводит 2, exact parser возвращает по одной записи для короткого и длинного probe; negative controls PASS 6/6; итоговые markers R4_BUNDLE_DTRACE_EXACT_MATCH=PASS и R4_BUNDLE_VERIFIER_TESTS=PASS. Эквивалентный host shell command block прошёл bash -n.
- Target DTrace: RUN199 не дошёл до VM, поэтому новый target compiler result NOT RUN. Предыдущий реальный OpenIndiana DTrace compile в RUN198 был PASS; RUN200 обязан повторить dtrace -e -Z на target до native C build.
- Точный commit SHA FIX-006: 81b5c4116e4b949e57a4199ee97ef795f0e59903 (RUN199 head_sha).
- Commit message FIX-007: fix(ax101): expose exact DTrace probe contract to tests.
- Commit SHA FIX-007: будет записан по head_sha единственного RUN200, вызванного этим fix commit; не создаётся отдельный journal-only commit.
- Project invariants: AX101 PCI 8086:54F0 / subsystem 8086:0244 / PCI 00:14.3 / revision 0x370 / RF 0x10c000 / MAC SO / RF HR1 / iwx_cfg_so_a0_hr_b0 неизменны; firmware iwx-so-a0-hr-b0-77 и API77 неизменны; target kernel illumos-c893fd03ad/amd64 неизменён; Solnix 1cee7021091f3df92b7816ece2902ff59b37f1be, illumos-gate 098e95820891f8a83fae679daece7fcf58b7b3a4 и builder 25a7144f849eec4c6c31303b41dfd2593ef59cfd остаются pinned; production branch не меняется; concurrency group ax101-run106-exact-october30-openindiana-global и cancel-in-progress=false не меняются; acceptance gates не ослаблены.
- Следующий запуск: один RUN200 после проверки завершённого RUN199 и свободной очереди.

## Матрица состояния после RUN199

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | NOT RUN | RUN199 step 6 skipped; no guest kernel preflight artifact |
| NATIVE C BUILD | NOT RUN | RUN199 NATIVE_BUILD_OUTCOME=skipped; no VM |
| LINK / ELF | NOT RUN | native build not reached in RUN199 |
| .ko | UNVERIFIED | RUN198 содержит реальный ELF module iwx и modload/modunload PASS, но literal .ko filename/install semantics не закрыты |
| OFFLINE BUNDLE | FAIL | RUN198 independent verifier blocked; RUN199 host regression failed before VM/package |
| PHYSICAL PCI / firmware / scan / WPA2 / DHCP / DNS / Internet | UNVERIFIED | physical laptop not tested; RUN198 VM devfsadm attach failed |


## INC-200 — exact SDT parser отвергал допустимую букву `s` в имени probe

- Время отказа UTC: 2026-11-29T06:30:29.948Z; workflow завершился 2026-11-29T06:30:33Z.
- RUN: 200; run_id=46233770525; run_attempt=1; head_sha=424620d0ae730a44391add0d691f4f0ea82f1f05; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46233770525
- Job build-iwx: ID=141255147864, conclusion=failure. Job package-recovery: ID=141255149217, conclusion=skipped.
- Step outcomes: steps 1–4 success; step 5 “Test CI diagnostics and exact replay checker harness” failure; step 6 “Run the single exact October 30 OpenIndiana guest build” skipped; steps 7–8 capture/upload evidence success; post-checkout и Complete job success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46233770525; ID=15298293902; size=2,283,400 bytes; GitHub digest sha256:6192cd644c5ff01b2916926c14b348073049415e5159b2101ad7072e6d0d8bce.
- Artifact verification: ZIP скачан через GitHub Actions artifact API; локальный SHA-256 совпал с GitHub digest; `unzip -tq` — PASS; архив содержит 15 host-evidence entries. `guest-artifacts.tar.gz` отсутствует, поскольку VM step был skipped. Внутри проверены `RUN153-R4-FAILURE-SUMMARY.txt`, `r4-bundle-verifier-tests-host.log`, `package-r4-identity-tests-host.log`, `source-transfer-validation.txt` и runner identity.
- Последняя команда: `python3 run106-support/tests/test_verify_run153_r4_bundle.py 2>&1 | tee wifi-ax101-artifacts/r4-bundle-verifier-tests-host.log`; pipeline завершился exit code 1 при включённом `pipefail`.
- Точная диагностика в artifact `r4-bundle-verifier-tests-host.log` и job log: `ValueError: malformed SDT probe description at line 5`. Traceback: `test_verify_run153_r4_bundle.py:46` → `verify-run153-r4-bundle.py:67` → `parse_dtrace_probe_declarations():46`.
- Подтверждённая первопричина: строка `_DTRACE_PROBE_RE` в `run106-support/verify-run153-r4-bundle.py` была записана с лишним экранированием: `r"sdt:([^:\\\\s]+):([^:\\\\s]+):([^:\\\\s]+)"`. В raw-regex это исключало буквальный символ `s` из каждого токена вместо того, чтобы исключать whitespace. Synthetic fixture содержит допустимый probe `iwx_rx_packet_missing`; его `s` в слове `missing` не проходил `fullmatch`, поэтому parser падал на строке 5 до exact-set validation. Это host parser regression, не DTrace compiler error и не native C compiler error.
- FIX-007 уже исправил module-level экспорт `DTRACE_PROBE_FUNCTIONS`; RUN200 подтвердил, что следующий отдельный дефект — character class regex. Это не повторение INC-199.
- Подтверждённые успешные host gates до отказа: exact R5 transfer validation; exact-tree checker; portability overlay; Python 3.9 compatibility; replay-order overlay; native diagnostics tests 7/7; integration-tree tests 4/4; scanfix adapter tests 17/17, QID negative controls 8/8, adapter negative controls 6/6; raw-argument controls 4/4; builder preparation 9/9 и prepare negative controls 7/7; package identity tests 4/4 (2/2 positive identity and 2/2 negative controls).
- `RUN153-R4-FAILURE-SUMMARY.txt` подтверждает `NATIVE_BUILD_OUTCOME=skipped`, `KERNEL_MATCH=NOT_CONFIRMED`, `RUN153_R4_OFFLINE_BUNDLE=NOT_CREATED`. В job log: `RUN153_R4_GUEST_EVIDENCE=MISSING`.
- Не достигнуты в RUN200: OpenIndiana VM boot; target kernel preflight; target DTrace compiler; native build preparation; native C compilation; linking; ELF inspection; module load/unload; offline package creation и independent verification. Не называть это ошибкой target DTrace или C compiler.
- Сохранённые результаты RUN198 остаются отдельными: там были подтверждены kernel match, target DTrace compile, native C/link/ELF, controlled modload/modunload и API77 payload SHA; но final offline verifier тогда отказал по INC-198. Эти PASS не переносятся на RUN200.
- Подтверждённая причина: over-escaped regex исключал literal `s`. Гипотезы: отсутствуют. UNVERIFIED для RUN200: target DTrace/native build/package и физические тесты ноутбука.

## FIX-008 — исправить whitespace-класс DTrace parser и закрепить literal-`s` regression

- Исправляемый инцидент: INC-200 (RUN200, run_id=46233770525).
- Первопричина: `[^:\\\\s]` в raw-regex исключал букву `s`; правильный класс — `[^:\\s]`, где `\s` обозначает whitespace.
- Изменённые файлы:
  - `run106-support/verify-run153-r4-bundle.py`: `_DTRACE_PROBE_RE` исправлен на `r"sdt:([^:\\s]+):([^:\\s]+):([^:\\s]+)"`. `fullmatch`, точная provider/module/function/name validation, уникальность, запрет wildcard и args[] остаются без ослабления.
  - `run106-support/tests/test_verify_run153_r4_bundle.py`: добавлен прямой positive regression `test_parser_accepts_literal_s()` для `sdt:iwx:iwx_rx_pkt:iwx_rx_packet_missing`; он проверяет точный tuple `("sdt", "iwx", "iwx_rx_pkt", "iwx_rx_packet_missing")`. Тест выполняется до общей 15-probe fixture и печатает `R4_BUNDLE_DTRACE_LITERAL_S=PASS`.
  - `run106-support/package-run153-r4.py` не менялся: текущая реализация уже запускает этот verifier regression suite повторно на фактическом post-overlay DTrace script (host source lines 289–295), поэтому target script coverage сохраняется.
  - `.github/workflows/wifi-ax101-openindiana.yml` не менялся: step 5 уже выполняет py_compile и regression gate до VM; guest workflow сохраняет обязательный `dtrace -e -Z` до native C build.
  - этот append-only журнал.
- Локальные проверки parser fix на фактическом DTrace script из проверенного RUN198 artifact: exact declarations 15/15 PASS; literal-`s` positive regression PASS; exact-contract negative controls 6/6 PASS (wildcard, duplicate, wrong function, malformed/missing field, trailing token, args[]). Это проверка parser/contract на host, не target compiler.
- Python syntax: целевые полные `py_compile` и regression script остаются обязательными в RUN201 host step 5; в этом scheduled iteration локально выполнен независимый Python fixture harness. Полный target DTrace compile здесь не запускался.
- Shell syntax: shell/workflow files не менялись; concurrency group и `cancel-in-progress=false` сохранены. RUN201 должен пройти обычные shell/Python gates.
- Target toolchain: DTrace compiler PASS не заявляется по host parser test. RUN201 обязан выполнить реальный OpenIndiana `dtrace -e -Z` до native C compilation.
- Commit message: `fix(ax101): accept literal s in DTrace probe tokens`.
- Commit SHA: будет подтверждён по head_sha единственного RUN201, вызванного этим commit; journal-only commit не создаётся.
- Project invariants: AX101 PCI 8086:54F0 / subsystem 8086:0244 / PCI function 00:14.3 / revision 0x370 / RF ID 0x10c000 / MAC SO / RF HR1 / `iwx_cfg_so_a0_hr_b0` не меняются; firmware `iwx-so-a0-hr-b0-77` и API77 не меняются; target kernel `illumos-c893fd03ad/amd64` не меняется; Solnix `1cee7021091f3df92b7816ece2902ff59b37f1be`, illumos-gate `098e95820891f8a83fae679daece7fcf58b7b3a4` и builder `25a7144f849eec4c6c31303b41dfd2593ef59cfd` остаются pinned; production branch не изменяется; concurrency group `ax101-run106-exact-october30-openindiana-global` и `cancel-in-progress=false` неизменны; acceptance gates не ослаблены.
- Следующий запуск: один RUN201 после push этого единственного fix commit. Далее цикл продолжается без лимита RUN до независимой offline delivery.

## Матрица состояния после RUN200

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | NOT RUN | RUN200 `RUN153-R4-FAILURE-SUMMARY.txt`: `KERNEL_MATCH=NOT_CONFIRMED`; VM step 6 skipped |
| NATIVE C BUILD | NOT RUN | RUN200 failure summary: `NATIVE_BUILD_OUTCOME=skipped` |
| LINK / ELF | NOT RUN | target VM/native build не запускались |
| .ko | NOT RUN | RUN200 не создал guest evidence; `guest-artifacts.tar.gz` отсутствует |
| OFFLINE BUNDLE | NOT RUN | `RUN153_R4_OFFLINE_BUNDLE=NOT_CREATED` |
| PHYSICAL PCI / firmware / scan / WPA2 / DHCP / DNS / Internet | UNVERIFIED | RUN200 не запускал physical laptop tests; отдельное RUN151 firmware/NVM preinit failure остаётся историческим hardware evidence |


## INC-201 — literal-s regression fixture содержал текстовые \\n вместо переводов строки

- Время отказа UTC: 2026-11-29T07:51:03.752Z; workflow завершился 2026-11-29T07:51:07Z.
- RUN: 201; run_id=46239851041; run_attempt=1; head_sha=b9f0d9b6e132014ca09b46370fcffa94a4597cce; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46239851041
- Job build-iwx: ID=141273946927, conclusion=failure. Job package-recovery: ID=141273948254, conclusion=skipped.
- Step outcomes: steps 1–4 success; step 5 “Test CI diagnostics and exact replay checker harness” failure; step 6 “Run the single exact October 30 OpenIndiana guest build” skipped; steps 7–8 capture/upload evidence success; post-checkout и Complete job success.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46239851041; ID=15302000625; size=2,285,253 bytes; GitHub digest sha256:a39fa6b2a00f97699754c1bb270f484565ac866b32b6abf5f720116e5fb3b6c7.
- Artifact verification: скачан через Actions artifact API; локальный SHA-256 совпал с GitHub digest; `unzip -tq` — PASS; архив содержит 15 host-evidence files. `guest-artifacts.tar.gz` отсутствует, VM step 6 skipped.
- Последняя команда: `python3 run106-support/tests/test_verify_run153_r4_bundle.py 2>&1 | tee wifi-ax101-artifacts/r4-bundle-verifier-tests-host.log`; exit code 1. Непосредственно перед этим `python3 -m py_compile run106-support/verify-run153-r4-bundle.py run106-support/tests/test_verify_run153_r4_bundle.py` завершился успешно.
- Точная диагностика в artifact `r4-bundle-verifier-tests-host.log`: `parser rejected or altered literal s in SDT probe name`. Job log подтверждает, что исключение возникло внутри нового `test_parser_accepts_literal_s()`, до общей fixture и до фактического DTrace script test.
- Подтверждённая первопричина: FIX-008 исправил regex parser, но сам новый test fixture был записан как Python string с двумя обратными слешами перед `n`: source line содержал `\\n`. Python создал одну физическую строку с буквальными символами backslash+n, а не три строки SDT declaration / action block. Parser корректно извлёк имя с этим буквальным суффиксом, поэтому exact tuple comparison не совпал. Это дефект нового regression test, а не отказ исправленного parser.
- Независимая проверка после RUN201 на фактическом DTrace script из проверенного RUN198 artifact: исправленный regex дал 15/15 exact declarations; fixture с реальными newline прошёл literal-`s` positive control; exact-contract negative controls прошли 6/6. Это host-side validation, не target DTrace compiler.
- Подтверждённые успешные host gates RUN201: exact R5 transfer validation; exact-tree checker; portability/Python 3.9/replay-order overlays; native diagnostics tests 7/7; integration-tree tests 4/4; scanfix adapter tests 17/17, QID negative controls 8/8, adapter negative controls 6/6; raw-argument controls 4/4; prepare-builder regression 9/9 и negative controls 7/7; package identity tests 4/4; Python py_compile verifier/test PASS.
- `RUN153-R4-FAILURE-SUMMARY.txt`: `NATIVE_BUILD_OUTCOME=skipped`, `KERNEL_MATCH=NOT_CONFIRMED`, `RUN153_R4_OFFLINE_BUNDLE=NOT_CREATED`. Job log: `RUN153_R4_GUEST_EVIDENCE=MISSING`.
- Не достигнуты: OpenIndiana VM boot; target kernel preflight; target DTrace compiler; native build preparation; native C compilation; linking; ELF inspection; module load/unload; offline package creation/verification. Не классифицировать RUN201 как target DTrace failure.
- Гипотезы: отсутствуют. UNVERIFIED для RUN201: target DTrace/native build/package и все физические проверки ноутбука.

## FIX-009 — формировать literal-s DTrace fixture с реальными newline

- Исправляемый инцидент: INC-201 (RUN201, run_id=46239851041).
- Первопричина: test fixture использовал `\\n` в Python source и создавал буквальные backslash+n, поэтому parser видел одну строку.
- Изменённые файлы:
  - `run106-support/tests/test_verify_run153_r4_bundle.py`: fixture теперь строится через `"\n".join((probe, "{", "}")) + "\n"`; перед parse добавлена проверка `source.splitlines()` на ровно три физические строки. Это ловит повторное двойное экранирование.
  - `run106-support/verify-run153-r4-bundle.py` не менялся: FIX-008 regex `r"sdt:([^:\\s]+):([^:\\s]+):([^:\\s]+)"` остаётся корректным.
  - этот append-only журнал.
- Regression checks после RUN201: fixture с реальными newline — PASS; literal `s` в `iwx_rx_packet_missing` — PASS; фактический RUN198 DTrace script — 15/15 exact declarations PASS; wildcard/duplicate/wrong-function/malformed/trailing-token/args[] negative controls — 6/6 PASS.
- Python syntax: RUN201 подтвердил `py_compile` verifier и test до запуска regression; новый fixture block дополнительно проверяется в RUN202 host step 5 вместе с полным test. Локальный Python harness прошёл. Shell files не менялись.
- Target toolchain: RUN201 не дошёл до VM; target DTrace compiler NOT RUN. RUN202 обязан выполнить реальный OpenIndiana `dtrace -e -Z` до native C compilation.
- Commit message: `fix(ax101): build literal-s DTrace fixture with actual newlines`.
- Commit SHA: будет подтверждён по head_sha единственного RUN202, вызванного этим commit; отдельный journal-only commit не создаётся.
- Project invariants: AX101 PCI 8086:54F0 / subsystem 8086:0244 / PCI 00:14.3 / revision 0x370 / RF ID 0x10c000 / MAC SO / RF HR1 / `iwx_cfg_so_a0_hr_b0` не меняются; firmware `iwx-so-a0-hr-b0-77` и API77 не меняются; target kernel `illumos-c893fd03ad/amd64` не меняется; Solnix `1cee7021091f3df92b7816ece2902ff59b37f1be`, illumos-gate `098e95820891f8a83fae679daece7fcf58b7b3a4` и builder `25a7144f849eec4c6c31303b41dfd2593ef59cfd` остаются pinned; production branch не изменяется; concurrency group `ax101-run106-exact-october30-openindiana-global` и `cancel-in-progress=false` не меняются; acceptance gates не ослаблены.
- Следующий запуск: один RUN202 после push единственного fix commit. Цепочка продолжается без лимита до независимо проверенного offline driver bundle.

## Матрица состояния после RUN201

| Проверка | Статус | Доказательство |
|---|---|---|
| KERNEL MATCH | NOT RUN | RUN201 failure summary: `KERNEL_MATCH=NOT_CONFIRMED`; VM step 6 skipped |
| NATIVE C BUILD | NOT RUN | RUN201 failure summary: `NATIVE_BUILD_OUTCOME=skipped` |
| LINK / ELF | NOT RUN | native guest stage не запускался |
| .ko | NOT RUN | guest-artifacts.tar.gz отсутствует |
| OFFLINE BUNDLE | NOT RUN | `RUN153_R4_OFFLINE_BUNDLE=NOT_CREATED` |
| PHYSICAL PCI / firmware / scan / WPA2 / DHCP / DNS / Internet | UNVERIFIED | физический ноутбук в RUN201 не тестировался; отдельное RUN151 firmware/NVM preinit failure остаётся историческим negative evidence |


## INC-202 — RUN202 native build completed; offline packaging failed on nested SHA256SUMS coverage

- UTC завершения: 2026-11-29T08:27:33Z.
- RUN: 202; run_id=46239976502; run_attempt=1; head_sha=2fb4e54e1f9a8c76363bc747e447091bd6b5fcaf; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46239976502
- Job build-iwx: ID=141274330428; conclusion=failure. Job package-recovery: ID=141274331881; conclusion=skipped.
- Step outcomes: steps 1–6 completed successfully; step 6, Run the single exact October 30 OpenIndiana guest build, succeeded; step 7, Capture target guest evidence and package RUN153 R4, failed; step 8 artifact upload succeeded. Workflow conclusion=failure.
- Artifact: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46239976502; ID=15301844373; size=8,428,735 bytes; GitHub digest and independently computed SHA-256 both equal b2bafe235f7b3abe619059ac6de48ee11764249bd1a1c6ce3540f668833fa37e. Outer ZIP CRC: PASS; 252 entries. The original artifact was not modified.
- The artifact contains the failed packaging candidate ZIP AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4.zip, size 3,199,443 bytes; its SHA-256 is 9f16fdce7985df55d2d856f5434c0972b11ab9d6286d776c1a689efebe906fdc; ZIP CRC passes. It is evidence only and MUST NOT be delivered as a verified offline bundle because the independent verifier rejected it.
- Candidate inspection: manifest contains 139 file records; root SHA256SUMS contains 139 entries, includes manifest.json, and excludes itself. Exactly one required checksum entry is missing: source/RUN153-R4-SOURCE-OVERLAY/SHA256SUMS. The nested file exists, is in the manifest, and has independently computed SHA-256 db2677fb2a3afca2403a4ee3c956c7dfaeed559ede3d7f78a1172eafdb640ec5. No extra root checksum entries were found.
- Last packaging command: python3 run106-support/package-run153-r4.py; exit code 1; failure stage HOST_OFFLINE_BUNDLE_PACKAGING. Exact output: RUN153 R4 PACKAGE BLOCKED: independent bundle verifier failed: RUN153 R4 BUNDLE VERIFY BLOCKED: SHA256SUMS coverage does not match manifest.
- Confirmed source defect at RUN202 HEAD: run106-support/package-run153-r4.py blob c4e5c218eb73edcecbc9b7f7f189120e0a8420a5 used x.name != SHA256SUMS during recursive checksum inventory, excluding every file with this basename, including the nested source-overlay checksum file. The independent verifier run106-support/verify-run153-r4-bundle.py blob 5de0eaaf57a6e96d850192a4d287dec3c61017e1 correctly rejected the missing record. This is a packaging inventory defect, not a native build failure.
- Preserved RUN202 guest evidence: target-kernel-identity.txt reports OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS; target OpenIndiana DTrace compilation and R4 source-integration gates completed; scan-regression-final.log reports 35 tests / OK; RX QID regression reports exhaustive 256/256 and negative controls 12/12 PASS.
- Native build evidence: native-build-status.txt has exit_code=0, gmake_exit=0; stage-status.tsv marks native compilation, linking and ELF module inspection PASS. Module iwx: 432,728 bytes; ELF64 little-endian, ET_REL, EM_AMD64, dependency misc/mac; SHA-256 95b88ff0311f5b1fe4d2731d1274037613dcf963bbded57ad3df37db268d2a19. Controlled modload_exit=0 and modunload_exit=0. Firmware iwx-so-a0-hr-b0-77: 1,500,532 bytes; API77; SHA-256 bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8.
- ELF evidence contains FLAGS [TEXTREL]; relocation policy remains a separate technical review item. Guest add-drv.txt says devfsadm: driver failed to attach: iwx; controlled modload/modunload does not prove physical PCI attach. Laptop PCI attach, BAR/DMA/interrupts, physical firmware ALIVE/NVM/RF, scan, WPA2, TX/RX, DHCP, DNS, Internet, reconnect and reboot persistence remain NOT RUN / UNVERIFIED.
- Last native guest command captured in command-journal.log: tar -czf /tmp/ax101-run106-artifacts.tar.gz ax101-run106-artifacts; exit code 0. Guest native-build-status.txt reports last_stage=ARTIFACT_PACKAGING and last_command=<none> because the diagnostics wrapper had already completed; this tar command was the final guest evidence-archive command.
- No successful native stage is rolled back or relabelled. Target-kernel match, native compilation/link/ELF and controlled module lifecycle are retained as successful CI evidence. Offline-bundle acceptance remains FAIL until a corrected bundle passes independent offline verification.

## FIX-010 — root-relative package inventory and exact independent coverage verification

- Исправляет: INC-202 / RUN202 (run_id=46239976502).
- Root cause: recursive packaging used a basename exclusion and omitted nested SHA256SUMS from the root checksum inventory.
- run106-support/package-run153-r4.py:
  - adds package_regular_files() to produce deterministic POSIX-path-sorted regular-file inventory and reject symbolic links, special files and unsafe/non-canonical relative paths;
  - adds build_manifest_files(), write_package_manifest(), write_root_sha256sums() and write_bundle_zip() as the shared production inventory/serialization functions;
  - manifest inventory excludes only the exact root paths package/manifest.json and package/SHA256SUMS; nested manifest.json and SHA256SUMS remain ordinary payload entries;
  - root checksum inventory excludes only the exact path package/SHA256SUMS while including root manifest.json and every nested checksum file;
  - secret scanning and ZIP creation use the same validated deterministic inventory.
- run106-support/verify-run153-r4-bundle.py:
  - adds strict parsing for lowercase 64-hex SHA-256 values and canonical POSIX relative paths;
  - adds verify_bundle_inventory() to check unique records, exact ZIP entry coverage, exact manifest coverage, exact root-checksum coverage, the root manifest checksum and every payload byte/size/hash;
  - rejects missing nested checksum records, extra checksum records, extra or missing ZIP entries, duplicate/non-canonical paths, malformed digests and root SHA256SUMS self-reference;
  - retains all existing firmware API77, exact target kernel, ELF64/AMD64, DTrace/source-overlay and physical NOT_RUN acceptance checks.
- run106-support/tests/test_verify_run153_r4_bundle.py now invokes the actual packager inventory functions and independent verifier function using temporary package trees and ZIP archives. Eleven fixture tests cover: root checksum self-exclusion; nested SHA256SUMS inclusion in manifest and root sums; exact manifest/ZIP coverage; root manifest checksum inclusion; missing nested checksum rejection; corrupted checksum rejection; nested-file mutation after inventory rejection; extra checksum record rejection; extra ZIP entry rejection; deterministic manifest/checksum/ZIP generation; and symlink rejection.
- CI integration: existing workflow step 5 already executes this regression script before the OpenIndiana VM; the packager runs the same script again before packaging. No workflow acceptance step is removed or bypassed. Python syntax and the eleven new regression cases are pending execution in RUN203; this journal does not pre-claim them as PASS.
- No driver production source, source-overlay ZIP, firmware API, AX101 PCI identity, target kernel, pinned Solnix/illumos/builder revisions, linker flags, native compiler stages, target DTrace compiler gate, scan/RX QID acceptance tests, installer/unloader/recovery scripts or production branch are intentionally changed by FIX-010.
- The fix commit and this journal update are one atomic validation-branch commit. Its authoritative SHA is the resulting RUN203 head_sha; a commit cannot embed its own final SHA in its own tree without a circular object-hash dependency.
- Workflow concurrency remains ax101-run106-exact-october30-openindiana-global with cancel-in-progress: false. Hourly automation 6b0b576300c08191af9847834154586f remains disabled.
- Next action: after rechecking exact validation HEAD, main HEAD, all queued/in-progress workflow runs and automation state, update the validation branch once with this combined FIX-010 commit, producing one RUN203.

## Матрица после RUN202 / до получения результата RUN203

| Проверка | Статус | Доказательство |
|---|---|---|
| Target kernel identity | PASS | RUN202 guest target-kernel-identity.txt, exact illumos-c893fd03ad |
| Native C compilation | PASS | RUN202 native-build-status.txt, native-compile-exit.txt and stage-status.tsv |
| Linking / ELF | PASS; TEXTREL review open | RUN202 ELF header/dynamic evidence; ELF64 ET_REL EM_AMD64, misc/mac dependency, TEXTREL present |
| Controlled module lifecycle | PASS | RUN202 modload/modunload status files, both exit 0 |
| Offline bundle | FAIL | RUN202 package candidate SHA 9f16fdce...; independent verifier reports one missing nested SHA256SUMS record |
| Physical PCI / firmware / scan / WPA2 / network | NOT RUN / UNVERIFIED | RUN202 guest add-drv.txt reports devfsadm driver failed to attach: iwx; no physical laptop test evidence |


## RUN203 — FIX-010 build and offline bundle independently verified

- RUN: 203; run_id=46248451027; run_attempt=1; head_sha=a3181307e1702a9f0ab615295f09a78206a8d50f; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46248451027
- Job build-iwx: ID=141300895727; conclusion=success. Steps 1–8 all completed successfully; package-recovery was skipped. Step 5 host regressions completed, step 6 exact OpenIndiana guest build completed, step 7 packaging and independent verification completed, step 8 uploaded evidence and bundle.
- Workflow artifact: ID=15305897268; name=AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46248451027; size=8,436,719 bytes; GitHub digest/verified SHA-256=81c3ef16577cd1e73c587e095437bbae2b7280de461e7a467df38d9b2bee0857.
- Offline candidate ZIP: SHA-256=dc38b338af54e8aa4cc751cc03d35640dcce7ed5620ba719b59aa4cc34ce84de; size=3,205,872 bytes. Packager reports OFFLINE_BUNDLE_VERIFY=PASS. Independent verifier reports ZIP_CRC=PASS, MANIFEST_FILES=139, SHA256SUMS_COVERAGE=PASS, FIRMWARE_API77_SHA256=PASS, MODULE_ELF64_X86_64=PASS and RUN153_R4_OFFLINE_BUNDLE_VERIFY=PASS.
- FIX-010 inventory regression: Ran 11 tests / OK; R4_BUNDLE_INVENTORY_REGRESSION=PASS 11/11. The exact nested source/RUN153-R4-SOURCE-OVERLAY/SHA256SUMS record is covered; root SHA256SUMS no longer excludes nested checksum files.
- Native OpenIndiana evidence retained: target kernel illumos-c893fd03ad; native C compilation/link/ELF and controlled modload/modunload succeeded. Module iwx is 432,728 bytes, ELF64 LE ET_REL EM_AMD64, dependency misc/mac, SHA-256 95b88ff0311f5b1fe4d2731d1274037613dcf963bbded57ad3df37db268d2a19. Firmware iwx-so-a0-hr-b0-77, API77, SHA-256 bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8.
- Open items carried forward: ELF TEXTREL review remains open; CI guest devfsadm reported driver failed to attach: iwx. Controlled module load/unload is not proof of PCI attach. Physical firmware ALIVE/NVM/RF, scan, WPA2, TX/RX, DHCP, DNS, internet and reboot persistence remain NOT RUN / UNVERIFIED.

## INC-203 — real AX101 prtconf evidence was rejected by the old installer preflight

- Date: 2026-11-29. The time and standalone filename of the user-provided laptop diagnostic were not included in the supplied evidence.
- Context: after successful RUN203 offline bundle verification, the user ran the installer on the real Chuwi MiniBook X N150 under OpenIndiana and received PREFLIGHT=NOT_PROVEN: subsystem 8086:0244 absent.
- Actual user-provided prtconf -pv excerpt identifies one node:
  - Node 0x000009
  - acpi-namespace: '_SB_.PC00.CNVW'
  - compatible: 'pciex8086,54f0.8086.244.0' + ...
  - unit-address: '14,3'
  - subsystem-id: 00000244
  - subsystem-vendor-id: 00008086
  - device-id: 000054f0
  - vendor-id: 00008086
  - device-name: 'CNVi: Wi-Fi'
  - subsystem-name: 'Wi-Fi 6 AX101NGW'
- This is positive PCI enumeration evidence for the exact requested adapter: PCI 8086:54F0, subsystem 8086:0244, function 00:14.3. It does NOT prove driver attach, firmware ALIVE, scan, WPA2 or network functionality.
- Confirmed preflight parser defect in the preserved R4 offline/preflight.sh:
  - grep -Eiq 'pci8086,54f0' expects the wrong compatible spelling/order; the actual string starts pciex8086,54f0 and includes .8086.244.0.
  - The subsystem AWK parser assumes legacy name='subsystem-*' followed by a separate value=... line. The real output uses direct properties such as subsystem-id: 00000244 and eight-digit hexadecimal values.
  - The function check expects legacy unit-address= or PCI path forms; the real property is unit-address: '14,3'.
- Therefore the message subsystem 8086:0244 absent is a parser false negative, not evidence that the hardware is absent. The old preflight is strict but does not parse the target OS real output format.
- The production installer begins with set -Eeuo pipefail and invokes preflight.sh before install-manual.sh. The intended fail-closed ordering is retained; FIX-011 strengthens identity recognition rather than bypassing the preflight. Whether the original failed real-laptop attempt reached any later command is UNVERIFIED because a full install log was not supplied.

## FIX-011 — parse one illumos prtconf Node and keep installer acceptance fail-closed

- Fixes: INC-203, the post-RUN203 real-laptop installation preflight false negative.
- run106-support/fix011/preflight.sh replaces basename/global-grep logic with a private mktemp capture of prtconf -pv, then calls a strict Python Node parser. It prints PREFLIGHT=PASS only after parser success; all missing tools, command errors, incomplete properties and identity conflicts remain PREFLIGHT=NOT_PROVEN with nonzero exit.
- run106-support/fix011/verify-ax101-prtconf.py parses explicit Node 0x... block boundaries and properties scoped to each block. It supports both illumos direct property: value output and legacy name='property' followed by value=... output. Hex IDs are normalized numerically (including eight-digit values and optional 0x); it requires vendor 8086, device 54F0, subsystem vendor 8086, subsystem ID 0244, unit-address 14,3 and compatible pciex8086,54f0.8086.244.0 in exactly one Node. Conflicting duplicate properties and multiple matching nodes are rejected. The parser never combines values from neighboring nodes.
- The actual diagnostic sample is retained as run106-support/fix011/tests/fixtures/prtconf-ax101-node-000009.txt, including the neighboring PCI root port and Realtek device to demonstrate Node scoping.
- run106-support/fix011/tests/fixtures/install.sh is pinned by SHA-256 to the reviewed production installer bytes (ec0ffd2e02a88216c6809451ab1518c51565bde90af29b1a0bf5b87a3a2fca15) for the integration test. The test copies that script and substitutes only the external command outputs and following scripts.
- run106-support/fix011/tests/test-ax101-prtconf.py tests the actual Node-format fixture, legacy name/value compatibility, parser Python syntax, preflight shell syntax, 15 negative controls (foreign PCI IDs, each absent required property, mismatched subsystem/compatible/function, split Node properties and ambiguous duplicate Node) and the real preflight/install fail-closed path. The failed identity must stop before install-manual.sh; a marker file makes any accidental manual-install invocation observable.
- run106-support/apply-r4-dtrace-stability.py applies FIX-011 to the verified R4 overlay after preserving the original source archive SHA. It installs the preflight/parser/bilingual documentation, adds the regression fixture/test, chains the test after the original offline gate's five negative controls, sets executable mode on the shell preflight and refreshes the overlay manifest and nested SHA256SUMS.
- run106-support/tests/test_prepare_builder_r4_overlay.py is extended to copy the FIX-011 support tree into its isolated fixture, run the production overlay applier, and execute the existing offline gate entry point. This is part of the already existing host Step 5; no workflow step is skipped.
- run106-support/package-run153-r4.py executes the overlay offline-gates regression during actual packaging, stores evidence/fix011-prtconf-regression.log, adds the parser to the bundle root, retains all FIX-011 source/test/fixture files and records FIX011_PRTCONF_NODE_PREFLIGHT in the manifest regression evidence.
- run106-support/verify-run153-r4-bundle.py requires the parser, FIX-011 source and fixture files, evidence log and all result markers. It compares the root installed preflight/parser with their verified overlay copies and compares the source copies of tests/fixtures/docs with the extracted overlay; it also verifies the installer fixture is byte-identical to the packaged install.sh. Existing exact kernel, firmware API77, ELF64/AMD64, DTrace, manifest, SHA256SUMS and physical NOT_RUN checks are unchanged.
- Local candidate validation performed before creating the FIX-011 commit:
  - python3 -m py_compile for the PCI identity parser and regression test — exit 0.
  - bash -n run106-support/fix011/preflight.sh — exit 0.
  - Direct real-format fixture: AX101_NODE=0x000009 and AX101_IDENTITY=PASS.
  - AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=15/15 PASS.
  - AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS.
  - Actual R4 overlay applier: RUN153_R4_DTRACE_STABILITY_OVERLAY=PASS; qualified consumers=15; raw arguments PASS; post-overlay manifest and SHA256SUMS PASS; original R4 archive unchanged.
  - Existing offline installer gates retained: OFFLINE_INSTALL_ORDER, ATTACH_ALIVE_GATES, BUNDLE_INTEGRITY_GATES and ROLLBACK_EBUSY_SAFETY PASS; OFFLINE_GATES_NEGATIVE_CONTROLS=5/5 PASS; RUN153_OFFLINE_GATE_TESTS=PASS.
  - These are local host/source-overlay checks. The workflow Step 5, target native build, final bundle generation and independent verifier for FIX-011 remain pending the next single CI run.
- Unchanged invariants: AX101 PCI 8086:54F0 / subsystem 8086:0244 / function 00:14.3 / revision 0x370 / RF ID 0x10c000 / SO / HR1 / iwx_cfg_so_a0_hr_b0; firmware iwx-so-a0-hr-b0-77 API77; kernel illumos-c893fd03ad/amd64; all pinned dependency commits; production main; concurrency group and cancel-in-progress: false; hourly automation stays disabled. No driver production C source, linker flags or driver acceptance gate is weakened.
- This FIX-011 source/test/journal change is intended as one atomic commit on ax101-r5-integration-validation. The authoritative commit SHA is the resulting RUN204 head_sha; it cannot be embedded in its own commit tree.
- Next action: after rechecking validation/main HEAD and all queued/in-progress/waiting Actions, push exactly one combined FIX-011 commit and let its push create one sequential RUN204. No manual workflow_dispatch, rerun or parallel build.

## Матрица после RUN203 и перед RUN204

| Проверка | Статус | Доказательство |
|---|---|---|
| RUN203 native build / link / ELF | PASS | RUN203 job 141300895727, step 6 and guest evidence |
| RUN203 offline bundle | PASS | Artifact 15305897268; independent verifier PASS; bundle SHA dc38b338... |
| Target OpenIndiana kernel | PASS | RUN203 target-kernel-identity.txt: illumos-c893fd03ad |
| FIX-011 parser against supplied prtconf fixture | PASS — local regression only | 15/15 negative controls; exact Node 0x000009 positive |
| Preflight / installer rejection on bad identity | PASS — local integration only | 2/2 fail-closed controls; manual installer marker remains absent |
| Actual laptop PCI enumeration | PASS | User-provided prtconf -pv Node 0x000009 shows AX101 8086:54F0 / 8086:0244 / 14,3 |
| Physical PCI driver attach / firmware ALIVE | NOT RUN / UNVERIFIED | CI devfsadm attach failure remains; no new attach log provided |
| Physical scan / WPA2 / DHCP / DNS / Internet | NOT RUN / UNVERIFIED | No physical operational Wi-Fi evidence provided |


## INC-204 — RUN204 host regression stopped on a missing sys import in the FIX-011 integration harness

- UTC workflow completion: 2026-11-29T13:08:38Z.
- RUN: 204; run_id=46265871286; attempt=1; head_sha=92a1709e4b038bbf326d1374689c2f000398b8d8; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46265871286
- Job build-iwx: ID=141355585856; conclusion=failure. Job package-recovery: ID=141355586973; skipped.
- Step outcomes: steps 1–4 success; step 5 "Test CI diagnostics and exact replay checker harness" failure; step 6 "Run the single exact October 30 OpenIndiana guest build" skipped; step 7 evidence capture success; step 8 upload success; post-checkout and complete job success.
- Diagnostic artifact: ID=15312182053; name=AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46265871286; size=2,292,819 bytes; GitHub digest and independently computed SHA-256 both equal d6a7089d07ff1dfe819f92f88b1a01758bab791c5cbad1b6598a830089f3a5ba. ZIP integrity: unzip -tq reported no errors. It contains 13 host evidence files; guest-artifacts.tar.gz is absent because the VM step was skipped.
- Exact failure: NameError: name 'sys' is not defined. Traceback in job build-iwx points to run106-support/tests/test_prepare_builder_r4_overlay.py, line 329, in main(), at sys.executable used to launch the FIX-011 overlay applier. The module imported subprocess and tarfile but omitted sys.
- Last workflow command: python3 run106-support/tests/test_prepare_builder_r4_overlay.py; exit code 1. Failure stage: host regression harness, before OpenIndiana guest build.
- Confirmed successful host checks before this failure: scanfix adapter tests 17/17; QID negative controls 8/8; adapter negative controls 6/6; raw-argument controls 4/4; earlier native diagnostics, exact-tree and transfer validation completed successfully in the same step. The traceback happened before the new FIX-011 target-preflight integration checks could be reached.
- Native C compilation, OpenIndiana boot, exact kernel guest preflight, DTrace target compiler, linking, ELF, module lifecycle and offline package generation were NOT RUN in RUN204. Do not classify this as a PCI parser failure or a native-build failure.
- RUN204 commit introduced the integration test call to sys.executable while test_prepare_builder_r4_overlay.py did not import sys. This is a host test harness defect; the FIX-011 Node parser and preflight source were not reached or disproven by RUN204.
- No new laptop evidence was collected by RUN204. The user's prtconf -pv Node 0x000009 still proves AX101 PCI enumeration only. Physical attach, firmware ALIVE/NVM/RF, scan, WPA2, TX/RX, DHCP, DNS and Internet remain NOT RUN / UNVERIFIED.

## FIX-011-R1 — add the missing sys import to the overlay integration test

- Corrects INC-204 / RUN204. The single source change is run106-support/tests/test_prepare_builder_r4_overlay.py: add import sys alongside the existing standard-library imports, because the test invokes the production overlay applier using sys.executable.
- No parser, preflight, installer, overlay inventory, target kernel, firmware, driver C source or acceptance gate is changed in this correction.
- Regression expectation: existing workflow host step 5 runs python3 run106-support/tests/test_prepare_builder_r4_overlay.py; with the import present it must reach the new overlay-apply/offline-gate checks, assert AX101_PRTCONF_NODE_SCOPE=PASS, AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=15/15 PASS, AX101_PREFLIGHT_INSTALL_FAIL_CLOSED=2/2 PASS, and then proceed through the existing full prepare-builder regression. Target CI evidence remains pending RUN205.
- The previous FIX-011 parser/preflight implementation remains in the same validation history and is not rolled back. Existing offline gates and all earlier acceptance tests remain mandatory.
- This corrective source change and this journal entry form one commit. The next build must be a single sequential RUN205 after the validation HEAD, main, queued/in-progress/waiting Actions and global concurrency are rechecked.
- Invariants preserved: AX101 8086:54F0 / subsystem 8086:0244 / function 00:14.3; firmware API77; target kernel illumos-c893fd03ad/amd64; pinned Solnix, illumos-gate and builder; production main untouched; global concurrency group and cancel-in-progress=false unchanged; hourly automation remains DISABLED.

## Матрица после RUN204

| Проверка | Статус | Доказательство |
|---|---|---|
| FIX-011 parser direct-format fixture | NOT RUN in CI | RUN204 host step failed before FIX-011 integration test |
| FIX-011 negative controls 15/15 | NOT RUN in CI | test_prepare_builder NameError occurred before offline gate runner |
| Preflight/install fail-closed 2/2 | NOT RUN in CI | same host harness failure |
| OpenIndiana kernel match | NOT RUN | guest step 6 skipped |
| Native compile / link / ELF | NOT RUN | guest step 6 skipped |
| Offline bundle | NOT CREATED | no guest artifacts |
| Laptop PCI enumeration | PASS | user-provided prtconf Node 0x000009 |
| Physical attach / firmware / scan / network | NOT RUN / UNVERIFIED | no new device logs |



## INC-205 — RUN205 FIX-011 overlay applier stopped because the helper omitted shutil

- UTC workflow completion: 2026-11-29T13:11:32Z.
- RUN: 205; run_id=46266123894; attempt=1; head_sha=fdadf3765d1af5ed457a7bf7240b22edeb608bcf; branch=ax101-r5-integration-validation.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46266123894
- Job build-iwx: ID=141356371501; conclusion=failure. package-recovery: ID=141356373046; skipped.
- Steps 1–4 success; step 5 host regression failure; step 6 OpenIndiana guest build skipped; steps 7–8 evidence capture and upload succeeded.
- Diagnostic artifact ID=15312152553; name=AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46266123894; size=2,294,128 bytes; GitHub digest and independently computed SHA-256 both equal 38696ad375c6181b890dc6082755eb8089dfaeb9be2f4fa66201862532f49b72. Outer ZIP CRC: PASS; 13 host evidence files; no guest-artifacts.tar.gz because step 6 was skipped.
- Last failing workflow command: python3 run106-support/tests/test_prepare_builder_r4_overlay.py; exit code 1. The previously corrected missing sys import worked: test_prepare_builder reached the actual R4 overlay applier invocation.
- Exact nested failure: run106-support/apply-r4-dtrace-stability.py, line 118 in apply_fix011_preflight(), called shutil.copy2(source, target); NameError: name 'shutil' is not defined. The applier's original imports did not include shutil, but FIX-011's new helper used it to stage the preflight/parser/tests/docs into the extracted R4 overlay.
- This is a host-side FIX-011 overlay application failure, not a DTrace failure, parser test failure, target OpenIndiana failure, native C compile/link failure or packaging checksum failure. New FIX-011 parser/installer integration test still was not reached.
- Confirmed successful checks before this exception include exact transfer preparation, native diagnostics regression, exact-tree checker, Python 3.9 overlay, scanfix adapter 17/17, QID negative controls 8/8, adapter negative controls 6/6 and DTrace raw-argument controls 4/4. The overlay applier was invoked only after those gates.
- RUN205 did not boot the OpenIndiana VM. Kernel identity, target DTrace compile, C compilation, linking, ELF, controlled modload/unload, and offline bundle creation are NOT RUN in RUN205. Preserve RUN203 native success separately; do not transfer it to RUN205.
- Laptop evidence is unchanged: user-provided prtconf Node 0x000009 proves exact AX101 PCI enumeration only. Physical attach, firmware ALIVE/NVM/RF, scan, WPA2, TX/RX, DHCP, DNS and Internet remain NOT RUN / UNVERIFIED.

## FIX-011-R2 — import shutil for the overlay preflight staging helper

- Corrects INC-205 / RUN205.
- run106-support/apply-r4-dtrace-stability.py: adds the standard-library import shutil required by apply_fix011_preflight() for shutil.copy2. No other behavior is changed.
- The previous corrective import sys in test_prepare_builder_r4_overlay.py is retained; RUN205 proves that the test now reaches the applier instead of failing at the test harness call site.
- Existing regression path remains: the overlay integration test invokes the production applier, then executes tests/test-run153-offline-gates.py; that runner preserves the original five offline negative controls and then invokes the FIX-011 PCI parser / preflight / installer fail-closed suite.
- Expected results for the next run remain: AX101_PRTCONF_NODE_SCOPE=PASS; identity negative controls 15/15; preflight/install fail-closed 2/2; original offline gates 5/5; then existing builder preparation/transfer gates. These are pending RUN206 and are not claimed PASS in this journal entry.
- This correction, together with the journal append, is one commit on the validation branch. The next run is exactly RUN206 after checking validation/main HEAD, all queued/in-progress/waiting workflows, and the global concurrency slot.
- All AX101 identity, firmware API77, target kernel, pinned dependencies, production branch, global concurrency and disabled automation invariants remain unchanged.

## Матрица после RUN205

| Проверка | Статус | Доказательство |
|---|---|---|
| FIX-011 integration harness | PARTIAL | test_prepare_builder reached actual overlay applier after FIX-011-R1 |
| Overlay application | FAIL | NameError: missing shutil import at apply_fix011_preflight |
| PCI parser direct-format regression | NOT RUN in RUN205 | applier failed before test-run153-offline-gates invocation |
| PCI identity negative controls 15/15 | NOT RUN in RUN205 | same |
| Preflight/install fail-closed 2/2 | NOT RUN in RUN205 | same |
| OpenIndiana kernel match / native build | NOT RUN | guest step 6 skipped |
| Offline bundle | NOT CREATED | no guest evidence |
| Laptop PCI enumeration | PASS | user's prtconf Node 0x000009 |
| Physical attach / firmware / Wi-Fi | NOT RUN / UNVERIFIED | no physical operational logs |



## RUN206 — native guest build and the pre-existing FIX-011 host gate completed successfully

- RUN: 206; run_id=46266300050; attempt=1; branch=ax101-r5-integration-validation; head_sha=15fc3027d7b9c619e5e997039299619bd5112d19.
- Workflow: https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/46266300050
- Job build-iwx: ID=141356910122; conclusion=success. Job package-recovery: ID=141356911402; conclusion=skipped (not a failure).
- Steps 1–8, post-checkout step 16 and complete-job step 17: SUCCESS. In particular step 5 host regression SUCCESS, step 6 exact OpenIndiana guest build SUCCESS, step 7 evidence capture/package SUCCESS, step 8 artifact upload SUCCESS.
- Artifact ID=15313815350; name=AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4-46266300050; size=8,466,629 bytes; GitHub digest sha256:624371f50a343e3611a6d09803d9ef2aa52d4adfb6c270cf57b4800b5a7ef78d. Artifact was downloaded and independently hashed; local SHA-256 matched that digest exactly. Outer archive contains 252 files and unzip -tq reports no CRC errors.
- RUN206 inner offline bundle: AX101-OpenIndiana-Hipster-2026.10-RUN153-OFFLINE-PATCH-R4.zip; size=3,233,284 bytes; SHA-256 bccad169fb0311ed0276de4fe4252c3caba4778f46dc2a592806b57da75ac1f8. Inner ZIP CRC passes. The packaged independent report RUN153-R4-OFFLINE-VERIFY.txt states ZIP_CRC=PASS, MANIFEST_FILES=152, SHA256SUMS_COVERAGE=PASS, FIRMWARE_API77_SHA256=PASS and MODULE_ELF64_X86_64=PASS. Extracted root SHA256SUMS was also checked independently against every file and passed.
- Last packaging command shown by the workflow is python3 run106-support/package-run153-r4.py; packager exit 0, OFFLINE_BUNDLE_VERIFY=PASS. It emitted OFFLINE_BUNDLE_SHA256=bccad169fb0311ed0276de4fe4252c3caba4778f46dc2a592806b57da75ac1f8.
- RUN206 host FIX-011 evidence on commit 15fc: RUN153_OFFLINE_GATE_TESTS=PASS; original offline-gate negatives 5/5; AX101 Node-scope parser PASS; older parser negative-control set 15/15; preflight/installer fail-closed 2/2. This was the 15-control revision present on the RUN206 commit; it is not evidence that the later expanded 21-control suite has run in CI.
- Target guest identity: OPENINDIANA_GUEST_KERNEL=illumos-c893fd03ad, TARGET_LAPTOP_KERNEL=illumos-c893fd03ad, KERNEL_MATCH=PASS; guest reports OpenIndiana Hipster 2026.10.
- Target DTrace actual OpenIndiana compiler: RUN153_R4_DTRACE_COMPILE=PASS; DTrace raw arguments and negative control PASS; source integration PASS. Existing scanfix adapter tests: 17/17, QID negative controls 8/8, adapter negative controls 6/6; RUN189 preparation regression 9/9 and preparation negative controls 7/7.
- Native C compilation, linking and ELF inspection: PASS. Guest native-gmake exited 0; module iwx is 432,728 bytes, ELF64 little-endian ET_REL EM_AMD64, dependency misc/mac; SHA-256 95b88ff0311f5b1fe4d2731d1274037613dcf963bbded57ad3df37db268d2a19. Controlled modload and modunload PASS.
- Firmware iwx-so-a0-hr-b0-77, API77, SHA-256 bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8.
- ELF has TEXTREL (ELF_TEXTREL_PRESENT=YES); the relocation-policy review remains OPEN. Guest also reported devfsadm: driver failed to attach: iwx and attach return status 1, despite controlled module load/unload. This does NOT prove physical PCI attach. Physical PCI attach, BAR/DMA/interrupts on the laptop, firmware ALIVE/NVM/RF, physical scan, WPA2, TX/RX, DHCP, DNS, Internet, reconnect, reboot persistence and long-duration stability remain NOT RUN / UNVERIFIED.
- RUN206 was already created from commit 15fc before the present full-compatible-list refinement. Do not report the pending parser/21-control changes below as having run in RUN206; their next CI validation is RUN207.

## FIX-011-R2 — complete illumos compatible aliases, authoritative full prtconf fixture and strict negative controls

- Continues the two confirmed import incidents already recorded as INC-204 (missing sys in test_prepare_builder_r4_overlay.py) and INC-205 (missing shutil in apply-r4-dtrace-stability.py). Both imports are present on base commit 15fc. RUN206 step 5 and the end-to-end overlay preparation regression prove that the host harness now reaches and completes the R4/host gates; the overlay applier shutil.copy2() stage was separately exercised locally with 6/6 files copied.
- Actual source diagnostic текст2(2).txt was retrieved from the user's Library file and independently hashed: SHA-256 63a158d0e04e9322828a42bccb0de7f0b0f565581050c4c78253c1be967dcc8a. It contains the target PCI Node 0x000009 and the exact numeric properties. A second full laptop capture, ax101-preflight-20261123-170733.txt, SHA-256 649f712fde39af52389ac28b753a3729be58d1105b96202aa4f0acfa46ce9bcb, contains Node 0x000008, the complete AX101 Node 0x000009, and neighboring Node 0x00000a. These observations prove PCI enumeration only.
- Target Node 0x000009: ACPI \_SB_.PC00.CNVW; vendor/device 00008086:000054f0; subsystem vendor/device 00008086:00000244; unit-address 14,3; class-code 00028000; compatible property contains 15 aliases, including both full forms pciex8086,54f0.8086.244.0 / pciex8086,54f0.8086.244 and pci8086,54f0.8086.244.0 / pci8086,54f0.8086.244, followed by device-only and class aliases; device-name CNVi: Wi-Fi; subsystem-name Wi-Fi 6 AX101NGW.
- The committed fixture run106-support/fix011/tests/fixtures/prtconf-ax101-node-000009.txt is expanded to the full Node8/Node9/NodeA extract, including the real compatible alias list, surrounding properties and neighboring Intel devices. It no longer abbreviates the property with + .... Fixture content SHA-256 98c2cc772afb063606cc7091c99330bc0768f3d3e0dcb6605bf59f0fcce406cb.
- run106-support/fix011/verify-ax101-prtconf.py now extracts every quoted token from the entire compatible property, rather than taking only its first quoted alias. It requires at least one complete PCIe/PCI vendor/device/subsystem-qualified alias for 8086:54F0 / 8086:0244; an incomplete device-only alias or partial subsystem suffix is insufficient. Any full subsystem-qualified alias for that same vendor/device that contradicts 8086:0244 causes a fail-closed rejection. The four numeric PCI properties, unit-address 14,3, compatible evidence and unique Node must still all match within one Node. Eight-digit illumos hex values are normalized numerically. Multiple matching Nodes remain ambiguous and are rejected.
- Parser imports explicitly include Optional from typing; the parser uses only standard-library modules (re, sys, pathlib, typing). No third-party Python dependency or pinned dependency was added or updated.
- run106-support/fix011/tests/test-ax101-prtconf.py now uses line-aware Node9 property replacement/removal helpers. This preserves actual illumos whitespace (two spaces after colon) and asserts a single property line was changed/removed, preventing silent no-op mutations in negative controls. The suite covers the full actual positive fixture, subsystem-qualified compatible alias appearing after a generic alias, legacy name/value prtconf representation, one-node-only property scope, empty/corrupt output, and 21 negative controls:
  1) foreign vendor; 2) foreign device; 3) foreign subsystem vendor; 4) foreign subsystem device; 5) wrong function/unit address 14,2; 6) wrong unit address 15,3; 7–12) each mandatory vendor/device/subsystem-vendor/subsystem/compatible/unit-address property missing; 13) properties split across different Nodes; 14) duplicated full AX101 node (ambiguous); 15) all neighboring Intel Nodes with target Node removed; 16) generic-only compatible; 17) wrong subsystem-qualified compatible; 18) partial compatible suffix; 19) every AX101 compatible alias changed to a wrong device; 20) empty input; 21) malformed/truncated input. Every negative invocation must exit unsuccessfully and print AX101_IDENTITY=NOT_PROVEN.
- Installer fail-closed integration test retains the exact production install.sh SHA-256 fixture guard ec0ffd2e02a88216c6809451ab1518c51565bde90af29b1a0bf5b87a3a2fca15. It makes fake prtconf return the mismatched device and records any invocation of install-manual.sh, register-driver.sh, load-and-verify-attach.sh or physical-ax101-validation.sh; expected outcome is PREFLIGHT=NOT_PROVEN and no post-preflight action log.
- The existing builder preparation harness expected parser marker is updated to AX101_PRTCONF_IDENTITY_NEGATIVE_CONTROLS=21/21 PASS; import sys is retained. The base applier import shutil is retained from RUN205. Existing offline gate continues to invoke the FIX-011 parser/integration suite; original offline acceptance and negative controls remain unchanged.
- Local pre-commit validation on the full captured fixture: both original laptop diagnostic files emitted AX101_NODE=0x000009, PCI 8086:54F0, subsystem 8086:0244, function 00:14.3, AX101_IDENTITY=PASS, exit 0. Reordered compatible aliases with generic ID first and subsystem-qualified ID second PASS. Parser negatives 21/21 PASS. Preflight/installer fail-closed 2/2 PASS. Original offline-gate negatives 5/5 PASS. RUN153_OFFLINE_GATE_TESTS=PASS. Python compilation of parser and FIX-011 tests PASS. bash -n of affected shell scripts PASS. Existing builder/apply regression PASS; applier copies 6/6 files, repeated overlay application is deterministic, original source archive SHA256 remains unchanged. Tests use temporary paths and include paths containing spaces. These are local pre-commit results; the expanded 21-control run remains pending RUN207.
- Import audit completed for the changed/used Python path: test_prepare_builder_r4_overlay.py imports sys for sys.executable; apply-r4-dtrace-stability.py imports shutil for shutil.copy2; FIX-011 parser and test modules import their referenced standard-library modules explicitly. No external Python package dependency was introduced.
- No driver C source, AX101 PCI identity, firmware API77, target kernel, Solnix/illumos/builder pins, global workflow concurrency, production main, offline installer acceptance gates, DTrace compile gate, scanfix/QID/mbuf/DMA gates or original R4 overlay ZIP was modified.
- The combined FIX-011-R2 parser, complete real fixture, expanded tests, builder marker and this journal append are committed together in one validation-branch commit. The resulting commit SHA is recorded by the subsequent RUN207 workflow head SHA; no journal-only commit is made.
- Global concurrency remains ax101-run106-exact-october30-openindiana-global with cancel-in-progress: false. Hourly automation 6b0b576300c08191af9847834154586f remains DISABLED.
- Next CI is RUN207 (not RUN206: RUN206 already completed successfully on parent commit 15fc3027...). Verify the new head SHA, main SHA, all repository active/queued/waiting runs and automation state before a single validation-branch ref update. RUN207 must prove the 21/21 parser negatives through the real host workflow before the single guest native build.

## Матрица состояния после RUN206 / до RUN207

| Проверка | Статус | Доказательство |
|---|---|---|
| Exact target kernel | PASS | RUN206 target-kernel-identity.txt, illumos-c893fd03ad |
| Target DTrace compile | PASS | RUN206 guest log RUN153_R4_DTRACE_COMPILE=PASS |
| Native C compilation | PASS | RUN206 guest native-gmake exit 0 / stage-status.tsv |
| Linking / ELF64 AMD64 | PASS; TEXTREL review open | RUN206 ELF inspection PASS; TEXTREL present |
| Controlled module modload / modunload | PASS | RUN206 guest KRTLD_NATIVE_MODLOAD=PASS, KRTLD_CONTROLLED_UNLOAD=PASS |
| Offline bundle | PASS | RUN206 inner bundle SHA bccad169...; ZIP CRC and SHA256SUMS independently checked |
| FIX-011 parser | PASS on real fixture locally; 21-control CI pending | Node 0x000009, both full captures; local 21/21; RUN207 pending |
| Physical PCI attach / firmware ALIVE/NVM/RF / scan / WPA2 / TX/RX / DHCP / DNS / Internet | NOT RUN / UNVERIFIED | RUN206 devfsadm: driver failed to attach: iwx; no physical Wi-Fi session log |
