# Независимое воспроизведение TL56–57

Внешний SHA-256 сверить по отдельной квитанции до распаковки. Использовать пустой каталог и отдельную Linux amd64 от обычного пользователя. Для этого этапа не запускать команды установки. Проверено на Debian с Python 3.13. Нужны Bash, GNU coreutils, git, patch, zip, unzip, tar, GCC, make, ASan/UBSan, OpenSSL, Python 3 с lxml, /usr/bin/python3 с PyGObject, GTK3 и X11, bubblewrap с доступными пользовательскими пространствами имён, исполняемые /tmp и /dev/shm. Для GTK нужен тестовый Xorg с поддержкой XTEST, xauth, mcookie, xdpyinfo. Графический стенд открывает отдельный дисплей с Xauthority, используя TCP. Изолировать машину от внешней сети, сохранив loopback. Нужны свободное место и доступ к запуску дочерних процессов. Не отключать assert. Все команды ниже выполняются из распакованного комплекта.

## Полная проверка

```bash
set -euo pipefail
sha256sum --quiet -c SHA256SUMS
python3 -IB verify-rc5.py
D=$(mktemp -d)
bash repeat-all.sh "$D/result" | tee "$D/console.log"
grep -qx 'ALL_REPLAYS_TL57=PASS' "$D/console.log"
python3 -IB methods.py "$D/result" >"$D/METHODS.tsv"
cmp METHODS.tsv "$D/METHODS.tsv"
unzip -q Logs.zip -d "$D/stored"
for f in validation.log process.log patch.log pair.log
do
    cmp "$D/result/$f" "$D/stored/$f"
done
printf '%s\n' "$D"
```

Команда запускает параллельные наборы в разных временных каталогах. Выходные файлы оставляются за пределами проверяемого дерева. Не переиспользовать каталог результата. Необходимы все маркеры успеха из validate-rc5.py и финальный маркер повторной сборки. Измеренные времена, идентификаторы процессов, временные пути и пик памяти могут различаться. Файлы tl57/strict и tl57/return содержат подробности новых независимых опытов. При ошибке читать соответствующий журнал целиком. Ранний отказ по окружению не считается воспроизведением программной ошибки.

## Отдельная серия Technical Team Lead

```bash
set -euo pipefail
K=$PWD
D=$(mktemp -d)
unzip -q Sources.zip -d "$D/source"
unzip -q AX101-RUN217-RC5-TL56-TL57-AGENT.zip -d "$D/task"
APP="$D/source/ax101-run217/app"
INSTALLER="$K/AX101-RUN217-RC5-TL57-Installer.zip"
(
    cd "$D/task"
    sha256sum --quiet -c SHA256SUMS
    python3 -IB check.py --baseline --out "$D/history"
    python3 -IB check_return.py --baseline --out "$D/return-history"
    python3 -IB check.py --app "$APP" --installer "$INSTALLER" --out "$D/strict"
    python3 -IB check_return.py --app "$APP" --installer "$INSTALLER" --out "$D/return"
    python3 -IB check_layout.py --app "$APP"
)
bash replay-tl57.sh "$D/review" | tee "$D/review.log"
```

Ожидаются BASELINE_REPRODUCED, HISTORICAL_RETURN_REPRODUCED, FOCUSED_CHECKS=PASS, RETURN_CASES=PASS, HOST_ONLY=PASS и TL57_REPLAY=PASS. Вложенное задание и HOLD сохранены побайтно. В каталоге task доступны решения 00–05 и протоколы исходного ревью. Последняя команда также проверяет отрицательные случаи на исторических версиях, очередь, C-стенд, аварийное завершение, вмешательства и PREFLIGHT57. Запускать команды из IWX-RU.md в отдельной среде с теми же ограничениями.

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
    git apply --whitespace=nowarn -R "$K/TL57-versus-parent.diff"
    for f in "$D"/parent/AX101-RUN217-Installer/app/*
    do
        cmp "$f" "ax101-run217/app/${f##*/}"
    done
    git apply --whitespace=nowarn "$K/TL57-versus-parent.diff"
)
diff -qr "$D/src" "$D/work"
unzip -q Logs.zip 'native/*' -d "$D"
(cd "$D/native" && sha256sum --quiet -c SHA256SUMS)
python3 -B "$D/src/ax101-run217/package.py" "$D/build" "$(sed -n 's/^commit=//p' BUILD.txt)" "$D/native/iwx" e0ea34923388e30d878f81ea5b9d85fd8ee96e3c 50342435105
cmp "$D/build/AX101-RUN217-Installer.zip" AX101-RUN217-RC5-TL57-Installer.zip
cmp "$D/build/INSTALL-RUN217.txt" INSTALL.txt
```

Внутреннее имя ZIP у package.py историческое. В поставке, поиске файла и проверенной команде используется только уникальное имя с TL57. Скрипт verify-rc5.py также сверяет имя, SHA-256, файлы и разрешения снимка Git, исходники payload, модуль, пин Firmware и артефакты. Служебные файлы Logs.zip/native и ci относятся к прежней сборке модуля. При повторе не заменять ими пользовательские компоненты.
