# Повтор TL12 на Linux x86-64

Это проверка для технического руководителя. Кандидат не устанавливается. Чтобы повторить работу, используйте отдельную копию проекта по SHA из архива. Эксперименты Mesa и X11 выполняются без доступа к устройствам и рабочему сеансу. Проверка готовности физического запуска остаётся закрытой.

## Короткая проверка

Запуск из корня ветки. Нужны Git с историей до 51811de7, Python 3, GCC, GNU binutils, libasan, libubsan и системные библиотеки EGL и GLES. Порядок проверяет снапшот, перенос ответа и отказ при недостоверном состоянии.

```bash
set -euo pipefail
w=gpu-n150/run012/tl12
v=gpu-n150/run012/tl11
bash "$w/stop/check.sh"
bash "$w/stop/compare.sh"
bash "$w/client/check.sh"
python3 -IB "$w/iris/test_inventory.py"
python3 -IB "$w/desktop/test_frames.py"
python3 -IB "$w/return/test_control.py"
python3 -IB "$w/return/check_control.py" "$w/evidence/return-13.json"
python3 -IB "$w/return/test_rehearsal.py" "$w/evidence/return-13.json"
for t in "$v/package"/test_{review,calls,return_review}.py "$w/test_qualify.py"; do
    python3 -IB "$t"
done
```

Контрольную ошибку старого драйвера можно повторить через `bash "$w/stop/before.sh" "$FULL7" "$CONSOLE7" "$NEW/before"` с подготовленными на 51811de7 интеграцией и консолью. Для неё обязательны исходные A0 и A1 до исправлений. В [протоколе](evidence/before.txt) обе строки FAIL являются ожидаемыми.

## Полная проверка

Подготовка исходных материалов описана в [каталоге восстановления](../tl11/handoff-8562d3a2/) и [TL11](../tl11/README-RU.md). WORK содержит basekit и candidate из комплекта TL10, KIT содержит input/inputs/headers.tar.xz. GATE указывает на чистый checkout illumos-gate c893fd03ad. В PATH нужны в том числе rustc и cargo от nightly-2026-04-16. NEW указывает на пустой абсолютный каталог вне репозитория и входов. В TL12 полная регрессия повторена на отдельном checkout 6131e98e. Для новых проверок после неё используется каталог TL12 из снимка для рецензента. Сверяйте [деревья](../tl11/trees.txt) до сравнения результатов.

```bash
# BUILD — абсолютный путь к отдельному checkout коммита нативной сборки.
bash "$BUILD/$v/handoff-8562d3a2/05-LINUX.sh" full "$BUILD" "$WORK" "$KIT" "$NEW/full"
FULL="$NEW/full/integration"
python3 -IB "$w/owner/admission.py" "$FULL/view/work"
bash "$v/iommu/console.sh" "$GATE" "$FULL/view/work/gate" "$FULL/tests/gate/retire" "$NEW/console"
bash "$w/owner/check.sh" "$FULL" "$FULL/isolation" "$NEW/console" "$NEW/owner"
for a in A0 A1; do bash "$w/iris/check.sh" "$FULL/view/work/$a"; done
python3 -IB "$w/return/test_pair_pixels.py" "$GATE/usr/src/data/consfonts" --watch
```

Для последней команды требуются Tesseract и шрифты c893. [Дополнительная Mesa](iris/mesa/README-RU.md) описывает проверку реального тела n150_iris_check3_v1 с тестовыми данными. Для полной версии см. [сценарий Linux](../../../.github/workflows/oi-n150-tl12-iris.yml) и [протокол №1](evidence/iris-1.txt). Его входы фиксируют коммит и дерево оригинальной Mesa. Путь дополнительного наблюдения использует только отдельную копию в одноразовом контейнере. [Графические тесты](desktop/README-RU.md) требуют дополнительных закреплённых деревьев. Машинозависимые пути, временные файлы и интервалы съёмки могут отличаться.

## Проверка оригинальных архивов GitHub

