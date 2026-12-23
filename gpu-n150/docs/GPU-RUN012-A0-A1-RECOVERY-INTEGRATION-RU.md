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
