# Поставщики символов ядра

## Контрольная VM · A0-R03

Набор сформирован из реальных ELF выгруженных из staging и файлов гостя на диске, без загрузки модулей. `collect.py` сохранил `providers.tsv` и отчёты нативных инструментов. `inspect_elf.py` построил списки неопределённых символов и видимых определений GLOBAL/WEAK DEFAULT/PROTECTED из `readelf -Ws`. Для каждого потребителя рассматриваются только unix, genunix и его прямые DT_NEEDED. [providers.py](../ci/providers.py) независимо перепроверяет каждый список по экспортам и анализирует приоритет. Неразрешённых сильных импортов в шести объектах R03 нет. Неопределённых слабых также нет.

| ELF | Импорт / экспорт | unix | genunix | Другие выбранные поставщики | Из unix и genunix в DDI / вне карты |
|---|---:|---:|---:|---|---:|
| drm_core | 96 / 146 | 15 | 79 | specfs 2 | 49 / 45 |
| linuxkpi | 197 / 702 | 52 | 107 | drm_core 38 | 106 / 53 |
| drm_helpers | 25 / 15 | 6 | 5 | linuxkpi 14 | 10 / 1 |
| drm_kms | 177 / 718 | 26 | 14 | drm_core 24, linuxkpi 113 | 34 / 6 |
| i915n headless | 421 / 1335 | 30 | 13 | drm_core 57, drm_helpers 12, linuxkpi 309 | 40 / 3 |
| i915n display | 853 / 2918 | 36 | 23 | drm_core 58, drm_helpers 12, drm_kms 371, linuxkpi 344, gfx_private 9 | 48 / 11 |

Два имени `makespecvp` и `specfind` встречаются в наборах экспортов unix и fs/specfs. Первичный `resolution.tsv` показывает обоих кандидатов. По [kobj_lookup_all](https://github.com/illumos/illumos-gate/blob/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67/usr/src/uts/common/krtld/kobj.c#L3403-L3434) прямые зависимости проверяются раньше primary modules. Для `drm_core` ожидаемый выбор — fs/specfs, что согласуется с его DT_NEEDED и [определениями](https://github.com/illumos/illumos-gate/blob/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67/usr/src/uts/common/fs/specfs/specsubr.c#L224-L408). Это статический вывод по закреплённому загрузчику. Привязка живого ядра не измерялась.

В A0 карта DDI содержит 437 объявлений EXTERN, 436 уникальных имён. `strdup` объявлен дважды в строках 457–458. Сценарий учитывает оба синтаксиса EXTERN и дубликаты. Нахождение вне этой карты — основание проверить частный интерфейс и тип, а не автоматическое доказательство отсутствия символа. В частности, linuxkpi импортирует `kernel_fpu_begin` и `kernel_fpu_end` из unix, а display использует девять функций gfx_private, включая `gfxp_fb_devmap` и `gfxp_fb_ioctl`. У headless такой связи нет. Проверку поставщиков следует повторять при каждой смене ядра.

## Как проверить

В корне репозитория указать распакованный каталог evidence в `E`. Путь должен содержать inspection.json, effective-ddi.mapfile, импорты, экспорты и resolution.tsv.

```sh
python3 gpu-n150/ci/providers.py "$E" > providers-review.json
python3 gpu-n150/ci/compare_ctf.py "$E/drm_core/ctf.txt" "$E/genunix-ctf.txt"
```

Первый отчёт включает полное соответствие каждого импорта и списки вне карты. Сверить карту и хеш каждого файла ядра из providers.tsv перед сравнением с другой системой. Совпадение имени не доказывает единство соглашения о вызовах, версий, обязательств блокировки и времени жизни объектов. Скрытые, локальные и неопределённые символы нельзя считать поставщиками.

## Целевые поставщики A1-R01

Хеши каждого реально прочитанного файла из gate/proto хранятся в [сводке A1](../evidence/A1-R01.json). По сравнению с A0-R06 видимых экспортов больше на 101 у unix, на 66 у genunix и на один у gfx_private (vga_dump_regs). У этих трёх поставщиков не утрачено ни одного имени из A0. Для specfs, virtio и ctf списки одинаковы. Часть дельты может относиться к DEBUG или смене ревизии. Причина каждого отличия не доказана. У шести потребителей **полные таблицы выбора поставщика по каждому импорту совпадают** с A0, как и списки вне DDI.

У i915n headless и display дополнительно обнаружено пересечение `alloc_pages`. LinuxKPI даёт определение функции, для двух i915n символ неопределён, а в целевом unix такое имя тоже видно. По [обработке ссылок](https://github.com/illumos/illumos-gate/blob/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67/usr/src/uts/common/krtld/kobj.c#L3138-L3144) применяется описанный выше порядок. Ожидается прямая зависимость misc/linuxkpi. Код [обработки дубликатов](https://github.com/illumos/illumos-gate/blob/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67/usr/src/uts/common/krtld/kobj.c#L2698-L2726) при определённых условиях предусматривает предупреждение multiply defined. Его появление на Chuwi не установлено. Не переименовывать API, не подавлять предупреждение и не разрешать загрузку до сверки с реальным ядром.

## Проверка типов A1-R02

В [проверенном архиве](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17171581051) и [сохранённой сводке](../evidence/A1-R02.json) зафиксированы таблицы readelf -Ws. Важно различать типы, даже если имена совпадают.

| Имя | unix | Прямая зависимость |
|---|---|---|
| alloc_pages | **OBJECT**, GLOBAL DEFAULT, 36 байт | linuxkpi **FUNC**, GLOBAL DEFAULT, 169 байт |
| makespecvp | FUNC, 40 байт | specfs FUNC, 300 байт |
| specfind | FUNC, 40 байт | specfs FUNC, 323 байта |

У headless ссылка на alloc_pages в .rela.text находится по 0xd259, у display по 0x142899, тип R_AMD64_PC32. Заявление, что функция предоставляется unix, было бы неверным. [lookup_one](https://github.com/illumos/illumos-gate/blob/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67/usr/src/uts/common/krtld/kobj.c#L3458-L3478) сравнивает имя и исключает STT_FILE, SHN_UNDEF и SHN_COMMON, но не сверяет сигнатуру функции с типом объекта данных. Именно поэтому требуется сохранить прямую зависимость misc/linuxkpi. Порядок кандидатов в resolution.tsv не является порядком выбора загрузчика. Без отдельной проверки фактического ядра запрещено полагаться на совпадение имени. В RUN003 функциональные изменения и переименование символов не применялись.
