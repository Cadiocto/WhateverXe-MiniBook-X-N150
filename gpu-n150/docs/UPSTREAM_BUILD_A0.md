# A0 · Контрольная сборка без изменения драйвера

Первое подтверждение полного штатного цикла — [A0-R03](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866/job/154620452877). Это красная job из-за последующих проверок. Хронология повторов и текущий итог приведены в [истории](../GPU-BUILD-HISTORY.md).

## Точное основание

| Вход | Проверенный идентификатор |
|---|---|
| [illumos-drm](https://github.com/isoriano1968/illumos-drm/tree/f65a9df3079f57a8479cd1d966bcd400e5def710) | f65a9df3079f57a8479cd1d966bcd400e5def710, дерево 5b76c9ffaa7515e765dc6e778c56b5c35d144f21 |
| Linux в составе порта | 8d3ae59288f1e7d58d76558a6ee96d533bc5019f. SHA-256 списка SOURCES `e4dac5708cb4997f674630438e5e3e05c6ad18be607b3b11f79b19025b9811da` |
| illumos-ddi | e82e75d406275cb4a0bf5c23e294d87c37a9a96c. SHA-256 Cargo.lock основного дерева `22f1b1cca5e9f88e32009c86f85839ec183387c7d09e26e2b5617db640915b4f` |
| A0 SYSINC | Копия /usr/include VM. В R03 хеши drm.h и drm_mode.h совпали с закреплённым gfx-drm d109414c4f014aa86b6b6c5d15f5d53aa24c3edb |
| A0 DDI | Карта из cda5b9a49f77a86a151a20cdde0e948a49b37160 по рецепту [штатной CI](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/.forgejo/workflows/ci.yml). SHA-256 `e54803cdfbe4f9e2877594489971e24201cff4f8ba05085f7f55bb3bec8af080` |

Проверено 1579 исходных файлов до и после dmake. Состав зависимостей хранится в `Cargo.lock`, `build-std.lock` и `vendor.json` (58 каталогов R03). Nightly использует `--release --locked --target usr/src/tools/targets/x86_64-illumos-kmod.json -Zjson-target-spec -Zbuild-std=core,alloc -Zbuild-std-features=compiler-builtins-mem`. Цель — x86_64, 64-разрядные указатели, kernel code model, static, softfloat, panic abort, отключены red zone и SIMD. У LinuxKPI/i915n сохраняются `-m64 -ffreestanding -mcmodel=kernel -fno-pie -fno-pic -mno-red-zone -mno-mmx -mno-sse -mno-sse2 -mno-avx -mno-80387 -mno-fp-ret-in-387`. Действительные параметры каждой цели хранятся в `generated/usr/src/uts/intel/` и `guest.log`.

## Что выполнила VM в R03

| Команда из корня illumos-drm после myenv.sh | UTC 17 декабря, начало | rc | Результат |
|---|---|---:|---|
| `/usr/bin/dmake setup` | 19:57:00 | 0 | Подготовлены флаги и каталоги |
| `/usr/bin/dmake install` | 19:57:07 | 0 | Сборка и копирование в изолированный ROOT |
| `/usr/bin/dmake check` | 19:59:58 | 0 | ELF, списки зависимостей, таблица aliases, host-тесты, C/Rust facade |
| `/usr/bin/dmake lint` | 20:00:27 | 0 | Штатная проверка |
| `/usr/bin/dmake package` | 20:00:39 | 0 | Локальный репозиторий IPS |
| `pkgrepo -s "$PKGREPO" list` | 20:00:48 | 0 | Семь пакетов версии 0.0.2.1-2026.0.0.0 |

Две серии host-тестов сообщили 40 тестов и 1380 проверок, затем 24 теста и 839569 проверок, без отказов. Проверка facade дала 41 размер и 277 смещений без расхождений. Тесты drmadm подставляют имитации системных команд в изолированном дереве. Переключения реального драйвера не было.

### Состав

- В сборочном дереве получены drm_core, linuxkpi, drm_helpers, drm_kms, i915n отдельно в headless64 и display64, а также virtio_gpu, rdrmnull, cdrmnull, linuxkpi_selftest и drm_helpers_test. Полный список в inspection.log. Среди 548 файлов .o в intel — 158 у headless и 292 у display, 48 у linuxkpi, 41 у drm_kms, 7 у helpers, по одному у CTF core и cdrmnull. Архивы Rust ведутся отдельно от этих .o.
- У двух i915n различаются входные единицы трансляции и перечень зависимостей. В linux-inputs.txt у headless 483 строки, из них 156 с суффиксом .c, у display 791 и 288 соответственно. В `headers-used.txt` собрано 1343 пути из зависимостей, в sdk.sha256 — 7071 файл, в mapfiles.sha256 — 13 карт. Для проверки отдельных объектов следует сверять `objects.sha256`, флаги и фактическую команду компилятора.
- В `proto/root_i386/kernel/drv/amd64/i915n` R03 попал display, что установлено сравнением SHA-256. Headless квалифицируется прямо из своего build-каталога. На диск владельца ни одна версия не переносилась.
- IPS содержит driver/graphics/{drm-core,drm-helpers,drm-kms,drmadm,i915n,linuxkpi,virtio-gpu}. Внутри staging есть исходные SKL/KBL DMC. Это не доказательство наличия ADL-N firmware. См. [правила публикации](BUILD_ARTIFACTS_MANIFEST.md).

## Дополнительные проверки

После штатного цикла собираются пользовательские программы проверки UAPI, отдельно запускаются xtask facade-check, Rust hosted-тесты и статическое сравнение DDI. Результаты этих операций отделены от пяти целей dmake в `steps.tsv`. Для R03 проверка UAPI была неполной. [Разбор и исправления](BUILD_FAILURES_AND_FIXES.md) сохраняют исходную ошибку.
