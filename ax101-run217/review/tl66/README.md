# TL66 · Восстановление комплекта

Работать обычным пользователем на отдельной Linux, с установленными зависимостями из TL66-REPLAY-RU.md. Исходная ревизия закреплена в prepare.sh. Нужен репозиторий с историей от TL42, включая c3e462b. В каталог INPUT поместить два неизменённых ZIP из комплекта возобновления. В GATE нужны шесть файлов с путями от usr/src из ax101-run217/evidence/tl66-illumos.txt. Их можно извлечь из illumos-tl66.zip либо взять из дерева illumos-gate указанной там ревизии. Скрипт проверит оба вида сумм. WORK — путь нового каталога вне репозитория.

Из корня репозитория выполнить в Bash с заданными INPUT, GATE и WORK.

```bash
set -euo pipefail
export PATH=/usr/bin:/bin
T="$PWD/ax101-run217/review/tl66"
WORK=$(realpath -m "$WORK")
bash "$T/prepare.sh" "$PWD" "$INPUT" "$GATE" "$WORK" | tee "$WORK.prepare.log"
(cd "$WORK/kit" && bash repeat-all.sh "$WORK/result") 2>&1 | tee "$WORK.complete.log"
grep -Fx ALL_REPLAYS_TL66=PASS "$WORK.complete.log"
```

prepare.sh формирует исходники через git archive, извлекает iwx из предыдущего проверенного комплекта, запускает проверку анализатора и создаёт установщик штатным package.py. Текущий рабочий каталог исходников не упаковывается. Не заменять RC5.diff файлом TL64. В первой фазе Logs.zip включает только проверенные ci и native для воспроизведения. Историю и результаты нового запуска добавлять отдельно перед финальной проверкой. Не выполнять INSTALL.txt или ROLLBACK.txt.
