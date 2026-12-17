# GPU-RUN003 · Native Build & ABI Qualification

**18 декабря 2026 года · READY FOR TEAM LEAD REVIEW**

На нативной OpenIndiana 2026.10 воспроизведена сборка неизменённого illumos-drm. Дважды собран полный комплект относительно отдельного SDK illumos-gate c893fd03ad. У двух целевых сборок совпали все шесть основных ELF, 548 объектных файлов и все 33 записи proto. Статические проверки пройдены в описанных ниже пределах.

**TARGET RUNTIME ABI UNVERIFIED.** Ветка не даёт разрешения на загрузку. Состояние реального ноутбука не изменялось. Доказательств работы нового драйвера или аппаратного ускорения на Chuwi нет.

## Решение для Team Lead

Предлагается принять результат нативной сборки и доступной статической квалификации. Оставить запрет на привязку 8086:46D4 и загрузку. Отдельно рассмотреть [план RUN004](GPU-RUN004-PLAN.md) для идентификации реального ядра и офлайн-проверки платформы и диапазонов памяти. RUN004 не начата.

| Критерий | Статус | Основание |
|---|---|---|
| NATIVE BUILD ENVIRONMENT | PASS | Нативная гостевая система amd64, 4 vCPU, 8192 MiB, GCC 14.3.0, Rust nightly и stable. Хост Linux выполняет отдельные пользовательские тесты |
| A0 BUILD | PASS | [A0-R06](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293). Все цели dmake, 11 ELF в дереве сборки, 7 IPS в локальном staging, дополнительные пробы |
| A1 BUILD | PASS | [A1-R01](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865) и [A1-R02](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482). Собственные headers, mapfile и провайдеры из gate/proto |
| REPRODUCIBILITY | PASS | Повторяемы 6/6 драйверных ELF и 548/548 .o внутри каждой закреплённой конфигурации при фиксированном пути. У A0 R04 и R05 сформировались идентичные R06 модули до отказов дополнительных проверок. Архивы IPS и произвольные пути сюда не входят |
| ELF VALIDATION | PASS | Шесть основных ET_REL AMD64, SUNW_KMOD, entry points, NEEDED, проверенные релокации и пути KFPU |
| CTF VALIDATION | PASS | Предусмотренная upstream секция drm_core прочитана. 12 размеров и 446 смещений сверены с genunix. У остальных пяти основных ELF секции нет |
| STATIC ABI | PASS | Проверенное подмножество C/Rust DDI 81/81, facade 318/318, UAPI 729/729, сильные импорты закрыты по проверенным поставщикам |
| TARGET RUNTIME ABI | UNVERIFIED | Версия ядра владельца имеет суффикс dirty. Нет подтверждения бинарной идентичности активной BE и статического SDK |
| DRIVER LOAD | NOT TESTED | Запрещена |
| GPU INITIALIZATION | NOT TESTED | Не выполнялась |
| GPU COMMAND EXECUTION | NOT TESTED | Движки не запускались |
| KMS | NOT TESTED | Режим не менялся |
| HARDWARE ROTATION | NOT TESTED | ROTFB остаётся резервным режимом |
| HARDWARE 2D | NOT TESTED | Glamor в новой конфигурации не запускался |
| HARDWARE 3D | NOT TESTED | Iris не проверялся |
| HARDWARE OPENGL | NOT TESTED | EGL/GLX без аппаратной квалификации |
| HARDWARE VULKAN | NOT TESTED | ANV не проверялся |
| HARDWARE VIDEO DECODE | NOT TESTED | VA-API/iHD, H.264, HEVC, VP9 и AV1 не проверялись |

## Идентичность

