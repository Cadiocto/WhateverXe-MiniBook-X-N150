# Независимое воспроизведение TL65–66

Внешний SHA-256 сверить по отдельной квитанции до распаковки. Использовать пустой каталог и отдельную Linux amd64 от обычного пользователя. Для этого этапа не запускать команды установки. Проверено на Debian с Python 3.13. Нужны Bash, GNU coreutils, git, patch, zip, unzip, tar, GCC, make, ASan/UBSan, OpenSSL, Python 3 с lxml, /usr/bin/python3 с PyGObject, GTK3 и X11, bubblewrap с доступными пользовательскими пространствами имён, исполняемые /tmp и /dev/shm. Для независимого локального HTTPS нужны OpenSSL с поддержкой req -addext и рабочее разрешение localhost. Временный сертификат и ключ удаляются после прогона. Для GTK нужен тестовый Xorg с поддержкой XTEST, xauth, mcookie, xdpyinfo. Графический стенд открывает отдельный дисплей с Xauthority, используя TCP. Изолировать машину от внешней сети, сохранив loopback. Нужны свободное место и доступ к запуску дочерних процессов. Не отключать assert. Все команды ниже выполняются из распакованного комплекта.

## Полная проверка

```bash
set -euo pipefail
export PATH=/usr/bin:/bin
sha256sum --quiet -c SHA256SUMS
python3 -IB verify-rc5.py
D=$(mktemp -d)
bash Rebuild/qualify.sh . "$D/result" | tee "$D/console.log"
grep -qx 'ALL_REPLAYS_TL66=PASS' "$D/console.log"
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


## Новая независимая серия TL65–66

Сначала сверить исходный результат. Встроенный replay-tl66.sh проверяет вложенные суммы, совпадение эталонных файлов с TL64, файлы illumos и последовательность результатов новых контрпримеров. Код 1 допустим только в отрицательных проверках. Время наблюдения и критерии tests/replay.py взяты без изменений.

```bash
set -euo pipefail
export PATH=/usr/bin:/bin
D=$(mktemp -d)
unzip -q AX101-TL64-HOLD-TL65-TL66.zip -d "$D/task"
(cd "$D/task" && sha256sum --quiet -c SHA256SUMS)
unzip -q Sources.zip -d "$D/src"
unzip -q AX101-RUN217-RC5-TL66-Installer.zip -d "$D/pkg"
for copy in source installer
do
    rc=0
    python3 -IB "$D/task/tests/replay.py" "$D/task/reference/$copy" >"$D/$copy.red" || rc=$?
    test "$rc" = 1
    cmp "$D/$copy.red" "$D/task/evidence/$copy.log"
    grep -Fx 'TOTAL 88 PASS 52 FAIL 36' "$D/$copy.red"
done
bash replay-tl66.sh "$D/full" 2>&1 |tee "$D/console"
grep -qx 'TL66_REPLAY=PASS' "$D/console"
for copy in source installer
do
    app="$D/src/ax101-run217/app"
    if test "$copy" = installer; then app="$D/pkg/AX101-RUN217-Installer/app"; fi
    for attempt in 1 2 3
    do
        f="$D/$copy-$attempt.log"
        python3 -IB "$D/task/tests/replay.py" "$app" >"$f"
        cmp "$f" "$D/full/$copy-$attempt.log"
        tail -n 3 "$f"
    done
done
```

Ожидается 78/78 COLD, 10/10 AP_LOSS, 88/88 всего в каждом запуске. У 24 отрицательных примеров ожидается отказ в признании готовности. В 10 строках AP_LOSS после исчезновения C требуется отдельное восстановление. Сравнить Matrix/TL66-independent.tsv и Logs.zip/tl66. Время model_seconds означает длительность наблюдения по сценарию. Реальный трафик через точку в этом тесте не передаётся.

Патчи TL66.diff, TL66-timing.diff и TL66-policy.diff получены относительно 761a2fc, cfabe66 и 41fc4be. В обратном направлении они восстанавливают три разных дерева из одного Sources.zip. Для timing используются граничные проверки новой версии, для policy сохранена первая редакция extra66.py с отказами до исправления. Контрольные журналы находятся в tl66/timing.red и tl66/policy.red. Прежние TL64.diff и TL64-audit.diff применяются только из дерева TL64.

## Прежние проверки TL63–TL64

В отдельном временном каталоге выполните эти команды из корня проверенного комплекта.

```bash
set -euo pipefail
export PATH=/usr/bin:/bin
D=$(mktemp -d)
bash replay-tl64.sh "$D/full" 2>&1 | tee "$D/console"
grep -qx 'TL64_REPLAY=PASS' "$D/console"
unzip -q AX101-TL63-TL64-AGENT-RU.zip -d "$D/task"
unzip -q Sources.zip -d "$D/src"
unzip -q AX101-RUN217-RC5-TL66-Installer.zip -d "$D/pkg"
unzip -q Recovery/TL62/AX101-RUN217-RC5-TL62-Installer.zip -d "$D/old"
(cd "$D/task" && sha256sum --quiet -c SHA256SUMS)
rc=0
python3 -IB "$D/task/tests/cold.py" "$D/old/AX101-RUN217-Installer/app" >"$D/red" || rc=$?
test "$rc" = 1
cmp "$D/red" "$D/task/evidence/installer.log"
for app in "$D/src/ax101-run217/app" "$D/pkg/AX101-RUN217-Installer/app"
do
    python3 -IB "$D/task/tests/cold.py" "$app"
