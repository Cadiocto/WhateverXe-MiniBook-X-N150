# RUN012 TL13 · Повтор для независимой проверки

В архиве передачи выполните `bash verify.sh`, затем `bash verify.sh /путь/к/клону`. Клону нужна история до 142dc1ac616d6458799b731738d82be8e590c2c0 включительно. Второй режим получает базовый коммит из локального Git, проверяет bundle и восстанавливает дерево в новом временном каталоге. Исходная ветка не переключается. Установки нет. При работе напрямую на GitHub сверьте хеш коммита с revision.txt из полученного комплекта.

## Оригиналы

Для точного самостоятельного повтора нужен Linux x86-64 с Python 3.11+, GCC, Git, binutils, sha256sum и зависимостями соответствующего теста. ART — отдельный каталог. Подготовьте в нём подкаталог с номером каждого прогона и оригиналами ZIP под именами ID.zip. Распакованный результат gh run download имеет другие байты. Нужен также индекс GitHub artifacts.json из того же запуска. Команды для одного прогона после входа в gh с правом чтения Actions

```bash
set -euo pipefail
export repo=Cadiocto/WhateverXe-MiniBook-X-N150
run=52463195996
mkdir -p "$ART/$run"
gh api "repos/$repo/actions/runs/$run/artifacts?per_page=100" > "$ART/$run/artifacts.json"
while read -r n; do
    gh api "repos/$repo/actions/artifacts/$n/zip" > "$ART/$run/$n.zip"
done < <(python3 -c 'import json,sys; print(*(r["id"] for r in json.load(open(sys.argv[1]))["artifacts"]), sep="\n")' "$ART/$run/artifacts.json")
```

Контрольные суммы исходных архивов и ссылки находятся в ACTIONS-RU.md комплекта. Если артефакт истёк, отметьте отсутствие оригинала. Не создавайте его заново из локальной копии дерева.

## Привязка ревизий

Для кода ядра выбрана ревизия 42fc9486260bae11b76467145620e1e472edca8c с запросом 32e131c01a6a6b80cf5f8116a2205ac905c447c1. Для повторяемой сборки архива анализа задана ревизия документов 20b382c63bb5f835250985169ed6879f72e6c682. Манифест клиента внутри этой сборки воспроизводится в отдельном временном worktree на 32e131c. Исправленные версии клиента №1 и №2 проверяются каждая со своим исходным деревом. Никакой ELF из отчётов CI не исполняется.

Из корня клона

```bash
set -euo pipefail
bash gpu-n150/run012/tl13/lead-cross/review/verify.sh
cd gpu-n150/run012
tmp=$(mktemp -d)
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
bash tl13/native/run13.sh "$ART/52463195996" "$tmp/native"
python3 -IB tl13/client/verify.py "$ART/52464107905" | cmp - tl13/client/oi1.json
python3 -IB tl13/client/verify.py "$ART/52467540307" | cmp - tl13/client/oi2.json
python3 -IB tl13/return/firmware/verify.py "$ART/52468080404" tl13/return/firmware/dual1.log
python3 -IB tl13/return/test_actual.py tl13/return/return-20.json
python3 -IB tl13/return/persistent.py ../.. "$ART/52464594419" dc04e70d41c57b2c9e7d08e7b4f62e8d91152dad 52464594419 1
python3 -IB tl13/iris/compare7.py "$ART"/52354138282/*.zip "$ART"/52460657649/*.zip
python3 -IB tl13/graphics/review7.py "$ART"/52340558274/*.zip | cmp - tl13/evidence/present7.json
```

## Стенды с исходниками

TEN содержит базовые A0, A1, gate, ddi по первому столбцу хешей tl11/trees.txt. Проверка stage.py обратима. Для матрицы компиляции и тестов консоли SDK_ILLUMOS указывает на заголовки c893fd03ad. Заголовки XCB, медиазависимости и источники Mesa задаются отдельно. Из каталога run012

```bash
set -euo pipefail
tmp=$(mktemp -d)
export ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
pair=$tmp/staged
python3 -IB tl11/stage.py "$TEN" "$pair"
bash tl13/client/node.sh
bash tl12/client/check.sh
bash tl13/platform/console.sh "$SDK_ILLUMOS"
bash tl13/platform/check.sh
bash tl13/platform/channel.sh
bash tl13/drain/host.sh "$pair/gate" "$SDK_ILLUMOS"
bash tl12/stop/check.sh
python3 -IB tl13/result/test.py "$(git rev-parse --show-toplevel)"
for a in A0 A1; do
    bash tl13/platform/probe.sh "$pair/$a"
    bash tl13/halt/queue.sh "$pair/$a" after
    bash tl13/halt/check.sh "$pair/$a" after
    bash tl13/vm/check.sh "$pair/$a"
    CHECK_FD_MODE=after bash tl12/iris/check.sh "$pair/$a"
    bash tl12/iris/check.sh "$pair/$a"
    bash tl12/iris/check.sh "$pair/$a" "$ART"/52340382381/*.zip "$ART"/52342118296/*.zip "$ART"/52354138282/*.zip
done
bash tl13/platform/regress.sh "$pair"
python3 -IB tl13/vm/test_account.py "$pair" "$ART"/52354138282/*.zip
bash tl13/graphics/blit/check.sh "$MESA" "$XCB" "$tmp/blit"
bash tl13/media/reference/check.sh "$CLIPS" "$MEDIA_SDK" "$tmp/reference"
bash tl13/session/trace.sh "$tmp/trace"
bash tl13/session/target.sh "$tmp/target"
bash tl13/session/panel.sh "$tmp/panel"
bash tl13/session/player.sh "$tmp/panel" "$MEDIA_SDK" "$tmp/player"
```

Для CHECK_FD_MODE в Linux нужна поддержка F_DUPFD_QUERY. Для №26 следуйте tl13/linux/VERIFY26-RU.md. Для старого и нового клиента смотрите tl13/iris/OPEN-RU.md, для двух моментов проверки SG — tl13/vm/ACCOUNT-RU.md. Сравнение проекта RenkuOS проводится только по зафиксированной истории по tl13/lead-cross/review/REPLAY-RU.md. Предыдущий тест №12 остаётся на своей ревизии.
