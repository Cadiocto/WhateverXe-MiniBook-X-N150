# Независимое воспроизведение TL61–62

Внешний SHA-256 сверить по отдельной квитанции до распаковки. Использовать пустой каталог и отдельную Linux amd64 от обычного пользователя. Для этого этапа не запускать команды установки. Проверено на Debian с Python 3.13. Нужны Bash, GNU coreutils, git, patch, zip, unzip, tar, GCC, make, ASan/UBSan, OpenSSL, Python 3 с lxml, /usr/bin/python3 с PyGObject, GTK3 и X11, bubblewrap с доступными пользовательскими пространствами имён, исполняемые /tmp и /dev/shm. Для независимого локального HTTPS нужны OpenSSL с поддержкой req -addext и рабочее разрешение localhost. Временный сертификат и ключ удаляются после прогона. Для GTK нужен тестовый Xorg с поддержкой XTEST, xauth, mcookie, xdpyinfo. Графический стенд открывает отдельный дисплей с Xauthority, используя TCP. Изолировать машину от внешней сети, сохранив loopback. Нужны свободное место и доступ к запуску дочерних процессов. Не отключать assert. Все команды ниже выполняются из распакованного комплекта.

## Полная проверка

```bash
set -euo pipefail
sha256sum --quiet -c SHA256SUMS
python3 -IB verify-rc5.py
D=$(mktemp -d)
bash repeat-all.sh "$D/result" | tee "$D/console.log"
grep -qx 'ALL_REPLAYS_TL62=PASS' "$D/console.log"
python3 -IB methods.py "$D/result" >"$D/METHODS.tsv"
cmp METHODS.tsv "$D/METHODS.tsv"
python3 -IB matrix.py "$D/result" "$D/Matrix"
diff -qr Matrix "$D/Matrix"
unzip -q Logs.zip -d "$D/stored"
for f in validation.log process.log patch.log pair.log
do
    cmp "$D/result/$f" "$D/stored/$f"
done
printf '%s\n' "$D"
```

Команда запускает параллельные наборы в разных временных каталогах. Выходные файлы оставляются за пределами проверяемого дерева. Не переиспользовать каталог результата. Необходимы все маркеры успеха из validate-rc5.py и финальный маркер повторной сборки. Измеренные времена, идентификаторы процессов, временные пути и пик памяти могут различаться. Инструмент matrix.py сравнивает действия, статусы и модельное время. Реальные времена локального HTTPS и длительность выполнения тестов в TSV не сравниваются. Они хранятся в соответствующих строках TRANSFER62 внутри tl62.log. Файлы tl62/strict, tl62/history, tl60/strict, tl57/strict и tl57/return содержат подробности новых независимых опытов. При ошибке читать соответствующий журнал целиком. Ранний отказ по окружению не считается воспроизведением программной ошибки.

## Отдельная серия Technical Team Lead

```bash
set -euo pipefail
K=$PWD
D=$(mktemp -d)
unzip -q Sources.zip -d "$D/source"
unzip -q AX101-RUN217-RC5-TL60-TEAMLEAD-REVIEW-HOLD.zip -d "$D/task"
APP="$D/source/ax101-run217/app"
INSTALLER="$K/AX101-RUN217-RC5-TL62-Installer.zip"
(
    cd "$D/task"
    sha256sum --quiet -c SHA256SUMS
    python3 -IB check.py --history --out "$D/history"
    python3 -IB check.py --app "$APP" --installer "$INSTALLER" --out "$D/strict"
)
bash replay-tl62.sh "$D/review" 2>&1 | tee "$D/review.log"
grep -qx 'TL62_REPLAY=PASS' "$D/review.log"
```

Ожидаются HISTORY_REPRODUCED, APP_MATCH True, FOCUSED_PASS и TL62_REPLAY=PASS. Исходный HOLD содержит документы 00–03 и reference без изменений. Код 0 в режиме истории только подтверждает старые отказы. Скрипт требует также строгий отрицательный запуск 1.4.14 с кодом 1 и 12 отказами, повтор наших отказов на 1.4.14 и на первом снимке 1.4.15, затем два положительных прогона. Для GTK и проверки обеих цепочек отката использовать полный запуск выше. Для отдельной проверки TX см. IWX-RU.md.

## Контроль дерева и повторной упаковки

```bash
set -euo pipefail
K=$PWD
D=$(mktemp -d)
unzip -q Sources.zip -d "$D/src"
unzip -q Recovery/TL42/AX101-RUN217-Installer.zip -d "$D/parent"
cp -a "$D/src" "$D/work"
(
    cd "$D/work"
    git apply --whitespace=nowarn -R "$K/TL62-versus-parent.diff"
    for f in "$D"/parent/AX101-RUN217-Installer/app/*
    do
        cmp "$f" "ax101-run217/app/${f##*/}"
    done
    git apply --whitespace=nowarn "$K/TL62-versus-parent.diff"
)
diff -qr "$D/src" "$D/work"
unzip -q Logs.zip 'native/*' -d "$D"
(cd "$D/native" && sha256sum --quiet -c SHA256SUMS)
python3 -B "$D/src/ax101-run217/package.py" "$D/build" "$(sed -n 's/^commit=//p' BUILD.txt)" "$D/native/iwx" e0ea34923388e30d878f81ea5b9d85fd8ee96e3c 50342435105
cmp "$D/build/AX101-RUN217-Installer.zip" AX101-RUN217-RC5-TL62-Installer.zip
cmp "$D/build/INSTALL-RUN217.txt" INSTALL.txt
```

Внутреннее имя ZIP у package.py историческое. В поставке, поиске файла и проверенной команде используется только уникальное имя с TL62. Скрипт verify-rc5.py также сверяет имя, SHA-256, файлы и разрешения снимка Git, исходники payload, модуль, пин Firmware и артефакты. Служебные файлы Logs.zip/native и ci относятся к прежней сборке модуля. При повторе не заменять ими пользовательские компоненты.
