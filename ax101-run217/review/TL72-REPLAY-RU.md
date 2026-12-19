# Повторное ревью из окончательного ZIP

Использовать отдельную Linux amd64 от непривилегированного пользователя. Проверено на Debian с CPython 3.13, Bash, GNU coreutils, git, patch, zip, unzip, tar, GCC, make, ASan/UBSan, OpenSSL, lxml, PyGObject, GTK3 и X11. Нужны bubblewrap с пользовательскими пространствами имён, исполняемые /tmp и /dev/shm, flock, Xorg с XTEST, xauth, mcookie, xdpyinfo, OpenSSL с req -addext и разрешение localhost. Стенд GTK запускает отдельный Xorg с Xauthority по TCP. Изолировать от внешней сети, сохранив loopback. Не отключать assert. Никаких обращений к устройству или установок.

Поместить один итоговый файл в текущий каталог. В Bash задать WANT равным внешнему SHA-256 из отдельного сообщения или квитанции Git. Все выходные каталоги должны быть новыми. Скрипт проверяет контрольную сумму до начала работы и после окончания. Повторно упаковывает сохранённые материалы для побайтного сравнения и выполняет проверки из второй чистой распаковки.

```bash
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
Z="$PWD/AX101-RUN217-RC5-TL72-TEAMLEAD-HANDOFF.zip"
test "$(sha256sum "$Z" | cut -d' ' -f1)" = "${WANT:?external SHA-256}"
D=$(mktemp -d)
unzip -tq "$Z"
unzip -q "$Z" -d "$D/reader"
(cd "$D/reader" && sha256sum --quiet -c SHA256SUMS && python3 -IB verify-rc5.py)
bash "$D/reader/Rebuild/verify-final.sh" "$Z" "$WANT" "$D/clean" 2>&1 | tee "$D/verification.log"
grep -Fx FINAL_TL72=PASS "$D/verification.log"
printf '%s\n' "$D"
```

Контроль включает обе стороны TL72.diff и TL70.diff, сопоставление справочника Team Lead, повторное построение установщика, точный INSTALL, проверку ROLLBACK, 647 методов, парные серии, негативные контроли, сравнение таблиц и полных результатов tl70 и tl72. Общий прогон в clean/result, исходные журналы в clean/stored. Ожидаемые ошибки программ старых версий фиксируются как отрицательные контроли. Критерий успеха — нулевой код всего скрипта и FINAL_TL72=PASS. Время, PID, графика и пути новой временной среды не являются детерминированными. Для Screenshots.zip проверяются структура, количество, сохранённый набор байтов и новый прогон графических проверок.

## Сокращённая проверка TL67–TL72

Из каталога распакованного архива выполнить отдельно. Этот вариант не заменяет полную квалификацию.

```bash
set -euo pipefail
X=$(mktemp -d)
sha256sum --quiet -c SHA256SUMS
python3 -IB verify-rc5.py
bash replay-tl72.sh "$X/tl72"
bash replay-tl70.sh "$X/tl70"
bash Rebuild/mixed.sh . "$X/mixed"
unzip -q Logs.zip -d "$X/stored"
diff -qr "$X/stored/tl72" "$X/tl72"
diff -qr "$X/stored/tl70" "$X/tl70"
diff -qr "$X/stored/mixed" "$X/mixed"
```

## Отдельная инструментированная выборка

Из проверенной распаковки выполнить следующие команды. В сборку приложения эти инструменты не входят. Содержимое выборки зависит от срабатывания потоков, поэтому в основном повторе карта пересчитывается по сохранённым сырым наблюдениям. Новую выборку сопоставлять отдельно.

```bash
set -euo pipefail
Q=$(mktemp -d)
unzip -q Sources.zip -d "$Q/src"
unzip -q AX101-TL66-FULL-REVIEW-TL67-TL70.zip -d "$Q/task"
bash Rebuild/sample.sh "$Q/src/ax101-run217" "$Q/sample"
python3 -IB Rebuild/audit.py "$Q/src" "$Q/task/evidence" Audit/map72 "$Q/sample" "$Q/audit"
```

Для восстановления по истории Git см. Rebuild/README.md. В Sources.zip документация относится к моменту фиксации кода. Документы проверки в корне и Rebuild содержат более поздние результаты. Архив задания и эталонный установщик сохранены без редактирования, старый полный ZIP для повтора из этого архива не нужен.

## Повтор дополнительного отказа из самоаудита

В промежуточном a215ba2 отказ ioctl после DROP блокировал повторный выбор. Сравнить с 4668c6b. В первой паре ожидается recovered False, во второй True. Для обеих пар используется один стенд из окончательной версии. Никаких изменений рабочего Git.

```bash
set -euo pipefail
D=$(mktemp -d)
R=$PWD
unzip -q Sources.zip -d "$D/new"
cp -a "$D/new" "$D/early"
(cd "$D/early" && git apply -R --whitespace=nowarn "$R/Audit/second-pass.diff")
(cd "$D/new/ax101-run217"
 for v in early new;do
   python3 -IB "$R/Audit/recheck.py" "$D/$v/ax101-run217/app" |grep -E '^(power_off|leave)'
 done)
```
