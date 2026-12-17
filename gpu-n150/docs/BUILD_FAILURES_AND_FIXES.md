# GPU-RUN003 · Ошибки и исправления

Воспроизведение каждой попытки задано её SHA в [журнале](../GPU-BUILD-HISTORY.md). Первичные доказательства — [артефакты](BUILD_ARTIFACTS_MANIFEST.md), доступные логи Actions и exit codes. Использовать те же зафиксированные исходники, не вносить исправления в функциональный код без согласования.

## A0-R01 · INFRA · transfer 127

В `guest.log` на строке 68 guest.sh отсутствует `/usr/gnu/bin/sha256sum`. Наличие file/gnu-coreutils не гарантировало этот путь. Предыдущие HTTP 404 при установке QEMU были преодолены штатным обновлением индекса APT. В госте IPS обновил onbld с 23356 до 23566 и сменил сборку ksh93. Это лишнее изменение SDK.

[780506fd](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/780506fd5db40d5cc1b64afd12c9c30017ef4fa8) вводит проверку SHA-256 через Python, отклонение пустых, повторяющихся и опасных путей и проверку инструментов из исходного образа без обновления. В R02 tar прошёл, установленный onbld 23356 подтверждён. Локальный тест отказа с изменённым файлом прошёл.

## A0-R02 · TOOLCHAIN · toolchain 137

`ld.so.1: rustup-init: fatal: libgcc_s.so.1: open failed` до запуска rustup. В ELF bootstrap есть DT_NEEDED для libgcc_s.so.1 и libssp.so.0 без RUNPATH. Сам rc=137 не устанавливает нехватку памяти. [0d35cdd6](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/0d35cdd6b1145865799c327347aaf7b48ece80ce) находит 64-битные библиотеки, ограничивает изменение средой гостевого процесса и фиксирует ldd. R03 показала оба файла в /usr/gcc/14/lib/amd64. Обе версии Rust и пять целей dmake прошли.

## A0-R03 · TEST · uapi-rust 1

Проба drm_layout.c дала 107 размеров, 475 смещений и 117 ioctl, все совпавшие. У 30 ожидаемых записей отсутствовало значение со стороны C. Причина в сценарии проверки. [README upstream](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/README.md#L2723-L2725) требует ещё два запуска virtgpu_compat_layout.c. Нельзя дописывать эталонные строки вместо измерения.

[8eb0e243](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/8eb0e2436f6c680560a1fdf22b63e36feb97c1ee) добавляет независимые сборки с -DV1 и -DV2. Включены неизменённые файлы virtgpu_drm.h от Red Hat с исходным разрешением и уведомлениями MIT. Они применяются только в тестах.

| Каталог | Оригинал | SHA-256 |
|---|---|---|
| v1 | [libdrm 2.4.109](https://gitlab.freedesktop.org/mesa/drm/-/blob/febfe0addd51a48c7c9dd7fd9ddf9b5a3b5cd7c6/include/drm/virtgpu_drm.h) | d80818cfe1ee862dfa9fb23d46f37a10ae80a2901037421742c40cff3a889772 |
| v2 | [Mesa 21.3.9](https://gitlab.freedesktop.org/mesa/mesa/-/blob/78c96ae5b6197c66c681b1825411d7a05f85f0a6/include/drm-uapi/virtgpu_drm.h) | e34c2b7d2beba0e7b50b4b8c227fadaf6816a550b0ac1d3aaadccf75fbec68b3 |

## A0-R03 · ABI / TEST · XMM

Грубое правило «любой XMM» пометило 50 реальных ассемблерных инструкций. Они не исчезли. Найдены 5 функций с парными релокациями к lkpi_kernel_fpu_begin/end. Проверены маска CPUID и вызывающие места. С R04 классификация допускает только установленную комбинацию имён, локальных границ, хешей источников, релокаций и последовательностей команд. Новая инструкция fldz либо подмена movntdqa на addps в копии данных каждой из трёх целей приводит к отказу. Для остальных целей по-прежнему требуется отсутствие таких команд. Требование закрытия сильных импортов включено в проверку. Трактовать результат как статическое свидетельство для закреплённой версии. Динамическое поведение вне области RUN003.
