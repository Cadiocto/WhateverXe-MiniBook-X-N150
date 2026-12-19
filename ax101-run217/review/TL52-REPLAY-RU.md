# Независимое воспроизведение RC5 + TL50–TL52

Проверить внешний SHA-256 по отдельной квитанции до распаковки. Распаковать в новый каталог. Запускать от обычного пользователя на изолированной Linux amd64 со свободным /tmp, /dev/shm и работающим loopback. Нужны Bash, GNU coreutils, git, patch, zip и unzip, tar, GCC, make, ASan/UBSan, OpenSSL, Python 3 с lxml, /usr/bin/python3 с PyGObject, GTK3 и X11, bubblewrap с доступными пользовательскими пространствами имён. Полноценная графическая проверка требует отдельного тестового Xorg с поддержкой XTEST, xauth, mcookie, xdpyinfo. Скрипт gui-rc5.sh предназначен только для изолированной машины, где разрешён запуск такого сервера. Для внешнего трафика используйте запрет выхода на уровне стенда. Проверочные сценарии работают с заглушками и loopback.

Никакая команда ниже не предназначена для владельческого ноутбука. Строки INSTALL.txt и ROLLBACK.txt не нужны для независимого тестирования.

## Целостность и испытания

Сначала сверить SHA256SUMS из корня без добавления файлов внутрь. Для журналов и исходников ниже используется отдельный каталог. Значение переменной D сохраните для повторной сверки.

```bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH PYTHONOPTIMIZE
K="$PWD"
D=$(mktemp -d)
sha256sum --quiet -c SHA256SUMS
python3 -B verify-rc5.py
bash replay-rc5.sh local >"$D/local.log" 2>&1
bash replay-rc5.sh package >"$D/package.log" 2>&1
bash extra-rc5.sh 10 >"$D/extra.log" 2>&1
unzip -q Sources.zip -d "$D/source"
bash "$D/source/ax101-run217/review/gui-rc5.sh" "$D/shots" >"$D/gui.log" 2>&1
bash replay-tl52.sh >"$D/tl52.log" 2>&1
python3 -B process-tl52.py "$D/source/ax101-run217" >"$D/process.log" 2>&1
grep '^PROCESS52=PASS' "$D/process.log"
python3 -B validate-rc5.py "$D"
bash paired-rc5.sh "$K" >"$D/pair.log" 2>&1
bash guard-rc5.sh "$K" "$D/source" >"$D/guard.log" 2>&1
```

Валидатор требует 17 групп на 356 методов, десять серий 8+5+33, ещё 29 методов RC5, 23 независимых и 27 новых методов TL50–TL52, 4 варианта с refresh, 120 дополнительных переходов, 15 повторов потоков, 4 опыта TLS после DROP, две полные цепочки отката, маркеры C/ABI и обе серии GUI. Исторические отрицательные проверки включают намеренные отказы. Сверять итоговые маркеры REPLAY_LOCAL=PASS, REPLAY_PACKAGE=PASS, RC5_EXTRA=PASS, GTK_PNG=130. Для парной модели нужны два PAIRED_TIMING=PASS. Для повторов с ограничением сокетов — GUARDED_PARENT_PROCESSES=PASS. Стенд с другим Xorg может использовать уже выделенный изолированный дисплей. Запустить из каталога исходников gui-tests.sh дважды с OUT вне исходников и GDK_DPI_SCALE=1 и 1.25, сверить вручную обе темы и число PNG.

## Отдельная проверка без изменения тестов Team Lead

Команды выполняются из корня распакованного комплекта с прежним D. Это независимый способ повторить часть replay-tl52.sh.

```bash
unzip -q AX101-RUN217-RC5-TEAMLEAD-REVIEW-HOLD.zip -d "$D/hold"
(cd "$D/hold" && sha256sum --quiet -c SHA256SUMS && python3 -IB run_review.py)
unzip -q AX101-RUN217-RC5-TL52-Installer.zip -d "$D/installed"
python3 -IB "$D/hold/run_review.py" --app "$D/installed/AX101-RUN217-Installer/app"
```

