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

## Повторяемость A0

На чистых R03 и R04 карта DDI, дерево SDK, список пакетов, исходные контрольные суммы, оба lock и хеши провайдеров идентичны. Отличались каталоги сборки. Из файлов .o совпали 255/548. В proto совпали 24/33. Шесть основных ELF различались. Причинность для каждого байта не установлена, воспроизводимость при смене пути не заявляется.

**Контроль с постоянным путём.** В двух новых чистых VM R04 и R05 каталог `/var/tmp/oi-gpu.native` был одинаковым. Побайтно совпали 548 из 548 объектных файлов, 33 из 33 записей proto.sha256 (включая служебную proto/.gitignore) и все шесть ELF. У R04 и R05 есть отдельные ошибки в дополнительных тестах уже после формирования этих объектов. Таблица ниже позволяет проверить повтор без хранения бинарников.

| A0-R04 и R05 | Байт | SHA-256 |
|---|---:|---|
| drm_core | 17894496 | 0b5cfb8ac01231ca16ec9aa9ce9060b0f0563c7a74cc82f545956b613bb6d6d2 |
| linuxkpi | 313496 | 6630989ff4693b684a3377bfe60f8657bdc548a3ffba8f860fb6f4a9c029ddee |
| drm_helpers | 16016 | c98283fbd6f9de24a5e2d0803993f68827dc12c2f3a54a8f64a8a13e004c28dd |
| drm_kms | 745360 | 6a40fd56155620131f46a7249a83c9b4a5cf917522fb96e53819c0944ed42135 |
| i915n headless | 1430392 | 1bafbfc5580ef2a5faa4d07e0445e818cf037a6bd97e1b5eb6531e75c48eb6c6 |
| i915n display | 4393384 | d01cfdafd3e1f0c39c263419fd7d9230556c2cec9b65975f82acd821dc95491b |

Команды для двух проверенных распаковок R04 и R05

```sh
set -eu
cmp "$R04/objects.sha256" "$R05/objects.sha256"
cmp "$R04/proto.sha256" "$R05/proto.sha256"
for e in "$R04" "$R05"
do
  jq -r 'to_entries[] | [.key,.value.size,.value.sha256] | @tsv' "$e/inspection.json"
done
```

Упаковка IPS использует временные метки, Actions добавляет идентификаторы запуска. Битовое совпадение этих архивов не заявлено. Сырые суммы служебных файлов .cargo-checksum.json для build-std также зависели от порядка обхода при сериализации. Начиная с подготовки R06 упорядочены ключи и дополнительно собирается vendor-content.json. Это изменение не затрагивает исходники зависимостей.

### Принятые технические результаты A0-R06

[Job 154652742548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/job/154652742548) завершилась success. Проверены оба архива. Совпали inspection.json, objects.sha256 и proto.sha256 R04, R05 и R06. Повторно получены идентичные поставщики, 12 структур CTF и 446 полей, 729/729 UAPI, 318/318 facade и 190 успешных тестов на Linux. В нативной VM успешно выполнены все пять целей и сравнение DDI.

[Сохранённая сводка A0-R06](../evidence/A0-R06.json) содержит результаты 81 сравнения x86_64-illumos-kmod с GCC (`.gpu_abi` в двух ET_REL), хеши SDK и поставщиков, статусы, анализ частных импортов, CTF и все пять участков KFPU. Сопоставлены ширина указателя и uintptr_t (обе 8 байт), размеры, выравнивания и поля dev_ops, cb_ops, modldrv, modlinkage, ddi_dma_attr_t, ddi_device_acc_attr_t, kmutex_t, iovec, uio. Частные поля kmutex_t не читаются. Функциональные вызовы не производились.
