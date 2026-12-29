# Проверка консолей и шага после подготовки

Из gpu-n150/run012 в Linux amd64 нужны Python 3.11+, GCC, GNU binutils,
оригинальные ZIP указанной попытки и полное дерево Git.
Результаты относятся к трём разным ревизиям.

## №13, отрицательный контроль

```bash
set -eo pipefail
bash tl13/native/run13.sh "$ART/52463195996" "$OUT"
z=$OUT/native13-review.zip
sha=adbf5a743a090f9142369962c18b18ab3abc07f50a04cb37ef7dc3184dfdedc4
python3 -IB tl13/native/entry.py "$z" "$sha" | cmp - tl13/evidence/entry13.json
```

В проверенном архиве Paired vgatext определяет vgatext_npe_service
по адресу 0x2ce0 в секции .text. Все 13 заполненных указателей
cb_vgatext_ops и восемь заполненных указателей vgatext_ops сверены
по символам и релокациям. Адреса локальных функций определяются через
секцию и смещение. Среди этих записей нет входа службы. Обращений к
ней по имени в других ELF комплекта нет. Метод не исключает обращение
из внешней службы, поиск по имени во время исполнения или вычисляемый
указатель. Штатный vgatext_open не выдаёт право запуска.

## №14

Запрос 4d4514bf2bc1f37e8be359e635324313af4f2a8c включает новый
vgatext_npe_session, но предшествует runtime.diff. Для новой пары
entry.py требует три прямых обращения к службе из этого входа и пару
getf/releasef. Публикация внешнего инициатора остаётся отдельной задачей.

## Linux после 17131354

PAIR задаёт **общий экспорт** tl11/stage.py или результат
tl11/native/prepare.py с режимом stock. SDK указывает на c893fd03ad.
MATRIX должен быть новым каталогом. Профиль выбирается при компиляции.

```bash
set -eo pipefail
mkdir -p "$MATRIX"/{paired,stock}
for profile in paired stock; do
    for a in A0 A1; do
        python3 -IB tl11/linux/matrix.py "$PAIR/$a" "$SDK" "$profile" "$MATRIX/$profile/$a"
    done
done
python3 -IB tl13/native/runtime.py "$MATRIX"
```

Четыре сборки, 2212 пар ELF и depfile. Протокол runtime-host.txt и
адреса текущей сборки в runtime.json в tl13/evidence. Для двух Paired
headless отдельно разобраны i915_driver.o и результат частичной линковки
ld -r. Определены все смещения заново. Сверены вход preflight, prepare,
проверка эпохи, новый обработчик, его три вызова и возврат к проверке
поколения. Поочерёдное отсутствие любой из трёх релокаций вызывает отказ.
В остальных шести вариантах нового обработчика нет. Хеши объектов
зависят от компилятора и путей. Реального исполнения это не подтверждает.