Первая команда проверки должна вывести REPRODUCED_RC5_HOLD, вторая CANDIDATE_EXTRA. Первая требует точно десять прежних отказов. Вторая оценивает готовность до ручного запроса. Для теста process-tl52.py нужны fork и SIGKILL. Он останавливает только собственные дочерние процессы со стендовым состоянием.

## Что лежит в комплекте

Sources.zip создан командой git archive из коммита 374769296d0d82a05b814c4d826408a322a62b0c. Включены каталоги Wi-Fi и зависимости для офлайн-воспроизведения. Каждому файлу сопоставлены режим и Git blob из SOURCE-BLOBS.tsv. Файлы диагностического анализатора лежат в ax101-run217/diagnostics. Исходные независимые проверки находятся в ax101-run217/review/TL50-52, TL43-49 и TL39-42. Оригиналы baseline и reference для текущего задания находятся в архиве HOLD.

TL52.diff переводит b5d9695 в 37476929. RC5-verified.diff переводит b3d6a03 в b5d9695. replay-tl52.sh применяет их в обратном порядке и сверяет прежний код с HOLD. RC5.diff представляет точную разницу между 94714c14b972bb1901586081c67cc394b805a0be и снимком RC5. Обратное применение восстанавливает базу, повторное обратное применение parent.diff восстанавливает bb4d5345. Более старые патчи в корне относятся к базе bb4d5345. Их использует negative5.sh для проверки прежних дефектов. Патч driver.patch относится к уже квалифицированному iwx. Он не означает изменения драйвера в RC5.

```bash
cp -a "$D/source" "$D/base"
(cd "$D/base" && git apply -R --whitespace=nowarn "$K/RC5.diff")
cp -a "$D/base" "$D/again"
(cd "$D/again" && git apply --whitespace=nowarn "$K/RC5.diff")
diff -qr "$D/source" "$D/again"
(cd "$D/base" && git apply -R --whitespace=nowarn "$K/parent.diff")
```

## Отдельная повторная упаковка

Из проверенного архива извлекаются точные байты iwx. Нативная сборка не нужна.

```bash
unzip -q Logs.zip 'native/*' -d "$D/evidence"
(cd "$D/evidence/native" && sha256sum --quiet -c SHA256SUMS)
python3 -B "$D/source/ax101-run217/package.py" "$D/repack" \
  374769296d0d82a05b814c4d826408a322a62b0c "$D/evidence/native/iwx" \
  e0ea34923388e30d878f81ea5b9d85fd8ee96e3c 50342435105
cmp "$D/repack/AX101-RUN217-Installer.zip" AX101-RUN217-RC5-TL52-Installer.zip
cmp "$D/repack/INSTALL-RUN217.txt" INSTALL.txt
```

Внешнее имя установщика уникально, корневой каталог внутри ZIP оставлен совместимым с проверенным загрузчиком. В Recovery/TL42 хранится копия прежнего установщика под внутренним именем для стенда. Копии в Recovery служат доказательствами, а не указанием запускать более ранние установщики. Откат активной RC5 использует её собственный снимок. Фактическая цепочка возврата проходит через RC4-TL42, RC3-TL31, RC2, TL14, TL13, RUN216-RC3 до RUN215.

Logs.zip содержит исторические native и ci со старым Tray, журналы квалификации RC5 в корне и ранние попытки в early. Метаданные четырёх исходных артефактов и срок хранения приведены в ACTIONS.json. Полные контрольные суммы самого внешнего комплекта и факт чистого повтора ищите в последнем ax101-run217/evidence/tl52-verified.json рабочей ветки. Эти данные формируются после упаковки.

## Восстановление работы

Проверить актуальную ветку и неизменность дерева исходников по COMMITS.txt и Git. Получить RUN217-STATE.md, ax101-run217/AGENTS.md, evidence/tl52-verified.json и evidence/tl52-closed.txt с ветки. Сравнить SHA-256 этого комплекта с внешней квитанцией. Проверить последние запуски по изменениям ci/BUILD и workflow. Для данного приложения не нужно запускать нативную сборку. При утрате среды достаточно снять новую рабочую копию и распаковать комплект отдельно. Не выполнять reset поверх незавершённых правок. При расхождении SHA остановить выпуск и выяснить причину. Встроенный verify.log относится к комплекту до добавления журналов и документов. Число файлов окончательного комплекта сверяется по внешней квитанции.