done
```

Неизменённый тест намеренно возвращает отказ при вызове WPA. Проверяет 20 решений, отдельно печатает 10 наблюдений OFF. Скрипт replay-tl64.sh сравнивает отрицательные результаты TL42 и TL62, 22 случая на первом кандидате 22e547e, затем выполняет новую серию на каждом дереве. Ожидается PROCESS64=PASS 13, RACES64=PASS 28, SERIES64=PASS и BOOT64_PASS 126 дважды. Один цикл содержит 36 переходов TRANSFER62 сверх старого набора. Привязка через iwx0 смоделирована. Измеряется локальный HTTPS на временном порту. Сетевые имена в тестах синтетические.

## Предыдущая серия TL61–TL62

```bash
set -euo pipefail
K=$PWD
D=$(mktemp -d)
unzip -q Sources.zip -d "$D/source"
unzip -q AX101-RUN217-RC5-TL60-TEAMLEAD-REVIEW-HOLD.zip -d "$D/task"
APP="$D/source/ax101-run217/app"
INSTALLER="$K/AX101-RUN217-RC5-TL66-Installer.zip"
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
    git apply --whitespace=nowarn -R "$K/TL66-versus-parent.diff"
    for f in "$D"/parent/AX101-RUN217-Installer/app/*
    do
        cmp "$f" "ax101-run217/app/${f##*/}"
    done
    git apply --whitespace=nowarn "$K/TL66-versus-parent.diff"
)
diff -qr "$D/src" "$D/work"
unzip -q Logs.zip 'native/*' -d "$D"
(cd "$D/native" && sha256sum --quiet -c SHA256SUMS)
python3 -B "$D/src/ax101-run217/package.py" "$D/build" "$(sed -n 's/^commit=//p' BUILD.txt)" "$D/native/iwx" e0ea34923388e30d878f81ea5b9d85fd8ee96e3c 50342435105
cmp "$D/build/AX101-RUN217-Installer.zip" AX101-RUN217-RC5-TL66-Installer.zip
cmp "$D/build/INSTALL-RUN217.txt" INSTALL.txt
```

Внутреннее имя ZIP у package.py историческое. В поставке, поиске файла и проверенной команде используется только уникальное имя с TL66. Скрипт verify-rc5.py также сверяет имя, SHA-256, файлы и разрешения снимка Git, исходники payload, модуль, пин Firmware и артефакты. Служебные файлы Logs.zip/native и ci относятся к прежней сборке модуля. При повторе не заменять ими пользовательские компоненты.

Для дополнительного сравнения самого внешнего контейнера распакуйте его утилитой unzip с сохранением прав в пустой каталог. На идентичной версии Python 3.13 и zlib выполните из этого каталога команду `python3 -IB pack-handoff.py . ../copy.zip` и сравните copy.zip с исходным архивом через cmp. Создавайте копию за пределами каталога. Журналы и снимки следует оставить первичными. Новый запуск даёт другие времена, пути и идентификаторы. Независимая пересборка вложенного установщика из кода проверяется отдельно.

## Сквозная проверка поставки

Дополнительные скрипты находятся в Rebuild. Если доступен исходный внешний ZIP, задайте ZIP как его абсолютный путь и SHA как его SHA-256 из отдельной квитанции. Из корня уже проверенной распаковки выполните следующую команду. Она создаст ещё одну распаковку, повторит весь штатный набор, проверит смешанные условия и побайтно сравнит журналы 88 сценариев, таблицы, повторные ZIP и установщик.

```bash
D=$(mktemp -d)
bash Rebuild/verify-final.sh "$ZIP" "$SHA" "$D/clean"
```

Ожидается FINAL_TL66=PASS. Для отдельной проверки сочетаний после отказов DHCP выполните из корня комплекта `bash Rebuild/mixed.sh . "$(mktemp -d)/mixed"`. В каждую копию входят 24 старта и 8 возвратов. Эти проверки считаются отдельно от 647 методов и от неизменённых 88 сценариев. Для восстановления комплекта по истории Git см. Rebuild/README.md.

Обёртка qualify.sh запускает исходный repeat-all.sh из корня комплекта. Для неё нужен flock из util-linux. Полные прогоны на одном стенде лучше выполнять по очереди. При задержке клиента localhost на целый интервал рабочего опроса менеджер может выполнить дополнительный poll. В этом случае seq изменяется и строгое сравнение завершается ошибкой. Эталон, таймауты и сравнение seq сохранены. Для проверки этого эффекта на изолированной Linux можно выполнить отдельный опыт.

```bash
set -euo pipefail
export PATH=/usr/bin:/bin
D=$(mktemp -d)
unzip -q Sources.zip -d "$D/src"
unzip -q AX101-RUN217-RC5-TL66-Installer.zip -d "$D/pkg"
python3 -IB Rebuild/poll-control.py "$D/src/ax101-run217/tests" "$D/pkg/AX101-RUN217-Installer/app"
```
