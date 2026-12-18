# OI-Intel-N150 · История GitHub Actions

## GPU-RUN004

[Журнал, сборочные коммиты и контрольные суммы](docs/RUN004-BUILDS.md) · [Машиночитаемый индекс](evidence/run004/actions.json). Попытка 1 для каждого запроса.

| Этап | Run | Job | Состояние | Результат |
|---|---|---|---|---|
| R4-R01 | [50237934130](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130) | [154943285121](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50237934130/job/154943285121) | failure | Гость прошёл. Тайм-аут hosted. Код Cargo отсутствует |
| R4-R02 | [50242039770](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770) | [154956693305](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50242039770/job/154956693305) | success | Весь набор Rust и отдельный эксперимент прошли |
| N4-R01 | [50244297657](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657) | [154964114658](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50244297657/job/154964114658) | success | Чистый non-DEBUG SDK. Шесть ELF совпали с A1-R02 |
| R4-R03 | [50250384606](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606) | [154984062715](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50250384606/job/154984062715) | success | Итоговый контроль A0-R06, заполнение CTF и версия unix |

## GPU-RUN003

Сборочный SHA включает запрос `gpu-n150/ci/request.json`. Следующий коммит состояния фиксирует запуск. Ссылки job открывают журналы. Все попытки ниже запускались отдельными push в `agent/oi-intel-n150-gpu`.

| Этап | Run / попытка | Job | Сборочный SHA | Итог Actions | Последняя точка гостя |
|---|---|---|---|---|---|
| A0-R01 | [50140159640](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640) / 1 | [154610176474](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640/job/154610176474) | [aabe5c53bd47c50dc26ccdb680bc83698c8f882a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/aabe5c53bd47c50dc26ccdb680bc83698c8f882a) | failure | transfer / 127 |
| A0-R02 | [50142077816](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816) / 1 | [154616797644](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816/job/154616797644) | [2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f) | failure | toolchain / 137 |
| A0-R03 | [50143111866](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866) / 1 | [154620452877](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50143111866/job/154620452877) | [fe57703d3898004023272e168c8538e5843472ec](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/fe57703d3898004023272e168c8538e5843472ec) | failure | uapi-rust / 1 |
| A0-R04 | [50145664414](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414) / 1 | [154629493061](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50145664414/job/154629493061) | [9b6fd7377cf15bebae0447c1e0c1aeefb65dccae](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/9b6fd7377cf15bebae0447c1e0c1aeefb65dccae) | failure | supplemental-failure / 101 |
| A0-R05 | [50148979518](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518) / 1 | [154641188867](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50148979518/job/154641188867) | [b1548eba6d6a73429d0624998b1932d05f4ba277](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/b1548eba6d6a73429d0624998b1932d05f4ba277) | failure | supplemental-failure / 1 |
| A0-R06 | [50152252293](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293) / 1 | [154652742548](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50152252293/job/154652742548) | [6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/6e13bd1ec90ed519a1c07f8d665d3c61ad48b36f) | success | complete / 0 |
| A1-R01 | [50155249865](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865) / 1 | [154663295344](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50155249865/job/154663295344) | [c8b5652d8ff75b3f3d3df54147259d2593bcf43a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/c8b5652d8ff75b3f3d3df54147259d2593bcf43a) | success | complete / 0 |
| A1-R02 | [50164333482](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482) / 1 | [154695384043](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50164333482/job/154695384043) | [be8b145e97255fb7edfcc0d756421c1050608196](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/be8b145e97255fb7edfcc0d756421c1050608196) | success | complete / 0 |

## Команды и фактические коды возврата

Значение 4 для pkg install в OpenIndiana означает отсутствие изменений. Отсутствие команды в списке не считается прохождением.

- **A0-R01** — install-tools=0, refresh=0. Сбор данных MISSING. Проверки на хосте failure.

- **A0-R02** — installed-tools=0. Сбор данных 0. Проверки на хосте failure.

- **A0-R03** — check=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=1. Сбор данных 0. Проверки на хосте failure.

- **A0-R04** — check=0, ddi-abi=1, facade-rust=0, hosted-drm=101, hosted-virtio=101, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A0-R05** — check=0, ddi-abi=1, facade-rust=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A0-R06** — check=0, ddi-abi=0, facade-rust=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A1-R01** — check=0, ddi-abi=0, facade-rust=0, facade-sdk=0, facade-sdk-rust=0, gate-bootstrap=0, gate-setup=0, gate-uts=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

- **A1-R02** — check=0, ddi-abi=0, facade-rust=0, facade-sdk=0, facade-sdk-rust=0, gate-bootstrap=0, gate-setup=0, gate-uts=0, hosted-drm=0, hosted-virtio=0, install=0, installed-tools=0, lint=0, package=0, packages-list=0, setup=0, uapi-c=0, uapi-rust=0, virtgpu-v1=0, virtgpu-v2=0. Сбор данных 0. Проверки на хосте success.

Команды восстановления — в [GPU-STATE.md](../GPU-STATE.md). См. также [разбор ошибок](docs/BUILD_FAILURES_AND_FIXES.md) и [хеши результатов](docs/BUILD_ARTIFACTS_MANIFEST.md).
