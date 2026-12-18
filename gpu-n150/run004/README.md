# Воспроизведение GPU-RUN004

Работать в отдельном каталоге Linux amd64 с Python 3.11+, GCC, GNU patch и binutils. Это лабораторные модели. Никаких операций с GPU, root или привязки устройств. Перед любым новым запросом прочитать [состояние](../../GPU-STATE.md) и [инструкции ветки](../AGENTS.md). Ни одна команда ниже не запускает сборку в GitHub.

## Без исходной диагностики

Из корня распакованной поставки выполнить

```sh
set -eu
sha256sum --strict -c SHA256SUMS.txt
cd gpu-n150/run004
python3 -B -m unittest -v test_replay test_padding test_version test_spec_types test_summary test_abi test_collector test_safety
python3 -B drain_model.py
bash local.sh
python3 -B ../ci/test_ci.py
```

Финальные [локальные проверки](../evidence/run004/final-local.log) включают 51 тест Python, 5 проверок CI и два запуска C. Четыре проверки test_replay добавлены после R4-R03. Они контролируют сверку полей CTF при распаковке. Сверить числа в [журнале](../evidence/run004/offline.log) и [повторной проверке](../evidence/run004/boundary-after.log). Логи с именами boundary-before и boundary-interim сохраняют отказы прежних версий. Они не описывают текущее состояние. В логах R4-R01 и R4-R02 проверяется ранний набор C. Новые восемь условий добавлены после отправки R4-R02.

## Закреплённые внешние деревья

Для следующих команд указать локальные каталоги неизменённых исходников, полученных из [illumos-drm](https://github.com/isoriano1968/illumos-drm/tree/f65a9df3079f57a8479cd1d966bcd400e5def710), [Linux](https://github.com/torvalds/linux/tree/8d3ae59288f1e7d58d76558a6ee96d533bc5019f) и [illumos-gate](https://github.com/illumos/illumos-gate/tree/c893fd03ad8b8be59f62b9f3a1573835ff5b1b67). Не применять изменения к этим checkout. Команды отсюда и ниже выполняются в gpu-n150/run004.

```sh
test "$(git -C "$PORT" rev-parse HEAD)" = f65a9df3079f57a8479cd1d966bcd400e5def710
test "$(git -C "$LINUX" rev-parse HEAD)" = 8d3ae59288f1e7d58d76558a6ee96d533bc5019f
test "$(git -C "$GATE" rev-parse HEAD)" = c893fd03ad8b8be59f62b9f3a1573835ff5b1b67
python3 -B source_check.py "$PORT"
python3 -B guard.py "$PORT"
python3 -B linux_oracle.py "$LINUX"
python3 -B gate_check.py "$GATE/usr/src/uts"
python3 -B published.py "$PORT"
```

Последняя команда проверяет хеш и применимость предложения только во временной копии. Для испытания с уже доступным rustc версии 1.97.1 через rustup выполнить `python3 -B published.py "$PORT" --rust`. Это отдельное испытание. Интеграции в модули нет.

## Контроль свидетельств

Установить VM и N4 в абсолютные пути распакованных **evidence** успешных R4 и N4 из журнала сборок. В качестве VM для восстановления таблиц допустим также проверенный комплект R4-R01, полная проверка verify_run для него обязана завершиться отказом. Путь A0 и A1 ниже относится к каталогу единого архива. При загрузке из GitHub сначала сверить SHA самого ZIP, затем все внутренние файлы относительно корня каждого распакованного артефакта. В обоих случаях выполнить

```sh
ROOT=$(cd ../.. && pwd)
VM=$ROOT/evidence/R4-R03-17205613987
VM_SHA=3e111898bf91b11a50b4f0f804d8e0cd862edf68
N4=$ROOT/evidence/N4-R01-17205456714
N4_SHA=0e09c72378a98d72dd8945d07207248ec64cbf4d
A0=$ROOT/evidence/A0-R06-17162424737
A1=$ROOT/evidence/A1-R02-17171581051
for D in "$A0" "$A1" "$VM" "$N4"; do
    (cd "$D" && sha256sum --strict -c SHA256SUMS.txt)
done
T=$(mktemp -d)
python3 -B abi.py baseline "$A1" > "$T/baseline.json"
cmp "$T/baseline.json" ../evidence/run004/baseline.json
python3 -B verify_run.py "$VM" "$VM_SHA" "$A0" > "$T/R4-R03.json"
cmp "$T/R4-R03.json" ../evidence/run004/R4-R03.json
python3 -B verify_run.py "$N4" "$N4_SHA" > "$T/N4-R01.json"
cmp "$T/N4-R01.json" ../evidence/run004/N4-R01.json
python3 -B ../tools/compare_runs.py "$A1" "$N4" > "$T/compare-A1-N4.json"
cmp "$T/compare-A1-N4.json" ../evidence/run004/compare-A1-N4.json
python3 -B ../tools/compare_runs.py "$VM" "$N4" > "$T/compare-R4-R03-N4.json"
cmp "$T/compare-R4-R03-N4.json" ../evidence/run004/compare-R4-R03-N4.json
python3 -B spec_types.py "$VM" "$N4"
python3 -B release_delta.py "$VM" "$A1" "$N4"
```

В переменных VM_SHA и N4_SHA должны быть точные сборочные коммиты соответствующих запросов из журнала, не текущий HEAD. Команда spec_types проверяет именно ссылки через CTF ID внутри каждой пары с родителем. Если необходимого типа нет, отказ не означает автоматическую несовместимость.

## Только для держателя исходного диагностического архива

Передавать замаскированную сводку. Не публиковать вход, лог инструментов владельца, значения идентификаторов и переменные оболочки. SHA владельца поступает независимо от архива через Team Lead. Читатель v1 в Git сохранён без правок. Переупаковка или правка сценария нарушит проверку.

```sh
python3 -B abi.py compare "$PRIVATE_ZIP" || test "$?" -eq 2
python3 -B owner_summary.py "$PRIVATE_ZIP" "$PRIVATE_SHA256" "$A1" "$N4" --vm "$VM" --a0 "$A0" > "$T/summary.json"
cmp "$T/summary.json" ../evidence/run004/owner-summary.json
```

Код 2 у compare означает расхождения и неполное покрытие A1. Скрипт owner_summary создаёт только агрегаты, без загрузки адресов в модель. Сравнение с другим R4 меняет номер прогона VM. Исходный снимок применяется лишь для перепроверки наблюдений реального ноутбука. Для повторения статических тестов и продолжения исследований он не нужен.

## Нативное окружение

[Workflow](../../.github/workflows/oi-intel-n150-gpu.yml) запускается изменением одного файла запроса в разрешённой ветке. [Ключи](../ci/pins.json), [подготовка](../ci/prepare.py), [сценарий гостя](../ci/guest.sh), [изолированный SDK](../ci/target-sdk.sh) и [тесты хоста](../ci/hosted.sh) включены. В госте допустим только disposable образ из CI. Не запускать подготовку гостя, dmake или установку IPS на ноутбуке. Документация, WIP и локальные тесты не требуют правки request.json. Без нового основания не повторять CI.
