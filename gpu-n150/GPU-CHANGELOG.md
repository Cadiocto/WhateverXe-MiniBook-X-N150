# История изменений OI-Intel-N150

## GPU-RUN003 · 18 декабря 2026 года, UTC+5

Изменения только в ветке `agent/oi-intel-n150-gpu`. Техническая база RUN002 и резервный ROTFB сохранены. Все технические изменения этого этапа относятся к сборке, квалификации и документации. Патчей поведения i915n, LinuxKPI и ядра нет.

| Контрольная точка | Изменение |
|---|---|
| [93fe5ce](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/93fe5cee4ce427c748526078bdd89599c3ee2b07) | В GPU-STATE.md сохранено разрешение Team Lead, сверены входной HEAD и предыдущие документы |
| 983f45e, 99cf897, e70388e, 3959090 | Изолированный workflow, закреплённые входы и VM, одноразовый staging, раздельные A0 и A1 |
| 780506f, 0d35cdd | Перенос проверки SHA на Python, отказ от обновления IPS, обнаружение GCC runtime |
| 8eb0e24, 92c2913, 3472b9c | Две legacy-пробы VirtGPU, анализ скрытого пути SSE, сравнение CTF и правила выбора поставщиков |
| 0a0e488, 7b8adcb, 737690e | Изолированный Cargo build-std, разделение hosted и native, правильный тип uio. Зафиксированы входы SDK и отдельная facade |
| [6e13bd1](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f) | Первая полностью успешная A0, проверены контрольные суммы и все дополнительные тесты |
| [c8b5652](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/c8b5652d8ff75b3f3d3df54147259d2593bcf43a) | Первая успешная A1, отдельный целевой SDK и собственные поставщики |
| ddca143, [be8b145](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/be8b145e97255fb7edfcc0d756421c1050608196) | Расширено сохранение ELF и generated headers. Повторная A1 прошла с побайтным совпадением драйверов |
| 615d6de, 028b820, 115ad9d | Уточнён 10-минутный протокол, опубликован отдельный WIP, затем завершён и испытан автономный инструмент сравнения. Эти коммиты CI не запустили |
| Итоговый пакет | GPU-STATE.md, GPU-ROADMAP.md, GPU-BUILD-HISTORY.md, GPU-KNOWN-ISSUES.md, GPU-HARDWARE-TESTS.md, GPU-CHANGELOG.md, девять документов в docs и компактные результаты в evidence |

Полные SHA и действия доступны в Git и в `evidence/commits.txt` итогового ZIP. [Журнал сборок](GPU-BUILD-HISTORY.md) отделён от [журнала исправлений](docs/BUILD_FAILURES_AND_FIXES.md).

## Предыдущие принятые результаты

- RUN001 завершена. Владельцем подтверждён резервный режим ROTFB Build №12. Восстановление BE пока не испытано.
- [RUN002](docs/GPU-RUN002-REPORT.md) принята на e496afaf768ff53df02d28694ba40eb20feeb490. Аудит и выбранная архитектура сохранены.
- Состояние и инструкции приняты на 5ec5cbb447f290b5e2ae28b980e3f7b0c87e6422. В RUN003 дополнены правила активной разработки. Корневой AGENTS.md не изменён.
