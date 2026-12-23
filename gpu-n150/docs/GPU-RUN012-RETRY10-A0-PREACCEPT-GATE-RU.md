# GPU-RUN012 — RETRY-10: независимый A0 pre-A1 gate

**Дата:** 24 декабря 2026 г.  
**Назначение:** исправить порядок A0/A1: модифицированный A1 не должен начинаться до независимой приёмки контрольной A0.

## Исходный дефект порядка

В прежнем guest_a01.sh выполнялось:

    build_one A0
    build_one A1

Полная статическая ELF/CTF и object/dependency inspection выполнялась отдельным host step только после гостевой сборки обеих конфигураций. Поэтому A1 мог начаться даже при дефекте A0. Это противоречило требованию Project Owner: A0 должен быть завершён и независимо принят до начала A1.

Run #9 (51420503137) запущен до внесения этого gate и не содержит новую проверку. Его результат остаётся самостоятельным; ему не приписывается проверка, которой не было в его checkout.

## Реализованное исправление для следующего immutable request

### Порядок в guest

Теперь в gpu-n150/ci/guest_a01.sh зафиксирована последовательность:

    build_one A0
    step A0-independent-gate python3 -I -B "$C/inspect_a0_guest.py" "$work" "$E"
    build_one A1

Поскольку guest script использует set -Eeuo pipefail и helper step возвращает исходный код команды, ненулевой результат A0 gate завершает guest до первого вызова build_one A1. В отчёте сохраняются stdout/stderr, команда, exit code и JSON receipt.

### Что независимо проверяет A0 inspector

Новый gpu-n150/ci/inspect_a0_guest.py:
- проверяет неизменность всех записей полного A0 source export по SHA-256;
- запускает fail-closed object_dep_pairs.scan_tree() по реальному Intel build tree;
- требует полные непустые regular .o/.d sibling pairs, без symlink/пустых/orphan-файлов;
- подтверждает 158 headless и 292 display TU/object counts;
- подтверждает отрицательный контроль: семь A1-only ADL-N .o отсутствуют в A0;
- записывает отдельные A0-all-module-object-files.sha256 и A0-all-module-dependency-files.sha256 в evidence и сохраняет count + SHA их содержимого;
- требует ровно шесть успешных Solaris ld -m link invocations;
- сверяет фактические .o в каждом linker argv с полным A0 inventory, правильным module prefix и working directory;
- требует непустые linker maps, точные map SHA-256 и size receipts;
- проверяет шесть итоговых ELF64 AMD64 relocatable kernel modules, SUNW_KMOD, ожидаемые NEEDED providers, _init/_info/_fini symbols и допустимый набор x86_64 relocations;
- отдельно проверяет CTF .SUNW_ctf в drm_core и наличие drm_device в ctfdump -t;
- связывает Rust drm_module.a, Cargo dep-info/source trace, Rust link map, link argv и финальный A0 drm_core ELF по SHA;
- повторно фиксирует отрицательный Rust control: gem_reservation_owner.rs не должен появляться в A0.

Inspector собирает отдельный JSON даже при отдельных FAIL: A0-independent-acceptance.json. Общий PASS возможен только при PASS всех перечисленных проверок.

### Финальная host inspection

gpu-n150/ci/inspect_a01.py теперь требует этот JSON, проверяет schema, source_set=A0, result=PASS и пустой список failures. Отчёт общей приёмки включает полный A0 guest receipt. Отсутствие или FAIL receipt блокирует общий A0/A1 PASS.

### Regression / workflow wiring

test_a01_contracts.py проверяет:
- порядок build_one A0 < A0-independent-gate < build_one A1;
- обязательные object/dependency/linker/Rust/ELF/CTF проверки;
- изолированный Python import path для запуска с -I;
- оба A0 SHA manifests;
- обязательный receipt в финальном host inspector.

Workflow host-controls py_compile включает inspect_a0_guest.py. Обычные code/doc commits не запускают этот workflow: paths filter привязан к one-shot request JSON.

## Ключевые опубликованные изменения

- 14c3a943bf45480250c80091a5c9d0ab58cc9bd1 — initial independent A0 inspector.
- bd26f740bec6a76cd50c8679f0fa89316636d69b — gate wired strictly between A0 and A1.
- 709f5c4d8fa556e80c49fe27bc836e8c3a0538d3 — host py_compile wiring.
- 112218b38895667cfc4452b5082be261769ac8b6 — first ordering/contract regression.
- f0ef6c202bb480b0cb5a8d911665efa9fb4a3865 — evidence-root path fix.
- 6dca205b120a41e30cd8139181dc4e491ca19d04 — explicit CI sys.path for python -I.
- d5f8af9b11b4ba816647be6f5fdeb93bfa047914 — isolated import regression.
- 683f98d9c22dd0c1d32f8f168493285f0a29303f — final inspector requires guest A0 PASS receipt.
- 04809aceffb9907cea084ffd0ae20b4371a35905 — final A0-gate regression.
- c6ddc8274834d06ae2832e927b0dda2cb2e285dd — record per-file A0 object/depfile hash manifests.
- f7fee84bae7797028f44c23fc2e621fef1ca31d2 — correct newline delimiters in those manifests.
- 18f3d42e8f783fd45edeef8ff56bbeb4554af12b — regression for A0 object and dependency SHA manifests.

## Статус

**NOT YET EXECUTED.** Изменения опубликованы, но не были проверены Actions на момент создания отчёта. Они предназначены для следующего immutable RETRY-10 / logical attempt 11, после завершения Run #9.

Run #9: 51420503137, request SHA 867f418083b807c0a9a2126585f8266f990debb1. На последнем poll host controls, request validation, QEMU install, KVM preflight и source preparation были PASS; guest step всё ещё выполнялся.

**Native A0/A1:** NOT PASS.  
**VM runtime / driver load/attach:** NOT RUN.  
**Display/2D, 3D/Mesa, video decode:** NOT TESTED.  
**Physical CHUWI:** NOT TESTED.
