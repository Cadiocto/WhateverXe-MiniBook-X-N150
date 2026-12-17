# GPU-RUN003 · История GitHub Actions

Сборочный SHA включает запрос `gpu-n150/ci/request.json`. Следующий коммит состояния фиксирует запуск. Ссылки job открывают журналы. Все попытки ниже запускались отдельными push в `agent/oi-intel-n150-gpu`.

| Этап | Run / попытка | Job | Сборочный SHA | Итог Actions | Последняя точка гостя |
|---|---|---|---|---|---|
| A0-R01 | [50140159640](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640) / 1 | [154610176474](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50140159640/job/154610176474) | [aabe5c53bd47c50dc26ccdb680bc83698c8f882a](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/aabe5c53bd47c50dc26ccdb680bc83698c8f882a) | failure | transfer / 127 |
| A0-R02 | [50142077816](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816) / 1 | [154616797644](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/actions/runs/50142077816/job/154616797644) | [2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f](https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150/commit/2a41734ffda09ed209d9eb2cd2f12c3e87cd1c0f) | failure | toolchain / 137 |

## Команды и фактические коды возврата

Значение 4 для pkg install в OpenIndiana означает отсутствие изменений. Отсутствие команды в списке не считается прохождением.

- **A0-R01** — install-tools=0, refresh=0. Сбор данных MISSING. Проверки на хосте failure.

- **A0-R02** — installed-tools=0. Сбор данных 0. Проверки на хосте failure.

Команды восстановления — в [GPU-STATE.md](../GPU-STATE.md). См. также [разбор ошибок](docs/BUILD_FAILURES_AND_FIXES.md) и [хеши результатов](docs/BUILD_ARTIFACTS_MANIFEST.md).