Каждая папка ниже содержит собственный artifacts.json из GitHub Actions REST для одного run и архивы с именами ID.zip. Сохраните исходные ZIP без переупаковки. Все проверки используют попытку 1. Не заменяйте отсутствующие файлы данными предыдущих сборок. Пример для новой пустой папки на машине рецензента с доступом к GitHub. Данные авторизации в архив не входят.

```bash
repo=Cadiocto/WhateverXe-MiniBook-X-N150
download_run() {
    local run="$1" dir="$2" id
    mkdir "$dir"
    gh api "repos/$repo/actions/runs/$run/artifacts?per_page=100" > "$dir/artifacts.json"
    while read -r id; do
        gh api "repos/$repo/actions/artifacts/$id/zip" > "$dir/$id.zip"
    done < <(jq -r '.artifacts[].id' "$dir/artifacts.json")
}
download_run 52277311165 "$NEW/52277311165"
python3 -IB "$v/package/return_review.py" . "$NEW/52277311165" \
    fe5dd77cbc4bc2453ca75e499d1d8cb7c94b717c 52277311165 1
download_run 52298343176 "$NEW/52298343176"
python3 -IB "$w/linux_review.py" "$NEW/52298343176" "$FULL/view/work"
```

Четыре нативных архива одного запуска проверяет [recheck.sh](recheck.sh). Команда с точным идентификатором запуска и двумя SHA указана в итоговой сводке. Первый SHA привязывает запрос к исходникам. Второй задаёт состав документов при детерминированной сборке проверочного архива. Смена второго SHA изменит его хеш. Контрольные копии SDK обрабатываются только как данные. Сведения о размере структур, наличии секций CTF, импортах, модулях и местах вызовов остаются раздельными для каждой конфигурации.

Проверки со скачиванием возможны, пока GitHub хранит соответствующие архивы. После истечения срока остаются сохранённые результаты, суммы и исходники. Из одной сводки воспроизвести статическую приёмку бинарных файлов невозможно.

## Дополнительные оригиналы

В компактном архиве сохранены две отдельные папки originals для CPU Iris №3 и возврата №13. Переменная PACKET указывает на полный путь к распакованному комплекту. При наличии этих папок повторная загрузка двух соответствующих архивов не требуется.

```bash
python3 -IB "$w/iris/verify_roles.py" "$PACKET/originals/52279534690/18043267034.zip" | cmp "$w/evidence/iris-3.json" -
python3 -IB "$v/package/return_review.py" . "$PACKET/originals/52277311165" \
    fe5dd77cbc4bc2453ca75e499d1d8cb7c94b717c 52277311165 1 | cmp "$w/evidence/return-13-accepted.json" -
```

## Сравнение в модуле LinuxKPI

На №10 [линковка](evidence/paired-10.txt) A0-linuxkpi-all остановлена двумя ссылками на memcmp внутри lkpi_npe_receipt_v1. В интерфейсе ядра c893 для проверки равенства предусмотрена bcmp. Новый контроль применён только к LinuxKPI. При обработке данных в пользовательском процессе по-прежнему используется memcmp. Порядок байтов и число сравниваемых байтов не менялись.

```bash
# BEFORE и AFTER содержат подготовленные A0, A1 и gate для старых и новых входов.
bash "$w/stop/compare_import.sh" "$GATE" "$BEFORE" "$AFTER"
```

Переменная BEFORE соответствует 175b98e2, AFTER — исправленным входам. Тест сравнивает списки импортов обоих вариантов, проверяет карту DDI, запускает ветвь сравнения ядра в 14 случаях RAM. На Linux №18 прежняя проверка частичной линковки прошла. Новый контроль отвергает архив №18 с оставшимся импортом memcmp. Для исторического повтора №18 используйте linux_review.py из 175b98e2. Для повторной квалификации используйте новый прогон с актуальными деревьями.

[Сравнение с №17](evidence/abi-delta.txt) использует только наборы импортов частично скомпонованных объектов Linux. Эта проверка не смешивает профили и не собирает нативный комплект.

```bash
download_run 52248993299 "$NEW/52248993299"
python3 -IB "$w/stop/abi_delta.py" "$NEW/52248993299" "$NEW/52298343176"
```