| Слой | SHA или ссылка |
|---|---|
| Ветка | [agent/oi-intel-n150-gpu](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/tree/agent/oi-intel-n150-gpu) |
| Начало RUN003 | 5ec5cbb447f290b5e2ae28b980e3f7b0c87e6422, утверждённый отчёт e496afaf768ff53df02d28694ba40eb20feeb490 |
| Драйвер | [f65a9df3079f57a8479cd1d966bcd400e5def710](https://github.com/isoriano1968/illumos-drm/tree/f65a9df3079f57a8479cd1d966bcd400e5def710), Linux i915 8d3ae59288f1e7d58d76558a6ee96d533bc5019f, illumos-ddi e82e75d406275cb4a0bf5c23e294d87c37a9a96c |
| Целевая база | [c893fd03ad8b8be59f62b9f3a1573835ff5b1b67](https://github.com/illumos/illumos-gate/tree/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67), DEBUG, чистый gate |
| Последнее изменение кода CI, входящего в A1-R02 | ddca1434b059a0aff2c77343206f117f97250df0 |
| Последний сборочный коммит | [be8b145e97255fb7edfcc0d756421c1050608196](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/be8b145e97255fb7edfcc0d756421c1050608196), включает request.json |
| Последний код автономной проверки | [115ad9dd9745624cece70eb5e898c05e19dd09cb](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/115ad9dd9745624cece70eb5e898c05e19dd09cb), после сборки. Протестирован на распакованных результатах |
| Состояние передачи | SHA документационного HEAD указан в START-HERE.txt и GIT-MANIFEST.json. Решение и команды восстановления — в [GPU-STATE.md](../../GPU-STATE.md) |

## История и доступные доказательства

Восемь запусков, каждый attempt 1. Пять отказов A0-R01–R05 сохранены, затем три успешные job. Нет активных или отменённых запусков. [Все SHA, Run ID, job и коды возврата](../GPU-BUILD-HISTORY.md) и [11 проверенных архивов с хешами и сроками](BUILD_ARTIFACTS_MANIFEST.md) включены в передачу.

- Последний успех — [50164333482, job 154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043). [Evidence](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17171581051) и [описи outputs](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/artifacts/17170217371) доступны до 17 марта 2027 года, 21:41:14 UTC по данным Actions.
- Последний отказ — [50148979518, job 154641188867](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/job/154641188867). Генератор DDI использовал имя модуля uio вместо полного имени типа. Исправление подтверждено A0-R06 и обеими A1.
- Исправлены переносимость SHA, окружение Rust, подготовка старых UAPI, проверка защищённых XMM, сборка DDI-пробы и платформа hosted-тестов. Дополнительные Rust-тесты логики на Linux прошли 190/190. Историческую проблему их линковки как пользовательских программ на OI см. в [разборе](BUILD_FAILURES_AND_FIXES.md).
- Поставка содержит доказательства и описи. Бинарные драйверы, private IPS, firmware, образ VM, исходная диагностика и резервные копии владельца исключены. Для распространения бинарников требуется отдельная проверка соответствия [лицензиям](LICENSE_AUDIT.md).

## Существенные ограничения

1. В A1 два определения alloc_pages. В unix это объект данных, в linuxkpi функция. Оба i915n требуют вторую. По статическому порядку поиска выбран linuxkpi. Доказательство фактической привязки в изменённом ядре отсутствует. См. [анализ символов](KERNEL_SYMBOLS_REPORT.md).
2. Явный XMM физически присутствует в коде. Проверены маска SSE4.1, вызовы KFPU и комбинации команд, но не прерывания и вложенность на оборудовании. См. [ELF и CTF](ELF_CTF_VALIDATION.md).
3. Пять общих заголовков отличаются. Два из шести основных ELF совпали между A0 и A1. В четырёх других наблюдается различие порядка релокаций при одинаковом составе. Одинаковая версия Hipster не доказывает одинаковое ядро. См. [сравнение ABI](TARGET_ABI_A1.md).
4. Защита Gen12, отсутствие alias, 64-битная stolen memory, DMA/IOMMU, владельцы framebuffer и определение панели остаются блокерами. Не проверено практическое восстановление BE. См. [открытые вопросы](../GPU-KNOWN-ISSUES.md) и [аппаратную границу](../GPU-HARDWARE-TESTS.md).

[Нативная среда](NATIVE_BUILD_ENVIRONMENT.md) · [Сборка A0](UPSTREAM_BUILD_A0.md) · [Изменения](../GPU-CHANGELOG.md) · [Дорожная карта](../GPU-ROADMAP.md) · [Следующее решение](GPU-RUN004-PLAN.md).
