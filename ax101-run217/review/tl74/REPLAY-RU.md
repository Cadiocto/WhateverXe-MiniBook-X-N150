# Проверка из чистой распаковки

Нужна одноразовая Linux x86_64 с обычной учётной записью. Проверено на Debian с CPython 3.13, Bash, GNU coreutils, git, patch, zip, unzip, tar, GCC, make, ASan/UBSan, OpenSSL, lxml, PyGObject, GTK3 и X11. Нужны bubblewrap с пользовательскими пространствами имён, исполняемые /tmp и /dev/shm, flock, Xorg с XTEST, xauth, mcookie, xdpyinfo и loopback. Не отключайте assert. Для дисплея тесты запускают временный Xorg с Xauthority. Изолируйте стенд от внешней сети. Не запускайте на хосте владельца.

В пустом каталоге рядом с ZIP укажите полученную отдельно сумму в переменной WANT. Все выходные каталоги должны быть новыми. Скрипт проверяет SHA-256, распаковывает вторую чистую копию, проверяет контрольные суммы и байты пересборки, затем выполняет прежние и новые серии. Нужное окончание — CLEAN_FINAL_TL74=PASS.

```bash
set -euo pipefail
name=AX101-RUN217-RC5-TL74-TEAMLEAD-HANDOFF.zip
test -n "$WANT"
test "$(sha256sum "$name" | cut -d ' ' -f1)" = "$WANT"
unzip -q "$name" -d review
(cd review && sha256sum --quiet -c SHA256SUMS)
bash review/Rebuild/clean.sh "$name" "$WANT" clean |& tee clean.log
```

Базу и лабораторные варианты повторяют отдельно. Программы без аргументов проверяют ожидаемые неудачи прежнего кода и успех эксперимента. Они не меняют reference.

```bash
unzip -q review/AX101-TL72-DHCP-SYSTEMS.zip -d task
(cd task && sha256sum --quiet -c SHA256SUMS.txt && /usr/bin/python3 -IB tests/suite.py && /usr/bin/python3 -IB tests/systems.py)
```

Для отдельных прогонов после проверки SHA256SUMS используются следующие команды. В режиме clean.sh они уже включены, кроме сбора дополнительной выборки строк.

```bash
bash review/Rebuild/qualify.sh review prior
bash review/Rebuild/mixed.sh review mixed
bash review/Rebuild/incident.sh review incident
bash review/Rebuild/reviewer.sh review side
bash review/Rebuild/sample.sh prior/source/ax101-run217 sample
unzip -q review/AX101-TL66-FULL-REVIEW-TL67-TL70.zip -d previous
/usr/bin/python3 -IB review/Rebuild/audit.py prior/source previous/evidence prior/tl70/map sample audit
```

Имена временных путей, длительности и планирование потоков могут отличаться. Сравнение по содержимому применяется к контрольным таблицам и детерминированным результатам. Повторный аудит по сохранённой выборке входит в clean.sh. Ожидаемые отрицательные исходы отмечены в TEST-MATRIX-RU.md. Лабораторная процедура с настоящим dhcpagent включается отдельно по Rebuild/NATIVE-RU.md. Квалификатор Linux её не запускает.

Для чтения Logs.zip начните с complete.log, validation.log, systems.log, incident, reviewer, package.log и gui.log. Исходные отказы вложены в baseline и development. Внутренние native и ci относятся к историческому RC4. Внешняя контрольная сумма и финальная квитанция не встраиваются в проверяемый ими ZIP.

Генерация AST-отпечатков привязана к системному CPython 3.13.5. В первоначальной упаковке использовался системный проверяющий код 3.13 и сторонний интерпретатор 3.12 для составления одной таблицы. В результате расходились только 204 поля ast256 в module-statements.tsv. Первый вариант отклонён, таблица пересоздана и сверена под /usr/bin/python3 3.13.5. Сохранены первоначальный контроль и описание в Logs.zip, каталог development/packaging. Идентификаторы исходников и установщика остались прежними.
