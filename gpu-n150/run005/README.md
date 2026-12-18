# GPU-RUN005 · Повтор без подключения устройств

## Из архива Team Lead

В Linux amd64 нужны Python 3.11+, GNU coreutils, binutils и GCC с UBSan. Распаковать в отдельный каталог. Команды выполняются из его корня.

```sh
set -eu
sha256sum --strict -c SHA256SUMS.txt --quiet
python3 -B gpu-n150/run005/verify_delivery.py
```

[Проверка](verify_delivery.py) пересчитывает контрольные суммы и Git blob ID, сверяет внутренние манифесты, коды шагов и идентификаторы запусков, повторяет сравнение R4-R03 и успешного R5, сверку с A0/A1 и N4, локальные тесты и два обязательных отрицательных контроля. Возврат 1 от старых версий принимается только вместе с ожидаемым свидетельством дефекта. Сам проверяющий процесс должен вернуть 0. Сборка ядра и повторное исполнение Rust в эту команду не входят. Содержимое ELF отсутствует, для сравнения используются аттестованные описи и вывод инструментов. Проверяющий не соединяется с GitHub.

Для самостоятельной сверки SHA дерева и изменений сравнить GIT-MANIFEST.json с опубликованным коммитом. В changes лежат патчи от принятой RUN004 и от точки восстановления владельца. Суммы в подпапках evidence относятся к содержимому распакованных артефактов. Внешние суммы GitHub относятся к исходным ZIP. Различать код CI, сборочный коммит и итоговый коммит отчёта.

## Из корня рабочей копии Git

```sh
set -eu
(cd gpu-n150/run004 && python3 -B -m unittest discover -v && bash local.sh && python3 -B drain_model.py)
(cd gpu-n150/run005 && python3 -B -m unittest discover -v && python3 -B publication.py)
python3 -B gpu-n150/ci/test_ci.py
```

Для проверки исходников нужны закреплённые версии [illumos-drm](https://github.com/isoriano1968/illumos-drm/tree/f65a9df3079f57a8479cd1d966bcd400e5def710), [Linux](https://github.com/torvalds/linux/tree/8d3ae59288f1e7d58d76558a6ee96d533bc5019f) и [illumos-gate](https://github.com/illumos/illumos-gate/tree/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67). В переменных PORT, LINUX и GATE указать корни этих деревьев.

```sh
set -eu
python3 -B gpu-n150/run004/source_check.py "$PORT"
python3 -B gpu-n150/run004/guard.py "$PORT"
python3 -B gpu-n150/run005/isolate.py "$PORT"
ASAN_OPTIONS=detect_leaks=1 python3 -B gpu-n150/run005/isolate.py "$PORT" --sanitize
python3 -B gpu-n150/run004/linux_oracle.py "$LINUX"
python3 -B gpu-n150/run004/gate_check.py "$GATE/usr/src/uts"
python3 -B gpu-n150/run005/packages.py "$GATE/usr/src/pkg/manifests"
python3 -B gpu-n150/run004/published.py "$PORT"
python3 -B gpu-n150/run005/publication.py "$PORT"
```

В окружении с ptrace LeakSanitizer может завершиться ошибкой. Локальная диагностика с detect_leaks=0 охватывает ASan и UBSan, статус LSan в этом случае остаётся неизвестным. Проверка утечек запрошена отдельно в hosted.

## Границы проверки

Файл preflight.diff описывает только изменение одного TU. Генератор сверяет его с новыми байтами и добавляет в отдельный каталог preflight.h и legacy.inc из точного набора alias. Стенд с fixtures/port поддерживает запуск isolate.py по двум MIT-файлам. Полный исходный контроль source_check.py требует полного PORT. Поставщика снимка PCI в KMOD-копии нет, wrapper отказывает для всех ID. Не применять diff к действующему дереву. Сборка изолированных модулей допускается только внутри одноразовой VM по [правилам ветки](../AGENTS.md). Весь пакет предназначен для независимой проверки офлайн.
