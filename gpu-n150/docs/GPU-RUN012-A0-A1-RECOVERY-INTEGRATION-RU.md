# GPU-RUN012 · A0/A1 recovery integration checkpoint

**Дата:** 23 декабря 2026 г.  
**Исходная ветка:** `agent/oi-intel-n150-gpu`  
**Исходный remote HEAD:** `12ca18aed641160c3749c2f8a59008b0ce043a8a`  
**Решение владельца:** полное продолжение RUN012, A0/A1, GitHub Actions и дальнейшая квалификация разрешены.

## Восстановление входов

Проверены SHA-256 трёх указанных владельцем материалов:

| Материал | SHA-256 | Результат |
|---|---|---|
| `GPU-RUN012-A0-A1-WORKFLOW-EXPERT-REVIEW-v3.zip` | `f1955f29852ea5b339caf0c69a614e96798843f3c6d7d8973c592a2b6a8c553b` | PASS |
| `GPU-RUN012-RECOVERY-LOCAL-COLLECTOR-FIXES.zip` | `d6dbbe4b115c3720ab0ea23802d34a1a31a5f7c4163fecad420e3a6353f51efa` | PASS |
| `GPU-RUN012-RECOVERY-LOCAL-COLLECTOR-FIXES.patch` | `0e0d88a4157527c33e6596298d91963a4e0b4312c39331ed5c4cfc280d637c60` | PASS |

Внутренние SHA-манифесты архивов проверены: v3 36/36, recovery 28/28. Recovery patch применён только к отдельной распакованной v3 staging-копии, не к удалённой ветке. Все 10 затронутых им файлов совпали побайтно с соответствующими файлами recovery ZIP. Исходная ветка и рабочий HEAD на этом этапе не переписывались.

## Интегрированные изменения

- Collector сохраняет частичные диагностические данные, но возвращает ошибку для любого обязательного отсутствующего/пустого ввода, неудачного инструмента и `OSError`; старый `outputs/` очищается до нового запуска.
- `object_dep_pairs.py` и независимый inspector проверяют конкретные пары `.o/.d`, пустые файлы, symlink, orphan/missing pair, принадлежность объектам модуля и соответствие фактических linker argv заявленному inventory.
- Native compile rules используют генерацию dependency-файлов через выбранные `COMPILE=$(COMPILE.tu)` и `DEPFLAGS=-MD -MF`. Фактическое поведение pinned OpenIndiana `dmake` ещё должно быть подтверждено нативным гостевым запуском.
- Workflow вызывает тесты полноты `.o/.d` и компилирует новые проверки.
- Ошибочная ссылка на отсутствующее локальное действие `./.gpu-vm` заменена на pinned `vmactions/openindiana-vm@b0669479e0325a25198dc7ed2a4b6089e98f91b3`.
- KVM gate fail-closed: QEMU запускается только с явным `accel=kvm`; TCG/default/fallback блокируются. В preflight добавлен реальный QMP `query-kvm` и проверка `enabled=true`, `present=true`; QMP-ответ сохраняется как evidence.
- Для action используется стандартный `github.token` с `contents: read` (без пустого token, который лишал AnyVM API-auth при поиске pinned asset).

## Локальная host-only проверка

На staging-копии, с неизменёнными базовыми helper-файлами из текущего base HEAD:

- Python unit tests: **35/35 PASS**;
- `py_compile` для всех Python-файлов `gpu-n150/ci`: PASS;
- `bash -n` для `gate_sdk_a01.sh` и `guest_a01.sh`: PASS;
- workflow YAML parse и структурные assertions: PASS.

Эти тесты не являются нативной квалификацией. В текущем Debian 13 container нет OpenIndiana guest, target SDK, штатного `dmake`, OI linker/ELF/CTF toolchain или подтверждённого KVM. Нативный `dmake` dependency generation, реальные ELF/CTF, линковка и запуск VM ещё не проверены.

## Известный KVM риск

Исторические GitHub Actions evidence: Run #58 завершился `Permission denied` при инициализации KVM; Run #63 выполнял TCG-only REPLAY и не квалифицировал нативную сборку. Новый workflow принципиально не допускает TCG. Если runner не предоставляет QEMU-процессу доступный `/dev/kvm`, A0/A1 job должен остановиться на KVM gate с сохранённой диагностикой.

## Следующий этап

1. Опубликовать интегрированные исходники/workflow отдельным fast-forward commit на разрешённой ветке и обновить `GPU-STATE.md`.
2. Создать отдельный one-shot request commit с точным `approved_head`, всеми owner GO-токенами и неизменённым legacy `gpu-n150/ci/request.json`.
3. Проверить фактический GitHub Actions run. До KVM PASS не начинать гостевую сборку; при KVM PASS выполнить A0, разобрать результаты и лишь затем A1.
4. Не объявлять RUN013/driver functionality PASS до отдельных VM и hardware gates.


## First controlled workflow attempt — 2026-12-23

Actions Run #1: [51343716847](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51343716847), request commit `e674924a330fd93380b383a365e4bba5b002afec`. The run reached host-control tests, then failed in `test_qmp_query_reads_real_protocol_exchange_and_requires_kvm`: the QMP server thread remained alive after the client returned. No owner-request validation, QEMU install, KVM preflight, OpenIndiana guest, or native build was reached. Artifact ID 17666709096; evidence ZIP SHA-256 `24c3deb6f6bc5da58535a2b60277f67ae5c56753e4a22e64d8710b5406da3837`.

Root cause: `socket.makefile()` retains the underlying descriptor; `qmp_query_kvm()` closed the socket object without closing its file stream. The fix explicitly closes the stream before the socket in `finally`. The first request remains immutable and recorded as consumed. A second request uses a fresh request path and ID with logical attempt 2; each GitHub Actions run must still have `run_attempt == 1`.


## Second controlled workflow attempt — 2026-12-23

Actions Run #2: [51345329824](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51345329824), request commit `8787a2875d2a01a05f37d06911b9f5785078eb30`. QMP host tests now passed 6/6. The step then failed because `tee` could not open `evidence/host-control-tests.log`: the workflow created `evidence/` before `actions/checkout` with `clean: true`, and checkout removed the directory. All later tests, request validation, QEMU, KVM, VM and native build were skipped. Partial artifact ID 17668430560; uploaded archive SHA-256 `2910abb0585da7197e6a06ac668a686bf4be37f9e1e07737799b868f68182544`.

Fix: move the evidence initialisation step after checkout and add a regression asserting the ordering. The second request remains immutable and consumed. The next one-shot request uses path `run012-a01-retry-2.json`, ID `RUN012-A01-OWNER-GO-RETRY-2`, logical attempt 3; its Actions run must still have `run_attempt=1`.


## Run #3 — apt package index rotation (2026-12-23)

Run [51346625027](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/51346625027) passed all host controls and owner-request validation. It failed only in QEMU runtime installation: the runner's baked-in apt indices selected noble-updates packages ending in `0ubuntu1.18`, but those package URLs returned HTTP 404 from `security.ubuntu.com`. This was a package-index freshness failure, not a KVM or driver failure. KVM, VM, A0 and A1 were not run. Partial evidence artifact 17668406473, SHA-256 `84bd1455a0e0e883a5922fbbeed43504940aa06cbdb43b0473f31c4c379685ed`.

The workflow now explicitly runs `apt-get update` with retries before installing QEMU packages and installs with `Acquire::Retries=3`. Retry-3 uses a fresh one-shot request path and logical attempt 4; previous requests remain immutable.
