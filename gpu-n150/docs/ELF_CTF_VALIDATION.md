# ELF, CTF и инструкции процессора

## Результат независимой проверки A0-R04

Проверены шесть основных модулей по отдельности. В guest evidence сохранены `elfdump -e -d -c -s -r` отдельными отчётами и nm. Анализ хоста выполнен на тех же объектах до их удаления вместе с VM. У всех шести ELF64 LSB, AMD64, ET_REL, SUNW_KMOD, экспортированы _init, _info и _fini. Зависимостей от libc, libgcc_s или иных пользовательских библиотек в DT_NEEDED нет. Списки DT_NEEDED совпали с [ожидаемыми upstream](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/tools/build/check.sh). Сильные ссылки проверены [отдельно](KERNEL_SYMBOLS_REPORT.md).

| Модуль | DT_NEEDED | Секция CTF | XMM в ELF |
|---|---|---|---:|
| drm_core | fs/specfs | присутствует | 0 |
| linuxkpi | misc/drm_core | нет | 0 |
| drm_helpers | misc/linuxkpi | нет | 10 |
| drm_kms | misc/drm_core, misc/linuxkpi, misc/drm_helpers | нет | 0 |
| headless | misc/drm_core, misc/linuxkpi, misc/drm_helpers | нет | 20 |
| display | те же три, misc/drm_kms, misc/gfx_private | нет | 20 |

В нотации GNU обнаружены R_X86_64_64, R_X86_64_32S и R_X86_64_PC32. У drm_core дополнительно R_X86_64_32 и R_X86_64_PLT32. Точный набор для каждого объекта сохраняется в `inspection.json`. Проверяется класс релокации. Достижимость адресов и возможное переполнение после фактического размещения модуля не испытаны. Вспомогательные пять модулей проходят проверки upstream, их инвентарь и NEEDED не увеличивают счётчик основных целей.

## Где возникла SIMD и как проверен риск

[LinuxKPI](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/uts/common/io/linuxkpi/src/lkpi_cpu.c#L142-L151) обнуляет бит 19 CPUID.01H:ECX в возвращаемом наборе возможностей. Это X86_FEATURE_XMM4_1 по [cpu_device_id.h](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/uts/common/io/linuxkpi/include/asm/cpu_device_id.h#L49-L56). В [drm_cache.c](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/contrib/linux/drivers/gpu/drm/drm_cache.c#L247-L338) и [i915_memcpy.c](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/contrib/linux/drivers/gpu/drm/i915/i915_memcpy.c#L40-L172) ключ has_movntdqa изначально выключен и требует SSE4.1. Единственный найденный вызов unaligned в [i915_cmd_parser.c](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/contrib/linux/drivers/gpu/drm/i915/i915_cmd_parser.c#L1182-L1191) также обусловлен i915_has_memcpy_from_wc(). Отсутствие SSE в флагах компилятора само по себе не исключает inline asm.

| ELF | Локальные функции копирования WC | Релокации begin → end в .text |
|---|---|---|
| drm_helpers | __memcpy_ntdqa | 0x166e → 0x1708 |
| headless | __memcpy_ntdqa, __memcpy_ntdqu | 0x7e53e → 0x7e5d8 и 0x7e61e → 0x7e6b8 |
| display | __memcpy_ntdqa, __memcpy_ntdqu | 0x1b5ede → 0x1b5f78 и 0x1b5fbe → 0x1b6058 |

В `wc-disassembly.txt` R04 для каждого из пяти локальных фрагментов проверены call до и после. Между ними находятся пять movntdqa и пять movaps либо movups. [Обёртки](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/uts/common/io/linuxkpi/src/lkpi_cpu.c#L235-L290) управляют preemption и используют [KFPU_NO_STATE](https://github.com/illumos/illumos-gate/blob/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67/usr/src/uts/common/sys/kfpu.h#L55-L60). Попытка входа из прерывания даёт предупреждение. Перед изменением маски требуется отдельная проверка контекстов и вложенности. Разрешения на это нет.

[Статическая классификация](../ci/kfpu.py) привязана к пяти файлам по SHA, границам символов, ожидаемым операциям, числу команд и релокациям. Вне них подозрительных x87, MMX, SIMD и операций управления FPU в проверенных объектах R04 сканер не обнаружил. Это не формальное доказательство недостижимости любой ветви и не утверждение об отсутствии XMM в файлах.

## Что доказывает CTF

Штатный [Makefile](https://github.com/isoriano1968/illumos-drm/blob/f65a9df3079f57a8479cd1d966bcd400e5def710/usr/src/uts/intel/drm_core/Makefile) собирает drm_facade_ctf.c с DWARF и применяет ctfconvert к объекту C. В R03 .SUNW_ctf у drm_core разобрана ctfdump, 2693 типа, 570 struct, 57 union, 32 объекта, 0 функций в разделе функций, размер struct drm_device 8528 байт. Пять других основных ELF не несут эту секцию. Нельзя приписывать им полное покрытие CTF или выводить ABI внутренних Rust-типов из C-представления.

Сравнение R03 и отдельно R04 с genunix соответствующей VM охватывает 12 размеров и 446 имён со смещениями в битах. Отличий не обнаружено. Размеры в байтах — mutex 8, _kthread 936, proc 4072, uio 48, iovec 16, ddi_device_acc_attr 6, ddi_dma_attr 80, cb_ops 136, dev_ops 88, modldrv 24, modlinkage 64, dev_info 720. Локальный отрицательный контроль `devo_rev 0 → 8 бит` корректно отклонён. Идентификаторы типов CTF локальны файлу и не сравниваются как глобальные. Функциональная семантика и типы всех полей по этому тесту не подтверждаются.

## Целевой повтор

Проверки на A1-R01 и R02 завершены. Условия по классам, типам, точкам входа, зависимостям и релокациям совпали с A0. Все нативные инструменты, отмеченные в native-tools.tsv, вернули ноль. Десять вызовов KFPU по локальным границам дополнительно проверены в wc-disassembly.txt. Присутствие .SUNW_ctf и разбор относятся к drm_core. Перечень CTF-полей в сравнении с genunix и SHA-256 обоих вариантов i915n приведены в [сводке](../evidence/A1-R02.json). При появлении требования о CTF всех шести ELF понадобится отдельная работа с правилами сборки. Этот результат проверяет фактически предусмотренный upstream объём.
